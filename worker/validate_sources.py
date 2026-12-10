"""Pydantic v2 schema validation and optional live reachability checks for sources.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

SectorType = Literal["fintech", "gaming", "mobile_apps"]
RegionType = Literal["tr", "global"]
BusinessModelType = Literal["b2c", "b2b", "hybrid"]
PageType = Literal["blog", "pricing", "api_changelog", "regulatory"]
FeedType = Literal["rss", "jina"]

DEFAULT_SOURCES_PATH = Path(__file__).with_name("sources.json")
ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"


def _validate_http_url(value: str) -> str:
    stripped = value.strip()
    if not stripped.startswith(("http://", "https://")):
        raise ValueError(f"URL must start with http:// or https://: {value!r}")
    return stripped


class NewsLocaleConfig(BaseModel):
    """Google News RSS locale parameters."""

    hl: str = Field(min_length=2)
    gl: str = Field(min_length=2)
    ceid: str = Field(min_length=3)


class AppStoreConfig(BaseModel):
    """App Store and Google Play identifiers for a tracked mobile app."""

    name: str = Field(min_length=1)
    play_store_id: str | None = None
    app_store_id: str | None = None
    country: str = Field(default="tr", min_length=2, max_length=5)
    lang: str = Field(default="tr", min_length=2, max_length=5)

    @field_validator("app_store_id")
    @classmethod
    def validate_apple_id(cls, value: str | None) -> str | None:
        if value is not None and value.strip() and not value.strip().isdigit():
            raise ValueError(f"app_store_id must be numeric: {value!r}")
        return value.strip() if isinstance(value, str) and value.strip() else None

    @model_validator(mode="after")
    def validate_store_ids(self) -> AppStoreConfig:
        has_play = bool(self.play_store_id and self.play_store_id.strip())
        has_apple = bool(self.app_store_id and self.app_store_id.strip())
        if not has_play and not has_apple:
            raise ValueError("AppStoreConfig requires at least one of play_store_id or app_store_id")
        return self


class MonitoredPageConfig(BaseModel):
    """Monitored web page for Jina Reader diffing."""

    key: str = Field(min_length=1)
    url: str
    page_type: PageType

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _validate_http_url(value)


class YouTubeChannelConfig(BaseModel):
    """Official YouTube channel tracked via zero-key Atom/RSS feed."""

    name: str = Field(min_length=1)
    handle: str = ""
    channel_id: str = ""

    @model_validator(mode="after")
    def validate_identifier(self) -> YouTubeChannelConfig:
        if not self.handle.strip() and not self.channel_id.strip():
            raise ValueError("YouTubeChannelConfig requires either 'handle' or 'channel_id'")
        return self


class CompanyConfig(BaseModel):
    """Tracked competitor configuration."""

    slug: str = Field(min_length=1, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str = Field(min_length=1)
    sector: SectorType
    region: RegionType
    business_model: BusinessModelType
    enabled: bool
    apple_developer_id: str | None = None
    rss_keywords: list[str] = Field(default_factory=list)
    news_locale: NewsLocaleConfig
    apps: list[AppStoreConfig] = Field(default_factory=list)
    blog_urls: list[str] = Field(default_factory=list)
    rss_feeds: list[str] = Field(default_factory=list)
    monitored_pages: list[MonitoredPageConfig] = Field(default_factory=list)
    youtube_channels: list[YouTubeChannelConfig] = Field(default_factory=list)

    @field_validator("apple_developer_id")
    @classmethod
    def validate_apple_developer_id(cls, value: str | None) -> str | None:
        if value is not None and value.strip() and not value.strip().isdigit():
            raise ValueError(f"apple_developer_id must be numeric: {value!r}")
        return value.strip() if isinstance(value, str) and value.strip() else None

    @field_validator("blog_urls", "rss_feeds")
    @classmethod
    def validate_http_url_lists(cls, urls: list[str]) -> list[str]:
        return [_validate_http_url(url) for url in urls]


class SectorRSSFeedConfig(BaseModel):
    """Sector-wide RSS or Jina feed definition."""

    key: str = Field(min_length=1)
    name: str = Field(min_length=1)
    url: str
    type: FeedType
    sector: SectorType
    region: RegionType
    keywords: list[str] = Field(default_factory=list)
    lookback_hours: int | None = Field(default=None, ge=1)
    max_items: int | None = Field(default=None, ge=1)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _validate_http_url(value)


class SectorYouTubeChannelConfig(YouTubeChannelConfig):
    """Sector-wide official YouTube channel tracked via Atom/RSS feed."""

    sector: SectorType
    region: RegionType = "global"


class CommunityQueryConfig(BaseModel):
    """Community search query (e.g. Hacker News Algolia) for sector radar."""

    key: str = Field(min_length=1)
    query: str = Field(min_length=1)
    sector: SectorType
    region: RegionType = "global"
    min_points: int = Field(default=5, ge=0)
    max_items: int = Field(default=8, ge=1)


class RegulatoryPageConfig(BaseModel):
    """Regulatory announcement page monitored via Jina Reader."""

    key: str = Field(min_length=1)
    name: str = Field(min_length=1)
    url: str

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _validate_http_url(value)


class RegulatorySourcesConfig(BaseModel):
    """Regulatory news query and monitored official pages."""

    google_news_query: str = Field(min_length=1)
    pages: list[RegulatoryPageConfig] = Field(default_factory=list)


class TopChartConfig(BaseModel):
    """App store top chart tracking configuration."""

    country: str = Field(min_length=2, max_length=5)
    chart: str = Field(min_length=1)
    limit: int = Field(ge=1, le=200)


class SourcesConfig(BaseModel):
    """Top-level validated sources.json schema."""

    companies: list[CompanyConfig] = Field(min_length=1)
    sector_rss_feeds: list[SectorRSSFeedConfig] = Field(default_factory=list)
    sector_youtube_channels: list[SectorYouTubeChannelConfig] = Field(default_factory=list)
    community_queries: list[CommunityQueryConfig] = Field(default_factory=list)
    regulatory_sources: RegulatorySourcesConfig
    top_charts: list[TopChartConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_unique_identifiers(self) -> SourcesConfig:
        slugs = [c.slug for c in self.companies]
        if len(slugs) != len(set(slugs)):
            raise ValueError("Duplicate company slug found in companies")

        feed_keys = [f.key for f in self.sector_rss_feeds]
        if len(feed_keys) != len(set(feed_keys)):
            raise ValueError("Duplicate key found in sector_rss_feeds")

        community_keys = [q.key for q in self.community_queries]
        if len(community_keys) != len(set(community_keys)):
            raise ValueError("Duplicate key found in community_queries")

        if set(feed_keys) & set(community_keys):
            raise ValueError("Duplicate key found across sector_rss_feeds and community_queries")

        page_keys = [p.key for c in self.companies for p in c.monitored_pages]
        page_keys.extend(p.key for p in self.regulatory_sources.pages)
        if len(page_keys) != len(set(page_keys)):
            raise ValueError("Duplicate page key found across monitored/regulatory pages")

        return self


def load_sources(path: Path | None = None) -> SourcesConfig:
    """Load and validate sources.json into a SourcesConfig instance."""
    target = path or DEFAULT_SOURCES_PATH
    with target.open("r", encoding="utf-8") as fh:
        raw_data = json.load(fh)
    return SourcesConfig.model_validate(raw_data)


def run_live_checks(config: SourcesConfig, timeout_seconds: float = 10.0) -> tuple[int, int]:
    """Check iTunes Lookup API for enabled apps and reachability of sector RSS feeds."""
    passed = 0
    warnings = 0
    headers = {"User-Agent": "pm-intel-worker/0.1 (+https://github.com/pm-intel)"}

    with httpx.Client(timeout=timeout_seconds, follow_redirects=True, headers=headers) as client:
        for company in config.companies:
            if not company.enabled:
                continue
            for app in company.apps:
                if not app.app_store_id:
                    continue
                try:
                    resp = client.get(
                        ITUNES_LOOKUP_URL,
                        params={"id": app.app_store_id, "country": app.country},
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                    if payload.get("resultCount", 0) >= 1:
                        track_name = payload["results"][0].get("trackName", app.name)
                        print(f"[OK] iTunes {company.slug}/{app.name} ({app.app_store_id}): {track_name}")
                        passed += 1
                    else:
                        print(
                            f"[WARN] iTunes {company.slug}/{app.name} ({app.app_store_id}): "
                            "0 results returned"
                        )
                        warnings += 1
                except Exception as exc:  # noqa: BLE001
                    print(f"[WARN] iTunes {company.slug}/{app.name}: {exc}")
                    warnings += 1

            for ch in company.youtube_channels:
                if not ch.channel_id:
                    continue
                try:
                    yt_resp = client.get(
                        "https://www.youtube.com/feeds/videos.xml",
                        params={"channel_id": ch.channel_id},
                    )
                    if yt_resp.status_code < 400:
                        print(f"[OK] YouTube {company.slug}/{ch.name} ({ch.channel_id}): HTTP {yt_resp.status_code}")
                        passed += 1
                    else:
                        print(f"[WARN] YouTube {company.slug}/{ch.name}: HTTP {yt_resp.status_code}")
                        warnings += 1
                except Exception as exc:  # noqa: BLE001
                    print(f"[WARN] YouTube {company.slug}/{ch.name}: {exc}")
                    warnings += 1

        for feed in config.sector_rss_feeds:
            try:
                resp = client.get(feed.url)
                if resp.status_code < 400:
                    print(f"[OK] Feed {feed.key} ({feed.type}): HTTP {resp.status_code}")
                    passed += 1
                else:
                    print(f"[WARN] Feed {feed.key} ({feed.type}): HTTP {resp.status_code}")
                    warnings += 1
            except Exception as exc:  # noqa: BLE001
                print(f"[WARN] Feed {feed.key} ({feed.type}): {exc}")
                warnings += 1

    return passed, warnings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate worker/sources.json configuration.")
    parser.add_argument(
        "--sources",
        type=Path,
        default=DEFAULT_SOURCES_PATH,
        help="Path to sources.json (default: worker/sources.json)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Perform live HTTP checks against iTunes Lookup API and sector RSS feeds.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for validating sources.json."""
    args = _build_parser().parse_args(argv)

    try:
        config = load_sources(args.sources)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        print(f"Configuration validation failed: {exc}", file=sys.stderr)
        return 1

    total_companies = len(config.companies)
    enabled_companies = sum(1 for c in config.companies if c.enabled)
    total_apps = sum(len(c.apps) for c in config.companies)
    rss_feeds = len(config.sector_rss_feeds)
    reg_pages = len(config.regulatory_sources.pages)

    print(
        f"Validated {args.sources}: "
        f"{total_companies} companies ({enabled_companies} enabled), "
        f"{total_apps} apps, {rss_feeds} sector feeds, "
        f"{reg_pages} regulatory pages, {len(config.top_charts)} top charts."
    )

    if args.live:
        passed, warnings = run_live_checks(config)
        print(f"Live checks complete: {passed} passed, {warnings} warnings.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
