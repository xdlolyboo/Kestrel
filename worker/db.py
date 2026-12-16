"""Database repository protocol and implementations (Supabase + InMemory + LocalJson)."""

from __future__ import annotations

import json
import os
import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from worker.config import WorkerSettings, get_settings

_COMPANY_CONFIG_KEYS = (
    "apps",
    "rss_keywords",
    "news_locale",
    "blog_urls",
    "rss_feeds",
    "monitored_pages",
    "youtube_channels",
    "apple_developer_id",
)


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _parse_iso_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    if isinstance(value, str) and value.strip():
        try:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
        except ValueError:
            pass
    return datetime.min.replace(tzinfo=UTC)


def _normalize_company_payload(company: dict[str, Any]) -> dict[str, Any]:
    """Normalize a company dict (from YAML or DB shape) into DB columns."""
    raw_config = company.get("config")
    config: dict[str, Any] = dict(raw_config) if isinstance(raw_config, dict) else {}
    for key in _COMPANY_CONFIG_KEYS:
        if key in company and key not in config:
            config[key] = company[key]

    return {
        "slug": company["slug"],
        "name": company["name"],
        "sector": company["sector"],
        "region": company["region"],
        "business_model": company["business_model"],
        "enabled": bool(company.get("enabled", True)),
        "config": config,
    }


def _insight_matches_sector(
    insight: dict[str, Any],
    sector: str,
    sector_by_company_id: dict[str, str | None],
) -> bool:
    """Return True when an insight belongs to the requested sector (including radar & regulatory)."""
    cid = insight.get("company_id")
    if cid:
        return sector_by_company_id.get(str(cid)) == sector
    if insight.get("signal_type") == "regulatory":
        return sector == "fintech"
    raw_sector = insight.get("sector")
    if isinstance(raw_sector, str) and raw_sector == sector:
        return True
    for snippet in insight.get("evidence_snippets") or []:
        if isinstance(snippet, dict) and snippet.get("sector") == sector:
            return True
    return False


def _normalize_raw_item(item: dict[str, Any], now_iso: str) -> dict[str, Any]:
    """Ensure required defaults and UUID id on a raw_items row."""
    pub = item.get("published_at")
    if isinstance(pub, datetime):
        pub_str = (pub if pub.tzinfo else pub.replace(tzinfo=UTC)).isoformat()
    elif isinstance(pub, str) and pub.strip():
        pub_str = pub
    else:
        pub_str = now_iso

    return {
        "id": str(item.get("id") or uuid.uuid4()),
        "company_id": item.get("company_id"),
        "dedup_hash": str(item["dedup_hash"]),
        "item_type": str(item["item_type"]),
        "source_name": str(item["source_name"]),
        "title": str(item["title"]),
        "content": str(item.get("content") or ""),
        "url": str(item.get("url") or ""),
        "published_at": pub_str,
        "fetched_at": str(item.get("fetched_at") or now_iso),
        "processed_at": item.get("processed_at"),
        "metadata": dict(item.get("metadata") or {}),
    }


@runtime_checkable
class Repository(Protocol):
    """Persistence interface shared across scrapers, analyzer, and pipeline."""

    def sync_companies(self, companies: list[dict[str, Any]]) -> dict[str, str]: ...

    def list_companies(self, enabled_only: bool = False) -> list[dict[str, Any]]: ...

    def get_company_by_slug(self, slug: str) -> dict[str, Any] | None: ...

    def insert_raw_items(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]: ...

    def get_unprocessed_raw_items(
        self, company_id: str | None = None, only_unassigned: bool = False
    ) -> list[dict[str, Any]]: ...

    def mark_raw_items_processed(self, item_ids: list[str]) -> None: ...

    def get_latest_store_snapshot(
        self, company_id: str, app_identifier: str, store: str
    ) -> dict[str, Any] | None: ...

    def insert_store_snapshots(
        self, snapshots: list[dict[str, Any]]
    ) -> list[dict[str, Any]]: ...

    def get_latest_page_snapshot(self, page_key: str) -> dict[str, Any] | None: ...

    def insert_page_snapshot(self, snapshot: dict[str, Any]) -> dict[str, Any]: ...

    def insert_insights(
        self, insights: list[dict[str, Any]]
    ) -> list[dict[str, Any]]: ...

    def get_recent_insights(
        self, days: int = 7, sector: str | None = None
    ) -> list[dict[str, Any]]: ...

    def upsert_weekly_digest(self, digest: dict[str, Any]) -> dict[str, Any]: ...

    def create_pipeline_run(self, run_type: str) -> dict[str, Any]: ...

    def finish_pipeline_run(
        self, run_id: str, status: str, stats: dict[str, Any]
    ) -> dict[str, Any]: ...

    def fail_stale_running_runs(self, max_age_minutes: int = 60) -> int: ...


class InMemoryRepository:
    """In-memory repository used for dry runs and unit tests."""

    def __init__(self) -> None:
        self.companies: dict[str, dict[str, Any]] = {}
        self._companies_by_slug: dict[str, str] = {}
        self.raw_items: list[dict[str, Any]] = []
        self._raw_dedup_hashes: set[str] = set()
        self.store_snapshots: list[dict[str, Any]] = []
        self.page_snapshots: list[dict[str, Any]] = []
        self.insights: list[dict[str, Any]] = []
        self.weekly_digests: list[dict[str, Any]] = []
        self.pipeline_runs: dict[str, dict[str, Any]] = {}

    def sync_companies(self, companies: list[dict[str, Any]]) -> dict[str, str]:
        now = _utc_now_iso()
        slug_to_id: dict[str, str] = {}
        for company in companies:
            normalized = _normalize_company_payload(company)
            slug = normalized["slug"]
            existing_id = self._companies_by_slug.get(slug)
            if existing_id and existing_id in self.companies:
                record = self.companies[existing_id]
                record.update(normalized)
                record["updated_at"] = now
                slug_to_id[slug] = existing_id
            else:
                new_id = str(company.get("id") or uuid.uuid4())
                record = {
                    "id": new_id,
                    **normalized,
                    "created_at": str(company.get("created_at") or now),
                    "updated_at": now,
                }
                self.companies[new_id] = record
                self._companies_by_slug[slug] = new_id
                slug_to_id[slug] = new_id
        return slug_to_id

    def list_companies(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        rows = list(self.companies.values())
        if enabled_only:
            rows = [r for r in rows if r.get("enabled", True)]
        return [deepcopy(r) for r in rows]

    def get_company_by_slug(self, slug: str) -> dict[str, Any] | None:
        company_id = self._companies_by_slug.get(slug)
        if not company_id:
            return None
        row = self.companies.get(company_id)
        return deepcopy(row) if row else None

    def insert_raw_items(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not items:
            return []
        now = _utc_now_iso()
        inserted: list[dict[str, Any]] = []
        for item in items:
            row = _normalize_raw_item(item, now)
            dedup_hash = row["dedup_hash"]
            if dedup_hash in self._raw_dedup_hashes:
                continue
            self._raw_dedup_hashes.add(dedup_hash)
            self.raw_items.append(row)
            inserted.append(deepcopy(row))
        return inserted

    def get_unprocessed_raw_items(
        self, company_id: str | None = None, only_unassigned: bool = False
    ) -> list[dict[str, Any]]:
        results = [r for r in self.raw_items if r.get("processed_at") is None]
        if only_unassigned:
            results = [r for r in results if r.get("company_id") is None]
        elif company_id is not None:
            results = [r for r in results if r.get("company_id") == company_id]
        results.sort(key=lambda r: _parse_iso_dt(r.get("published_at")), reverse=True)
        return [deepcopy(r) for r in results]

    def mark_raw_items_processed(self, item_ids: list[str]) -> None:
        if not item_ids:
            return
        id_set = set(item_ids)
        now = _utc_now_iso()
        for row in self.raw_items:
            if row["id"] in id_set:
                row["processed_at"] = now

    def get_latest_store_snapshot(
        self, company_id: str, app_identifier: str, store: str
    ) -> dict[str, Any] | None:
        matches = [
            s
            for s in self.store_snapshots
            if s.get("company_id") == company_id
            and s.get("app_identifier") == app_identifier
            and s.get("store") == store
        ]
        if not matches:
            return None
        latest = max(matches, key=lambda s: _parse_iso_dt(s.get("captured_at")))
        return deepcopy(latest)

    def insert_store_snapshots(
        self, snapshots: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if not snapshots:
            return []
        now = _utc_now_iso()
        inserted: list[dict[str, Any]] = []
        for snap in snapshots:
            row = {
                "id": str(snap.get("id") or uuid.uuid4()),
                "company_id": snap["company_id"],
                "app_identifier": str(snap["app_identifier"]),
                "app_name": str(snap["app_name"]),
                "store": str(snap["store"]),
                "country": str(snap.get("country") or "tr"),
                "version": str(snap.get("version") or ""),
                "release_notes": str(snap.get("release_notes") or ""),
                "avg_rating": snap.get("avg_rating"),
                "rating_count": snap.get("rating_count"),
                "chart_name": snap.get("chart_name"),
                "chart_rank": snap.get("chart_rank"),
                "captured_at": str(snap.get("captured_at") or now),
            }
            self.store_snapshots.append(row)
            inserted.append(deepcopy(row))
        return inserted

    def get_latest_page_snapshot(self, page_key: str) -> dict[str, Any] | None:
        matches = [s for s in self.page_snapshots if s.get("page_key") == page_key]
        if not matches:
            return None
        latest = max(matches, key=lambda s: _parse_iso_dt(s.get("captured_at")))
        return deepcopy(latest)

    def insert_page_snapshot(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now_iso()
        row = {
            "id": str(snapshot.get("id") or uuid.uuid4()),
            "company_id": snapshot.get("company_id"),
            "page_key": str(snapshot["page_key"]),
            "page_url": str(snapshot["page_url"]),
            "page_type": str(snapshot["page_type"]),
            "content_hash": str(snapshot["content_hash"]),
            "content_markdown": str(snapshot.get("content_markdown") or ""),
            "captured_at": str(snapshot.get("captured_at") or now),
        }
        self.page_snapshots.append(row)
        return deepcopy(row)

    def insert_insights(self, insights: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not insights:
            return []
        now = _utc_now_iso()
        inserted: list[dict[str, Any]] = []
        for ins in insights:
            row = {
                "id": str(ins.get("id") or uuid.uuid4()),
                "company_id": ins.get("company_id"),
                "title": str(ins["title"]),
                "signal_type": str(ins["signal_type"]),
                "feature_summary": str(ins["feature_summary"]),
                "target_metric": str(ins["target_metric"]),
                "sentiment_breakdown": deepcopy(ins["sentiment_breakdown"]),
                "pm_takeaway": str(ins["pm_takeaway"]),
                "impact_score": int(ins["impact_score"]),
                "correlated_version": ins.get("correlated_version"),
                "rating_delta": ins.get("rating_delta"),
                "evidence_item_ids": list(ins.get("evidence_item_ids") or []),
                "evidence_snippets": deepcopy(ins.get("evidence_snippets") or []),
                "model_used": str(ins["model_used"]),
                "created_at": str(ins.get("created_at") or now),
            }
            self.insights.append(row)
            inserted.append(deepcopy(row))
        return inserted

    def get_recent_insights(
        self, days: int = 7, sector: str | None = None
    ) -> list[dict[str, Any]]:
        cutoff = datetime.now(UTC) - timedelta(days=days)
        sector_by_id = {
            str(cid): comp.get("sector") for cid, comp in self.companies.items()
        }
        results: list[dict[str, Any]] = []
        for ins in self.insights:
            if _parse_iso_dt(ins.get("created_at")) < cutoff:
                continue
            if sector is not None and not _insight_matches_sector(
                ins, sector, sector_by_id
            ):
                continue
            results.append(deepcopy(ins))
        results.sort(key=lambda r: _parse_iso_dt(r.get("created_at")), reverse=True)
        return results

    def upsert_weekly_digest(self, digest: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now_iso()
        week_start = str(digest["week_start"])
        sector = str(digest["sector"])
        for idx, existing in enumerate(self.weekly_digests):
            if (
                str(existing.get("week_start")) == week_start
                and existing.get("sector") == sector
            ):
                updated = {
                    **existing,
                    **deepcopy(digest),
                    "id": existing["id"],
                    "week_start": week_start,
                    "week_end": str(digest["week_end"]),
                    "sector": sector,
                }
                self.weekly_digests[idx] = updated
                return deepcopy(updated)

        row = {
            "id": str(digest.get("id") or uuid.uuid4()),
            "week_start": week_start,
            "week_end": str(digest["week_end"]),
            "sector": sector,
            "title": str(digest["title"]),
            "summary_markdown": str(digest["summary_markdown"]),
            "highlights": deepcopy(digest.get("highlights") or []),
            "insight_ids": list(digest.get("insight_ids") or []),
            "webhook_sent_at": digest.get("webhook_sent_at"),
            "created_at": str(digest.get("created_at") or now),
        }
        self.weekly_digests.append(row)
        return deepcopy(row)

    def create_pipeline_run(self, run_type: str) -> dict[str, Any]:
        now = _utc_now_iso()
        run_id = str(uuid.uuid4())
        row = {
            "id": run_id,
            "run_type": run_type,
            "status": "running",
            "started_at": now,
            "finished_at": None,
            "items_fetched": 0,
            "items_inserted": 0,
            "insights_created": 0,
            "llm_requests_used": 0,
            "source_stats": {},
            "errors": [],
        }
        self.pipeline_runs[run_id] = row
        return deepcopy(row)

    def finish_pipeline_run(
        self, run_id: str, status: str, stats: dict[str, Any]
    ) -> dict[str, Any]:
        row = self.pipeline_runs.get(run_id)
        if row is None:
            row = {
                "id": run_id,
                "run_type": stats.get("run_type", "scrape_and_analyze"),
                "started_at": _utc_now_iso(),
            }
            self.pipeline_runs[run_id] = row
        row.update(
            {
                "status": status,
                "finished_at": stats.get("finished_at") or _utc_now_iso(),
                "items_fetched": int(stats.get("items_fetched", 0)),
                "items_inserted": int(stats.get("items_inserted", 0)),
                "insights_created": int(stats.get("insights_created", 0)),
                "llm_requests_used": int(stats.get("llm_requests_used", 0)),
                "source_stats": deepcopy(stats.get("source_stats", {})),
                "errors": deepcopy(stats.get("errors", [])),
            }
        )
        return deepcopy(row)

    def fail_stale_running_runs(self, max_age_minutes: int = 60) -> int:
        cutoff = datetime.now(UTC) - timedelta(minutes=max_age_minutes)
        now_iso = _utc_now_iso()
        cleaned = 0
        for row in self.pipeline_runs.values():
            if row.get("status") != "running":
                continue
            if _parse_iso_dt(row.get("started_at")) < cutoff:
                row["status"] = "failed"
                row["finished_at"] = now_iso
                errors = list(row.get("errors") or [])
                errors.append(
                    "Marked failed automatically: stale running session exceeded timeout"
                )
                row["errors"] = errors
                cleaned += 1
        return cleaned


class SupabaseRepository:
    """Supabase PostgREST repository backed by supabase-py service role client."""

    def __init__(self, supabase_url: str, supabase_service_role_key: str) -> None:
        try:
            from supabase import create_client
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "The 'supabase' package is required for SupabaseRepository."
            ) from exc
        self._client = create_client(supabase_url, supabase_service_role_key)

    def sync_companies(self, companies: list[dict[str, Any]]) -> dict[str, str]:
        if not companies:
            return {}
        payload = [_normalize_company_payload(c) for c in companies]
        resp = (
            self._client.table("companies")
            .upsert(payload, on_conflict="slug")
            .execute()
        )
        rows = resp.data or []
        if rows:
            return {row["slug"]: row["id"] for row in rows if "slug" in row and "id" in row}
        slugs = [p["slug"] for p in payload]
        fetched = (
            self._client.table("companies")
            .select("id,slug")
            .in_("slug", slugs)
            .execute()
        )
        return {row["slug"]: row["id"] for row in (fetched.data or [])}

    def list_companies(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        query = self._client.table("companies").select("*")
        if enabled_only:
            query = query.eq("enabled", True)
        resp = query.order("name").execute()
        return list(resp.data or [])

    def get_company_by_slug(self, slug: str) -> dict[str, Any] | None:
        resp = (
            self._client.table("companies")
            .select("*")
            .eq("slug", slug)
            .limit(1)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else None

    def insert_raw_items(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not items:
            return []
        now = _utc_now_iso()
        deduped_batch: list[dict[str, Any]] = []
        seen_hashes: set[str] = set()
        for item in items:
            row = _normalize_raw_item(item, now)
            h = row["dedup_hash"]
            if h not in seen_hashes:
                seen_hashes.add(h)
                deduped_batch.append(row)

        all_hashes = [r["dedup_hash"] for r in deduped_batch]
        existing_hashes: set[str] = set()
        chunk_size = 100
        for i in range(0, len(all_hashes), chunk_size):
            chunk = all_hashes[i : i + chunk_size]
            resp = (
                self._client.table("raw_items")
                .select("dedup_hash")
                .in_("dedup_hash", chunk)
                .execute()
            )
            for r in resp.data or []:
                existing_hashes.add(r["dedup_hash"])

        new_rows = [r for r in deduped_batch if r["dedup_hash"] not in existing_hashes]
        if not new_rows:
            return []

        inserted: list[dict[str, Any]] = []
        for i in range(0, len(new_rows), chunk_size):
            chunk = new_rows[i : i + chunk_size]
            resp = (
                self._client.table("raw_items")
                .upsert(chunk, on_conflict="dedup_hash", ignore_duplicates=True)
                .execute()
            )
            inserted.extend(resp.data or [])
        return inserted

    def get_unprocessed_raw_items(
        self, company_id: str | None = None, only_unassigned: bool = False
    ) -> list[dict[str, Any]]:
        query = self._client.table("raw_items").select("*").is_("processed_at", "null")
        if only_unassigned:
            query = query.is_("company_id", "null")
        elif company_id is not None:
            query = query.eq("company_id", company_id)
        resp = query.order("published_at", desc=True).execute()
        return list(resp.data or [])

    def mark_raw_items_processed(self, item_ids: list[str]) -> None:
        if not item_ids:
            return
        now = _utc_now_iso()
        chunk_size = 100
        for i in range(0, len(item_ids), chunk_size):
            chunk = item_ids[i : i + chunk_size]
            (
                self._client.table("raw_items")
                .update({"processed_at": now})
                .in_("id", chunk)
                .execute()
            )

    def get_latest_store_snapshot(
        self, company_id: str, app_identifier: str, store: str
    ) -> dict[str, Any] | None:
        resp = (
            self._client.table("store_snapshots")
            .select("*")
            .eq("company_id", company_id)
            .eq("app_identifier", app_identifier)
            .eq("store", store)
            .order("captured_at", desc=True)
            .limit(1)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else None

    def insert_store_snapshots(
        self, snapshots: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        if not snapshots:
            return []
        now = _utc_now_iso()
        payload = [
            {
                "id": str(s.get("id") or uuid.uuid4()),
                "company_id": s["company_id"],
                "app_identifier": str(s["app_identifier"]),
                "app_name": str(s["app_name"]),
                "store": str(s["store"]),
                "country": str(s.get("country") or "tr"),
                "version": str(s.get("version") or ""),
                "release_notes": str(s.get("release_notes") or ""),
                "avg_rating": s.get("avg_rating"),
                "rating_count": s.get("rating_count"),
                "chart_name": s.get("chart_name"),
                "chart_rank": s.get("chart_rank"),
                "captured_at": str(s.get("captured_at") or now),
            }
            for s in snapshots
        ]
        resp = self._client.table("store_snapshots").insert(payload).execute()
        return list(resp.data or [])

    def get_latest_page_snapshot(self, page_key: str) -> dict[str, Any] | None:
        resp = (
            self._client.table("page_snapshots")
            .select("*")
            .eq("page_key", page_key)
            .order("captured_at", desc=True)
            .limit(1)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else None

    def insert_page_snapshot(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now_iso()
        payload = {
            "id": str(snapshot.get("id") or uuid.uuid4()),
            "company_id": snapshot.get("company_id"),
            "page_key": str(snapshot["page_key"]),
            "page_url": str(snapshot["page_url"]),
            "page_type": str(snapshot["page_type"]),
            "content_hash": str(snapshot["content_hash"]),
            "content_markdown": str(snapshot.get("content_markdown") or ""),
            "captured_at": str(snapshot.get("captured_at") or now),
        }
        resp = self._client.table("page_snapshots").insert(payload).execute()
        rows = resp.data or []
        return rows[0] if rows else payload

    def insert_insights(self, insights: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not insights:
            return []
        now = _utc_now_iso()
        payload = [
            {
                "id": str(ins.get("id") or uuid.uuid4()),
                "company_id": ins.get("company_id"),
                "title": str(ins["title"]),
                "signal_type": str(ins["signal_type"]),
                "feature_summary": str(ins["feature_summary"]),
                "target_metric": str(ins["target_metric"]),
                "sentiment_breakdown": ins["sentiment_breakdown"],
                "pm_takeaway": str(ins["pm_takeaway"]),
                "impact_score": int(ins["impact_score"]),
                "correlated_version": ins.get("correlated_version"),
                "rating_delta": ins.get("rating_delta"),
                "evidence_item_ids": list(ins.get("evidence_item_ids") or []),
                "evidence_snippets": list(ins.get("evidence_snippets") or []),
                "model_used": str(ins["model_used"]),
                "created_at": str(ins.get("created_at") or now),
            }
            for ins in insights
        ]
        resp = self._client.table("insights").insert(payload).execute()
        return list(resp.data or [])

    def get_recent_insights(
        self, days: int = 7, sector: str | None = None
    ) -> list[dict[str, Any]]:
        cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat()
        resp = (
            self._client.table("insights")
            .select("*")
            .gte("created_at", cutoff)
            .order("created_at", desc=True)
            .execute()
        )
        rows = list(resp.data or [])
        if sector is None:
            return rows
        companies = self.list_companies(enabled_only=False)
        sector_by_id = {str(c["id"]): c.get("sector") for c in companies}
        return [
            r for r in rows if _insight_matches_sector(r, sector, sector_by_id)
        ]

    def upsert_weekly_digest(self, digest: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now_iso()
        payload = {
            "id": str(digest.get("id") or uuid.uuid4()),
            "week_start": str(digest["week_start"]),
            "week_end": str(digest["week_end"]),
            "sector": str(digest["sector"]),
            "title": str(digest["title"]),
            "summary_markdown": str(digest["summary_markdown"]),
            "highlights": list(digest.get("highlights") or []),
            "insight_ids": list(digest.get("insight_ids") or []),
            "webhook_sent_at": digest.get("webhook_sent_at"),
            "created_at": str(digest.get("created_at") or now),
        }
        resp = (
            self._client.table("weekly_digests")
            .upsert(payload, on_conflict="week_start,sector")
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else payload

    def create_pipeline_run(self, run_type: str) -> dict[str, Any]:
        payload = {
            "id": str(uuid.uuid4()),
            "run_type": run_type,
            "status": "running",
            "started_at": _utc_now_iso(),
            "finished_at": None,
            "items_fetched": 0,
            "items_inserted": 0,
            "insights_created": 0,
            "llm_requests_used": 0,
            "source_stats": {},
            "errors": [],
        }
        resp = self._client.table("pipeline_runs").insert(payload).execute()
        rows = resp.data or []
        return rows[0] if rows else payload

    def finish_pipeline_run(
        self, run_id: str, status: str, stats: dict[str, Any]
    ) -> dict[str, Any]:
        payload = {
            "status": status,
            "finished_at": stats.get("finished_at") or _utc_now_iso(),
            "items_fetched": int(stats.get("items_fetched", 0)),
            "items_inserted": int(stats.get("items_inserted", 0)),
            "insights_created": int(stats.get("insights_created", 0)),
            "llm_requests_used": int(stats.get("llm_requests_used", 0)),
            "source_stats": stats.get("source_stats", {}),
            "errors": stats.get("errors", []),
        }
        resp = (
            self._client.table("pipeline_runs")
            .update(payload)
            .eq("id", run_id)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else {"id": run_id, **payload}

    def fail_stale_running_runs(self, max_age_minutes: int = 60) -> int:
        cutoff = (datetime.now(UTC) - timedelta(minutes=max_age_minutes)).isoformat()
        now_iso = _utc_now_iso()
        resp = (
            self._client.table("pipeline_runs")
            .select("id,errors")
            .eq("status", "running")
            .lt("started_at", cutoff)
            .execute()
        )
        stale_rows = list(resp.data or [])
        cleaned = 0
        for row in stale_rows:
            rid = row.get("id")
            if not rid:
                continue
            errors = list(row.get("errors") or [])
            errors.append(
                "Marked failed automatically: stale running session exceeded timeout"
            )
            (
                self._client.table("pipeline_runs")
                .update(
                    {
                        "status": "failed",
                        "finished_at": now_iso,
                        "errors": errors,
                    }
                )
                .eq("id", rid)
                .execute()
            )
            cleaned += 1
        return cleaned


def _has_valid_supabase_creds(settings: WorkerSettings) -> bool:
    url = settings.supabase_url.strip()
    key = settings.supabase_service_role_key.strip()
    if not url or not key:
        return False
    if "your-project-ref" in url or key.startswith("your-"):
        return False
    return True


_DEFAULT_LOCAL_STORE_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "local_store.json"
)


class LocalJsonRepository(InMemoryRepository):
    """JSON-backed local repository for running live scraping + AI without Supabase."""

    def __init__(self, file_path: Path | None = None) -> None:
        super().__init__()
        self.file_path = file_path or _DEFAULT_LOCAL_STORE_PATH
        self._load()

    def _load(self) -> None:
        if not self.file_path.is_file():
            return
        try:
            payload = json.loads(self.file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(payload, dict):
            return

        for comp in payload.get("companies") or []:
            cid = str(comp.get("id") or "")
            slug = str(comp.get("slug") or "")
            if cid and slug:
                self.companies[cid] = comp
                self._companies_by_slug[slug] = cid

        for item in payload.get("raw_items") or []:
            self.raw_items.append(item)
            if item.get("dedup_hash"):
                self._raw_dedup_hashes.add(str(item["dedup_hash"]))

        self.store_snapshots = list(payload.get("store_snapshots") or [])
        self.page_snapshots = list(payload.get("page_snapshots") or [])
        self.insights = list(payload.get("insights") or [])
        self.weekly_digests = list(payload.get("weekly_digests") or [])
        for run in payload.get("pipeline_runs") or []:
            rid = str(run.get("id") or "")
            if rid:
                self.pipeline_runs[rid] = run

    def _save(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        runs = sorted(
            self.pipeline_runs.values(),
            key=lambda r: _parse_iso_dt(r.get("started_at")),
            reverse=True,
        )
        payload = {
            "companies": list(self.companies.values()),
            "raw_items": self.raw_items,
            "store_snapshots": self.store_snapshots,
            "page_snapshots": self.page_snapshots,
            "insights": self.insights,
            "weekly_digests": self.weekly_digests,
            "pipeline_runs": runs,
        }
        tmp_path = self.file_path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_path, self.file_path)

    def sync_companies(self, companies: list[dict[str, Any]]) -> dict[str, str]:
        result = super().sync_companies(companies)
        self._save()
        return result

    def insert_raw_items(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result = super().insert_raw_items(items)
        if result:
            self._save()
        return result

    def mark_raw_items_processed(self, item_ids: list[str]) -> None:
        super().mark_raw_items_processed(item_ids)
        if item_ids:
            self._save()

    def insert_store_snapshots(
        self, snapshots: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        result = super().insert_store_snapshots(snapshots)
        if result:
            self._save()
        return result

    def insert_page_snapshot(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        result = super().insert_page_snapshot(snapshot)
        self._save()
        return result

    def insert_insights(self, insights: list[dict[str, Any]]) -> list[dict[str, Any]]:
        result = super().insert_insights(insights)
        if result:
            self._save()
        return result

    def upsert_weekly_digest(self, digest: dict[str, Any]) -> dict[str, Any]:
        result = super().upsert_weekly_digest(digest)
        self._save()
        return result

    def create_pipeline_run(self, run_type: str) -> dict[str, Any]:
        result = super().create_pipeline_run(run_type)
        self._save()
        return result

    def finish_pipeline_run(
        self, run_id: str, status: str, stats: dict[str, Any]
    ) -> dict[str, Any]:
        result = super().finish_pipeline_run(run_id, status, stats)
        self._save()
        return result

    def fail_stale_running_runs(self, max_age_minutes: int = 60) -> int:
        cleaned = super().fail_stale_running_runs(max_age_minutes=max_age_minutes)
        if cleaned:
            self._save()
        return cleaned


def get_repository(
    dry_run: bool = False,
    settings: WorkerSettings | None = None,
    local_path: Path | None = None,
) -> Repository:
    """Return SupabaseRepository when configured, LocalJsonRepository on disk, or InMemoryRepository for dry_run."""
    if dry_run:
        return InMemoryRepository()
    cfg = settings or get_settings()
    if _has_valid_supabase_creds(cfg):
        return SupabaseRepository(
            supabase_url=cfg.supabase_url.strip(),
            supabase_service_role_key=cfg.supabase_service_role_key.strip(),
        )
    return LocalJsonRepository(file_path=local_path)
