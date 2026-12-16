"""Jina Reader markdown fetcher and SHA-256 page diff scraper."""

from __future__ import annotations

import difflib
import hashlib
import re
from contextlib import nullcontext
from datetime import UTC, datetime
from typing import Any

import httpx

from worker.scrapers import (
    DEFAULT_TIMEOUT,
    compute_dedup_hash,
    create_http_client,
    get_company_config,
)

JINA_READER_BASE = "https://r.jina.ai/"
_VALID_PAGE_TYPES = {"blog", "pricing", "api_changelog", "regulatory"}
_JINA_TARGET_ERROR_RE = re.compile(
    r"^Warning:\s*Target URL returned error\s+([45]\d{2})\b.*$",
    re.MULTILINE | re.IGNORECASE,
)


def fetch_jina_markdown(
    url: str,
    jina_api_key: str = "",
    client: httpx.Client | None = None,
) -> str:
    """Fetch clean markdown for a URL using Jina Reader (r.jina.ai)."""
    target = url.strip()
    jina_url = f"{JINA_READER_BASE}{target}"
    headers: dict[str, str] = {"Accept": "text/markdown"}
    if jina_api_key.strip():
        headers["Authorization"] = f"Bearer {jina_api_key.strip()}"

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        resp = http.get(jina_url, headers=headers, timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
        text = resp.text

    # Jina Reader returns HTTP 200 even when the upstream target responded with 4xx/5xx.
    header_probe = text[:1200]
    warn_match = _JINA_TARGET_ERROR_RE.search(header_probe)
    if warn_match:
        raise RuntimeError(
            f"Jina upstream error for {target}: {warn_match.group(0).strip()}"
        )
    return text


def compute_markdown_diff(old_md: str, new_md: str, max_chars: int = 3000) -> str:
    """Compute a unified diff between two markdown strings, bounded by max_chars."""
    diff_lines = list(
        difflib.unified_diff(
            old_md.splitlines(),
            new_md.splitlines(),
            fromfile="previous",
            tofile="current",
            lineterm="",
        )
    )
    diff_text = "\n".join(diff_lines)
    if len(diff_text) <= max_chars:
        return diff_text
    suffix = "\n... [truncated]"
    keep = max(0, max_chars - len(suffix))
    return diff_text[:keep] + suffix


def diff_and_store_page(
    *,
    page_key: str,
    page_url: str,
    page_type: str,
    company_id: str | None,
    source_name: str,
    title: str,
    item_type: str,
    repo: Any,
    jina_api_key: str = "",
    client: httpx.Client | None = None,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Fetch page via Jina, compare SHA-256 with latest snapshot, and return raw_item if changed."""
    new_md = fetch_jina_markdown(page_url, jina_api_key=jina_api_key, client=client)
    content_hash = hashlib.sha256(new_md.encode("utf-8")).hexdigest()
    prev = repo.get_latest_page_snapshot(page_key)

    if prev is not None and prev.get("content_hash") == content_hash:
        return None

    now_iso = datetime.now(UTC).isoformat()
    norm_page_type = page_type if page_type in _VALID_PAGE_TYPES else "blog"
    repo.insert_page_snapshot(
        {
            "company_id": company_id,
            "page_key": page_key,
            "page_url": page_url,
            "page_type": norm_page_type,
            "content_hash": content_hash,
            "content_markdown": new_md,
            "captured_at": now_iso,
        }
    )

    is_initial = prev is None
    if is_initial:
        content = new_md[:3000]
    else:
        content = compute_markdown_diff(prev.get("content_markdown") or "", new_md)
        if not content.strip():
            content = new_md[:3000]

    metadata = {
        "page_key": page_key,
        "page_type": norm_page_type,
        "content_hash": content_hash,
        "is_initial_snapshot": is_initial,
        **(extra_metadata or {}),
    }

    return {
        "company_id": company_id,
        "dedup_hash": compute_dedup_hash(item_type, page_key, content_hash),
        "item_type": item_type,
        "source_name": source_name,
        "title": title,
        "content": content,
        "url": page_url,
        "published_at": now_iso,
        "metadata": metadata,
    }


def _iter_company_pages(company: dict[str, Any]) -> list[dict[str, str]]:
    cfg = get_company_config(company)
    slug = str(company["slug"])
    name = str(company["name"])
    targets: list[dict[str, str]] = []

    for idx, page in enumerate(cfg.get("monitored_pages") or []):
        if isinstance(page, str):
            url = page.strip()
            page_type = "pricing"
            page_key = f"{slug}:page:{idx}"
            label = f"{name} Sayfa Değişikliği"
        elif isinstance(page, dict):
            url = str(page.get("url") or "").strip()
            page_type = str(page.get("page_type") or page.get("type") or "pricing").strip()
            page_key = str(page.get("key") or f"{slug}:{page_type}:{idx}").strip()
            label = str(page.get("name") or f"{name} ({page_type})")
        else:
            continue
        if not url:
            continue
        item_type = "blog_post" if page_type == "blog" else "page_diff"
        targets.append(
            {
                "page_key": page_key,
                "url": url,
                "page_type": page_type,
                "item_type": item_type,
                "source_name": f"{name} Web",
                "title": label,
            }
        )

    for idx, blog in enumerate(cfg.get("blog_urls") or []):
        if isinstance(blog, str):
            url = blog.strip()
            label = f"{name} Blog"
        elif isinstance(blog, dict):
            url = str(blog.get("url") or "").strip()
            label = str(blog.get("name") or f"{name} Blog")
        else:
            continue
        if not url:
            continue
        targets.append(
            {
                "page_key": f"{slug}:blog:{idx}",
                "url": url,
                "page_type": "blog",
                "item_type": "blog_post",
                "source_name": f"{name} Blog",
                "title": label,
            }
        )

    return targets


def collect_page_diffs(
    companies: list[dict[str, Any]],
    sector_feeds: list[dict[str, Any]],
    repo: Any,
    jina_api_key: str = "",
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Collect page diffs and blog updates via Jina Reader and SHA-256 snapshots."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []
    jina_diff_count = 0

    enabled_companies = [c for c in companies if c.get("enabled", True)]

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for company in enabled_companies:
            for target in _iter_company_pages(company):
                try:
                    item = diff_and_store_page(
                        page_key=target["page_key"],
                        page_url=target["url"],
                        page_type=target["page_type"],
                        company_id=company["id"],
                        source_name=target["source_name"],
                        title=target["title"],
                        item_type=target["item_type"],
                        repo=repo,
                        jina_api_key=jina_api_key,
                        client=http,
                    )
                except Exception as exc:
                    errors.append(f"jina:{target['page_key']}: {exc}")
                    continue

                if item and item["dedup_hash"] not in seen_hashes:
                    seen_hashes.add(item["dedup_hash"])
                    raw_items.append(item)
                    jina_diff_count += 1

        for feed in sector_feeds or []:
            if feed.get("type") != "jina":
                continue
            feed_url = str(feed.get("url") or "").strip()
            feed_name = str(feed.get("name") or "Sector Blog").strip()
            if not feed_url:
                continue
            page_key = str(
                feed.get("key")
                or f"sector:{feed_name.lower().replace(' ', '_')}"
            )
            try:
                item = diff_and_store_page(
                    page_key=page_key,
                    page_url=feed_url,
                    page_type="blog",
                    company_id=None,
                    source_name=feed_name,
                    title=f"{feed_name} Güncellemesi",
                    item_type="blog_post",
                    repo=repo,
                    jina_api_key=jina_api_key,
                    client=http,
                    extra_metadata={"sector": feed.get("sector"), "region": feed.get("region") or "global"},
                )
            except Exception as exc:
                errors.append(f"jina:{page_key}: {exc}")
                continue

            if item and item["dedup_hash"] not in seen_hashes:
                seen_hashes.add(item["dedup_hash"])
                raw_items.append(item)
                jina_diff_count += 1

    return raw_items, {"jina_diff": jina_diff_count}, errors
