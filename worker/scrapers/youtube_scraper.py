"""Zero-API-key YouTube official channel Atom/RSS scraper."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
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

YOUTUBE_FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
YOUTUBE_HANDLE_URL = "https://www.youtube.com/{handle}"

_ATOM_NS = "http://www.w3.org/2005/Atom"
_YT_NS = "http://www.youtube.com/xml/schemas/2015"
_MEDIA_NS = "http://search.yahoo.com/mrss/"

_CHANNEL_ID_PATTERNS = (
    re.compile(r"channel_id=(UC[A-Za-z0-9_-]{22})"),
    re.compile(r"/channel/(UC[A-Za-z0-9_-]{22})"),
    re.compile(r'"externalId"\s*:\s*"(UC[A-Za-z0-9_-]{22})"'),
    re.compile(r'"channelId"\s*:\s*"(UC[A-Za-z0-9_-]{22})"'),
)


def _normalize_handle(raw: str) -> str:
    handle = raw.strip()
    if not handle:
        return ""
    return handle if handle.startswith("@") else f"@{handle}"


def resolve_youtube_channel_id(
    channel_cfg: dict[str, Any],
    repo: Any = None,
    client: httpx.Client | None = None,
) -> str:
    """Resolve a UC... channel ID directly, from repo cache, or via YouTube @handle HTML."""
    direct_id = str(channel_cfg.get("channel_id") or "").strip()
    if direct_id.startswith("UC"):
        return direct_id

    handle = _normalize_handle(str(channel_cfg.get("handle") or ""))
    if not handle:
        raise ValueError("YouTube channel requires channel_id or handle")

    cache_key = f"yt_channel:{handle.lower()}"
    if repo is not None:
        cached = repo.get_latest_page_snapshot(cache_key)
        if cached:
            cached_id = str(cached.get("content_markdown") or "").strip()
            if cached_id.startswith("UC"):
                return cached_id

    page_url = YOUTUBE_HANDLE_URL.format(handle=handle)
    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        resp = http.get(
            page_url,
            headers={"Cookie": "CONSENT=YES+cb"},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        html_text = resp.text

    resolved_id = ""
    for pattern in _CHANNEL_ID_PATTERNS:
        match = pattern.search(html_text)
        if match:
            resolved_id = match.group(1)
            break

    if not resolved_id:
        raise ValueError(f"Could not extract UC channel_id from {page_url}")

    if repo is not None:
        repo.insert_page_snapshot(
            {
                "company_id": None,
                "page_key": cache_key,
                "page_url": page_url,
                "page_type": "blog",
                "content_hash": compute_dedup_hash("yt_channel", resolved_id),
                "content_markdown": resolved_id,
            }
        )
    return resolved_id


def parse_youtube_atom_feed(xml_text: str) -> list[dict[str, Any]]:
    """Parse YouTube Atom XML feed entries into normalized video dicts."""
    root = ET.fromstring(xml_text)
    entries: list[dict[str, Any]] = []

    for entry in root.findall(f"{{{_ATOM_NS}}}entry"):
        video_id_el = entry.find(f"{{{_YT_NS}}}videoId")
        title_el = entry.find(f"{{{_ATOM_NS}}}title")
        published_el = entry.find(f"{{{_ATOM_NS}}}published")
        updated_el = entry.find(f"{{{_ATOM_NS}}}updated")
        link_el = entry.find(f"{{{_ATOM_NS}}}link")
        media_group = entry.find(f"{{{_MEDIA_NS}}}group")
        desc_el = (
            media_group.find(f"{{{_MEDIA_NS}}}description")
            if media_group is not None
            else None
        )

        video_id = (video_id_el.text or "").strip() if video_id_el is not None else ""
        title = strip_html((title_el.text or "").strip()) if title_el is not None else ""
        url = str(link_el.attrib.get("href") or "") if link_el is not None else ""
        if not url and video_id:
            url = f"https://www.youtube.com/watch?v={video_id}"

        pub_raw = (
            (published_el.text or "").strip()
            if published_el is not None and published_el.text
            else ((updated_el.text or "").strip() if updated_el is not None else "")
        )
        description = (
            strip_html((desc_el.text or "").strip())
            if desc_el is not None and desc_el.text
            else ""
        )

        if not title and not video_id:
            continue

        entries.append(
            {
                "video_id": video_id,
                "title": title or f"YouTube Video {video_id}",
                "url": url,
                "description": description or title,
                "published_at": parse_datetime(pub_raw),
                "is_short": "/shorts/" in url.lower() or "#shorts" in title.lower(),
            }
        )

    return entries


def _as_channel_dict(ch: Any) -> dict[str, Any]:
    if hasattr(ch, "model_dump"):
        return dict(ch.model_dump())
    if isinstance(ch, dict):
        return ch
    return {}


def collect_youtube_items(
    companies: list[dict[str, Any]],
    repo: Any = None,
    lookback_days: int = 14,
    client: httpx.Client | None = None,
    sector_channels: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, int], list[str]]:
    """Collect official company and sector YouTube channel videos via zero-key Atom feeds."""
    raw_items: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    errors: list[str] = []
    youtube_count = 0
    cutoff = datetime.now(UTC) - timedelta(days=lookback_days)

    targets: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for company in companies:
        if not company.get("enabled", True):
            continue
        cfg = get_company_config(company)
        for ch in cfg.get("youtube_channels") or []:
            ch_dict = _as_channel_dict(ch)
            if ch_dict.get("channel_id") or ch_dict.get("handle"):
                targets.append((company, ch_dict))

    sector_targets: list[dict[str, Any]] = []
    for ch in sector_channels or []:
        ch_dict = _as_channel_dict(ch)
        if ch_dict.get("channel_id") or ch_dict.get("handle"):
            sector_targets.append(ch_dict)

    if not targets and not sector_targets:
        return raw_items, {"youtube": 0}, errors

    ctx = nullcontext(client) if client is not None else create_http_client(DEFAULT_TIMEOUT)
    with ctx as http:
        for company, ch in targets:
            slug = str(company.get("slug") or "")
            ch_name = str(ch.get("name") or ch.get("handle") or company.get("name") or slug)
            try:
                channel_id = resolve_youtube_channel_id(ch, repo=repo, client=http)
                feed_url = YOUTUBE_FEED_URL.format(channel_id=channel_id)
                resp = http.get(feed_url, timeout=DEFAULT_TIMEOUT)
                resp.raise_for_status()
                videos = parse_youtube_atom_feed(resp.text)
            except Exception as exc:
                errors.append(f"youtube:{slug}:{ch_name}: {exc}")
                continue

            for vid in videos:
                if vid["published_at"] < cutoff:
                    continue
                dedup_key = vid["video_id"] or vid["url"] or vid["title"]
                dedup_hash = compute_dedup_hash("youtube_video", slug, dedup_key)
                if dedup_hash in seen_hashes:
                    continue
                seen_hashes.add(dedup_hash)
                raw_items.append(
                    {
                        "company_id": company.get("id"),
                        "dedup_hash": dedup_hash,
                        "item_type": "youtube_video",
                        "source_name": f"YouTube ({ch_name})",
                        "title": vid["title"],
                        "content": vid["description"][:1500],
                        "url": vid["url"],
                        "published_at": vid["published_at"].isoformat(),
                        "metadata": {
                            "channel_name": ch_name,
                            "channel_id": channel_id,
                            "video_id": vid["video_id"],
                            "is_short": vid["is_short"],
                        },
                    }
                )
                youtube_count += 1

        for ch in sector_targets:
            ch_sector = str(ch.get("sector") or "")
            ch_region = str(ch.get("region") or "global")
            ch_name = str(ch.get("name") or ch.get("handle") or "Sector YouTube")
            try:
                channel_id = resolve_youtube_channel_id(ch, repo=repo, client=http)
                feed_url = YOUTUBE_FEED_URL.format(channel_id=channel_id)
                resp = http.get(feed_url, timeout=DEFAULT_TIMEOUT)
                resp.raise_for_status()
                videos = parse_youtube_atom_feed(resp.text)
            except Exception as exc:
                errors.append(f"youtube:sector:{ch_sector}:{ch_name}: {exc}")
                continue

            recent_videos = [v for v in videos if v["published_at"] >= cutoff]
            recent_videos.sort(key=lambda v: v["published_at"], reverse=True)
            for vid in recent_videos[:3]:
                dedup_key = vid["video_id"] or vid["url"] or vid["title"]
                dedup_hash = compute_dedup_hash(
                    "youtube_video", f"sector:{ch_sector}", dedup_key
                )
                if dedup_hash in seen_hashes:
                    continue
                seen_hashes.add(dedup_hash)
                raw_items.append(
                    {
                        "company_id": None,
                        "dedup_hash": dedup_hash,
                        "item_type": "youtube_video",
                        "source_name": f"YouTube ({ch_name})",
                        "title": vid["title"],
                        "content": vid["description"][:1500],
                        "url": vid["url"],
                        "published_at": vid["published_at"].isoformat(),
                        "metadata": {
                            "channel_name": ch_name,
                            "channel_id": channel_id,
                            "video_id": vid["video_id"],
                            "is_short": vid["is_short"],
                            "sector": ch_sector or None,
                            "region": ch_region,
                        },
                    }
                )
                youtube_count += 1

    return raw_items, {"youtube": youtube_count}, errors
