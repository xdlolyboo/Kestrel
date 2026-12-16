"""Shared scraper utilities for deduplication, datetime parsing, and RSS feeds."""

from __future__ import annotations

import hashlib
import html
import re
import time
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

DEFAULT_TIMEOUT = 15.0
DEFAULT_USER_AGENT = "Mozilla/5.0 (compatible; KestrelBot/0.1; +https://github.com/xdlolyboo/Kestrel)"
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

try:
    import feedparser  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover
    feedparser = None  # type: ignore[assignment]


def compute_dedup_hash(*parts: str) -> str:
    """Compute SHA-256 hex digest of normalized, stripped, lowercase parts."""
    normalized = "|".join(
        _WHITESPACE_RE.sub(" ", str(part or "").strip().lower()) for part in parts
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def parse_datetime(value: Any) -> datetime:
    """Parse common date/time representations into a timezone-aware UTC datetime."""
    if isinstance(value, datetime):
        return (
            value.astimezone(UTC)
            if value.tzinfo is not None
            else value.replace(tzinfo=UTC)
        )
    if isinstance(value, time.struct_time):
        return datetime(*value[:6], tzinfo=UTC)
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=UTC)
        except (OSError, OverflowError, ValueError):
            return datetime.now(UTC)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return datetime.now(UTC)
        try:
            iso = raw.replace("Z", "+00:00")
            dt = datetime.fromisoformat(iso)
            return (
                dt.astimezone(UTC)
                if dt.tzinfo is not None
                else dt.replace(tzinfo=UTC)
            )
        except ValueError:
            pass
        try:
            dt = parsedate_to_datetime(raw)
            return (
                dt.astimezone(UTC)
                if dt.tzinfo is not None
                else dt.replace(tzinfo=UTC)
            )
        except (TypeError, ValueError):
            pass
        try:
            from dateutil import parser as dateutil_parser

            dt = dateutil_parser.parse(raw)
            return (
                dt.astimezone(UTC)
                if dt.tzinfo is not None
                else dt.replace(tzinfo=UTC)
            )
        except Exception:
            pass
    return datetime.now(UTC)


def strip_html(text: str) -> str:
    """Remove HTML tags, unescape entities, and collapse excess whitespace."""
    if not text:
        return ""
    unescaped = html.unescape(text)
    cleaned = _HTML_TAG_RE.sub(" ", unescaped)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def get_company_config(company: dict[str, Any]) -> dict[str, Any]:
    """Return nested company config with fallback to top-level YAML keys."""
    cfg = company.get("config")
    if isinstance(cfg, dict) and cfg:
        return cfg
    return company


def create_http_client(timeout: float = DEFAULT_TIMEOUT) -> httpx.Client:
    """Create a configured httpx.Client with standard timeout and headers."""
    return httpx.Client(
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": DEFAULT_USER_AGENT},
    )


def parse_rss_entries(xml_text: str) -> list[dict[str, Any]]:
    """Parse RSS 2.0 or Atom XML into normalized entry dicts."""
    if not xml_text or not xml_text.strip():
        return []

    if feedparser is not None:
        parsed = feedparser.parse(xml_text)
        entries: list[dict[str, Any]] = []
        for entry in getattr(parsed, "entries", []) or []:
            src = entry.get("source")
            source_title = (
                src.get("title", "") if isinstance(src, dict) else str(src or "")
            )
            entries.append(
                {
                    "id": str(entry.get("id") or entry.get("link") or ""),
                    "title": strip_html(str(entry.get("title") or "")),
                    "link": str(entry.get("link") or "").strip(),
                    "summary": strip_html(
                        str(entry.get("summary") or entry.get("description") or "")
                    ),
                    "published_at": parse_datetime(
                        entry.get("published_parsed")
                        or entry.get("updated_parsed")
                        or entry.get("published")
                        or entry.get("updated")
                    ),
                    "source": source_title.strip(),
                }
            )
        return entries

    # XML ElementTree fallback when feedparser is not installed
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    entries = []
    # RSS 2.0 <item>
    for item in root.findall(".//item"):
        source_el = item.find("source")
        link_text = (item.findtext("link") or "").strip()
        guid_text = (item.findtext("guid") or "").strip()
        entries.append(
            {
                "id": guid_text or link_text,
                "title": strip_html(item.findtext("title") or ""),
                "link": link_text,
                "summary": strip_html(item.findtext("description") or ""),
                "published_at": parse_datetime(
                    item.findtext("pubDate") or item.findtext("date")
                ),
                "source": (source_el.text or "").strip() if source_el is not None else "",
            }
        )
    if entries:
        return entries

    # Atom <entry>
    atom_ns = "{http://www.w3.org/2005/Atom}"
    for entry_el in root.findall(f".//{atom_ns}entry") or root.findall(".//entry"):
        prefix = atom_ns if entry_el.tag.startswith(atom_ns) else ""
        link_el = entry_el.find(f"{prefix}link")
        link_href = ""
        if link_el is not None:
            link_href = (link_el.attrib.get("href") or link_el.text or "").strip()
        summary_text = (
            entry_el.findtext(f"{prefix}summary")
            or entry_el.findtext(f"{prefix}content")
            or ""
        )
        entries.append(
            {
                "id": (entry_el.findtext(f"{prefix}id") or link_href).strip(),
                "title": strip_html(entry_el.findtext(f"{prefix}title") or ""),
                "link": link_href,
                "summary": strip_html(summary_text),
                "published_at": parse_datetime(
                    entry_el.findtext(f"{prefix}published")
                    or entry_el.findtext(f"{prefix}updated")
                ),
                "source": "",
            }
        )
    return entries


__all__ = [
    "DEFAULT_TIMEOUT",
    "DEFAULT_USER_AGENT",
    "compute_dedup_hash",
    "create_http_client",
    "get_company_config",
    "parse_datetime",
    "parse_rss_entries",
    "strip_html",
]
