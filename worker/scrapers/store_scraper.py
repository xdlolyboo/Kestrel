"""App Store (official iTunes endpoints) and Google Play store scraper."""

from __future__ import annotations

import time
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
    strip_html,
)

try:
    from google_play_scraper import Sort  # type: ignore[import-untyped]
    from google_play_scraper import app as gp_app
    from google_play_scraper import reviews as gp_reviews
except ImportError:  # pragma: no cover
    Sort = None  # type: ignore[assignment]
    gp_app = None  # type: ignore[assignment]
    gp_reviews = None  # type: ignore[assignment]

ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"
ITUNES_REVIEWS_URL = (
    "https://itunes.apple.com/{country}/rss/customerreviews/"
    "page={page}/id={app_id}/sortby=mostrecent/json"
)

_GENERIC_RELEASE_NOTES = {
    "",
    "bug fixes",
    "bug fixes.",
    "minor bug fixes",
    "bug fixes and improvements",
    "performance improvements",
    "stability improvements",
    "hata düzeltmeleri",
    "hata gidermeleri",
    "iyileştirmeler",
    "performans iyileştirmeleri",
}


def fetch_app_store_details(
    app_id: str, country: str = "tr", client: httpx.Client | None = None
) -> dict[str, Any] | None:
    """Fetch App Store metadata from Apple's official iTunes Lookup endpoint."""
    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        resp = http.get(
            ITUNES_LOOKUP_URL,
            params={"id": str(app_id), "country": country.lower()},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()

    results = data.get("results") or []
    if not results:
        return None
    item = results[0]
    avg_rating = item.get("averageUserRating")
    rating_count = item.get("userRatingCount")
    return {
        "app_identifier": str(item.get("trackId") or app_id),
        "app_name": str(item.get("trackName") or ""),
        "version": str(item.get("version") or "").strip(),
        "release_notes": strip_html(str(item.get("releaseNotes") or "")),
        "avg_rating": round(float(avg_rating), 2) if avg_rating is not None else None,
        "rating_count": int(rating_count) if rating_count is not None else None,
        "url": str(item.get("trackViewUrl") or ""),
        "release_date": item.get("currentVersionReleaseDate") or item.get("releaseDate"),
    }


def _extract_entry_link(entry: dict[str, Any]) -> str:
    link_obj = entry.get("link")
    if isinstance(link_obj, dict):
        attrs = link_obj.get("attributes") or {}
        return str(attrs.get("href") or "")
    if isinstance(link_obj, list) and link_obj:
        first = link_obj[0]
        if isinstance(first, dict):
            return str((first.get("attributes") or {}).get("href") or "")
    return ""


def fetch_app_store_reviews(
    app_id: str,
    country: str = "tr",
    pages: int = 2,
    lookback_days: int = 7,
    client: httpx.Client | None = None,
    include_praise_for_version: str | None = None,
    max_critical_reviews: int = 20,
    max_praise_reviews: int = 6,
) -> list[dict[str, Any]]:
    """Fetch recent 1-3★ critical and optional version-matched 4-5★ praise reviews."""
    cutoff = datetime.now(UTC) - timedelta(days=lookback_days)
    critical_reviews: list[dict[str, Any]] = []
    praise_reviews: list[dict[str, Any]] = []
    target_ver = (include_praise_for_version or "").strip()

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for page in range(1, max(1, pages) + 1):
            url = ITUNES_REVIEWS_URL.format(
                country=country.lower(), page=page, app_id=str(app_id)
            )
            resp = http.get(url, timeout=DEFAULT_TIMEOUT)
            if page > 1 and resp.status_code in (400, 404):
                break
            resp.raise_for_status()
            payload = resp.json()

            raw_entries = payload.get("feed", {}).get("entry") or []
            if isinstance(raw_entries, dict):
                raw_entries = [raw_entries]
            if not raw_entries:
                break

            found_review = False
            for entry in raw_entries:
                if not isinstance(entry, dict):
                    continue
                # Skip Apple's app metadata header entry
                if "im:name" in entry or "im:rating" not in entry:
                    continue
                found_review = True

                rating_label = (entry.get("im:rating") or {}).get("label")
                try:
                    rating = int(str(rating_label))
                except (TypeError, ValueError):
                    continue

                published_at = parse_datetime(
                    (entry.get("updated") or {}).get("label")
                )
                if published_at < cutoff:
                    continue

                review_version = str(
                    (entry.get("im:version") or {}).get("label") or ""
                ).strip()
                content = strip_html(
                    str((entry.get("content") or {}).get("label") or "")
                )

                is_critical = rating <= 3
                is_praise = rating >= 4 and bool(target_ver)
                if not is_critical and not is_praise:
                    continue
                if is_critical and len(critical_reviews) >= max_critical_reviews:
                    continue
                if is_praise:
                    if len(praise_reviews) >= max_praise_reviews or len(content) < 25:
                        continue
                    if (
                        target_ver != "*"
                        and review_version
                        and review_version != target_ver
                    ):
                        continue

                record = {
                    "review_id": str((entry.get("id") or {}).get("label") or ""),
                    "title": strip_html(
                        str((entry.get("title") or {}).get("label") or "")
                    ),
                    "content": content,
                    "rating": rating,
                    "version": review_version,
                    "author": str(
                        ((entry.get("author") or {}).get("name") or {}).get("label")
                        or ""
                    ),
                    "url": _extract_entry_link(entry),
                    "published_at": published_at,
                }
                if is_critical:
                    critical_reviews.append(record)
                else:
                    praise_reviews.append(record)
            if not found_review:
                break

    return critical_reviews + praise_reviews


def detect_snapshot_anomaly(
    prev: dict[str, Any] | None,
    current: dict[str, Any],
    rating_drop_threshold: float = -0.15,
) -> dict[str, Any]:
    """Compare previous and current store snapshots for version/rating anomalies."""
    curr_version = str(current.get("version") or "").strip()
    prev_version = str(prev.get("version") or "").strip() if prev else ""
    version_changed = bool(prev is not None and curr_version and curr_version != prev_version)

    notes_clean = strip_html(str(current.get("release_notes") or "")).strip().lower()
    silent_update = bool(
        version_changed
        and (len(notes_clean) < 20 or notes_clean in _GENERIC_RELEASE_NOTES)
    )

    rating_delta: float | None = None
    if (
        prev is not None
        and prev.get("avg_rating") is not None
        and current.get("avg_rating") is not None
    ):
        rating_delta = round(
            float(current["avg_rating"]) - float(prev["avg_rating"]), 2
        )

    rating_drop_alert = bool(
        rating_delta is not None and rating_delta <= rating_drop_threshold
    )

    return {
        "version_changed": version_changed,
        "silent_update": silent_update,
        "rating_delta": rating_delta,
        "rating_drop_alert": rating_drop_alert,
        "previous_version": prev_version or None,
        "current_version": curr_version or None,
    }


def _build_store_raw_items(
    company_id: str,
    company_slug: str,
    store: str,
    source_name: str,
    snapshot: dict[str, Any],
    prev_snapshot: dict[str, Any] | None,
    anomaly: dict[str, Any],
    reviews: list[dict[str, Any]],
    app_url: str,
    release_published_at: datetime,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    app_name = snapshot["app_name"]
    app_identifier = snapshot["app_identifier"]
    version = snapshot["version"]

    if prev_snapshot is None or anomaly["version_changed"]:
        release_notes = snapshot["release_notes"] or "(No release notes provided)"
        title = (
            f"{app_name} v{version} ({source_name})"
            if version
            else f"{app_name} ({source_name})"
        )
        items.append(
            {
                "company_id": company_id,
                "dedup_hash": compute_dedup_hash(
                    "release_note", company_slug, store, app_identifier, version or title
                ),
                "item_type": "release_note",
                "source_name": source_name,
                "title": title,
                "content": release_notes,
                "url": app_url,
                "published_at": release_published_at.isoformat(),
                "metadata": {
                    "store": store,
                    "app_name": app_name,
                    "app_identifier": app_identifier,
                    "version": version,
                    "chart_rank": snapshot.get("chart_rank"),
                    "anomaly": anomaly,
                    "rating_delta": anomaly["rating_delta"],
                },
            }
        )

    for rev in reviews:
        rev_id = rev.get("review_id") or ""
        rev_title = rev.get("title") or f"{rev['rating']}★ Yorum — {app_name}"
        rev_content = rev.get("content") or rev_title
        pub_dt: datetime = rev["published_at"]
        items.append(
            {
                "company_id": company_id,
                "dedup_hash": compute_dedup_hash(
                    "store_review",
                    company_slug,
                    store,
                    app_identifier,
                    rev_id or f"{rev.get('author', '')}:{rev_content[:120]}",
                ),
                "item_type": "store_review",
                "source_name": source_name,
                "title": rev_title,
                "content": rev_content,
                "url": rev.get("url") or app_url,
                "published_at": pub_dt.isoformat(),
                "metadata": {
                    "store": store,
                    "app_name": app_name,
                    "app_identifier": app_identifier,
                    "rating": rev["rating"],
                    "review_sentiment": "critical" if int(rev["rating"]) <= 3 else "praise",
                    "version": rev.get("version") or version,
                    "author": rev.get("author") or "",
                    "anomaly": anomaly,
                    "rating_delta": anomaly["rating_delta"],
                },
            }
        )

    return items


def _fetch_google_play_data(
    play_store_id: str,
    country: str,
    lang: str,
    lookback_days: int,
    max_critical_reviews: int = 20,
    max_praise_reviews: int = 6,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if gp_app is None or gp_reviews is None or Sort is None:
        raise RuntimeError("google-play-scraper is not installed")

    details = gp_app(play_store_id, lang=lang, country=country)
    avg_score = details.get("score")
    ratings_cnt = details.get("ratings")
    current_version = str(details.get("version") or "").strip()
    app_info = {
        "app_identifier": play_store_id,
        "app_name": str(details.get("title") or play_store_id),
        "version": current_version,
        "release_notes": strip_html(str(details.get("recentChanges") or "")),
        "avg_rating": round(float(avg_score), 2) if avg_score is not None else None,
        "rating_count": int(ratings_cnt) if ratings_cnt is not None else None,
        "url": str(
            details.get("url")
            or f"https://play.google.com/store/apps/details?id={play_store_id}"
        ),
        "release_date": details.get("updated"),
    }

    cutoff = datetime.now(UTC) - timedelta(days=lookback_days)
    raw_reviews, _ = gp_reviews(
        play_store_id,
        lang=lang,
        country=country,
        sort=Sort.NEWEST,
        count=80,
    )
    critical_reviews: list[dict[str, Any]] = []
    version_praise: list[dict[str, Any]] = []
    general_praise: list[dict[str, Any]] = []

    for r in raw_reviews or []:
        score = r.get("score")
        if score is None:
            continue
        rating = int(score)
        pub_dt = parse_datetime(r.get("at"))
        if pub_dt < cutoff:
            continue
        content = strip_html(str(r.get("content") or ""))
        rev_ver = str(r.get("reviewCreatedVersion") or "").strip()

        record = {
            "review_id": str(r.get("reviewId") or ""),
            "title": f"{rating}★ Google Play Yorumu",
            "content": content,
            "rating": rating,
            "version": rev_ver,
            "author": str(r.get("userName") or ""),
            "url": app_info["url"],
            "published_at": pub_dt,
        }

        if rating <= 3:
            if len(critical_reviews) < max_critical_reviews:
                critical_reviews.append(record)
        elif len(content) >= 25:
            if current_version and rev_ver == current_version:
                version_praise.append(record)
            else:
                general_praise.append(record)

    praise_reviews = (version_praise + general_praise)[:max_praise_reviews]
    return app_info, critical_reviews + praise_reviews


def collect_store_data(
    companies: list[dict[str, Any]],
    repo: Any,
    charts_by_country: dict[str, dict[str, int]],
    lookback_days: int = 7,
    rating_drop_threshold: float = -0.15,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int], list[str]]:
    """Collect App Store & Google Play snapshots, release notes, and 1-3★ reviews."""
    raw_items: list[dict[str, Any]] = []
    new_snapshots: list[dict[str, Any]] = []
    errors: list[str] = []
    app_store_count = 0
    play_store_count = 0
    seen_hashes: set[str] = set()
    gp_calls = 0

    enabled_companies = [c for c in companies if c.get("enabled", True)]
    now_dt = datetime.now(UTC)

    def _append_items(items: list[dict[str, Any]]) -> int:
        added = 0
        for item in items:
            if item["dedup_hash"] in seen_hashes:
                continue
            seen_hashes.add(item["dedup_hash"])
            raw_items.append(item)
            added += 1
        return added

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for company in enabled_companies:
            cfg = get_company_config(company)
            apps = cfg.get("apps") or []
            company_id = company["id"]
            company_slug = company["slug"]

            for app_cfg in apps:
                app_name_cfg = str(app_cfg.get("name") or company["name"])
                country = str(app_cfg.get("country") or "tr").strip().lower()
                lang = str(app_cfg.get("lang") or "tr").strip().lower()

                app_store_id = str(app_cfg.get("app_store_id") or "").strip()
                if app_store_id:
                    try:
                        details = fetch_app_store_details(
                            app_store_id, country=country, client=http
                        )
                        if details is not None:
                            chart_rank = charts_by_country.get(country, {}).get(
                                app_store_id
                            )
                            snapshot = {
                                "company_id": company_id,
                                "app_identifier": app_store_id,
                                "app_name": details["app_name"] or app_name_cfg,
                                "store": "app_store",
                                "country": country,
                                "version": details["version"],
                                "release_notes": details["release_notes"],
                                "avg_rating": details["avg_rating"],
                                "rating_count": details["rating_count"],
                                "chart_name": "top-free" if chart_rank else None,
                                "chart_rank": chart_rank,
                                "captured_at": now_dt.isoformat(),
                            }
                            prev = repo.get_latest_store_snapshot(
                                company_id, app_store_id, "app_store"
                            )
                            anomaly = detect_snapshot_anomaly(
                                prev, snapshot, rating_drop_threshold
                            )
                            new_snapshots.append(snapshot)

                            reviews = fetch_app_store_reviews(
                                app_store_id,
                                country=country,
                                pages=2,
                                lookback_days=lookback_days,
                                client=http,
                                include_praise_for_version=details["version"] or "*",
                            )
                            rel_dt = (
                                parse_datetime(details.get("release_date"))
                                if details.get("release_date")
                                else now_dt
                            )
                            built = _build_store_raw_items(
                                company_id=company_id,
                                company_slug=company_slug,
                                store="app_store",
                                source_name="App Store",
                                snapshot=snapshot,
                                prev_snapshot=prev,
                                anomaly=anomaly,
                                reviews=reviews,
                                app_url=details["url"],
                                release_published_at=rel_dt,
                            )
                            app_store_count += _append_items(built)
                    except Exception as exc:
                        errors.append(
                            f"app_store:{company_slug}:{app_store_id}: {exc}"
                        )

                play_store_id = str(app_cfg.get("play_store_id") or "").strip()
                if play_store_id:
                    if gp_calls > 0:
                        time.sleep(0.5)
                    gp_calls += 1
                    try:
                        details, reviews = _fetch_google_play_data(
                            play_store_id=play_store_id,
                            country=country,
                            lang=lang,
                            lookback_days=lookback_days,
                        )
                        snapshot = {
                            "company_id": company_id,
                            "app_identifier": play_store_id,
                            "app_name": details["app_name"] or app_name_cfg,
                            "store": "play_store",
                            "country": country,
                            "version": details["version"],
                            "release_notes": details["release_notes"],
                            "avg_rating": details["avg_rating"],
                            "rating_count": details["rating_count"],
                            "chart_name": None,
                            "chart_rank": None,
                            "captured_at": now_dt.isoformat(),
                        }
                        prev = repo.get_latest_store_snapshot(
                            company_id, play_store_id, "play_store"
                        )
                        anomaly = detect_snapshot_anomaly(
                            prev, snapshot, rating_drop_threshold
                        )
                        new_snapshots.append(snapshot)

                        rel_dt = (
                            parse_datetime(details.get("release_date"))
                            if details.get("release_date")
                            else now_dt
                        )
                        built = _build_store_raw_items(
                            company_id=company_id,
                            company_slug=company_slug,
                            store="play_store",
                            source_name="Google Play",
                            snapshot=snapshot,
                            prev_snapshot=prev,
                            anomaly=anomaly,
                            reviews=reviews,
                            app_url=details["url"],
                            release_published_at=rel_dt,
                        )
                        play_store_count += _append_items(built)
                    except Exception as exc:
                        errors.append(
                            f"play_store:{company_slug}:{play_store_id}: {exc}"
                        )

    source_stats = {
        "app_store": app_store_count,
        "play_store": play_store_count,
    }
    return raw_items, new_snapshots, source_stats, errors
