"""Zero-API-key Hacker News Algolia community discussion scraper."""

from __future__ import annotations

import re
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

HN_ALGOLIA_SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"


def _as_dict(entry: Any) -> dict[str, Any]:
    if hasattr(entry, "model_dump"):
        return dict(entry.model_dump())
    if isinstance(entry, dict):
        return entry
    return {}


def _match_company_in_sector(
    text: str,
    sector: str | None,
    enabled_companies: list[dict[str, Any]],
) -> str | None:
    for company in enabled_companies:
        if sector and company.get("sector") != sector:
            continue
        cfg = get_company_config(company)
        keywords = list(cfg.get("rss_keywords") or [])
        if company.get("name"):
            keywords.append(str(company["name"]))
        for kw in keywords:
            term = str(kw).strip()
            if len(term) < 2:
                continue
            pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
            if re.search(pattern, text, re.IGNORECASE):
                cid = company.get("id")
                return str(cid) if cid is not None else None
    return None


def collect_community_items(
    companies: list[dict[str, Any]],
    community_queries: list[dict[str, Any]],
    lookback_days: int = 7,
    min_points: int = 5,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Collect recent Hacker News stories via Algolia search_by_date API."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []

    enabled_companies = [c for c in companies if c.get("enabled", True)]
    cutoff_ts = int((datetime.now(UTC) - timedelta(days=lookback_days)).timestamp())

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for raw_q in community_queries or []:
            q_cfg = _as_dict(raw_q)
            query = str(q_cfg.get("query") or "").strip()
            q_key = str(q_cfg.get("key") or query or "hn")
            if not query:
                continue

            q_sector = q_cfg.get("sector")
            q_region = str(q_cfg.get("region") or "global")
            q_min_points = int(
                q_cfg["min_points"] if q_cfg.get("min_points") is not None else min_points
            )
            q_max_items = int(q_cfg.get("max_items") or 10)

            try:
                resp = http.get(
                    HN_ALGOLIA_SEARCH_URL,
                    params={
                        "query": query,
                        "tags": "story",
                        "numericFilters": f"created_at_i>{cutoff_ts},points>={q_min_points}",
                        "hitsPerPage": q_max_items,
                    },
                    timeout=DEFAULT_TIMEOUT,
                )
                resp.raise_for_status()
                hits = resp.json().get("hits") or []
            except Exception as exc:
                errors.append(f"hacker_news:{q_key}: {exc}")
                continue

            for hit in hits:
                if not isinstance(hit, dict):
                    continue
                object_id = str(hit.get("objectID") or "").strip()
                if not object_id:
                    continue

                dedup_hash = compute_dedup_hash("hacker_news", object_id)
                if dedup_hash in seen_hashes:
                    continue
                seen_hashes.add(dedup_hash)

                title = strip_html(
                    str(hit.get("title") or hit.get("story_title") or "").strip()
                )
                if not title:
                    continue

                story_url = str(hit.get("url") or "").strip()
                points = int(hit.get("points") or 0)
                num_comments = int(hit.get("num_comments") or 0)
                story_text = strip_html(str(hit.get("story_text") or "").strip())
                content = (
                    story_text
                    or f"{title} ({points} points, {num_comments} comments on Hacker News)"
                )

                hn_url = f"https://news.ycombinator.com/item?id={object_id}"
                matched_company_id = _match_company_in_sector(
                    f"{title} {story_url}",
                    str(q_sector) if q_sector else None,
                    enabled_companies,
                )

                raw_items.append(
                    {
                        "company_id": matched_company_id,
                        "dedup_hash": dedup_hash,
                        "item_type": "news",
                        "source_name": "Hacker News",
                        "title": title,
                        "content": content,
                        "url": story_url or hn_url,
                        "published_at": parse_datetime(hit.get("created_at")).isoformat(),
                        "metadata": {
                            "feed": "hacker_news",
                            "query_key": q_key,
                            "object_id": object_id,
                            "points": points,
                            "num_comments": num_comments,
                            "hn_url": hn_url,
                            "sector": q_sector,
                            "region": q_region,
                        },
                    }
                )

    return raw_items, {"hacker_news": len(raw_items)}, errors
