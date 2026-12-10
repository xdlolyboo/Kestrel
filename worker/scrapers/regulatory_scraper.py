"""Turkish fintech regulatory scraper (BDDK / TCMB / SPK via Google News & Jina)."""

from __future__ import annotations

from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from worker.scrapers import (
    DEFAULT_TIMEOUT,
    compute_dedup_hash,
    create_http_client,
    parse_rss_entries,
)
from worker.scrapers.news_rss import build_google_news_rss_url
from worker.scrapers.page_diff_scraper import diff_and_store_page


def _normalize_queries(regulatory_sources: dict[str, Any]) -> list[dict[str, str]]:
    queries: list[dict[str, str]] = []
    raw_list = (
        regulatory_sources.get("google_news_queries")
        or regulatory_sources.get("rss_queries")
        or regulatory_sources.get("queries")
        or []
    )
    if isinstance(raw_list, list):
        for entry in raw_list:
            if isinstance(entry, str) and entry.strip():
                queries.append(
                    {
                        "name": "Regülasyon Haberleri",
                        "query": entry.strip(),
                        "hl": "tr",
                        "gl": "TR",
                        "ceid": "TR:tr",
                    }
                )
            elif isinstance(entry, dict) and str(entry.get("query") or "").strip():
                queries.append(
                    {
                        "name": str(entry.get("name") or "Regülasyon Haberleri"),
                        "query": str(entry["query"]).strip(),
                        "hl": str(entry.get("hl") or "tr"),
                        "gl": str(entry.get("gl") or "TR"),
                        "ceid": str(entry.get("ceid") or "TR:tr"),
                    }
                )

    single_q = regulatory_sources.get("google_news_query") or regulatory_sources.get("query")
    if isinstance(single_q, str) and single_q.strip():
        queries.append(
            {
                "name": "Regülasyon Haberleri",
                "query": single_q.strip(),
                "hl": "tr",
                "gl": "TR",
                "ceid": "TR:tr",
            }
        )
    return queries


def _normalize_pages(regulatory_sources: dict[str, Any]) -> list[dict[str, str]]:
    pages: list[dict[str, str]] = []
    raw_pages = (
        regulatory_sources.get("pages")
        or regulatory_sources.get("monitored_pages")
        or regulatory_sources.get("jina_pages")
        or []
    )
    if not isinstance(raw_pages, list):
        return pages

    for idx, entry in enumerate(raw_pages):
        if isinstance(entry, str) and entry.strip():
            pages.append(
                {
                    "key": f"regulatory:page:{idx}",
                    "name": f"Regülasyon Duyurusu ({idx + 1})",
                    "source_name": "Regülasyon",
                    "url": entry.strip(),
                }
            )
        elif isinstance(entry, dict) and str(entry.get("url") or "").strip():
            name = str(entry.get("name") or entry.get("source_name") or "Regülasyon")
            key = str(
                entry.get("key")
                or f"regulatory:{name.lower().replace(' ', '_')}:{idx}"
            )
            pages.append(
                {
                    "key": key,
                    "name": name,
                    "source_name": str(entry.get("source_name") or name),
                    "url": str(entry["url"]).strip(),
                }
            )
    return pages


def collect_regulatory_items(
    regulatory_sources: dict[str, Any],
    repo: Any,
    jina_api_key: str = "",
    lookback_hours: int = 72,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Collect Turkish regulatory news and BDDK/TCMB/SPK page changes."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []
    reg_news_count = 0
    reg_pages_count = 0

    if not regulatory_sources:
        return raw_items, {"regulatory": 0}, errors

    cutoff = datetime.now(UTC) - timedelta(hours=lookback_hours)
    queries = _normalize_queries(regulatory_sources)
    pages = _normalize_pages(regulatory_sources)

    def _add_item(item: dict[str, Any]) -> bool:
        if item["dedup_hash"] in seen_hashes:
            return False
        seen_hashes.add(item["dedup_hash"])
        raw_items.append(item)
        return True

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for q_cfg in queries:
            rss_url = build_google_news_rss_url(
                query=q_cfg["query"],
                hl=q_cfg["hl"],
                gl=q_cfg["gl"],
                ceid=q_cfg["ceid"],
            )
            try:
                resp = http.get(rss_url, timeout=DEFAULT_TIMEOUT)
                resp.raise_for_status()
                entries = parse_rss_entries(resp.text)
            except Exception as exc:
                errors.append(f"regulatory_rss:{q_cfg['name']}: {exc}")
                continue

            for entry in entries:
                if entry["published_at"] < cutoff:
                    continue
                title = entry.get("title") or "(No title)"
                url = entry.get("link") or ""
                content = entry.get("summary") or title
                src_name = entry.get("source") or q_cfg["name"]
                item = {
                    "company_id": None,
                    "dedup_hash": compute_dedup_hash("regulatory", url or title),
                    "item_type": "regulatory",
                    "source_name": src_name,
                    "title": title,
                    "content": content,
                    "url": url,
                    "published_at": entry["published_at"].isoformat(),
                    "metadata": {"feed": "regulatory_news", "query": q_cfg["query"]},
                }
                if _add_item(item):
                    reg_news_count += 1

        for page in pages:
            try:
                item = diff_and_store_page(
                    page_key=page["key"],
                    page_url=page["url"],
                    page_type="regulatory",
                    company_id=None,
                    source_name=page["source_name"],
                    title=f"{page['name']} Duyuru Güncellemesi",
                    item_type="regulatory",
                    repo=repo,
                    jina_api_key=jina_api_key,
                    client=http,
                )
            except Exception as exc:
                errors.append(f"regulatory_page:{page['key']}: {exc}")
                continue

            if item and _add_item(item):
                reg_pages_count += 1

    source_stats = {"regulatory": reg_news_count + reg_pages_count}
    return raw_items, source_stats, errors
