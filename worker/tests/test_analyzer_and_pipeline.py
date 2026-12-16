"""Offline unit and integration tests for LLM analyzer, quota guard, pipeline, and webhooks."""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

import worker.analyzer as analyzer_mod
import worker.pipeline as pipeline_mod
from worker.analyzer import (
    BudgetExceededError,
    OpenRouterClient,
    build_evidence_snippets,
    run_analysis,
)
from worker.config import WorkerSettings
from worker.db import InMemoryRepository, LocalJsonRepository, get_repository
from worker.digest import send_discord_webhook, send_slack_webhook
from worker.schemas import BatchAnalysisResponse


def _sample_insight_payload(evidence_ids: list[str] | None = None) -> dict[str, Any]:
    return {
        "insights": [
            {
                "title": "Midas v3.14.0 Güncellemesi ve Kullanıcı Tepkileri",
                "signal_type": "feature_launch",
                "feature_summary": "Hızlı emir ekranı ve temettü bildirimleri eklendi.",
                "target_metric": "Retention",
                "sentiment_breakdown": {
                    "dominant_sentiment": "mixed",
                    "sentiment_score": 0.52,
                    "top_complaints": ["Piyasa açılışında kısa süreli donma"],
                    "top_praises": ["Otomatik temettü takibi çok pratik"],
                },
                "pm_takeaway": "Benzer özelliklerde kademeli rollout ile performans riskini sınırlayın.",
                "impact_score": 4,
                "correlated_version": "3.14.0",
                "rating_delta": -0.2,
                "evidence_item_ids": evidence_ids or [],
            }
        ]
    }


def test_openrouter_client_falls_back_on_429_to_second_model() -> None:
    """OpenRouterClient switches to the next model when the first returns HTTP 429."""
    attempted_models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        model = body["model"]
        attempted_models.append(model)
        if model == "google/gemini-2.5-flash:free":
            return httpx.Response(429, json={"error": {"message": "Rate limit"}})
        content = (
            "<think>Analiz yapılıyor...</think>\n```json\n"
            + json.dumps(_sample_insight_payload(["id-1"]), ensure_ascii=False)
            + "\n```"
        )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": content}}]},
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="google/gemini-2.5-flash:free,meta-llama/llama-3.3-70b-instruct:free",
        max_llm_requests_per_run=5,
    )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=1,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )
        parsed, model_used = client.generate_structured(
            "system", "user", BatchAnalysisResponse
        )

    assert model_used == "meta-llama/llama-3.3-70b-instruct:free"
    assert attempted_models == [
        "google/gemini-2.5-flash:free",
        "google/gemini-2.5-flash:free",
        "meta-llama/llama-3.3-70b-instruct:free",
    ]
    assert client.requests_used == 3
    assert len(parsed.insights) == 1
    assert parsed.insights[0].signal_type == "feature_launch"


def test_quota_guard_stops_cleanly_at_max_llm_requests_per_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Quota guard enforces max_llm_requests_per_run in OpenRouterClient and run_analysis."""
    # 1. Direct OpenRouterClient budget guard
    def always_429(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="model/a:free,model/b:free",
        max_llm_requests_per_run=2,
    )
    with httpx.Client(transport=httpx.MockTransport(always_429)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=3,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )
        with pytest.raises(BudgetExceededError):
            client.generate_structured("sys", "usr", BatchAnalysisResponse)
        assert client.requests_used == 2

    # 2. run_analysis stops cleanly when budget is reached mid-run
    repo = InMemoryRepository()
    slug_to_id = repo.sync_companies(
        [
            {
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            },
            {
                "slug": "papara",
                "name": "Papara",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            },
        ]
    )
    now = datetime.now(UTC).isoformat()
    item_1 = str(uuid.uuid4())
    item_2 = str(uuid.uuid4())
    repo.insert_raw_items(
        [
            {
                "id": item_1,
                "company_id": slug_to_id["midas"],
                "dedup_hash": "hash-midas-1",
                "item_type": "news",
                "source_name": "Google News",
                "title": "Midas haberi",
                "content": "Midas yeni özellik duyurdu",
                "url": "https://example.com/1",
                "published_at": now,
            },
            {
                "id": item_2,
                "company_id": slug_to_id["papara"],
                "dedup_hash": "hash-papara-1",
                "item_type": "news",
                "source_name": "Google News",
                "title": "Papara haberi",
                "content": "Papara yeni kart duyurdu",
                "url": "https://example.com/2",
                "published_at": now,
            },
        ]
    )

    run_settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="model/a:free",
        max_llm_requests_per_run=1,
    )

    def mock_openrouter_factory(cfg: WorkerSettings) -> OpenRouterClient:
        def ok_once(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(_sample_insight_payload([item_1]))
                            }
                        }
                    ]
                },
            )

        return OpenRouterClient(
            cfg,
            client=httpx.Client(transport=httpx.MockTransport(ok_once)),
            max_retries_per_model=0,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )

    monkeypatch.setattr(analyzer_mod, "OpenRouterClient", mock_openrouter_factory)
    insights_created, llm_used, errors = run_analysis(repo, run_settings, dry_run=False)

    assert insights_created == 1
    assert llm_used == 1
    assert len(errors) == 1
    assert "budget exhausted" in errors[0].lower()


def test_build_evidence_snippets_drops_hallucinated_uuids_and_falls_back() -> None:
    """build_evidence_snippets removes unknown UUIDs and falls back to top input items."""
    valid_release_id = str(uuid.uuid4())
    valid_review_id = str(uuid.uuid4())
    now = datetime.now(UTC)

    items_by_id = {
        valid_review_id: {
            "id": valid_review_id,
            "item_type": "store_review",
            "source_name": "App Store",
            "title": "Emir ekranı yavaş",
            "content": "Güncelleme sonrası 2 yıldızlık yorum",
            "url": "https://apps.apple.com/rev/1",
            "published_at": (now - timedelta(hours=2)).isoformat(),
            "metadata": {"rating": 2},
        },
        valid_release_id: {
            "id": valid_release_id,
            "item_type": "release_note",
            "source_name": "App Store",
            "title": "Midas v3.14.0",
            "content": "Temettü takibi ve hızlı emir eklendi",
            "url": "https://apps.apple.com/app/id1544031649",
            "published_at": (now - timedelta(hours=5)).isoformat(),
            "metadata": {"anomaly": True, "version": "3.14.0"},
        },
    }

    # Mixed valid + hallucinated UUIDs -> keeps only valid UUID
    valid_ids, snippets = build_evidence_snippets(
        ["00000000-0000-0000-0000-000000000000", valid_review_id, "hallucinated-id"],
        items_by_id,
    )
    assert valid_ids == [valid_review_id]
    assert len(snippets) == 1
    assert snippets[0]["item_id"] == valid_review_id
    assert snippets[0]["rating"] == 2
    assert snippets[0]["source_name"] == "App Store"

    # All hallucinated UUIDs -> falls back to top ranked input items
    fallback_ids, fallback_snippets = build_evidence_snippets(
        ["fake-uuid-1", "fake-uuid-2"],
        items_by_id,
    )
    assert fallback_ids[0] == valid_release_id
    assert set(fallback_ids) == {valid_release_id, valid_review_id}
    assert len(fallback_snippets) == 2


def test_offline_pipeline_dry_run_skip_network_and_digest(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """worker.pipeline.main runs end-to-end offline with and without --digest."""
    # Direct CLI call without monkeypatching repo
    exit_code = pipeline_mod.main(["--dry-run", "--skip-network"])
    assert exit_code == 0
    captured = capsys.readouterr()
    summary = json.loads(captured.out)
    assert summary["status"] == "success"
    assert summary["dry_run"] is True
    assert summary["skip_network"] is True
    assert summary["items_inserted"] > 0
    assert summary["insights_created"] > 0
    assert summary["llm_requests_used"] == 0

    # Spy repo call with --digest to inspect persisted InMemoryRepository records
    shared_repo = InMemoryRepository()
    monkeypatch.setattr(
        pipeline_mod,
        "get_repository",
        lambda dry_run=False, settings=None: shared_repo,
    )

    exit_code_digest = pipeline_mod.main(["--dry-run", "--skip-network", "--digest"])
    assert exit_code_digest == 0
    captured_digest = capsys.readouterr()
    summary_digest = json.loads(captured_digest.out)
    assert summary_digest["status"] == "success"
    assert summary_digest["digest_title"] is not None

    assert len(shared_repo.insights) >= 3
    assert len(shared_repo.weekly_digests) == 1
    assert len(shared_repo.weekly_digests[0]["highlights"]) >= 1
    assert len(shared_repo.pipeline_runs) == 1

    run_record = next(iter(shared_repo.pipeline_runs.values()))
    assert run_record["status"] == "success"
    assert run_record["insights_created"] == len(shared_repo.insights)
    assert run_record["items_inserted"] > 0


def test_send_slack_and_discord_webhooks_with_mock_transport() -> None:
    """send_slack_webhook and send_discord_webhook format payloads and handle HTTP statuses."""
    digest = {
        "title": "Haftalık PM Rekabet Özeti",
        "week_start": "2026-11-23",
        "week_end": "2026-11-29",
        "sector": "all",
        "summary_markdown": "## Özet\nBu hafta 8 içgörü üretildi.",
        "highlights": [
            {
                "company_slug": "midas",
                "company_name": "Midas",
                "headline": "Otomatik Temettü Takibi Yayında",
                "impact_score": 5,
                "signal_type": "feature_launch",
                "takeaway": "Retention için önemli bir hamle.",
            }
        ],
    }

    captured_payloads: list[tuple[str, dict[str, Any]]] = []

    def ok_handler(request: httpx.Request) -> httpx.Response:
        captured_payloads.append(
            (str(request.url), json.loads(request.content.decode("utf-8")))
        )
        return httpx.Response(200, text="ok")

    with httpx.Client(transport=httpx.MockTransport(ok_handler)) as client:
        assert send_slack_webhook("https://hooks.slack.com/services/T/B/X", digest, client=client) is True
        assert send_discord_webhook("https://discord.com/api/webhooks/1/abc", digest, client=client) is True

    assert len(captured_payloads) == 2
    slack_url, slack_body = captured_payloads[0]
    assert "hooks.slack.com" in slack_url
    assert slack_body["text"] == digest["title"]
    assert any(block["type"] == "header" for block in slack_body["blocks"])

    discord_url, discord_body = captured_payloads[1]
    assert "discord.com" in discord_url
    assert len(discord_body["embeds"]) == 1
    assert discord_body["embeds"][0]["title"] == digest["title"]
    assert len(discord_body["embeds"][0]["fields"]) == 1

    # Failure / empty URL handling
    def fail_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="server error")

    with httpx.Client(transport=httpx.MockTransport(fail_handler)) as fail_client:
        assert send_slack_webhook("", digest, client=fail_client) is False
        assert send_slack_webhook("https://hooks.slack.com/services/T/B/X", digest, client=fail_client) is False
        assert send_discord_webhook("", digest, client=fail_client) is False
        assert send_discord_webhook("https://discord.com/api/webhooks/1/abc", digest, client=fail_client) is False


def test_local_json_repository_persists_across_instances(tmp_path: Any) -> None:
    """LocalJsonRepository persists companies, raw items, insights, and runs to disk."""
    store_file = tmp_path / "local_store.json"
    settings = WorkerSettings(supabase_url="", supabase_service_role_key="")

    repo = get_repository(dry_run=False, settings=settings, local_path=store_file)
    assert isinstance(repo, LocalJsonRepository)

    slug_map = repo.sync_companies(
        [
            {
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            }
        ]
    )
    run = repo.create_pipeline_run("scrape_and_analyze")
    repo.insert_raw_items(
        [
            {
                "company_id": slug_map["midas"],
                "dedup_hash": "hash-local-1",
                "item_type": "release_note",
                "source_name": "App Store",
                "title": "Midas v3.15",
                "content": "Yeni opsiyon ekranı",
                "url": "https://apps.apple.com/tr/app/id1544031649",
            }
        ]
    )
    repo.insert_insights(
        [
            {
                "company_id": slug_map["midas"],
                "title": "Midas Opsiyon Ekranını Yeniledi",
                "signal_type": "feature_launch",
                "feature_summary": "Emir ekranına hızlı geçiş eklendi.",
                "target_metric": "Retention",
                "sentiment_breakdown": {
                    "dominant_sentiment": "positive",
                    "sentiment_score": 0.8,
                    "top_complaints": [],
                    "top_praises": ["Hızlı açılıyor"],
                },
                "pm_takeaway": "Emir akışı adımı azaltılmalı.",
                "impact_score": 4,
                "evidence_item_ids": [],
                "evidence_snippets": [],
                "model_used": "google/gemini-2.5-flash:free",
            }
        ]
    )
    repo.finish_pipeline_run(
        run["id"],
        "success",
        {"items_fetched": 1, "items_inserted": 1, "insights_created": 1, "llm_requests_used": 1},
    )

    assert store_file.is_file()
    reloaded = LocalJsonRepository(file_path=store_file)
    assert reloaded.get_company_by_slug("midas") is not None
    assert len(reloaded.get_recent_insights(days=7)) == 1
    assert reloaded.pipeline_runs[run["id"]]["status"] == "success"


def test_openrouter_client_skips_404_model_and_preserves_budget() -> None:
    """OpenRouterClient blacklists 404 models for the rest of the run and refunds budget."""
    attempted_models: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        model = body["model"]
        attempted_models.append(model)
        if model == "dead/model:free":
            return httpx.Response(404, json={"error": {"message": "No endpoints found"}})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                _sample_insight_payload(["id-1"]), ensure_ascii=False
                            )
                        }
                    }
                ]
            },
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="dead/model:free,openrouter/free",
        max_llm_requests_per_run=5,
    )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=1,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )
        _, model_1 = client.generate_structured("sys", "u1", BatchAnalysisResponse)
        _, model_2 = client.generate_structured("sys", "u2", BatchAnalysisResponse)

    assert model_1 == "openrouter/free"
    assert model_2 == "openrouter/free"
    assert attempted_models == ["dead/model:free", "openrouter/free", "openrouter/free"]
    assert client.requests_used == 2


def test_run_analysis_partitions_regulatory_and_sector_radar_items() -> None:
    """run_analysis routes company_id=None items into regulatory vs sector radar and stamps sector."""
    repo = InMemoryRepository()
    repo.sync_companies(
        [
            {
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            },
            {
                "slug": "codeway",
                "name": "Codeway",
                "sector": "mobile_apps",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            },
        ]
    )

    now = datetime.now(UTC).isoformat()
    reg_id = str(uuid.uuid4())
    sector_id = str(uuid.uuid4())

    repo.insert_raw_items(
        [
            {
                "id": reg_id,
                "company_id": None,
                "dedup_hash": "hash-reg-partition-1",
                "item_type": "regulatory",
                "source_name": "BDDK",
                "title": "BDDK Yeni Kimlik Doğrulama Tebliği",
                "content": "Uzaktan kimlik tespiti kuralları güncellendi.",
                "url": "https://www.bddk.org.tr/Duyuru/1",
                "published_at": now,
                "metadata": {"page_type": "regulatory"},
            },
            {
                "id": sector_id,
                "company_id": None,
                "dedup_hash": "hash-sector-partition-1",
                "item_type": "news",
                "source_name": "Hacker News",
                "title": "StoreKit 2 paywall subscription conversion lessons",
                "content": "Hard vs soft paywall conversion metrics for iOS apps.",
                "url": "https://example.com/hn-paywall",
                "published_at": now,
                "metadata": {"sector": "mobile_apps", "region": "global"},
            },
        ]
    )

    settings = WorkerSettings(openrouter_api_key="")
    insights_created, llm_used, errors = run_analysis(repo, settings, dry_run=True)

    assert errors == []
    assert llm_used == 0
    assert insights_created == 2
    assert len(repo.insights) == 2

    reg_insight = next(i for i in repo.insights if i["signal_type"] == "regulatory")
    sector_insight = next(i for i in repo.insights if i["signal_type"] != "regulatory")

    assert reg_insight["company_id"] is None
    assert reg_insight["target_metric"] == "Trust/Compliance"
    assert reg_insight["evidence_item_ids"] == [reg_id]

    assert sector_insight["company_id"] is None
    assert sector_insight["evidence_item_ids"] == [sector_id]
    assert len(sector_insight["evidence_snippets"]) == 1
    assert sector_insight["evidence_snippets"][0]["sector"] == "mobile_apps"
    assert sector_insight["evidence_snippets"][0]["region"] == "global"

    assert repo.get_unprocessed_raw_items(company_id=None, only_unassigned=True) == []


def test_is_anomaly_flagged_ignores_clean_store_snapshot_dict() -> None:
    """Normal store anomaly metadata dict with all-False flags must not be treated as an anomaly."""
    from worker.prompts import is_anomaly_flagged

    normal_meta = {
        "anomaly": {
            "version_changed": False,
            "silent_update": False,
            "rating_delta": 0.0,
            "rating_drop_alert": False,
        }
    }
    assert is_anomaly_flagged(normal_meta) is False
    assert is_anomaly_flagged({"anomaly": {"rating_drop_alert": True}}) is True
    assert is_anomaly_flagged({"anomaly": {"silent_update": True}}) is True
    assert is_anomaly_flagged({"anomaly": True}) is True
    assert is_anomaly_flagged({"anomaly": False}) is False
    assert is_anomaly_flagged({}) is False


def test_openrouter_client_stops_immediately_on_daily_quota_exhaustion() -> None:
    """OpenRouterClient raises BudgetExceededError immediately on daily free-tier exhaustion."""
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            429,
            json={"error": {"message": "Rate limit exceeded: free-models-per-day."}},
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="openrouter/free,google/gemma-4-31b-it:free",
        max_llm_requests_per_run=10,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=2,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )
        with pytest.raises(BudgetExceededError):
            client.generate_structured("sys", "usr", BatchAnalysisResponse)

    assert attempts == 1
    assert client.requests_used == 1


def test_fail_stale_running_runs_and_sector_recent_insights() -> None:
    """Stale running runs are failed cleanly and sector digests include regulatory/radar insights."""
    repo = InMemoryRepository()
    repo.sync_companies(
        [
            {
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
            }
        ]
    )

    old_run = repo.create_pipeline_run("scrape_and_analyze")
    repo.pipeline_runs[old_run["id"]]["started_at"] = (
        datetime.now(UTC) - timedelta(hours=3)
    ).isoformat()
    fresh_run = repo.create_pipeline_run("scrape_and_analyze")

    cleaned = repo.fail_stale_running_runs(max_age_minutes=60)
    assert cleaned == 1
    assert repo.pipeline_runs[old_run["id"]]["status"] == "failed"
    assert repo.pipeline_runs[old_run["id"]]["finished_at"] is not None
    assert repo.pipeline_runs[fresh_run["id"]]["status"] == "running"

    repo.insert_insights(
        [
            {
                "company_id": None,
                "title": "BDDK Duyurusu",
                "signal_type": "regulatory",
                "feature_summary": "Yeni KYC düzenlemesi.",
                "target_metric": "Trust/Compliance",
                "sentiment_breakdown": {
                    "dominant_sentiment": "mixed",
                    "sentiment_score": 0.5,
                    "top_complaints": [],
                    "top_praises": [],
                },
                "pm_takeaway": "KYC akışını güncelleyin.",
                "impact_score": 4,
                "evidence_item_ids": [],
                "evidence_snippets": [],
                "model_used": "mock-analyzer",
            },
            {
                "company_id": None,
                "title": "StoreKit 2 Paywall Trendi",
                "signal_type": "monetization",
                "feature_summary": "Abonelik dönüşümlerinde artış.",
                "target_metric": "Monetization",
                "sentiment_breakdown": {
                    "dominant_sentiment": "positive",
                    "sentiment_score": 0.7,
                    "top_complaints": [],
                    "top_praises": [],
                },
                "pm_takeaway": "Paywall deneyi planlayın.",
                "impact_score": 4,
                "evidence_item_ids": [],
                "evidence_snippets": [
                    {
                        "item_id": "1",
                        "item_type": "news",
                        "source_name": "RevenueCat",
                        "title": "Paywall report",
                        "excerpt": "Benchmarks",
                        "url": "https://www.revenuecat.com/blog/",
                        "sector": "mobile_apps",
                        "region": "global",
                        "published_at": datetime.now(UTC).isoformat(),
                    }
                ],
                "model_used": "mock-analyzer",
            },
        ]
    )

    fintech_recent = repo.get_recent_insights(days=7, sector="fintech")
    assert [i["title"] for i in fintech_recent] == ["BDDK Duyurusu"]

    mobile_recent = repo.get_recent_insights(days=7, sector="mobile_apps")
    assert [i["title"] for i in mobile_recent] == ["StoreKit 2 Paywall Trendi"]


def test_pipeline_partial_status_when_fetched_items_deduped_and_minor_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Scraping items that are all already deduped plus 1 non-fatal feed warning yields partial (exit 0)."""
    repo = InMemoryRepository()
    monkeypatch.setattr(
        pipeline_mod,
        "get_repository",
        lambda dry_run=False, settings=None: repo,
    )
    monkeypatch.setattr(
        pipeline_mod,
        "_run_scrapers",
        lambda **_kwargs: (120, 0, {"google_news": 120}, ["sector_rss:FlakyFeed: HTTP 503"]),
    )

    exit_code = pipeline_mod.main(["--dry-run", "--scrape-only"])
    assert exit_code == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["status"] == "partial"
    assert summary["items_fetched"] == 120
    assert summary["items_inserted"] == 0


def test_openrouter_client_enforces_wall_clock_deadline_and_falls_back() -> None:
    """OpenRouterClient aborts keepalive-stalled streams past wall-clock deadline and falls back."""
    attempted_models: list[str] = []
    clock = {"now": 0.0}

    def fake_monotonic() -> float:
        return clock["now"]

    class SlowKeepaliveStream(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"   "
            clock["now"] += 75.0
            yield b"   "

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        model = body["model"]
        attempted_models.append(model)
        if model == "slow/model:free":
            return httpx.Response(200, stream=SlowKeepaliveStream())
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                _sample_insight_payload(["id-1"]), ensure_ascii=False
                            )
                        }
                    }
                ]
            },
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="slow/model:free,google/gemma-4-26b-a4b-it:free",
        max_llm_requests_per_run=5,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=1,
            base_backoff_seconds=0.0,
            request_timeout_seconds=60.0,
            sleep_fn=lambda _: None,
            monotonic_fn=fake_monotonic,
        )
        parsed, model_used = client.generate_structured(
            "sys", "usr", BatchAnalysisResponse
        )

    assert model_used == "google/gemma-4-26b-a4b-it:free"
    assert attempted_models == [
        "slow/model:free",
        "google/gemma-4-26b-a4b-it:free",
    ]
    assert client.requests_used == 2
    assert len(parsed.insights) == 1


def test_openrouter_client_cools_down_rate_limited_model_across_batches() -> None:
    """OpenRouterClient deprioritizes 429'd models for cooldown window across subsequent calls."""
    attempted_models: list[str] = []
    clock = {"now": 0.0}

    def fake_monotonic() -> float:
        return clock["now"]

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        model = body["model"]
        attempted_models.append(model)
        assert body["reasoning"] == {"enabled": False}
        if model == "rate-limited/model:free":
            return httpx.Response(429, json={"error": {"message": "Upstream busy"}})
        return httpx.Response(
            200,
            json={
                "model": model,
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                _sample_insight_payload(["id-1"]), ensure_ascii=False
                            )
                        }
                    }
                ],
            },
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="rate-limited/model:free,healthy/model:free",
        max_llm_requests_per_run=10,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=0,
            base_backoff_seconds=0.0,
            model_cooldown_seconds=180.0,
            sleep_fn=lambda _: None,
            monotonic_fn=fake_monotonic,
        )
        _, model_1 = client.generate_structured("sys", "u1", BatchAnalysisResponse)
        clock["now"] += 15.0
        _, model_2 = client.generate_structured("sys", "u2", BatchAnalysisResponse)

    assert model_1 == "healthy/model:free"
    assert model_2 == "healthy/model:free"
    assert attempted_models == [
        "rate-limited/model:free",
        "healthy/model:free",
        "healthy/model:free",
    ]
    assert client.requests_used == 3


def test_openrouter_client_retries_without_reasoning_when_mandatory() -> None:
    """OpenRouterClient retries once without reasoning.enabled=false on HTTP 400 mandatory reasoning."""
    received_bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        received_bodies.append(body)
        if "reasoning" in body:
            return httpx.Response(
                400,
                json={"error": {"message": "Reasoning is mandatory for this model"}},
            )
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                _sample_insight_payload(["id-1"]), ensure_ascii=False
                            )
                        }
                    }
                ],
            },
        )

    settings = WorkerSettings(
        openrouter_api_key="sk-or-test-key",
        openrouter_models="mandatory-reasoning/model:free",
        max_llm_requests_per_run=5,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = OpenRouterClient(
            settings,
            client=http,
            max_retries_per_model=0,
            base_backoff_seconds=0.0,
            sleep_fn=lambda _: None,
        )
        parsed, model_used = client.generate_structured(
            "sys", "usr", BatchAnalysisResponse
        )

    assert model_used == "mandatory-reasoning/model:free"
    assert len(received_bodies) == 2
    assert received_bodies[0]["reasoning"] == {"enabled": False}
    assert "reasoning" not in received_bodies[1]
    assert client.requests_used == 1
    assert len(parsed.insights) == 1
