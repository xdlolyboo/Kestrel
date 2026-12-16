"""CLI entrypoint and orchestration for scraping, AI synthesis, and weekly digests."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from worker.analyzer import run_analysis
from worker.config import WorkerSettings, get_settings
from worker.db import get_repository
from worker.digest import generate_and_send_weekly_digest
from worker.scrapers.charts_scraper import fetch_apple_top_charts
from worker.scrapers.community_scraper import collect_community_items
from worker.scrapers.news_rss import collect_news_items
from worker.scrapers.page_diff_scraper import collect_page_diffs
from worker.scrapers.regulatory_scraper import collect_regulatory_items
from worker.scrapers.soft_launch_scraper import collect_soft_launch_items
from worker.scrapers.store_scraper import collect_store_data
from worker.scrapers.youtube_scraper import collect_youtube_items

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_WORKER_DIR = Path(__file__).resolve().parent
_DEFAULT_CONFIG_CANDIDATES = (
    _WORKER_DIR / "sources.json",
    _PROJECT_ROOT / "sources.json",
    _PROJECT_ROOT / "competitors.yaml",
    _PROJECT_ROOT / "competitors.yml",
    _PROJECT_ROOT / "competitors.json",
    _WORKER_DIR / "competitors.yaml",
    _WORKER_DIR / "competitors.json",
)

_DEFAULT_OFFLINE_COMPANIES: list[dict[str, Any]] = [
    {
        "slug": "midas",
        "name": "Midas",
        "sector": "fintech",
        "region": "tr",
        "business_model": "b2c",
        "enabled": True,
        "config": {
            "apps": [
                {
                    "name": "Midas",
                    "play_store_id": "com.getmidas.app",
                    "app_store_id": "1544031649",
                    "country": "tr",
                    "lang": "tr",
                }
            ]
        },
    },
    {
        "slug": "dream-games",
        "name": "Dream Games",
        "sector": "gaming",
        "region": "global",
        "business_model": "b2c",
        "enabled": True,
        "config": {
            "apps": [
                {
                    "name": "Royal Match",
                    "play_store_id": "com.dreamgames.royalmatch",
                    "app_store_id": "1482155847",
                    "country": "us",
                    "lang": "en",
                }
            ]
        },
    },
]


def _load_competitors_config(config_path: str | None = None) -> dict[str, Any]:
    """Load competitors config from YAML or JSON, returning {} if absent."""
    candidates: list[Path] = []
    if config_path:
        candidates.append(Path(config_path))
    else:
        candidates.extend(_DEFAULT_CONFIG_CANDIDATES)

    for path in candidates:
        if not path.is_file():
            continue
        raw_text = path.read_text(encoding="utf-8")
        if path.suffix.lower() in (".yaml", ".yml"):
            import yaml

            loaded = yaml.safe_load(raw_text) or {}
        else:
            loaded = json.loads(raw_text) or {}
        if isinstance(loaded, dict):
            return loaded
    return {}


def _dedup_hash(*parts: str) -> str:
    joined = "|".join(p.strip().lower() for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def _build_offline_sample_items(
    companies: list[dict[str, Any]], company_slug: str | None = None
) -> list[dict[str, Any]]:
    """Create realistic offline raw_items for --skip-network end-to-end verification."""
    now = datetime.now(UTC)
    fintech_company = next(
        (c for c in companies if c.get("sector") == "fintech"),
        companies[0] if companies else None,
    )
    gaming_company = next(
        (c for c in companies if c.get("sector") == "gaming"),
        companies[1] if len(companies) > 1 else None,
    )

    samples: list[dict[str, Any]] = []

    if fintech_company and (
        company_slug is None or fintech_company.get("slug") == company_slug
    ):
        cid = str(fintech_company["id"])
        cname = str(fintech_company["name"])
        samples.extend(
            [
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "release_note", "v3.14.0"),
                    "item_type": "release_note",
                    "source_name": "App Store",
                    "title": f"{cname} v3.14.0 Sürüm Notları — BIST Canlı Veri ve Hızlı Emir",
                    "content": (
                        "Yeni v3.14.0 sürümüyle birlikte BIST ve ABD borsaları için yenilenen emir "
                        "ekranı, anlık portföy dağılımı ve otomatik temettü bildirimleri eklendi."
                    ),
                    "url": "https://apps.apple.com/tr/app/id1544031649",
                    "published_at": (now - timedelta(hours=18)).isoformat(),
                    "metadata": {
                        "store": "app_store",
                        "app_name": cname,
                        "version": "v3.14.0",
                        "rating_delta": -0.25,
                        "anomaly": True,
                    },
                },
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "store_review", "r1"),
                    "item_type": "store_review",
                    "source_name": "App Store",
                    "title": "v3.14.0 güncellemesi sonrası emir ekranı donuyor",
                    "content": (
                        "Son güncellemeden beri piyasa açılışında al-sat ekranı 5-6 saniye donuyor. "
                        "Komisyon detayı da onay adımında zor görünüyor."
                    ),
                    "url": "https://apps.apple.com/tr/app/id1544031649",
                    "published_at": (now - timedelta(hours=10)).isoformat(),
                    "metadata": {
                        "store": "app_store",
                        "app_name": cname,
                        "version": "v3.14.0",
                        "rating": 2,
                    },
                },
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "store_review", "r2"),
                    "item_type": "store_review",
                    "source_name": "Google Play",
                    "title": "Temettü bildirimleri faydalı ama giriş yavaşladı",
                    "content": (
                        "Yeni portföy grafikleri güzel olmuş fakat biyometrik giriş bazen hata veriyor."
                    ),
                    "url": "https://play.google.com/store/apps/details?id=com.getmidas.app",
                    "published_at": (now - timedelta(hours=6)).isoformat(),
                    "metadata": {
                        "store": "play_store",
                        "app_name": cname,
                        "version": "v3.14.0",
                        "rating": 3,
                    },
                },
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "page_diff", "pricing"),
                    "item_type": "page_diff",
                    "source_name": "Jina Page Diff",
                    "title": f"{cname} Ücretler & Komisyonlar Sayfası Güncellendi",
                    "content": (
                        "ABD borsası işlem ücreti tablosunda standart paket ve aktif yatırımcı "
                        "kademeleri için yeni komisyon açıklamaları eklendi."
                    ),
                    "url": "https://www.getmidas.com/ucretler",
                    "published_at": (now - timedelta(hours=12)).isoformat(),
                    "metadata": {"page_type": "pricing"},
                },
            ]
        )

    if gaming_company and (
        company_slug is None or gaming_company.get("slug") == company_slug
    ):
        cid = str(gaming_company["id"])
        cname = str(gaming_company["name"])
        samples.extend(
            [
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "release_note", "v24100"),
                    "item_type": "release_note",
                    "source_name": "App Store",
                    "title": f"{cname} v24100 — 100 Yeni Seviye ve Sezon Bileti Etkinliği",
                    "content": (
                        "100 yeni bölüm ve haftalık takım turnuvası (Royal Pass) canlı etkinliği yayında."
                    ),
                    "url": "https://apps.apple.com/us/app/id1482155847",
                    "published_at": (now - timedelta(hours=20)).isoformat(),
                    "metadata": {
                        "store": "app_store",
                        "app_name": cname,
                        "version": "v24100",
                    },
                },
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "store_review", "g1"),
                    "item_type": "store_review",
                    "source_name": "Google Play",
                    "title": "Yeni bölümler çok zor, güçlendirici olmadan geçilmiyor",
                    "content": (
                        "Son yamadan sonra süper zor bölümler peş peşe geliyor ve coin ödülleri azaldı."
                    ),
                    "url": "https://play.google.com/store/apps/details?id=com.dreamgames.royalmatch",
                    "published_at": (now - timedelta(hours=8)).isoformat(),
                    "metadata": {
                        "store": "play_store",
                        "app_name": cname,
                        "version": "v24100",
                        "rating": 2,
                    },
                },
                {
                    "id": str(uuid.uuid4()),
                    "company_id": cid,
                    "dedup_hash": _dedup_hash("offline", cid, "youtube_video", "yt1"),
                    "item_type": "youtube_video",
                    "source_name": "YouTube (Royal Match)",
                    "title": "Royal Match — Winter Crown League & Yeni Sezon Tanıtımı",
                    "content": (
                        "Dream Games resmi kanalında paylaşılan sezon videosunda yeni takım etkinliği "
                        "ve Super Light Ball güçlendiricisi tanıtılıyor."
                    ),
                    "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                    "published_at": (now - timedelta(hours=14)).isoformat(),
                    "metadata": {"channel_name": "Royal Match", "is_short": False},
                },
            ]
        )

    if company_slug is None:
        samples.append(
            {
                "id": str(uuid.uuid4()),
                "company_id": None,
                "dedup_hash": _dedup_hash("offline", "bddk", "regulatory", "kyc-2026"),
                "item_type": "regulatory",
                "source_name": "BDDK",
                "title": "BDDK Uzaktan Kimlik Tespiti ve Elektronik Ödeme Güvenlik Tebliği Güncellemesi",
                "content": (
                    "BDDK, dijital bankalar ve ödeme/menkul kıymet platformlarında uzaktan kimlik "
                    "doğrulama ve canlılık testi adımlarına ek güvenlik doğrulaması getiren taslağı yayımladı."
                ),
                "url": "https://www.bddk.org.tr/Duyuru",
                "published_at": (now - timedelta(hours=16)).isoformat(),
                "metadata": {"page_type": "regulatory"},
            }
        )

    return samples


def _merge_source_stats(
    target: dict[str, int], incoming: dict[str, int]
) -> None:
    for key, val in incoming.items():
        target[key] = target.get(key, 0) + int(val)


def _run_scrapers(
    *,
    companies: list[dict[str, Any]],
    cfg: dict[str, Any],
    repo: Any,
    settings: WorkerSettings,
    single_company_mode: bool,
) -> tuple[int, int, dict[str, int], list[str]]:
    """Run all enabled scrapers, persist store snapshots + raw items, and return stats."""
    all_raw_items: list[dict[str, Any]] = []
    source_stats: dict[str, int] = {}
    errors: list[str] = []

    top_charts_cfg = list(
        cfg.get("apple_top_charts") or cfg.get("top_charts") or []
    )
    sector_feeds = list(
        cfg.get("sector_rss_feeds") or cfg.get("sector_feeds") or []
    )
    sector_youtube_channels = list(cfg.get("sector_youtube_channels") or [])
    community_queries = list(cfg.get("community_queries") or [])
    regulatory_sources = dict(cfg.get("regulatory_sources") or {})

    charts_by_country: dict[str, dict[str, int]] = {}
    if top_charts_cfg:
        try:
            charts_by_country, chart_errors = fetch_apple_top_charts(top_charts_cfg)
            errors.extend(chart_errors)
            source_stats["apple_charts"] = sum(
                len(v) for v in charts_by_country.values()
            )
        except Exception as exc:
            errors.append(f"charts_scraper: {exc}")
            logger.exception("Apple charts scraper failed")

    try:
        store_items, snapshots, store_stats, store_errors = collect_store_data(
            companies,
            repo,
            charts_by_country,
            lookback_days=settings.review_lookback_days,
            rating_drop_threshold=settings.rating_drop_threshold,
        )
        all_raw_items.extend(store_items)
        _merge_source_stats(source_stats, store_stats)
        errors.extend(store_errors)
        if snapshots:
            repo.insert_store_snapshots(snapshots)
    except Exception as exc:
        errors.append(f"store_scraper: {exc}")
        logger.exception("Store scraper failed")

    try:
        news_items, news_stats, news_errors = collect_news_items(
            companies,
            [] if single_company_mode else sector_feeds,
            lookback_hours=settings.news_lookback_hours,
        )
        all_raw_items.extend(news_items)
        _merge_source_stats(source_stats, news_stats)
        errors.extend(news_errors)
    except Exception as exc:
        errors.append(f"news_rss: {exc}")
        logger.exception("News RSS scraper failed")

    try:
        diff_items, diff_stats, diff_errors = collect_page_diffs(
            companies,
            [] if single_company_mode else sector_feeds,
            repo,
            jina_api_key=settings.jina_api_key,
        )
        all_raw_items.extend(diff_items)
        _merge_source_stats(source_stats, diff_stats)
        errors.extend(diff_errors)
    except Exception as exc:
        errors.append(f"page_diff_scraper: {exc}")
        logger.exception("Page diff scraper failed")

    try:
        yt_items, yt_stats, yt_errors = collect_youtube_items(
            companies,
            repo=repo,
            lookback_days=settings.youtube_lookback_days,
            sector_channels=[] if single_company_mode else sector_youtube_channels,
        )
        all_raw_items.extend(yt_items)
        _merge_source_stats(source_stats, yt_stats)
        errors.extend(yt_errors)
    except Exception as exc:
        errors.append(f"youtube_scraper: {exc}")
        logger.exception("YouTube scraper failed")

    try:
        sl_items, sl_stats, sl_errors = collect_soft_launch_items(companies, repo)
        all_raw_items.extend(sl_items)
        _merge_source_stats(source_stats, sl_stats)
        errors.extend(sl_errors)
    except Exception as exc:
        errors.append(f"soft_launch_scraper: {exc}")
        logger.exception("Soft launch scraper failed")

    if not single_company_mode and community_queries:
        try:
            comm_items, comm_stats, comm_errors = collect_community_items(
                companies, community_queries
            )
            all_raw_items.extend(comm_items)
            _merge_source_stats(source_stats, comm_stats)
            errors.extend(comm_errors)
        except Exception as exc:
            errors.append(f"community_scraper: {exc}")
            logger.exception("Community scraper failed")

    if not single_company_mode and regulatory_sources:
        try:
            reg_items, reg_stats, reg_errors = collect_regulatory_items(
                regulatory_sources,
                repo,
                jina_api_key=settings.jina_api_key,
            )
            all_raw_items.extend(reg_items)
            _merge_source_stats(source_stats, reg_stats)
            errors.extend(reg_errors)
        except Exception as exc:
            errors.append(f"regulatory_scraper: {exc}")
            logger.exception("Regulatory scraper failed")

    inserted = repo.insert_raw_items(all_raw_items) if all_raw_items else []
    return len(all_raw_items), len(inserted), source_stats, errors


def build_arg_parser() -> argparse.ArgumentParser:
    """Construct CLI argument parser for python -m worker.pipeline."""
    parser = argparse.ArgumentParser(
        prog="worker.pipeline",
        description="PM Competitive Intelligence Pipeline (Scrape -> Synthesize -> Digest)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Use InMemoryRepository and deterministic MockAnalyzer without DB/LLM/webhook calls.",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--scrape-only",
        action="store_true",
        help="Run only scraping (or offline seeding with --skip-network).",
    )
    mode_group.add_argument(
        "--analyze-only",
        action="store_true",
        help="Run only AI synthesis on unprocessed raw_items.",
    )
    parser.add_argument(
        "--digest",
        action="store_true",
        help="Generate (and send unless --dry-run) the weekly executive digest.",
    )
    parser.add_argument(
        "--sector",
        choices=("all", "fintech", "gaming", "mobile_apps"),
        default="all",
        help="Sector scope for --digest (default: all).",
    )
    parser.add_argument(
        "--company",
        type=str,
        default=None,
        help="Restrict scraping and analysis to a single company slug.",
    )
    parser.add_argument(
        "--skip-network",
        action="store_true",
        help="Skip live network scrapers and seed realistic offline sample raw_items.",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Optional path to competitors.yaml / competitors.json.",
    )
    return parser


def _print_summary(
    *,
    run_id: str,
    run_type: str,
    status: str,
    dry_run: bool,
    skip_network: bool,
    company_slug: str | None,
    items_fetched: int,
    items_inserted: int,
    insights_created: int,
    llm_requests_used: int,
    source_stats: dict[str, int],
    digest_record: dict[str, Any] | None,
    errors: list[str],
) -> None:
    summary = {
        "pipeline_run_id": run_id,
        "run_type": run_type,
        "status": status,
        "dry_run": dry_run,
        "skip_network": skip_network,
        "company": company_slug,
        "items_fetched": items_fetched,
        "items_inserted": items_inserted,
        "insights_created": insights_created,
        "llm_requests_used": llm_requests_used,
        "source_stats": source_stats,
        "digest_title": digest_record.get("title") if digest_record else None,
        "errors": errors,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def run_pipeline(args: argparse.Namespace) -> int:
    """Execute requested pipeline phases and record pipeline_runs telemetry."""
    settings = get_settings()
    repo = get_repository(dry_run=args.dry_run, settings=settings)

    digest_only = (
        args.digest
        and not args.scrape_only
        and not args.analyze_only
        and not args.skip_network
    )
    run_scrape = not args.analyze_only and not digest_only
    run_analyze = not args.scrape_only and not digest_only
    run_digest = bool(args.digest)

    if hasattr(repo, "fail_stale_running_runs"):
        try:
            stale_cleaned = repo.fail_stale_running_runs(max_age_minutes=60)
            if stale_cleaned:
                logger.warning(
                    "Marked %s stale running pipeline_runs as failed before starting new run",
                    stale_cleaned,
                )
        except Exception:
            logger.exception("Failed to clean up stale running pipeline_runs")

    run_type = "weekly_digest" if digest_only else "scrape_and_analyze"
    run_record = repo.create_pipeline_run(run_type)
    run_id = str(run_record["id"]) if isinstance(run_record, dict) else str(run_record)

    items_fetched = 0
    items_inserted = 0
    insights_created = 0
    llm_requests_used = 0
    source_stats: dict[str, int] = {}
    errors: list[str] = []
    digest_record: dict[str, Any] | None = None
    fatal_error = False
    interrupted = False

    try:
        cfg = _load_competitors_config(args.config)
        config_companies = list(cfg.get("companies") or [])
        if not config_companies and (args.skip_network or args.dry_run):
            config_companies = list(_DEFAULT_OFFLINE_COMPANIES)
        if config_companies:
            repo.sync_companies(config_companies)

        if args.company:
            target_company = repo.get_company_by_slug(args.company)
            if not target_company:
                errors.append(f"Company not found: {args.company}")
                fatal_error = True
                target_companies: list[dict[str, Any]] = []
            else:
                target_companies = [target_company]
        else:
            target_companies = repo.list_companies(enabled_only=True)

        if not fatal_error and run_scrape:
            if args.skip_network:
                sample_items = _build_offline_sample_items(
                    target_companies, company_slug=args.company
                )
                items_fetched = len(sample_items)
                inserted = repo.insert_raw_items(sample_items) if sample_items else []
                items_inserted = len(inserted)
                source_stats["offline_seed"] = items_inserted
            else:
                (
                    items_fetched,
                    items_inserted,
                    source_stats,
                    scrape_errors,
                ) = _run_scrapers(
                    companies=target_companies,
                    cfg=cfg,
                    repo=repo,
                    settings=settings,
                    single_company_mode=bool(args.company),
                )
                errors.extend(scrape_errors)

        if not fatal_error and run_analyze:
            insights_created, analyze_llm_used, analyze_errors = run_analysis(
                repo,
                settings,
                company_slug=args.company,
                dry_run=args.dry_run,
            )
            llm_requests_used += analyze_llm_used
            errors.extend(analyze_errors)

        if not fatal_error and run_digest:
            digest_record, digest_llm_used, digest_errors = (
                generate_and_send_weekly_digest(
                    repo,
                    settings,
                    sector=args.sector,
                    dry_run=args.dry_run,
                )
            )
            llm_requests_used += digest_llm_used
            errors.extend(digest_errors)

    except KeyboardInterrupt:
        fatal_error = True
        interrupted = True
        errors.append("pipeline:interrupted: KeyboardInterrupt")
        logger.warning("Pipeline interrupted by user (KeyboardInterrupt)")
    except Exception as exc:
        fatal_error = True
        errors.append(f"pipeline:fatal: {exc}")
        logger.exception("Unhandled error in pipeline execution")

    made_progress = (
        items_fetched > 0
        or items_inserted > 0
        or insights_created > 0
        or digest_record is not None
    )
    if fatal_error:
        status = "failed"
    elif errors:
        status = "partial" if made_progress else "failed"
    else:
        status = "success"

    repo.finish_pipeline_run(
        run_id,
        status,
        {
            "run_type": run_type,
            "items_fetched": items_fetched,
            "items_inserted": items_inserted,
            "insights_created": insights_created,
            "llm_requests_used": llm_requests_used,
            "source_stats": source_stats,
            "errors": errors,
        },
    )

    _print_summary(
        run_id=run_id,
        run_type=run_type,
        status=status,
        dry_run=args.dry_run,
        skip_network=args.skip_network,
        company_slug=args.company,
        items_fetched=items_fetched,
        items_inserted=items_inserted,
        insights_created=insights_created,
        llm_requests_used=llm_requests_used,
        source_stats=source_stats,
        digest_record=digest_record,
        errors=errors,
    )
    return 130 if interrupted else (1 if status == "failed" else 0)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return run_pipeline(args)


if __name__ == "__main__":
    sys.exit(main())
