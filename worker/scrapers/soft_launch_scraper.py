"""App Store developer catalog soft-launch detector via iTunes Lookup API."""

from __future__ import annotations

import json
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from worker.scrapers import (
    DEFAULT_TIMEOUT,
    compute_dedup_hash,
    create_http_client,
    get_company_config,
    parse_datetime,
)

ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"


def fetch_developer_apps(
    developer_id: str,
    country: str = "us",
    client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    """Fetch all software apps published under an Apple developer ID."""
    dev_id = str(developer_id or "").strip()
    if not dev_id:
        return []

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        resp = http.get(
            ITUNES_LOOKUP_URL,
            params={"id": dev_id, "entity": "software", "country": country},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        payload = resp.json()

    apps: list[dict[str, Any]] = []
    for item in payload.get("results") or []:
        if not isinstance(item, dict):
            continue
        if item.get("wrapperType") != "software":
            continue
        track_id = str(item.get("trackId") or "").strip()
        if not track_id:
            continue
        apps.append(
            {
                "track_id": track_id,
                "track_name": str(item.get("trackName") or "").strip(),
                "bundle_id": str(item.get("bundleId") or "").strip(),
                "release_date": str(item.get("releaseDate") or "").strip(),
                "genre": str(item.get("primaryGenreName") or "").strip(),
                "url": str(item.get("trackViewUrl") or "").strip(),
                "version": str(item.get("version") or "").strip(),
                "description": str(item.get("description") or "").strip(),
            }
        )
    return apps


def _resolve_developer_country(cfg: dict[str, Any]) -> str:
    apps_cfg = cfg.get("apps") or []
    if isinstance(apps_cfg, list) and apps_cfg and isinstance(apps_cfg[0], dict):
        first_country = str(apps_cfg[0].get("country") or "").strip().lower()
        if first_country:
            return first_country
    return "us"


def _extract_previous_track_ids(prev_snapshot: dict[str, Any] | None) -> set[str]:
    if prev_snapshot is None:
        return set()
    raw_content = prev_snapshot.get("content_markdown")
    if not raw_content:
        return set()
    try:
        parsed = json.loads(str(raw_content))
    except (TypeError, ValueError):
        return set()
    if not isinstance(parsed, list):
        return set()

    prev_ids: set[str] = set()
    for entry in parsed:
        if isinstance(entry, dict) and entry.get("track_id"):
            tid = str(entry["track_id"]).strip()
            if tid:
                prev_ids.add(tid)
        elif isinstance(entry, str) and entry.strip():
            prev_ids.add(entry.strip())
    return prev_ids


def collect_soft_launch_items(
    companies: list[dict[str, Any]],
    repo: Any,
    recent_launch_days: int = 45,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Detect new app releases / soft launches from Apple developer catalogs."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []

    now = datetime.now(UTC)
    baseline_cutoff = now - timedelta(days=recent_launch_days)

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for company in companies:
            if not company.get("enabled", True):
                continue
            cfg = get_company_config(company)
            developer_id = str(cfg.get("apple_developer_id") or "").strip()
            if not developer_id:
                continue

            slug = str(company.get("slug") or "")
            company_name = str(company.get("name") or slug)
            country = _resolve_developer_country(cfg)

            try:
                apps = fetch_developer_apps(developer_id, country=country, client=http)
                page_key = f"itunes_dev:{slug}:{developer_id}"
                prev = repo.get_latest_page_snapshot(page_key) if repo is not None else None
                prev_ids = _extract_previous_track_ids(prev)

                sorted_ids = sorted(app["track_id"] for app in apps)
                catalog_hash = compute_dedup_hash("itunes_dev", developer_id, *sorted_ids)

                if repo is not None and (prev is None or prev.get("content_hash") != catalog_hash):
                    repo.insert_page_snapshot(
                        {
                            "company_id": company.get("id"),
                            "page_key": page_key,
                            "page_url": f"https://apps.apple.com/developer/id{developer_id}",
                            "page_type": "blog",
                            "content_hash": catalog_hash,
                            "content_markdown": json.dumps(
                                [
                                    {
                                        "track_id": a["track_id"],
                                        "track_name": a["track_name"],
                                        "bundle_id": a["bundle_id"],
                                        "release_date": a["release_date"],
                                    }
                                    for a in apps
                                ],
                                ensure_ascii=False,
                            ),
                        }
                    )
            except Exception as exc:
                errors.append(f"soft_launch:{slug}:{developer_id}: {exc}")
                continue

            launches: list[dict[str, Any]] = []
            for app in apps:
                if prev is not None:
                    if app["track_id"] not in prev_ids:
                        launches.append(app)
                else:
                    release_raw = app.get("release_date")
                    if not release_raw:
                        continue
                    release_dt = parse_datetime(release_raw)
                    if release_dt >= baseline_cutoff:
                        launches.append(app)

            for app in launches:
                dedup_hash = compute_dedup_hash("soft_launch", slug, app["track_id"])
                if dedup_hash in seen_hashes:
                    continue
                seen_hashes.add(dedup_hash)
                published_iso = (
                    parse_datetime(app["release_date"]).isoformat()
                    if app.get("release_date")
                    else datetime.now(UTC).isoformat()
                )
                raw_items.append(
                    {
                        "company_id": company.get("id"),
                        "dedup_hash": dedup_hash,
                        "item_type": "release_note",
                        "source_name": "App Store Soft Launch Radar",
                        "title": f"{company_name} yeni uygulama / soft launch: {app['track_name']}",
                        "content": (
                            f"Kategori: {app['genre']} | Sürüm: {app['version']} | Bundle: {app['bundle_id']}\n"
                            f"{app['description'][:900]}"
                        ),
                        "url": app["url"],
                        "published_at": published_iso,
                        "metadata": {
                            "signal_hint": "soft_launch",
                            "app_id": app["track_id"],
                            "app_name": app["track_name"],
                            "bundle_id": app["bundle_id"],
                            "genre": app["genre"],
                            "developer_id": developer_id,
                            "anomaly": True,
                        },
                    }
                )

    return raw_items, {"soft_launch": len(raw_items)}, errors
