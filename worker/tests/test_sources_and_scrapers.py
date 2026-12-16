"""Offline unit and integration tests for sources config, deduplication, and scrapers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from typing import Any

import httpx

from worker.db import InMemoryRepository
from worker.scrapers import compute_dedup_hash
from worker.scrapers.community_scraper import collect_community_items
from worker.scrapers.news_rss import collect_news_items
from worker.scrapers.page_diff_scraper import (
    collect_page_diffs,
    compute_markdown_diff,
    diff_and_store_page,
)
from worker.scrapers.soft_launch_scraper import collect_soft_launch_items
from worker.scrapers.store_scraper import (
    detect_snapshot_anomaly,
    fetch_app_store_details,
    fetch_app_store_reviews,
)
from worker.scrapers.youtube_scraper import collect_youtube_items
from worker.validate_sources import SourcesConfig, load_sources
from worker.validate_sources import main as validate_sources_main


def _rfc2822(dt: datetime) -> str:
    return format_datetime(dt.astimezone(UTC))


def _rss_xml(items: list[dict[str, str]]) -> str:
    item_blocks = "\n".join(
        (
            "<item>"
            f"<title>{it['title']}</title>"
            f"<link>{it['link']}</link>"
            f"<description>{it['description']}</description>"
            f"<pubDate>{it['pubDate']}</pubDate>"
            "</item>"
        )
        for it in items
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        "<title>Test Feed</title>"
        "<link>https://news.google.com</link>"
        f"{item_blocks}"
        "</channel></rss>"
    )


def test_load_sources_validates_worker_sources_json() -> None:
    """worker/sources.json loads cleanly via SourcesConfig with expected companies and feeds."""
    config = load_sources()
    assert isinstance(config, SourcesConfig)
    assert len(config.companies) == 47

    enabled_slugs = [c.slug for c in config.companies if c.enabled]
    assert enabled_slugs == [
        "midas",
        "papara",
        "iyzico",
        "revolut",
        "robinhood",
        "stripe",
        "dream-games",
        "peak",
        "supercell",
        "scopely",
        "moon-active",
        "habby",
        "amanotes",
        "codeway",
        "hubx",
        "mad-duck",
        "bending-spoons",
        "duolingo",
        "openai",
    ]
    assert len(config.sector_rss_feeds) >= 1
    assert len(config.sector_youtube_channels) >= 9
    assert len(config.community_queries) >= 3
    assert len(config.regulatory_sources.pages) >= 1
    assert len(config.top_charts) == 6

    by_slug = {c.slug: c for c in config.companies}
    assert by_slug["codeway"].apple_developer_id == "1833881740"
    iyzico_feed = "https://medium.com/feed/iyzico-engineering"
    iyzico_feed_owners = [c.slug for c in config.companies if iyzico_feed in c.rss_feeds]
    assert iyzico_feed_owners == ["iyzico"]

    sources_path = Path(__file__).resolve().parent.parent / "sources.json"
    assert validate_sources_main(["--sources", str(sources_path)]) == 0


def test_compute_dedup_hash_idempotent_and_normalized() -> None:
    """compute_dedup_hash is deterministic and normalizes case and whitespace."""
    h1 = compute_dedup_hash("News", " Midas ", "https://example.com/a ")
    h2 = compute_dedup_hash("news", "midas", "https://example.com/a")
    h3 = compute_dedup_hash("news", "midas", "https://example.com/b")

    assert h1 == h2
    assert len(h1) == 64
    assert h1 != h3


def test_in_memory_repo_insert_raw_items_rejects_duplicates() -> None:
    """InMemoryRepository.insert_raw_items rejects duplicate dedup_hash rows."""
    repo = InMemoryRepository()
    shared_hash = compute_dedup_hash("news", "midas", "item-1")
    other_hash = compute_dedup_hash("news", "midas", "item-2")

    first_batch = [
        {
            "company_id": None,
            "dedup_hash": shared_hash,
            "item_type": "news",
            "source_name": "Google News",
            "title": "Midas haberi 1",
            "content": "İçerik 1",
            "url": "https://example.com/1",
            "published_at": datetime.now(UTC).isoformat(),
        },
        {
            "company_id": None,
            "dedup_hash": shared_hash,
            "item_type": "news",
            "source_name": "Google News",
            "title": "Midas haberi 1 (duplicate in same batch)",
            "content": "İçerik 1",
            "url": "https://example.com/1",
            "published_at": datetime.now(UTC).isoformat(),
        },
        {
            "company_id": None,
            "dedup_hash": other_hash,
            "item_type": "news",
            "source_name": "Google News",
            "title": "Midas haberi 2",
            "content": "İçerik 2",
            "url": "https://example.com/2",
            "published_at": datetime.now(UTC).isoformat(),
        },
    ]

    inserted_first = repo.insert_raw_items(first_batch)
    assert len(inserted_first) == 2
    assert len(repo.raw_items) == 2

    inserted_second = repo.insert_raw_items([first_batch[0], first_batch[2]])
    assert inserted_second == []
    assert len(repo.raw_items) == 2


def test_fetch_app_store_details_parses_lookup_json() -> None:
    """fetch_app_store_details parses iTunes lookup JSON and strips HTML."""

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/lookup"
        if request.url.params.get("id") == "1544031649":
            return httpx.Response(
                200,
                json={
                    "resultCount": 1,
                    "results": [
                        {
                            "trackId": 1544031649,
                            "trackName": "Midas",
                            "version": "3.14.0",
                            "releaseNotes": "<p>Otomatik <b>temettü</b> takibi eklendi.</p>",
                            "averageUserRating": 4.536,
                            "userRatingCount": 48200,
                            "trackViewUrl": "https://apps.apple.com/tr/app/id1544031649",
                            "currentVersionReleaseDate": "2026-12-01T10:00:00Z",
                        }
                    ],
                },
            )
        return httpx.Response(200, json={"resultCount": 0, "results": []})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        details = fetch_app_store_details("1544031649", country="tr", client=client)
        missing = fetch_app_store_details("9999999999", country="tr", client=client)

    assert details is not None
    assert details["app_identifier"] == "1544031649"
    assert details["app_name"] == "Midas"
    assert details["version"] == "3.14.0"
    assert details["release_notes"] == "Otomatik temettü takibi eklendi."
    assert details["avg_rating"] == 4.54
    assert details["rating_count"] == 48200
    assert missing is None


def test_fetch_app_store_reviews_filters_header_rating_and_lookback() -> None:
    """fetch_app_store_reviews skips metadata header, >3 star reviews, and stale reviews."""
    now = datetime.now(UTC)
    recent_1 = (now - timedelta(days=1)).isoformat()
    recent_2 = (now - timedelta(days=3)).isoformat()
    stale = (now - timedelta(days=15)).isoformat()

    page1_payload: dict[str, Any] = {
        "feed": {
            "entry": [
                # Metadata header entry (has im:name, no im:rating) -> must be skipped
                {
                    "im:name": {"label": "Midas"},
                    "id": {"label": "https://itunes.apple.com/tr/app/id1544031649"},
                },
                # 5-star recent review -> filtered out (> 3 stars)
                {
                    "id": {"label": "rev-5star"},
                    "title": {"label": "Harika"},
                    "content": {"label": "Çok beğendim"},
                    "im:rating": {"label": "5"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent_1},
                    "author": {"name": {"label": "Ali"}},
                },
                # 2-star stale review -> filtered out (older than 7 days)
                {
                    "id": {"label": "rev-stale"},
                    "title": {"label": "Eski sorun"},
                    "content": {"label": "Geçen ay açılmadı"},
                    "im:rating": {"label": "2"},
                    "im:version": {"label": "3.12.0"},
                    "updated": {"label": stale},
                    "author": {"name": {"label": "Veli"}},
                },
                # 1-star recent review -> kept
                {
                    "id": {"label": "rev-1star"},
                    "title": {"label": "Emir ekranı <b>donuyor</b>"},
                    "content": {"label": "Güncellemeden sonra piyasa açılışında donma var."},
                    "im:rating": {"label": "1"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent_1},
                    "author": {"name": {"label": "Ayşe"}},
                    "link": {"attributes": {"href": "https://itunes.apple.com/review/1"}},
                },
                # 3-star recent review -> kept
                {
                    "id": {"label": "rev-3star"},
                    "title": {"label": "Komisyon detayı eksik"},
                    "content": {"label": "Onay ekranında net görünmüyor."},
                    "im:rating": {"label": "3"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent_2},
                    "author": {"name": {"label": "Mehmet"}},
                },
            ]
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if "/page=1/" in str(request.url):
            return httpx.Response(200, json=page1_payload)
        return httpx.Response(404, json={})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        reviews = fetch_app_store_reviews(
            "1544031649", country="tr", pages=2, lookback_days=7, client=client
        )

    assert len(reviews) == 2
    assert [r["review_id"] for r in reviews] == ["rev-1star", "rev-3star"]
    assert reviews[0]["title"] == "Emir ekranı donuyor"
    assert reviews[0]["rating"] == 1
    assert reviews[0]["url"] == "https://itunes.apple.com/review/1"
    assert reviews[1]["rating"] == 3


def test_fetch_app_store_reviews_includes_version_matched_praise_when_enabled() -> None:
    """When include_praise_for_version is set, keep 1-3★ critical and matching 4-5★ substantive praise."""
    now = datetime.now(UTC)
    recent = (now - timedelta(days=1)).isoformat()

    page1_payload: dict[str, Any] = {
        "feed": {
            "entry": [
                {
                    "id": {"label": "rev-1star"},
                    "title": {"label": "Çöküyor"},
                    "content": {"label": "Güncelleme sonrası açılışta kapanıyor."},
                    "im:rating": {"label": "1"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent},
                },
                {
                    "id": {"label": "rev-5star-match"},
                    "title": {"label": "Hızlı emir"},
                    "content": {"label": "Yeni 3.14.0 emir ekranı gerçekten çok akıcı ve pratik olmuş."},
                    "im:rating": {"label": "5"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent},
                },
                {
                    "id": {"label": "rev-5star-short"},
                    "title": {"label": "İyi"},
                    "content": {"label": "Güzel"},
                    "im:rating": {"label": "5"},
                    "im:version": {"label": "3.14.0"},
                    "updated": {"label": recent},
                },
                {
                    "id": {"label": "rev-5star-oldver"},
                    "title": {"label": "Eski sürüm"},
                    "content": {"label": "Önceki sürümde portföy görünümünü çok beğeniyordum."},
                    "im:rating": {"label": "5"},
                    "im:version": {"label": "3.12.0"},
                    "updated": {"label": recent},
                },
            ]
        }
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if "/page=1/" in str(request.url):
            return httpx.Response(200, json=page1_payload)
        return httpx.Response(404, json={})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        reviews = fetch_app_store_reviews(
            "1544031649",
            country="tr",
            pages=1,
            lookback_days=7,
            client=client,
            include_praise_for_version="3.14.0",
        )

    assert [r["review_id"] for r in reviews] == ["rev-1star", "rev-5star-match"]
    assert reviews[0]["rating"] == 1
    assert reviews[1]["rating"] == 5


def test_detect_snapshot_anomaly_flags() -> None:
    """detect_snapshot_anomaly detects version change, silent update, and rating drops."""
    baseline = detect_snapshot_anomaly(
        prev=None,
        current={"version": "1.0.0", "release_notes": "Initial launch", "avg_rating": 4.6},
    )
    assert baseline["version_changed"] is False
    assert baseline["silent_update"] is False
    assert baseline["rating_delta"] is None
    assert baseline["rating_drop_alert"] is False

    prev = {"version": "3.13.0", "avg_rating": 4.60}

    silent_drop = detect_snapshot_anomaly(
        prev=prev,
        current={
            "version": "3.14.0",
            "release_notes": "Bug fixes and improvements",
            "avg_rating": 4.40,
        },
        rating_drop_threshold=-0.15,
    )
    assert silent_drop["version_changed"] is True
    assert silent_drop["silent_update"] is True
    assert silent_drop["rating_delta"] == -0.2
    assert silent_drop["rating_drop_alert"] is True
    assert silent_drop["previous_version"] == "3.13.0"
    assert silent_drop["current_version"] == "3.14.0"

    rich_minor_change = detect_snapshot_anomaly(
        prev=prev,
        current={
            "version": "3.14.1",
            "release_notes": "Yeni temettü takibi, hızlı al-sat ekranı ve gelişmiş grafikler eklendi.",
            "avg_rating": 4.52,
        },
        rating_drop_threshold=-0.15,
    )
    assert rich_minor_change["version_changed"] is True
    assert rich_minor_change["silent_update"] is False
    assert rich_minor_change["rating_delta"] == -0.08
    assert rich_minor_change["rating_drop_alert"] is False


def test_page_diff_scraper_baseline_noop_and_change_detection() -> None:
    """page_diff_scraper captures SHA-256 baseline, skips unchanged pages, and diffs changes."""
    old_md = "# Ücretler\nBIST Komisyon: %0.15\nABD Komisyon: $1.50"
    new_md = "# Ücretler\nBIST Komisyon: %0.00\nABD Komisyon: $1.50\nYeni: Canlı veri ücretsiz"

    diff = compute_markdown_diff(old_md, new_md)
    assert "-BIST Komisyon: %0.15" in diff
    assert "+BIST Komisyon: %0.00" in diff
    assert "+Yeni: Canlı veri ücretsiz" in diff

    truncated = compute_markdown_diff("a\n" * 200, "b\n" * 200, max_chars=80)
    assert len(truncated) <= 80
    assert truncated.endswith("... [truncated]")

    responses = [old_md, old_md, new_md]
    call_idx = {"i": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith("https://r.jina.ai/")
        text = responses[call_idx["i"]]
        call_idx["i"] += 1
        return httpx.Response(200, text=text)

    repo = InMemoryRepository()
    company_map = repo.sync_companies(
        [
            {
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
                "config": {
                    "monitored_pages": [
                        {
                            "key": "midas:pricing",
                            "url": "https://www.getmidas.com/ucretler",
                            "page_type": "pricing",
                        }
                    ]
                },
            }
        ]
    )
    company = repo.list_companies()[0]
    assert company["id"] == company_map["midas"]

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # 1. Baseline capture
        first_item = diff_and_store_page(
            page_key="midas:pricing",
            page_url="https://www.getmidas.com/ucretler",
            page_type="pricing",
            company_id=company["id"],
            source_name="Midas Web",
            title="Midas (pricing)",
            item_type="page_diff",
            repo=repo,
            client=client,
        )
        assert first_item is not None
        assert first_item["metadata"]["is_initial_snapshot"] is True
        assert len(repo.page_snapshots) == 1

        # 2. Same content -> unchanged (None returned, no new snapshot)
        items_unchanged, stats_unchanged, errors_unchanged = collect_page_diffs(
            [company], [], repo=repo, client=client
        )
        assert items_unchanged == []
        assert stats_unchanged == {"jina_diff": 0}
        assert errors_unchanged == []
        assert len(repo.page_snapshots) == 1

        # 3. Changed content -> unified diff returned + new snapshot saved
        items_changed, stats_changed, errors_changed = collect_page_diffs(
            [company], [], repo=repo, client=client
        )
        assert errors_changed == []
        assert stats_changed == {"jina_diff": 1}
        assert len(items_changed) == 1
        assert items_changed[0]["metadata"]["is_initial_snapshot"] is False
        assert "-BIST Komisyon: %0.15" in items_changed[0]["content"]
        assert "+BIST Komisyon: %0.00" in items_changed[0]["content"]
        assert len(repo.page_snapshots) == 2


def _youtube_atom_xml(entries: list[dict[str, str]]) -> str:
    blocks = "\n".join(
        f"""
        <entry>
          <id>yt:video:{e['video_id']}</id>
          <yt:videoId>{e['video_id']}</yt:videoId>
          <title>{e['title']}</title>
          <link rel="alternate" href="https://www.youtube.com/watch?v={e['video_id']}"/>
          <published>{e['published']}</published>
          <media:group>
            <media:description>{e['description']}</media:description>
          </media:group>
        </entry>
        """
        for e in entries
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" '
        'xmlns:media="http://search.yahoo.com/mrss/" '
        'xmlns="http://www.w3.org/2005/Atom">'
        f"{blocks}</feed>"
    )


def test_youtube_scraper_handle_resolution_atom_parsing_and_error_resilience() -> None:
    """youtube_scraper resolves @handle -> UC ID, caches it, parses Atom XML, and handles 404/429."""
    now = datetime.now(UTC)
    recent_iso = (now - timedelta(days=2)).isoformat()
    stale_iso = (now - timedelta(days=30)).isoformat()
    resolved_uc = "UC1234567890abcdefghijkl"

    company = {
        "id": "comp-dream",
        "slug": "dream-games",
        "name": "Dream Games",
        "sector": "gaming",
        "region": "tr",
        "business_model": "b2c",
        "enabled": True,
        "config": {
            "youtube_channels": [
                {"name": "Royal Match", "handle": "@RoyalMatch", "channel_id": ""}
            ]
        },
    }

    atom_body = _youtube_atom_xml(
        [
            {
                "video_id": "vid_recent_1",
                "title": "Winter Crown League Trailer",
                "description": "New team chest rewards and seasonal booster.",
                "published": recent_iso,
            },
            {
                "video_id": "vid_stale_1",
                "title": "Old Summer Event",
                "description": "Archived announcement.",
                "published": stale_iso,
            },
        ]
    )

    handle_requests: list[str] = []

    def ok_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "youtube.com/@RoyalMatch" in url:
            handle_requests.append(url)
            return httpx.Response(
                200,
                text=f'<html><head><link rel="canonical" href="https://www.youtube.com/channel/{resolved_uc}"><meta itemprop="channelId" content="x"></head><script>"externalId":"{resolved_uc}"</script></html>',
            )
        if f"feeds/videos.xml?channel_id={resolved_uc}" in url:
            return httpx.Response(200, text=atom_body)
        return httpx.Response(404, text="not found")

    repo = InMemoryRepository()
    with httpx.Client(transport=httpx.MockTransport(ok_handler)) as client:
        items, stats, errors = collect_youtube_items([company], repo=repo, lookback_days=14, client=client)
        # Second run should reuse cached UC ID without hitting @RoyalMatch HTML again
        items2, stats2, errors2 = collect_youtube_items([company], repo=repo, lookback_days=14, client=client)

    assert errors == []
    assert errors2 == []
    assert stats == {"youtube": 1}
    assert stats2 == {"youtube": 1}
    assert len(handle_requests) == 1
    assert len(items) == 1
    assert items[0]["item_type"] == "youtube_video"
    assert items[0]["source_name"] == "YouTube (Royal Match)"
    assert items[0]["metadata"]["channel_id"] == resolved_uc

    # Error resilience: HTTP 429 on Atom feed should not raise
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    company_direct = {
        "id": "comp-peak",
        "slug": "peak",
        "name": "Peak",
        "sector": "gaming",
        "region": "tr",
        "business_model": "b2c",
        "enabled": True,
        "config": {
            "youtube_channels": [
                {"name": "Toon Blast", "handle": "@ToonBlast", "channel_id": "UCQgBkLZvCwO00ElLfJWoCWg"}
            ]
        },
    }
    with httpx.Client(transport=httpx.MockTransport(fail_handler)) as fail_client:
        err_items, err_stats, err_list = collect_youtube_items([company_direct], repo=repo, client=fail_client)

    assert err_items == []
    assert err_stats == {"youtube": 0}
    assert len(err_list) == 1
    assert "429" in err_list[0]


def test_youtube_scraper_sector_channels_emits_unassigned_sector_items() -> None:
    """youtube_scraper collects sector_channels with company_id=None and sector metadata."""
    now = datetime.now(UTC)
    atom_body = _youtube_atom_xml(
        [
            {
                "video_id": f"sec_vid_{i}",
                "title": f"Paywall Benchmark {i}",
                "description": "Subscription conversion insights.",
                "published": (now - timedelta(hours=i + 1)).isoformat(),
            }
            for i in range(5)
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if "feeds/videos.xml?channel_id=UCsectorchannel1234567890" in str(request.url):
            return httpx.Response(200, text=atom_body)
        return httpx.Response(404, text="not found")

    sector_channels = [
        {
            "name": "RevenueCat",
            "handle": "@RevenueCat",
            "channel_id": "UCsectorchannel1234567890",
            "sector": "mobile_apps",
            "region": "global",
        }
    ]
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items, stats, errors = collect_youtube_items(
            [], lookback_days=14, client=client, sector_channels=sector_channels
        )

    assert errors == []
    assert stats == {"youtube": 3}
    assert len(items) == 3
    assert all(it["company_id"] is None for it in items)
    assert all(it["metadata"]["sector"] == "mobile_apps" for it in items)
    assert all(it["metadata"]["region"] == "global" for it in items)


def test_soft_launch_scraper_baseline_and_new_app_detection() -> None:
    """soft_launch_scraper detects recent baseline launches and subsequent new app additions."""
    now = datetime.now(UTC)
    recent_release = (now - timedelta(days=5)).isoformat().replace("+00:00", "Z")
    old_release = (now - timedelta(days=200)).isoformat().replace("+00:00", "Z")

    catalogs = [
        [
            {"wrapperType": "artist", "artistId": 1833881740},
            {
                "wrapperType": "software",
                "trackId": 1001,
                "trackName": "Legacy App",
                "bundleId": "com.codeway.legacy",
                "releaseDate": old_release,
                "primaryGenreName": "Utilities",
                "trackViewUrl": "https://apps.apple.com/us/app/id1001",
                "version": "2.0.0",
                "description": "Existing app",
            },
            {
                "wrapperType": "software",
                "trackId": 1002,
                "trackName": "Fresh Voice AI",
                "bundleId": "com.codeway.voiceai",
                "releaseDate": recent_release,
                "primaryGenreName": "Productivity",
                "trackViewUrl": "https://apps.apple.com/us/app/id1002",
                "version": "1.0.0",
                "description": "Brand new voice assistant",
            },
        ],
        [
            {
                "wrapperType": "software",
                "trackId": 1001,
                "trackName": "Legacy App",
                "bundleId": "com.codeway.legacy",
                "releaseDate": old_release,
                "primaryGenreName": "Utilities",
                "trackViewUrl": "https://apps.apple.com/us/app/id1001",
                "version": "2.0.0",
                "description": "Existing app",
            },
            {
                "wrapperType": "software",
                "trackId": 1002,
                "trackName": "Fresh Voice AI",
                "bundleId": "com.codeway.voiceai",
                "releaseDate": recent_release,
                "primaryGenreName": "Productivity",
                "trackViewUrl": "https://apps.apple.com/us/app/id1002",
                "version": "1.0.0",
                "description": "Brand new voice assistant",
            },
        ],
        [
            {
                "wrapperType": "software",
                "trackId": 1001,
                "trackName": "Legacy App",
                "bundleId": "com.codeway.legacy",
                "releaseDate": old_release,
                "primaryGenreName": "Utilities",
                "trackViewUrl": "https://apps.apple.com/us/app/id1001",
                "version": "2.0.0",
                "description": "Existing app",
            },
            {
                "wrapperType": "software",
                "trackId": 1002,
                "trackName": "Fresh Voice AI",
                "bundleId": "com.codeway.voiceai",
                "releaseDate": recent_release,
                "primaryGenreName": "Productivity",
                "trackViewUrl": "https://apps.apple.com/us/app/id1002",
                "version": "1.0.0",
                "description": "Brand new voice assistant",
            },
            {
                "wrapperType": "software",
                "trackId": 1003,
                "trackName": "Soft Launch Scanner",
                "bundleId": "com.codeway.scanner",
                "releaseDate": old_release,
                "primaryGenreName": "Business",
                "trackViewUrl": "https://apps.apple.com/us/app/id1003",
                "version": "1.0.1",
                "description": "New regional soft launch",
            },
        ],
    ]
    call_idx = {"i": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/lookup"
        idx = call_idx["i"]
        call_idx["i"] += 1
        return httpx.Response(200, json={"results": catalogs[idx]})

    repo = InMemoryRepository()
    slug_map = repo.sync_companies(
        [
            {
                "slug": "codeway",
                "name": "Codeway",
                "sector": "mobile_apps",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
                "config": {
                    "apple_developer_id": "1833881740",
                    "apps": [{"name": "Chat AI", "app_store_id": "1668787639", "country": "us"}],
                },
            }
        ]
    )
    company = repo.list_companies()[0]
    assert company["id"] == slug_map["codeway"]

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items_1, stats_1, err_1 = collect_soft_launch_items([company], repo, client=client)
        items_2, stats_2, err_2 = collect_soft_launch_items([company], repo, client=client)
        items_3, stats_3, err_3 = collect_soft_launch_items([company], repo, client=client)

    assert err_1 == [] and err_2 == [] and err_3 == []
    assert stats_1 == {"soft_launch": 1}
    assert len(items_1) == 1
    assert items_1[0]["metadata"]["app_id"] == "1002"
    assert items_1[0]["metadata"]["signal_hint"] == "soft_launch"
    assert items_1[0]["metadata"]["anomaly"] is True

    assert items_2 == []
    assert stats_2 == {"soft_launch": 0}

    assert stats_3 == {"soft_launch": 1}
    assert len(items_3) == 1
    assert items_3[0]["metadata"]["app_id"] == "1003"


def test_community_scraper_matches_companies_and_tags_unassigned_sector() -> None:
    """community_scraper links matching companies and leaves ecosystem posts unassigned with sector."""
    now_iso = datetime.now(UTC).isoformat()

    def handler(request: httpx.Request) -> httpx.Response:
        assert "hn.algolia.com" in str(request.url)
        return httpx.Response(
            200,
            json={
                "hits": [
                    {
                        "objectID": "42001",
                        "title": "How Codeway scales AI mobile subscription onboarding",
                        "url": "https://example.com/codeway-growth",
                        "points": 45,
                        "num_comments": 12,
                        "created_at": now_iso,
                    },
                    {
                        "objectID": "42002",
                        "title": "StoreKit 2 paywall experiments and trial retention benchmarks",
                        "url": "https://example.com/storekit-paywall",
                        "points": 88,
                        "num_comments": 31,
                        "created_at": now_iso,
                    },
                ]
            },
        )

    companies = [
        {
            "id": "comp-codeway",
            "slug": "codeway",
            "name": "Codeway",
            "sector": "mobile_apps",
            "region": "tr",
            "business_model": "b2c",
            "enabled": True,
            "config": {"rss_keywords": ["Codeway"]},
        }
    ]
    queries = [
        {
            "key": "hn_mobile_apps",
            "query": "StoreKit OR paywall",
            "sector": "mobile_apps",
            "region": "global",
            "min_points": 10,
            "max_items": 8,
        }
    ]

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items, stats, errors = collect_community_items(companies, queries, client=client)

    assert errors == []
    assert stats == {"hacker_news": 2}
    assert len(items) == 2
    assert items[0]["company_id"] == "comp-codeway"
    assert items[1]["company_id"] is None
    assert items[1]["metadata"]["sector"] == "mobile_apps"
    assert items[1]["metadata"]["region"] == "global"


def test_news_rss_company_feeds_and_sector_fallback_with_keywords() -> None:
    """news_rss collects company rss_feeds as blog_post and filters sector fallback by keywords."""
    now = datetime.now(UTC)
    recent = _rfc2822(now - timedelta(hours=4))

    company_feed_xml = _rss_xml(
        [
            {
                "title": "Scaling Payment Latency at iyzico",
                "link": "https://medium.com/iyzico-engineering/latency",
                "description": "Engineering deep dive.",
                "pubDate": recent,
            }
        ]
    )
    ph_feed_xml = _rss_xml(
        [
            {
                "title": "PaywallKit — iOS Subscription Testing",
                "link": "https://www.producthunt.com/posts/paywallkit",
                "description": "A/B test your mobile app paywall.",
                "pubDate": recent,
            },
            {
                "title": "Boring Spreadsheet Macro",
                "link": "https://www.producthunt.com/posts/macro",
                "description": "Desktop finance utility.",
                "pubDate": recent,
            },
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "medium.com/feed/iyzico-engineering" in url:
            return httpx.Response(200, text=company_feed_xml)
        if "producthunt.com/feed" in url:
            return httpx.Response(200, text=ph_feed_xml)
        return httpx.Response(404, text="not found")

    companies = [
        {
            "id": "comp-iyzico",
            "slug": "iyzico",
            "name": "iyzico",
            "sector": "fintech",
            "region": "tr",
            "business_model": "b2b",
            "enabled": True,
            "config": {
                "rss_keywords": [],
                "rss_feeds": ["https://medium.com/feed/iyzico-engineering"],
            },
        }
    ]
    sector_feeds = [
        {
            "key": "product_hunt",
            "name": "Product Hunt",
            "url": "https://www.producthunt.com/feed",
            "type": "rss",
            "sector": "mobile_apps",
            "region": "global",
            "lookback_hours": 72,
            "keywords": ["paywall", "ios", "subscription"],
            "max_items": 4,
        }
    ]

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items, stats, errors = collect_news_items(
            companies, sector_feeds, lookback_hours=48, client=client
        )

    assert errors == []
    assert stats["company_rss"] == 1
    assert stats["sector_rss"] == 1
    assert len(items) == 2

    blog_item = next(it for it in items if it["item_type"] == "blog_post")
    assert blog_item["company_id"] == "comp-iyzico"

    sector_item = next(it for it in items if it["company_id"] is None)
    assert sector_item["title"] == "PaywallKit — iOS Subscription Testing"
    assert sector_item["metadata"]["sector"] == "mobile_apps"
    assert sector_item["metadata"]["region"] == "global"


def test_jina_reader_rejects_upstream_404_warning_body() -> None:
    """fetch_jina_markdown / diff_and_store_page reject HTTP 200 Jina responses with 4xx/5xx warnings."""
    import pytest

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text=(
                "Title: Page Not Found\n"
                "URL Source: https://example.com/missing\n"
                "Warning: Target URL returned error 404: Not Found\n"
                "Markdown Content:\n404"
            ),
        )

    repo = InMemoryRepository()
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(RuntimeError, match="Jina upstream error"):
            diff_and_store_page(
                page_key="example:pricing",
                page_url="https://example.com/missing",
                page_type="pricing",
                company_id=None,
                source_name="Example Web",
                title="Example",
                item_type="page_diff",
                repo=repo,
                client=client,
            )

    assert repo.page_snapshots == []
