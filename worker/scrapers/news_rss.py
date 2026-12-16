"""Google News RSS and sector RSS feed collector."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote_plus

import httpx

from worker.scrapers import (
    DEFAULT_TIMEOUT,
    compute_dedup_hash,
    create_http_client,
    get_company_config,
    parse_rss_entries,
)


def build_google_news_rss_url(
    query: str, hl: str = "tr", gl: str = "TR", ceid: str = "TR:tr"
) -> str:
    """Build a Google News RSS search URL for the given query and locale."""
    encoded_q = quote_plus(query.strip())
    return f"https://news.google.com/rss/search?q={encoded_q}&hl={hl}&gl={gl}&ceid={ceid}"


def _resolve_locale(company: dict[str, Any], cfg: dict[str, Any]) -> tuple[str, str, str]:
    locale = cfg.get("news_locale")
    if isinstance(locale, dict):
        return (
            str(locale.get("hl") or "tr"),
            str(locale.get("gl") or "TR"),
            str(locale.get("ceid") or "TR:tr"),
        )
    if isinstance(locale, str) and "-" in locale:
        hl, gl = locale.split("-", 1)
        return hl.lower(), gl.upper(), f"{gl.upper()}:{hl.lower()}"
    if company.get("region") == "global":
        return "en", "US", "US:en"
    return "tr", "TR", "TR:tr"


def _format_or_query(keywords: list[str]) -> str:
    parts: list[str] = []
    for kw in keywords:
        cleaned = str(kw).strip()
        if not cleaned:
            continue
        if " " in cleaned and not (cleaned.startswith('"') and cleaned.endswith('"')):
            parts.append(f'"{cleaned}"')
        else:
            parts.append(cleaned)
    return " OR ".join(parts)


def _matches_company(text: str, company: dict[str, Any], cfg: dict[str, Any]) -> bool:
    keywords = list(cfg.get("rss_keywords") or [])
    if company.get("name"):
        keywords.append(str(company["name"]))
    for kw in keywords:
        term = str(kw).strip()
        if len(term) < 2:
            continue
        pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False


def _matches_feed_keywords(text: str, keywords: list[Any]) -> bool:
    if not keywords:
        return True
    lower_text = text.lower()
    for kw in keywords:
        term = str(kw).strip()
        if len(term) < 2:
            continue
        pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
        if re.search(pattern, text, re.IGNORECASE):
            return True
        if len(term) >= 4 and term.lower() in lower_text:
            return True
    return False


def _make_news_raw_item(
    company_id: str | None,
    company_slug: str,
    entry: dict[str, Any],
    source_name: str,
    metadata: dict[str, Any],
    *,
    dedup_hash: str | None = None,
    item_type: str = "news",
) -> dict[str, Any]:
    title = entry.get("title") or "(No title)"
    url = entry.get("link") or ""
    content = entry.get("summary") or title
    published_at: datetime = entry["published_at"]
    return {
        "company_id": company_id,
        "dedup_hash": dedup_hash or compute_dedup_hash("news", company_slug, url or title),
        "item_type": item_type,
        "source_name": source_name,
        "title": title,
        "content": content,
        "url": url,
        "published_at": published_at.isoformat(),
        "metadata": metadata,
    }


def collect_news_items(
    companies: list[dict[str, Any]],
    sector_feeds: list[dict[str, Any]],
    lookback_hours: int = 48,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Fetch Google News RSS, company blog/Medium RSS feeds, and sector RSS feeds."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []
    google_news_count = 0
    company_rss_count = 0
    sector_rss_count = 0

    enabled_companies = [c for c in companies if c.get("enabled", True)]
    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=lookback_hours)
    company_rss_cutoff = now - timedelta(hours=max(lookback_hours, 24 * 14))

    def _add_item(item: dict[str, Any]) -> bool:
        if item["dedup_hash"] in seen_hashes:
            return False
        seen_hashes.add(item["dedup_hash"])
        raw_items.append(item)
        return True

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for company in enabled_companies:
            cfg = get_company_config(company)
            keywords = [str(k).strip() for k in (cfg.get("rss_keywords") or []) if str(k).strip()]
            if keywords:
                query = _format_or_query(keywords)
                hl, gl, ceid = _resolve_locale(company, cfg)
                rss_url = build_google_news_rss_url(query=query, hl=hl, gl=gl, ceid=ceid)
                try:
                    resp = http.get(rss_url, timeout=DEFAULT_TIMEOUT)
                    resp.raise_for_status()
                    entries = parse_rss_entries(resp.text)
                except Exception as exc:
                    errors.append(f"google_news:{company.get('slug', 'unknown')}: {exc}")
                else:
                    for entry in entries:
                        if entry["published_at"] < cutoff:
                            continue
                        src_name = entry.get("source") or "Google News"
                        item = _make_news_raw_item(
                            company_id=company["id"],
                            company_slug=company["slug"],
                            entry=entry,
                            source_name=src_name,
                            metadata={"feed": "google_news", "query": query},
                        )
                        if _add_item(item):
                            google_news_count += 1

            for feed_entry in cfg.get("rss_feeds") or []:
                feed_url = (
                    str(feed_entry.get("url") or "").strip()
                    if isinstance(feed_entry, dict)
                    else str(feed_entry or "").strip()
                )
                if not feed_url:
                    continue
                try:
                    resp = http.get(feed_url, timeout=DEFAULT_TIMEOUT)
                    resp.raise_for_status()
                    entries = parse_rss_entries(resp.text)
                except Exception as exc:
                    errors.append(f"company_rss:{company.get('slug', 'unknown')}: {exc}")
                    continue

                for entry in entries:
                    if entry["published_at"] < company_rss_cutoff:
                        continue
                    title = entry.get("title") or "(No title)"
                    url = entry.get("link") or ""
                    item = _make_news_raw_item(
                        company_id=company["id"],
                        company_slug=company["slug"],
                        entry=entry,
                        source_name=f"{company['name']} Blog/Medium",
                        metadata={"feed": "company_rss", "feed_url": feed_url},
                        dedup_hash=compute_dedup_hash(
                            "company_rss", company["slug"], url or title
                        ),
                        item_type="blog_post",
                    )
                    if _add_item(item):
                        company_rss_count += 1

        rss_sector_feeds = [
            feed
            for feed in (sector_feeds or [])
            if feed.get("type") == "rss" and str(feed.get("url") or "").strip()
        ]

        def _fetch_one_sector_feed(
            feed: dict[str, Any],
        ) -> tuple[dict[str, Any], list[dict[str, Any]] | None, str | None]:
            feed_url = str(feed.get("url") or "").strip()
            feed_name = str(feed.get("name") or "Sector RSS")
            try:
                if client is not None:
                    resp = http.get(feed_url, timeout=DEFAULT_TIMEOUT)
                    resp.raise_for_status()
                    return feed, parse_rss_entries(resp.text), None
                with create_http_client(DEFAULT_TIMEOUT) as worker_http:
                    resp = worker_http.get(feed_url, timeout=DEFAULT_TIMEOUT)
                    resp.raise_for_status()
                    return feed, parse_rss_entries(resp.text), None
            except Exception as exc:
                return feed, None, f"sector_rss:{feed_name}: {exc}"

        if client is not None or len(rss_sector_feeds) <= 1:
            fetched_sector_feeds = [
                _fetch_one_sector_feed(feed) for feed in rss_sector_feeds
            ]
        else:
            with ThreadPoolExecutor(max_workers=6) as pool:
                fetched_sector_feeds = list(
                    pool.map(_fetch_one_sector_feed, rss_sector_feeds)
                )

        for feed, entries, fetch_error in fetched_sector_feeds:
            feed_url = str(feed.get("url") or "").strip()
            feed_name = str(feed.get("name") or "Sector RSS")
            if fetch_error is not None or entries is None:
                if fetch_error:
                    errors.append(fetch_error)
                continue

            feed_sector = feed.get("sector")
            feed_region = feed.get("region") or "global"
            feed_key = str(feed.get("key") or feed_name.lower().replace(" ", "_"))
            feed_keywords = list(feed.get("keywords") or [])
            max_sector_items = int(feed.get("max_items") or 4)
            feed_cutoff = now - timedelta(hours=int(feed.get("lookback_hours") or lookback_hours))
            sector_wide_count = 0

            for entry in entries:
                if entry["published_at"] < feed_cutoff:
                    continue
                haystack = f"{entry.get('title', '')} {entry.get('summary', '')}"
                matched_any = False
                for company in enabled_companies:
                    if feed_sector and company.get("sector") != feed_sector:
                        continue
                    cfg = get_company_config(company)
                    if _matches_company(haystack, company, cfg):
                        matched_any = True
                        item = _make_news_raw_item(
                            company_id=company["id"],
                            company_slug=company["slug"],
                            entry=entry,
                            source_name=feed_name,
                            metadata={"feed": "sector_rss", "feed_url": feed_url},
                        )
                        if _add_item(item):
                            sector_rss_count += 1

                if not matched_any:
                    if feed_keywords and not _matches_feed_keywords(haystack, feed_keywords):
                        continue
                    if sector_wide_count >= max_sector_items:
                        continue
                    title = entry.get("title") or "(No title)"
                    url = entry.get("link") or ""
                    sector_item = _make_news_raw_item(
                        company_id=None,
                        company_slug="",
                        entry=entry,
                        source_name=feed_name,
                        metadata={
                            "feed": "sector_rss",
                            "feed_key": feed_key,
                            "feed_url": feed_url,
                            "sector": feed_sector,
                            "region": feed_region,
                        },
                        dedup_hash=compute_dedup_hash("sector_news", feed_key, url or title),
                        item_type="news",
                    )
                    if _add_item(sector_item):
                        sector_rss_count += 1
                        sector_wide_count += 1

    source_stats = {
        "google_news": google_news_count,
        "company_rss": company_rss_count,
        "sector_rss": sector_rss_count,
    }
    return raw_items, source_stats, errors
