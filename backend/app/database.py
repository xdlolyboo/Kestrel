"""Repository layer reading from Supabase, local JSON store, or mock fallback."""

from __future__ import annotations

import json
import stat as stat_mod
import threading
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from .config import BackendSettings, get_settings
from .mock_data import get_mock_dataset
from .models import (
    AppInfo,
    CompaniesResponse,
    CompanyOut,
    CompanySnapshotsResponse,
    DataSource,
    DigestHighlightOut,
    DigestsResponse,
    EvidenceSnippetOut,
    FeedResponse,
    HealthResponse,
    InsightDetailResponse,
    InsightOut,
    PipelineHealthResponse,
    PipelineRunOut,
    RawEvidenceOut,
    SentimentBreakdownOut,
    StatsSummaryResponse,
    StoreSnapshotOut,
    TopCompanyCount,
    WeeklyDigestOut,
)

ANOMALY_RATING_DELTA_THRESHOLD = -0.15
REGULATORY_DISPLAY_NAME = "BDDK / TCMB Radarı"
SECTOR_RADAR_DISPLAY_NAMES: dict[str, str] = {
    "fintech": "Fintech Ekosistem Radarı",
    "gaming": "Mobil Oyun Ekosistem Radarı",
    "mobile_apps": "Mobil Uygulama & Platform Radarı",
}
_DB_PARENTS = Path(__file__).resolve().parents
DEFAULT_LOCAL_STORE_PATH = (
    (_DB_PARENTS[2] if len(_DB_PARENTS) > 2 else _DB_PARENTS[-1]) / "data" / "local_store.json"
)


def _parse_dt(value: str | datetime) -> datetime:
    """Parse an ISO-8601 timestamp or datetime into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _sort_count_dict(counts: Counter[str]) -> dict[str, int]:
    """Return a dict sorted by descending frequency then key."""
    return {
        key: count
        for key, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    }


def _snapshot_since_bucket(snapshot_since: datetime | None) -> int | None:
    """Bucket snapshot lower-bound timestamps to 60s windows for cache keys."""
    if snapshot_since is None:
        return None
    dt = snapshot_since if snapshot_since.tzinfo is not None else snapshot_since.replace(tzinfo=UTC)
    return int(dt.astimezone(UTC).timestamp() // 60)


@dataclass
class _InFlightCall:
    """Tracks an in-flight upstream call shared by coalesced waiters."""

    event: threading.Event = field(default_factory=threading.Event)
    result: Any = None
    error: BaseException | None = None


class SingleFlight:
    """Coalesce concurrent calls for the same key into a single upstream execution."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._inflight: dict[Any, _InFlightCall] = {}

    def do(self, key: Any, fn: Callable[[], Any]) -> Any:
        """Execute ``fn`` once per key while concurrent callers wait on the leader."""
        with self._lock:
            call = self._inflight.get(key)
            if call is None:
                call = _InFlightCall()
                self._inflight[key] = call
                is_leader = True
            else:
                is_leader = False

        if not is_leader:
            call.event.wait()
            if call.error is not None:
                raise call.error
            return call.result

        try:
            result = fn()
        except BaseException as exc:
            with self._lock:
                call.error = exc
                self._inflight.pop(key, None)
            call.event.set()
            raise
        else:
            with self._lock:
                call.result = result
                self._inflight.pop(key, None)
            call.event.set()
            return result


class BackendRepository:
    """Unified read repository supporting Supabase, local JSON store, and mock fallback."""

    def __init__(
        self,
        settings: BackendSettings | None = None,
        local_store_path: Path | None = None,
        cache_ttl_seconds: float = 45.0,
    ) -> None:
        self.settings = settings or get_settings()
        self._local_store_path = local_store_path or DEFAULT_LOCAL_STORE_PATH
        self._cache_ttl_seconds = float(cache_ttl_seconds)
        self._cache_lock = threading.Lock()
        self._table_cache: dict[tuple[Any, ...], tuple[float, list[dict[str, Any]]]] = {}
        self._local_store_cache: tuple[tuple[int, int], dict[str, Any]] | None = None
        self._cache_generation = 0
        self._single_flight = SingleFlight()
        self._client: Any | None = None
        if self.settings.use_supabase:
            from supabase import create_client

            self._client = create_client(
                self.settings.supabase_url,
                self.settings.supabase_key,
            )

    def invalidate_cache(self) -> None:
        """Clear cached Supabase table payloads and parsed local-store JSON."""
        with self._cache_lock:
            self._table_cache.clear()
            self._local_store_cache = None
            self._cache_generation += 1

    def _ttl_for_table(self, table_name: str) -> float:
        """Return configured TTL in seconds for a given Supabase table."""
        if self._cache_ttl_seconds <= 0:
            return 0.0
        if table_name == "pipeline_runs":
            return min(self._cache_ttl_seconds, 15.0)
        if table_name in ("companies", "store_snapshots", "weekly_digests"):
            return max(self._cache_ttl_seconds, 60.0)
        return self._cache_ttl_seconds

    def _get_cached_table(self, cache_key: tuple[Any, ...]) -> list[dict[str, Any]] | None:
        """Return shallow-copied cached rows if present and unexpired, else None."""
        now = time.monotonic()
        with self._cache_lock:
            entry = self._table_cache.get(cache_key)
            if entry is None:
                return None
            expires_at, rows = entry
            if now >= expires_at:
                self._table_cache.pop(cache_key, None)
                return None
            return list(rows)

    def _get_or_fetch_table(
        self,
        table_name: str,
        cache_key: tuple[Any, ...],
        fetcher: Callable[[], list[dict[str, Any]]],
        *,
        bypass_cache: bool = False,
    ) -> list[dict[str, Any]]:
        """Return cached table rows or fetch via SingleFlight coalescing."""
        ttl = self._ttl_for_table(table_name)
        if not bypass_cache and ttl > 0:
            cached = self._get_cached_table(cache_key)
            if cached is not None:
                return cached

        flight_key = (cache_key, "bypass") if bypass_cache else cache_key

        def _execute() -> list[dict[str, Any]]:
            if not bypass_cache and ttl > 0:
                cached_inside = self._get_cached_table(cache_key)
                if cached_inside is not None:
                    return cached_inside

            with self._cache_lock:
                generation = self._cache_generation

            rows = fetcher()
            if ttl > 0:
                expires_at = time.monotonic() + ttl
                with self._cache_lock:
                    if self._cache_generation == generation:
                        self._table_cache[cache_key] = (expires_at, list(rows))
            return rows

        return list(self._single_flight.do(flight_key, _execute))

    def _fetch_companies(self) -> list[dict[str, Any]]:
        resp = self._client.table("companies").select("*").execute()
        return list(resp.data or [])

    def _fetch_insights(self) -> list[dict[str, Any]]:
        resp = (
            self._client.table("insights")
            .select("*")
            .order("created_at", desc=True)
            .limit(500)
            .execute()
        )
        return list(resp.data or [])

    def _fetch_snapshots(
        self,
        snapshot_company_id: str | None,
        snapshot_since: datetime | None,
    ) -> list[dict[str, Any]]:
        query = self._client.table("store_snapshots").select("*")
        if snapshot_company_id is not None:
            query = query.eq("company_id", snapshot_company_id)
        if snapshot_since is not None:
            query = query.gte("captured_at", snapshot_since.isoformat())
        resp = query.order("captured_at", desc=True).limit(1000).execute()
        return list(resp.data or [])

    def _fetch_digests(self, digest_sector: str | None) -> list[dict[str, Any]]:
        query = self._client.table("weekly_digests").select("*")
        if digest_sector is not None:
            query = query.eq("sector", digest_sector)
        resp = (
            query.order("week_start", desc=True)
            .order("created_at", desc=True)
            .limit(100)
            .execute()
        )
        return list(resp.data or [])

    def _fetch_runs(self, runs_limit: int) -> list[dict[str, Any]]:
        resp = (
            self._client.table("pipeline_runs")
            .select("*")
            .order("started_at", desc=True)
            .limit(runs_limit)
            .execute()
        )
        return list(resp.data or [])

    def _fetch_raw_items_by_ids(self, item_ids: list[str]) -> list[dict[str, Any]]:
        if not item_ids:
            return []
        resp = (
            self._client.table("raw_items")
            .select("*")
            .in_("id", item_ids)
            .execute()
        )
        return list(resp.data or [])

    @staticmethod
    def _company_fallback_url(company: dict[str, Any] | None) -> str:
        if not company:
            return ""
        apps = (company.get("config") or {}).get("apps") or []
        for app in apps:
            if not isinstance(app, dict):
                continue
            app_store_id = str(app.get("app_store_id") or "").strip()
            if app_store_id:
                return f"https://apps.apple.com/app/id{app_store_id}"
            play_store_id = str(app.get("play_store_id") or "").strip()
            if play_store_id:
                return f"https://play.google.com/store/apps/details?id={play_store_id}"
        return ""

    def _read_local_store(self) -> dict[str, Any] | None:
        """Read local_store.json if it exists and contains scraped/synthesized records."""
        try:
            st = self._local_store_path.stat()
        except OSError:
            with self._cache_lock:
                self._local_store_cache = None
            return None
        if not stat_mod.S_ISREG(st.st_mode):
            with self._cache_lock:
                self._local_store_cache = None
            return None

        file_key = (st.st_mtime_ns, st.st_size)
        with self._cache_lock:
            if self._local_store_cache is not None:
                cached_key, cached_payload = self._local_store_cache
                if cached_key == file_key:
                    return cached_payload

        try:
            payload = json.loads(self._local_store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict):
            return None
        if not (payload.get("companies") or payload.get("insights")):
            return None

        with self._cache_lock:
            self._local_store_cache = (file_key, payload)
        return payload

    @property
    def data_source(self) -> DataSource:
        """Return active backend data source ('supabase', 'local', or 'mock')."""
        if self._client is not None:
            return "supabase"
        if self._read_local_store() is not None:
            return "local"
        return "mock"

    def _load_tables(
        self,
        *,
        include_companies: bool = False,
        include_insights: bool = False,
        include_snapshots: bool = False,
        include_digests: bool = False,
        include_runs: bool = False,
        snapshot_company_id: str | None = None,
        snapshot_since: datetime | None = None,
        digest_sector: str | None = None,
        runs_limit: int = 10,
        bypass_cache: bool = False,
    ) -> dict[str, list[dict[str, Any]]]:
        """Fetch raw records from Supabase, local JSON store, or mock dataset."""
        if self._client is None:
            dataset = self._read_local_store() or get_mock_dataset()
            snapshots = list(dataset.get("store_snapshots") or [])
            if snapshot_company_id is not None:
                snapshots = [s for s in snapshots if s.get("company_id") == snapshot_company_id]
            if snapshot_since is not None:
                snapshots = [
                    s for s in snapshots if _parse_dt(s["captured_at"]) >= snapshot_since
                ]
            digests = sorted(
                list(dataset.get("weekly_digests") or []),
                key=lambda d: (str(d.get("week_start") or ""), str(d.get("created_at") or "")),
                reverse=True,
            )
            if digest_sector is not None:
                digests = [d for d in digests if d.get("sector") == digest_sector]
            runs = sorted(
                list(dataset.get("pipeline_runs") or []),
                key=lambda r: _parse_dt(r["started_at"]),
                reverse=True,
            )
            return {
                "companies": list(dataset.get("companies") or []) if include_companies else [],
                "insights": list(dataset.get("insights") or []) if include_insights else [],
                "store_snapshots": snapshots if include_snapshots else [],
                "weekly_digests": digests if include_digests else [],
                "pipeline_runs": runs[:runs_limit] if include_runs else [],
            }

        result: dict[str, list[dict[str, Any]]] = {
            "companies": [],
            "insights": [],
            "store_snapshots": [],
            "weekly_digests": [],
            "pipeline_runs": [],
        }

        tasks: list[tuple[str, tuple[Any, ...], Callable[[], list[dict[str, Any]]]]] = []
        if include_companies:
            tasks.append(("companies", ("companies",), self._fetch_companies))
        if include_insights:
            tasks.append(("insights", ("insights",), self._fetch_insights))
        if include_snapshots:
            snapshot_bucket = _snapshot_since_bucket(snapshot_since)
            tasks.append(
                (
                    "store_snapshots",
                    ("store_snapshots", snapshot_company_id, snapshot_bucket),
                    lambda: self._fetch_snapshots(snapshot_company_id, snapshot_since),
                )
            )
        if include_digests:
            tasks.append(
                (
                    "weekly_digests",
                    ("weekly_digests", digest_sector),
                    lambda: self._fetch_digests(digest_sector),
                )
            )
        if include_runs:
            tasks.append(
                (
                    "pipeline_runs",
                    ("pipeline_runs", runs_limit),
                    lambda: self._fetch_runs(runs_limit),
                )
            )

        if not tasks:
            return result

        pending: list[tuple[str, tuple[Any, ...], Callable[[], list[dict[str, Any]]]]] = []
        for table_name, cache_key, fetcher in tasks:
            if not bypass_cache and self._ttl_for_table(table_name) > 0:
                cached = self._get_cached_table(cache_key)
                if cached is not None:
                    result[table_name] = cached
                    continue
            pending.append((table_name, cache_key, fetcher))

        if not pending:
            return result

        try:
            if len(pending) == 1:
                table_name, cache_key, fetcher = pending[0]
                result[table_name] = self._get_or_fetch_table(
                    table_name,
                    cache_key,
                    fetcher,
                    bypass_cache=bypass_cache,
                )
            else:
                with ThreadPoolExecutor(max_workers=3) as executor:
                    futures = {
                        table_name: executor.submit(
                            self._get_or_fetch_table,
                            table_name,
                            cache_key,
                            fetcher,
                            bypass_cache=bypass_cache,
                        )
                        for table_name, cache_key, fetcher in pending
                    }
                    for table_name, future in futures.items():
                        result[table_name] = future.result()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Supabase veritabanına bağlanılamadı veya şema eksik "
                    f"(001_init.sql çalıştırıldı mı?): {exc}"
                ),
            ) from exc

        return result

    @staticmethod
    def _build_company_out(
        row: dict[str, Any],
        company_snapshots: list[dict[str, Any]],
        insight_count: int,
    ) -> CompanyOut:
        """Transform a raw company row plus snapshots into a CompanyOut schema."""
        config = row.get("config") or {}
        raw_apps = config.get("apps") or []
        apps = [AppInfo.model_validate(app) for app in raw_apps]

        ordered_snaps = sorted(
            company_snapshots,
            key=lambda snap: _parse_dt(snap["captured_at"]),
            reverse=True,
        )
        latest_version = next(
            (str(s["version"]) for s in ordered_snaps if s.get("version")),
            None,
        )
        latest_rating = next(
            (float(s["avg_rating"]) for s in ordered_snaps if s.get("avg_rating") is not None),
            None,
        )
        latest_chart_rank = next(
            (int(s["chart_rank"]) for s in ordered_snaps if s.get("chart_rank") is not None),
            None,
        )

        return CompanyOut(
            id=str(row["id"]),
            slug=str(row["slug"]),
            name=str(row["name"]),
            sector=row["sector"],
            region=row["region"],
            business_model=row["business_model"],
            enabled=bool(row.get("enabled", True)),
            apps=apps,
            latest_version=latest_version,
            latest_rating=latest_rating,
            latest_chart_rank=latest_chart_rank,
            insight_count=insight_count,
        )

    @staticmethod
    def _build_insight_out(
        row: dict[str, Any],
        companies_by_id: dict[str, dict[str, Any]],
    ) -> InsightOut:
        """Transform a raw insight row and company lookup into an InsightOut schema."""
        raw_company_id = row.get("company_id")
        company_id = str(raw_company_id) if raw_company_id else None
        company = companies_by_id.get(company_id) if company_id else None

        if company is not None:
            company_slug: str | None = str(company["slug"])
            company_name = str(company["name"])
            sector = company["sector"]
            region = company["region"]
            business_model = company["business_model"]
        else:
            company_slug = None
            business_model = None
            inferred_sector: str | None = None
            inferred_region: str | None = None
            if row.get("signal_type") != "regulatory":
                raw_sector = row.get("sector")
                if isinstance(raw_sector, str) and raw_sector in SECTOR_RADAR_DISPLAY_NAMES:
                    inferred_sector = raw_sector
                raw_region = row.get("region")
                if isinstance(raw_region, str) and raw_region in ("tr", "global"):
                    inferred_region = raw_region

                for snippet in row.get("evidence_snippets") or []:
                    if not isinstance(snippet, dict):
                        continue
                    snippet_sector = snippet.get("sector")
                    if inferred_sector is None and snippet_sector in SECTOR_RADAR_DISPLAY_NAMES:
                        inferred_sector = str(snippet_sector)
                        snippet_region = snippet.get("region")
                        if inferred_region is None and snippet_region in ("tr", "global"):
                            inferred_region = str(snippet_region)
                        break
                    if inferred_region is None and snippet.get("region") in ("tr", "global"):
                        inferred_region = str(snippet.get("region"))

            if inferred_sector is not None:
                sector = inferred_sector
                region = inferred_region or "global"
                company_name = SECTOR_RADAR_DISPLAY_NAMES[inferred_sector]
            else:
                company_name = REGULATORY_DISPLAY_NAME
                sector = None
                region = "tr"

        raw_sentiment = row.get("sentiment_breakdown") or {
            "dominant_sentiment": "mixed",
            "sentiment_score": 0.5,
            "top_complaints": [],
            "top_praises": [],
        }
        sentiment = SentimentBreakdownOut.model_validate(raw_sentiment)
        fallback_url = BackendRepository._company_fallback_url(company)
        snippets: list[EvidenceSnippetOut] = []
        for snippet in row.get("evidence_snippets") or []:
            parsed_snippet = EvidenceSnippetOut.model_validate(snippet)
            if not parsed_snippet.url and fallback_url:
                parsed_snippet = parsed_snippet.model_copy(update={"url": fallback_url})
            snippets.append(parsed_snippet)
        evidence_ids = [str(eid) for eid in (row.get("evidence_item_ids") or [])]

        rating_delta = row.get("rating_delta")
        return InsightOut(
            id=str(row["id"]),
            company_id=company_id,
            company_slug=company_slug,
            company_name=company_name,
            sector=sector,
            region=region,
            business_model=business_model,
            title=str(row["title"]),
            signal_type=row["signal_type"],
            feature_summary=str(row["feature_summary"]),
            target_metric=row["target_metric"],
            sentiment_breakdown=sentiment,
            pm_takeaway=str(row["pm_takeaway"]),
            impact_score=int(row["impact_score"]),
            correlated_version=row.get("correlated_version"),
            rating_delta=float(rating_delta) if rating_delta is not None else None,
            evidence_item_ids=evidence_ids,
            evidence_snippets=snippets,
            model_used=str(row.get("model_used") or "unknown"),
            created_at=_parse_dt(row["created_at"]),
        )

    def get_health(self) -> HealthResponse:
        """Return API health and active data source."""
        return HealthResponse(status="ok", data_source=self.data_source, version="0.1.0")

    def get_feed(
        self,
        *,
        sector: str | None = None,
        region: str | None = None,
        company: str | None = None,
        signal_type: str | None = None,
        target_metric: str | None = None,
        min_impact: int | None = None,
        include_regulatory: bool = False,
        q: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> FeedResponse:
        """Return filtered, paginated competitive intelligence feed."""
        tables = self._load_tables(include_companies=True, include_insights=True)
        companies_by_id = {str(c["id"]): c for c in tables["companies"]}

        enriched = [
            self._build_insight_out(row, companies_by_id)
            for row in tables["insights"]
        ]
        enriched.sort(key=lambda item: item.created_at, reverse=True)

        query_text = q.strip().lower() if q else ""
        filtered: list[InsightOut] = []
        for item in enriched:
            if sector is not None:
                matches_sector = item.sector == sector or (
                    include_regulatory
                    and sector == "fintech"
                    and item.signal_type == "regulatory"
                )
                if not matches_sector:
                    continue
            if region is not None and item.region != region:
                continue
            if company is not None and item.company_slug != company:
                continue
            if signal_type is not None and item.signal_type != signal_type:
                continue
            if target_metric is not None and item.target_metric != target_metric:
                continue
            if min_impact is not None and item.impact_score < min_impact:
                continue
            if query_text:
                haystack = " ".join(
                    (item.title, item.feature_summary, item.pm_takeaway, item.company_name)
                ).lower()
                if query_text not in haystack:
                    continue
            filtered.append(item)

        total = len(filtered)
        page = filtered[offset : offset + limit]
        return FeedResponse(
            items=page,
            total=total,
            limit=limit,
            offset=offset,
            data_source=self.data_source,
        )

    def get_companies(
        self,
        *,
        sector: str | None = None,
        region: str | None = None,
        enabled_only: bool = False,
    ) -> CompaniesResponse:
        """Return tracked companies with latest store metrics and insight counts."""
        tables = self._load_tables(
            include_companies=True,
            include_insights=True,
            include_snapshots=True,
        )
        snapshots_by_company: dict[str, list[dict[str, Any]]] = {}
        for snap in tables["store_snapshots"]:
            cid = str(snap["company_id"])
            snapshots_by_company.setdefault(cid, []).append(snap)

        insight_counts: Counter[str] = Counter()
        for insight in tables["insights"]:
            if insight.get("company_id"):
                insight_counts[str(insight["company_id"])] += 1

        items: list[CompanyOut] = []
        for row in tables["companies"]:
            if sector is not None and row.get("sector") != sector:
                continue
            if region is not None and row.get("region") != region:
                continue
            if enabled_only and not row.get("enabled", True):
                continue
            cid = str(row["id"])
            items.append(
                self._build_company_out(
                    row,
                    snapshots_by_company.get(cid, []),
                    insight_counts.get(cid, 0),
                )
            )

        items.sort(key=lambda c: (not c.enabled, -c.insight_count, c.name.lower()))
        return CompaniesResponse(items=items, total=len(items), data_source=self.data_source)

    def get_company_snapshots(
        self,
        slug: str,
        *,
        days: int = 30,
    ) -> CompanySnapshotsResponse | None:
        """Return store snapshot history and recent insights for a company slug."""
        tables = self._load_tables(include_companies=True, include_insights=True)
        companies_by_id = {str(c["id"]): c for c in tables["companies"]}
        company_row = next((c for c in tables["companies"] if c.get("slug") == slug), None)
        if company_row is None:
            return None

        company_id = str(company_row["id"])
        since = datetime.now(UTC) - timedelta(days=days)
        snap_tables = self._load_tables(
            include_snapshots=True,
            snapshot_company_id=company_id,
            snapshot_since=since,
        )
        raw_snaps = sorted(
            snap_tables["store_snapshots"],
            key=lambda s: _parse_dt(s["captured_at"]),
            reverse=True,
        )
        snapshots = [StoreSnapshotOut.model_validate(s) for s in raw_snaps]

        company_insights = [
            self._build_insight_out(row, companies_by_id)
            for row in tables["insights"]
            if row.get("company_id") and str(row["company_id"]) == company_id
        ]
        company_insights.sort(key=lambda item: item.created_at, reverse=True)

        company_out = self._build_company_out(
            company_row,
            raw_snaps,
            len(company_insights),
        )
        return CompanySnapshotsResponse(
            company=company_out,
            snapshots=snapshots,
            recent_insights=company_insights[:20],
            data_source=self.data_source,
        )

    def get_digests(
        self,
        *,
        sector: str | None = None,
        limit: int = 10,
    ) -> DigestsResponse:
        """Return weekly executive digests optionally filtered by sector."""
        tables = self._load_tables(include_digests=True, digest_sector=sector)
        raw_digests = sorted(
            tables["weekly_digests"],
            key=lambda d: (str(d["week_start"]), str(d["created_at"])),
            reverse=True,
        )
        total = len(raw_digests)
        items = [
            WeeklyDigestOut(
                id=str(row["id"]),
                week_start=row["week_start"],
                week_end=row["week_end"],
                sector=row["sector"],
                title=str(row["title"]),
                summary_markdown=str(row["summary_markdown"]),
                highlights=[
                    DigestHighlightOut.model_validate(h)
                    for h in (row.get("highlights") or [])
                ],
                insight_ids=[str(iid) for iid in (row.get("insight_ids") or [])],
                webhook_sent_at=(
                    _parse_dt(row["webhook_sent_at"])
                    if row.get("webhook_sent_at")
                    else None
                ),
                created_at=_parse_dt(row["created_at"]),
            )
            for row in raw_digests[:limit]
        ]
        return DigestsResponse(items=items, total=total, data_source=self.data_source)

    def get_stats_summary(
        self,
        *,
        days: int = 7,
        sector: str | None = None,
    ) -> StatsSummaryResponse:
        """Return KPI aggregations across recent insights and tracked companies."""
        tables = self._load_tables(include_companies=True, include_insights=True)
        companies_by_id = {str(c["id"]): c for c in tables["companies"]}
        cutoff = datetime.now(UTC) - timedelta(days=days)

        recent_insights = [
            item
            for item in (
                self._build_insight_out(row, companies_by_id)
                for row in tables["insights"]
            )
            if item.created_at >= cutoff
        ]
        if sector == "fintech":
            recent_insights = [
                item
                for item in recent_insights
                if item.sector == "fintech" or item.signal_type == "regulatory"
            ]
        elif sector is not None:
            recent_insights = [
                item for item in recent_insights if item.sector == sector
            ]

        sector_companies = [
            c
            for c in tables["companies"]
            if sector is None or c.get("sector") == sector
        ]

        signal_counts: Counter[str] = Counter()
        metric_counts: Counter[str] = Counter()
        company_counts: Counter[tuple[str, str]] = Counter()
        high_impact_count = 0
        anomaly_count = 0

        for insight in recent_insights:
            signal_counts[insight.signal_type] += 1
            metric_counts[insight.target_metric] += 1
            if insight.impact_score >= 4:
                high_impact_count += 1
            if (
                insight.rating_delta is not None
                and insight.rating_delta <= ANOMALY_RATING_DELTA_THRESHOLD
            ):
                anomaly_count += 1
            if insight.company_slug is not None:
                company_counts[(insight.company_slug, insight.company_name)] += 1

        top_companies = [
            TopCompanyCount(slug=slug, name=name, count=count)
            for (slug, name), count in sorted(
                company_counts.items(),
                key=lambda kv: (-kv[1], kv[0][1].lower()),
            )[:10]
        ]

        return StatsSummaryResponse(
            total_insights=len(recent_insights),
            high_impact_count=high_impact_count,
            anomaly_count=anomaly_count,
            tracked_companies=len(sector_companies),
            enabled_companies=sum(1 for c in sector_companies if c.get("enabled")),
            by_signal_type=_sort_count_dict(signal_counts),
            by_target_metric=_sort_count_dict(metric_counts),
            top_companies=top_companies,
            data_source=self.data_source,
        )

    def get_pipeline_health(
        self,
        *,
        limit: int = 10,
        refresh: bool = False,
    ) -> PipelineHealthResponse:
        """Return recent pipeline run telemetry logs."""
        tables = self._load_tables(
            include_runs=True,
            runs_limit=limit,
            bypass_cache=refresh,
        )
        raw_runs = sorted(
            tables["pipeline_runs"],
            key=lambda r: _parse_dt(r["started_at"]),
            reverse=True,
        )[:limit]
        runs = [
            PipelineRunOut(
                id=str(row["id"]),
                run_type=row["run_type"],
                status=row["status"],
                started_at=_parse_dt(row["started_at"]),
                finished_at=(
                    _parse_dt(row["finished_at"]) if row.get("finished_at") else None
                ),
                items_fetched=int(row.get("items_fetched") or 0),
                items_inserted=int(row.get("items_inserted") or 0),
                insights_created=int(row.get("insights_created") or 0),
                llm_requests_used=int(row.get("llm_requests_used") or 0),
                source_stats=dict(row.get("source_stats") or {}),
                errors=list(row.get("errors") or []),
            )
            for row in raw_runs
        ]
        return PipelineHealthResponse(runs=runs, data_source=self.data_source)

    def get_insight_detail(self, insight_id: str) -> InsightDetailResponse | None:
        """Return full insight payload and untruncated backing raw_items."""
        tables = self._load_tables(include_companies=True, include_insights=True)
        companies_by_id = {str(c["id"]): c for c in tables["companies"]}

        target_row = next(
            (row for row in tables["insights"] if str(row["id"]) == insight_id),
            None,
        )
        if target_row is None:
            return None

        insight_out = self._build_insight_out(target_row, companies_by_id)
        company = (
            companies_by_id.get(insight_out.company_id)
            if insight_out.company_id
            else None
        )
        fallback_url = self._company_fallback_url(company)

        snippet_by_id = {s.item_id: s for s in insight_out.evidence_snippets}
        ordered_ids: list[str] = []
        seen_ids: set[str] = set()
        for raw_id in [*insight_out.evidence_item_ids, *(s.item_id for s in insight_out.evidence_snippets)]:
            if raw_id and raw_id not in seen_ids:
                seen_ids.add(raw_id)
                ordered_ids.append(raw_id)

        raw_rows: list[dict[str, Any]] = []
        if ordered_ids:
            if self._client is not None:
                cache_key = ("raw_items", tuple(sorted(ordered_ids)))
                try:
                    raw_rows = self._get_or_fetch_table(
                        "raw_items",
                        cache_key,
                        lambda: self._fetch_raw_items_by_ids(ordered_ids),
                    )
                except Exception:
                    raw_rows = []
            else:
                local_dataset = self._read_local_store()
                if local_dataset is not None:
                    id_set = set(ordered_ids)
                    raw_rows = [
                        r
                        for r in (local_dataset.get("raw_items") or [])
                        if str(r.get("id") or "") in id_set
                    ]

        raw_by_id = {str(r["id"]): r for r in raw_rows if r.get("id")}
        resolved_items: list[RawEvidenceOut] = []
        for item_id in ordered_ids:
            raw_row = raw_by_id.get(item_id)
            snippet = snippet_by_id.get(item_id)
            if raw_row is not None:
                meta = dict(raw_row.get("metadata") or {})
                raw_rating = meta.get("rating")
                rating = (
                    raw_rating
                    if isinstance(raw_rating, (int, float))
                    else (snippet.rating if snippet else None)
                )
                url = str(raw_row.get("url") or (snippet.url if snippet else "") or fallback_url)
                resolved_items.append(
                    RawEvidenceOut(
                        id=item_id,
                        item_type=raw_row["item_type"],
                        source_name=str(raw_row.get("source_name") or (snippet.source_name if snippet else "")),
                        title=str(raw_row.get("title") or (snippet.title if snippet else "")),
                        content=str(raw_row.get("content") or raw_row.get("title") or (snippet.excerpt if snippet else "")),
                        url=url,
                        published_at=_parse_dt(raw_row.get("published_at") or insight_out.created_at),
                        rating=rating,
                        metadata=meta,
                    )
                )
            elif snippet is not None:
                resolved_items.append(
                    RawEvidenceOut(
                        id=snippet.item_id,
                        item_type=snippet.item_type,
                        source_name=snippet.source_name,
                        title=snippet.title,
                        content=snippet.excerpt,
                        url=snippet.url or fallback_url,
                        published_at=snippet.published_at,
                        rating=snippet.rating,
                        metadata={},
                    )
                )

        return InsightDetailResponse(
            insight=insight_out,
            raw_items=resolved_items,
            data_source=self.data_source,
        )
