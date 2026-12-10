"""Integration tests for FastAPI REST endpoints and Vercel ASGI entrypoint."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from api.index import app as vercel_app  # noqa: E402
from backend.app.config import get_settings as backend_get_settings  # noqa: E402
from backend.app.main import CACHE_CONTROL_HEADER, app  # noqa: E402
from backend.app.main import get_repository as backend_get_repository  # noqa: E402


@pytest.fixture(autouse=True)
def _force_mock_mode(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Ensure deterministic mock mode even if Supabase env vars or local_store.json exist."""
    for env_key in (
        "SUPABASE_URL",
        "SUPABASE_ANON_KEY",
        "SUPABASE_SERVICE_ROLE_KEY",
    ):
        monkeypatch.setenv(env_key, "")

    import backend.app.database as backend_db_mod

    missing_store = tmp_path / "absent_local_store.json"
    monkeypatch.setattr(backend_db_mod, "DEFAULT_LOCAL_STORE_PATH", missing_store)

    backend_get_settings.cache_clear()
    backend_get_repository.cache_clear()
    yield
    backend_get_settings.cache_clear()
    backend_get_repository.cache_clear()


def test_health_endpoint_and_vercel_app() -> None:
    """GET /api/health returns 200 with data_source == 'mock' on both backend and api.index apps."""
    for target_app in (app, vercel_app):
        client = TestClient(target_app)
        resp = client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body == {
            "status": "ok",
            "data_source": "mock",
            "version": "0.1.0",
        }


def test_feed_endpoint_unfiltered_and_all_filters() -> None:
    """GET /api/feed supports unfiltered retrieval and every contract filter parameter."""
    client = TestClient(app)

    base_resp = client.get("/api/feed")
    assert base_resp.status_code == 200
    assert base_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    base_data = base_resp.json()
    assert base_data["data_source"] == "mock"
    assert base_data["total"] == 18
    assert len(base_data["items"]) == 18
    assert base_data["limit"] == 20
    assert base_data["offset"] == 0

    # sector
    fintech_resp = client.get("/api/feed", params={"sector": "fintech"})
    assert fintech_resp.status_code == 200
    fintech_items = fintech_resp.json()["items"]
    assert len(fintech_items) >= 1
    assert all(item["sector"] == "fintech" for item in fintech_items)

    gaming_resp = client.get("/api/feed", params={"sector": "gaming"})
    assert gaming_resp.status_code == 200
    gaming_items = gaming_resp.json()["items"]
    assert len(gaming_items) >= 1
    assert all(item["sector"] == "gaming" for item in gaming_items)

    mobile_resp = client.get("/api/feed", params={"sector": "mobile_apps"})
    assert mobile_resp.status_code == 200
    mobile_items = mobile_resp.json()["items"]
    assert len(mobile_items) >= 1
    assert all(item["sector"] == "mobile_apps" for item in mobile_items)

    # region
    tr_resp = client.get("/api/feed", params={"region": "tr"})
    assert tr_resp.status_code == 200
    tr_items = tr_resp.json()["items"]
    assert len(tr_items) >= 1
    assert all(item["region"] == "tr" for item in tr_items)

    # company
    midas_resp = client.get("/api/feed", params={"company": "midas"})
    assert midas_resp.status_code == 200
    midas_items = midas_resp.json()["items"]
    assert len(midas_items) >= 1
    assert all(item["company_slug"] == "midas" for item in midas_items)

    # signal_type
    sig_resp = client.get("/api/feed", params={"signal_type": "feature_launch"})
    assert sig_resp.status_code == 200
    sig_items = sig_resp.json()["items"]
    assert len(sig_items) >= 1
    assert all(item["signal_type"] == "feature_launch" for item in sig_items)

    # target_metric
    metric_resp = client.get("/api/feed", params={"target_metric": "Monetization"})
    assert metric_resp.status_code == 200
    metric_items = metric_resp.json()["items"]
    assert len(metric_items) >= 1
    assert all(item["target_metric"] == "Monetization" for item in metric_items)

    # min_impact
    impact_resp = client.get("/api/feed", params={"min_impact": 5})
    assert impact_resp.status_code == 200
    impact_items = impact_resp.json()["items"]
    assert len(impact_items) >= 1
    assert all(item["impact_score"] >= 5 for item in impact_items)

    # q (case-insensitive substring match)
    q_resp = client.get("/api/feed", params={"q": "temettü"})
    assert q_resp.status_code == 200
    q_items = q_resp.json()["items"]
    assert len(q_items) >= 1
    assert all(
        "temettü"
        in " ".join(
            [
                it["title"],
                it["feature_summary"],
                it["pm_takeaway"],
                it["company_name"],
            ]
        ).lower()
        for it in q_items
    )

    # limit + offset pagination
    page_resp = client.get("/api/feed", params={"limit": 2, "offset": 2})
    assert page_resp.status_code == 200
    page_data = page_resp.json()
    assert page_data["total"] == 18
    assert page_data["limit"] == 2
    assert page_data["offset"] == 2
    assert len(page_data["items"]) == 2
    assert [it["id"] for it in page_data["items"]] == [
        it["id"] for it in base_data["items"][2:4]
    ]


def test_companies_endpoint_and_enabled_only_filter() -> None:
    """GET /api/companies returns all companies and filters by enabled_only=true."""
    client = TestClient(app)

    all_resp = client.get("/api/companies")
    assert all_resp.status_code == 200
    assert all_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    all_data = all_resp.json()
    assert all_data["data_source"] == "mock"
    assert all_data["total"] == 47
    assert len(all_data["items"]) == 47

    enabled_resp = client.get("/api/companies", params={"enabled_only": "true"})
    assert enabled_resp.status_code == 200
    assert enabled_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    enabled_data = enabled_resp.json()
    assert enabled_data["total"] == 19
    assert len(enabled_data["items"]) == 19
    assert all(c["enabled"] is True for c in enabled_data["items"])

    mobile_companies_resp = client.get("/api/companies", params={"sector": "mobile_apps"})
    assert mobile_companies_resp.status_code == 200
    mobile_companies = mobile_companies_resp.json()["items"]
    assert len(mobile_companies) == 13
    assert {c["slug"] for c in mobile_companies if c["enabled"]} == {
        "codeway",
        "hubx",
        "mad-duck",
        "bending-spoons",
        "duolingo",
        "openai",
    }


def test_company_snapshots_endpoint_found_and_not_found() -> None:
    """GET /api/companies/{slug}/snapshots returns snapshots + insights or 404."""
    client = TestClient(app)

    ok_resp = client.get("/api/companies/midas/snapshots")
    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    ok_data = ok_resp.json()
    assert ok_data["data_source"] == "mock"
    assert ok_data["company"]["slug"] == "midas"
    assert len(ok_data["snapshots"]) >= 1
    assert len(ok_data["recent_insights"]) >= 1

    not_found_resp = client.get("/api/companies/nonexistent/snapshots")
    assert not_found_resp.status_code == 404


def test_digests_endpoint_and_sector_filter() -> None:
    """GET /api/digests returns digests and supports sector=fintech filter."""
    client = TestClient(app)

    all_resp = client.get("/api/digests")
    assert all_resp.status_code == 200
    assert all_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    all_data = all_resp.json()
    assert all_data["data_source"] == "mock"
    assert all_data["total"] == 3
    assert len(all_data["items"]) == 3

    fintech_resp = client.get("/api/digests", params={"sector": "fintech"})
    assert fintech_resp.status_code == 200
    assert fintech_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    fintech_data = fintech_resp.json()
    assert fintech_data["total"] >= 1
    assert all(d["sector"] == "fintech" for d in fintech_data["items"])

    mobile_digest_resp = client.get("/api/digests", params={"sector": "mobile_apps"})
    assert mobile_digest_resp.status_code == 200
    mobile_digest_data = mobile_digest_resp.json()
    assert mobile_digest_data["total"] >= 1
    assert all(d["sector"] == "mobile_apps" for d in mobile_digest_data["items"])


def test_stats_summary_and_pipeline_health_and_vercel_routes() -> None:
    """GET /api/stats/summary and /api/pipeline/health return valid payloads with Cache-Control."""
    for target_app in (app, vercel_app):
        client = TestClient(target_app)

        stats_resp = client.get("/api/stats/summary")
        assert stats_resp.status_code == 200
        assert stats_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
        stats = stats_resp.json()
        assert stats["data_source"] == "mock"
        assert stats["total_insights"] > 0
        assert stats["tracked_companies"] == 47
        assert stats["enabled_companies"] == 19
        assert len(stats["by_signal_type"]) >= 1
        assert len(stats["by_target_metric"]) >= 1
        assert len(stats["top_companies"]) >= 1

        health_resp = client.get("/api/pipeline/health")
        assert health_resp.status_code == 200
        assert health_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
        pipeline = health_resp.json()
        assert pipeline["data_source"] == "mock"
        assert len(pipeline["runs"]) >= 1


def test_backend_repository_reads_local_json_store(tmp_path: Path) -> None:
    """BackendRepository returns data_source == 'local' when local_store.json is populated."""
    import json

    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository

    local_file = tmp_path / "local_store.json"
    local_file.write_text(
        json.dumps(
            {
                "companies": [
                    {
                        "id": "comp-1",
                        "slug": "midas",
                        "name": "Midas",
                        "sector": "fintech",
                        "region": "tr",
                        "business_model": "b2c",
                        "enabled": True,
                        "config": {"apps": []},
                    }
                ],
                "insights": [
                    {
                        "id": "ins-1",
                        "company_id": "comp-1",
                        "title": "Lokal AI Sentezi Test Kartı",
                        "signal_type": "feature_launch",
                        "feature_summary": "Yeni özellik yayında.",
                        "target_metric": "Retention",
                        "sentiment_breakdown": {
                            "dominant_sentiment": "positive",
                            "sentiment_score": 0.9,
                            "top_complaints": [],
                            "top_praises": ["Sorunsuz"],
                        },
                        "pm_takeaway": "Rakip hamlesi takip edilmeli.",
                        "impact_score": 5,
                        "evidence_item_ids": [],
                        "evidence_snippets": [],
                        "model_used": "google/gemini-2.5-flash:free",
                        "created_at": "2026-12-03T12:00:00Z",
                    }
                ],
                "store_snapshots": [],
                "weekly_digests": [],
                "pipeline_runs": [],
            }
        ),
        encoding="utf-8",
    )

    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key=""),
        local_store_path=local_file,
    )
    assert repo.data_source == "local"
    feed = repo.get_feed()
    assert feed.data_source == "local"
    assert feed.total == 1
    assert feed.items[0].title == "Lokal AI Sentezi Test Kartı"
    assert feed.items[0].model_used == "google/gemini-2.5-flash:free"


def test_placeholder_supabase_url_falls_back_to_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Placeholder SUPABASE_URL like your-project-ref must fall back safely instead of 500."""
    monkeypatch.setenv("SUPABASE_URL", "https://your-project-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "sb_secret_real_looking_key")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sb_secret_real_looking_key")

    backend_get_settings.cache_clear()
    backend_get_repository.cache_clear()

    settings = backend_get_settings()
    assert settings.use_supabase is False

    client = TestClient(app)
    resp = client.get("/api/feed")
    assert resp.status_code == 200
    assert resp.json()["data_source"] == "mock"


def test_sector_isolated_feed_and_stats_summary() -> None:
    """GET /api/feed?sector=fintech&include_regulatory=true and /api/stats/summary?sector=... isolate verticals."""
    client = TestClient(app)

    fintech_reg_resp = client.get(
        "/api/feed",
        params={"sector": "fintech", "include_regulatory": "true"},
    )
    assert fintech_reg_resp.status_code == 200
    fintech_reg_items = fintech_reg_resp.json()["items"]
    assert any(it["signal_type"] == "regulatory" for it in fintech_reg_items)
    assert all(
        it["sector"] == "fintech" or it["signal_type"] == "regulatory"
        for it in fintech_reg_items
    )

    fintech_tr_reg_resp = client.get(
        "/api/feed",
        params={"sector": "fintech", "region": "tr", "include_regulatory": "true"},
    )
    assert fintech_tr_reg_resp.status_code == 200
    fintech_tr_reg_items = fintech_tr_reg_resp.json()["items"]
    assert any(it["signal_type"] == "regulatory" for it in fintech_tr_reg_items)
    assert all(it["region"] == "tr" for it in fintech_tr_reg_items)

    fintech_global_resp = client.get(
        "/api/feed",
        params={"sector": "fintech", "region": "global"},
    )
    assert fintech_global_resp.status_code == 200
    fintech_global_items = fintech_global_resp.json()["items"]
    assert {it["company_slug"] for it in fintech_global_items} >= {"revolut", "stripe"}
    assert all(it["sector"] == "fintech" and it["region"] == "global" for it in fintech_global_items)

    fintech_global_reg_resp = client.get(
        "/api/feed",
        params={"sector": "fintech", "region": "global", "include_regulatory": "true"},
    )
    assert fintech_global_reg_resp.status_code == 200
    fintech_global_reg_items = fintech_global_reg_resp.json()["items"]
    assert all(it["sector"] == "fintech" and it["region"] == "global" for it in fintech_global_reg_items)
    assert not any(it["signal_type"] == "regulatory" for it in fintech_global_reg_items)

    fintech_stats = client.get("/api/stats/summary", params={"sector": "fintech"})
    gaming_stats = client.get("/api/stats/summary", params={"sector": "gaming"})
    mobile_stats = client.get("/api/stats/summary", params={"sector": "mobile_apps"})
    assert fintech_stats.status_code == 200
    assert gaming_stats.status_code == 200
    assert mobile_stats.status_code == 200
    f_data = fintech_stats.json()
    g_data = gaming_stats.json()
    m_data = mobile_stats.json()
    assert f_data["tracked_companies"] + g_data["tracked_companies"] + m_data["tracked_companies"] == 47
    assert f_data["total_insights"] >= 1
    assert g_data["total_insights"] >= 1
    assert m_data["total_insights"] >= 1


def test_supabase_url_strips_rest_v1_suffix() -> None:
    """BackendSettings normalizes accidental /rest/v1/ suffix and trailing slashes."""
    from backend.app.config import BackendSettings

    settings = BackendSettings(
        supabase_url="https://abc.supabase.co/rest/v1/",
        supabase_anon_key="key",
    )
    assert settings.supabase_url == "https://abc.supabase.co"


class _FakeExecuteResult:
    def __init__(self, data: list[dict[str, object]]) -> None:
        self.data = data


class _FakeTableQuery:
    def __init__(self, client: _FakeSupabaseClient, table_name: str) -> None:
        self._client = client
        self._table_name = table_name
        self._limit: int | None = None
        self._filters: dict[str, object] = {}

    def select(self, *_args: object, **_kwargs: object) -> _FakeTableQuery:
        return self

    def order(self, *_args: object, **_kwargs: object) -> _FakeTableQuery:
        return self

    def eq(self, column: str, value: object) -> _FakeTableQuery:
        self._filters[column] = value
        return self

    def gte(self, *_args: object, **_kwargs: object) -> _FakeTableQuery:
        return self

    def limit(self, value: int) -> _FakeTableQuery:
        self._limit = value
        return self

    def execute(self) -> _FakeExecuteResult:
        return self._client._execute(self._table_name, self._filters, self._limit)


class _FakeSupabaseClient:
    def __init__(self, dataset: dict[str, list[dict[str, object]]]) -> None:
        import threading

        self._dataset = dataset
        self._lock = threading.Lock()
        self.execute_counts: dict[str, int] = {}
        self.delay_seconds: float = 0.0
        self.fail_tables: set[str] = set()

    def table(self, name: str) -> _FakeTableQuery:
        return _FakeTableQuery(self, name)

    def _execute(
        self,
        table_name: str,
        filters: dict[str, object],
        limit: int | None,
    ) -> _FakeExecuteResult:
        import time

        if self.delay_seconds > 0:
            time.sleep(self.delay_seconds)
        with self._lock:
            self.execute_counts[table_name] = self.execute_counts.get(table_name, 0) + 1
            should_fail = table_name in self.fail_tables
        if should_fail:
            raise RuntimeError(f"Simulated failure on {table_name}")
        rows = list(self._dataset.get(table_name) or [])
        for col, val in filters.items():
            rows = [r for r in rows if r.get(col) == val]
        if limit is not None:
            rows = rows[:limit]
        return _FakeExecuteResult(rows)


def test_backend_repository_caches_supabase_queries_and_invalidates() -> None:
    """BackendRepository caches Supabase tables across endpoints and clears on invalidate_cache."""
    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository
    from backend.app.mock_data import get_mock_dataset

    fake_client = _FakeSupabaseClient(get_mock_dataset())
    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key="")
    )
    repo._client = fake_client

    feed_resp = repo.get_feed()
    assert feed_resp.data_source == "supabase"
    assert feed_resp.total == 18
    assert fake_client.execute_counts == {"companies": 1, "insights": 1}

    stats_resp = repo.get_stats_summary()
    assert stats_resp.data_source == "supabase"
    assert stats_resp.tracked_companies == 47
    assert fake_client.execute_counts == {"companies": 1, "insights": 1}

    repo.invalidate_cache()
    repo.get_feed()
    assert fake_client.execute_counts == {"companies": 2, "insights": 2}


def test_backend_repository_singleflight_coalescing_and_error_handling() -> None:
    """Concurrent uncached requests coalesce into one query and errors do not poison cache."""
    from concurrent.futures import ThreadPoolExecutor

    from fastapi import HTTPException

    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository
    from backend.app.mock_data import get_mock_dataset

    fake_client = _FakeSupabaseClient(get_mock_dataset())
    fake_client.delay_seconds = 0.05
    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key="")
    )
    repo._client = fake_client

    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda _: repo.get_feed(), range(5)))

    assert all(res.total == 18 for res in results)
    assert fake_client.execute_counts == {"companies": 1, "insights": 1}

    # Simulate leader failure: waiters receive 503 and cache remains unpoisoned.
    repo.invalidate_cache()
    fake_client.fail_tables.add("insights")

    def _call_expect_503(_: int) -> int:
        try:
            repo.get_feed()
        except HTTPException as exc:
            return exc.status_code
        return 200

    with ThreadPoolExecutor(max_workers=3) as pool:
        statuses = list(pool.map(_call_expect_503, range(3)))

    assert statuses == [503, 503, 503]
    assert fake_client.execute_counts["insights"] == 2

    fake_client.fail_tables.clear()
    recovered = repo.get_feed()
    assert recovered.total == 18
    assert fake_client.execute_counts["insights"] == 3


def test_pipeline_health_refresh_query_bypasses_cache() -> None:
    """GET /api/pipeline/health?refresh=true bypasses the pipeline_runs cache."""
    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository
    from backend.app.mock_data import get_mock_dataset

    fake_client = _FakeSupabaseClient(get_mock_dataset())
    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key="")
    )
    repo._client = fake_client

    app.dependency_overrides[backend_get_repository] = lambda: repo
    try:
        client = TestClient(app)
        r1 = client.get("/api/pipeline/health")
        assert r1.status_code == 200
        assert fake_client.execute_counts["pipeline_runs"] == 1

        r2 = client.get("/api/pipeline/health")
        assert r2.status_code == 200
        assert fake_client.execute_counts["pipeline_runs"] == 1

        r3 = client.get("/api/pipeline/health", params={"refresh": "true"})
        assert r3.status_code == 200
        assert fake_client.execute_counts["pipeline_runs"] == 2
    finally:
        app.dependency_overrides.pop(backend_get_repository, None)


def test_local_store_caches_parsed_json_until_modified_or_invalidated(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """_read_local_store caches parsed JSON by (mtime_ns, size) until modified or invalidated."""
    import json

    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository

    local_file = tmp_path / "local_store.json"
    payload = {
        "companies": [
            {
                "id": "comp-1",
                "slug": "midas",
                "name": "Midas",
                "sector": "fintech",
                "region": "tr",
                "business_model": "b2c",
                "enabled": True,
                "config": {"apps": []},
            }
        ],
        "insights": [],
        "store_snapshots": [],
        "weekly_digests": [],
        "pipeline_runs": [],
    }
    local_file.write_text(json.dumps(payload), encoding="utf-8")

    read_calls = 0
    real_loads = json.loads

    def _counting_loads(raw: str) -> object:
        nonlocal read_calls
        read_calls += 1
        return real_loads(raw)

    monkeypatch.setattr(json, "loads", _counting_loads)

    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key=""),
        local_store_path=local_file,
    )
    assert repo.get_companies().total == 1
    assert repo.get_companies().total == 1
    assert read_calls == 1

    repo.invalidate_cache()
    assert repo.get_companies().total == 1
    assert read_calls == 2

    payload["companies"][0]["name"] = "Midas Updated"
    local_file.write_text(json.dumps(payload), encoding="utf-8")
    companies_after_edit = repo.get_companies()
    assert companies_after_edit.items[0].name == "Midas Updated"
    assert read_calls == 3


def test_gzip_middleware_compresses_feed_response() -> None:
    """GZipMiddleware compresses /api/feed responses larger than minimum_size=500."""
    client = TestClient(app)
    resp = client.get("/api/feed", headers={"Accept-Encoding": "gzip"})
    assert resp.status_code == 200
    assert resp.headers.get("Content-Encoding") == "gzip"
    assert resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    assert resp.json()["total"] == 18


def test_sector_radar_unassigned_insight_routes_by_snippet_sector(tmp_path: Path) -> None:
    """Unassigned non-regulatory insights infer sector/region from evidence_snippets and get radar titles."""
    import json

    from backend.app.config import BackendSettings
    from backend.app.database import BackendRepository

    local_file = tmp_path / "local_store.json"
    local_file.write_text(
        json.dumps(
            {
                "companies": [
                    {
                        "id": "comp-codeway",
                        "slug": "codeway",
                        "name": "Codeway",
                        "sector": "mobile_apps",
                        "region": "global",
                        "business_model": "b2c",
                        "enabled": True,
                        "config": {"apps": []},
                    }
                ],
                "insights": [
                    {
                        "id": "ins-radar-1",
                        "company_id": None,
                        "title": "App Store Abonelik Fiyatlandırma Değişikliği",
                        "signal_type": "market_move",
                        "feature_summary": "Mobil abonelik ekosisteminde yeni paywall testi trendi.",
                        "target_metric": "Monetization",
                        "sentiment_breakdown": {
                            "dominant_sentiment": "mixed",
                            "sentiment_score": 0.55,
                            "top_complaints": [],
                            "top_praises": [],
                        },
                        "pm_takeaway": "Paywall denemeleri abonelik dönüşümünü etkileyebilir.",
                        "impact_score": 4,
                        "evidence_item_ids": ["1"],
                        "evidence_snippets": [
                            {
                                "item_id": "1",
                                "item_type": "news",
                                "source_name": "RevenueCat Blog",
                                "title": "State of Subscription Apps",
                                "excerpt": "Subscription benchmarks and paywall experiments across mobile apps.",
                                "url": "https://www.revenuecat.com/blog/",
                                "sector": "mobile_apps",
                                "region": "global",
                                "published_at": "2026-12-04T08:00:00Z",
                            }
                        ],
                        "model_used": "google/gemini-2.5-flash:free",
                        "created_at": "2026-12-04T09:00:00Z",
                    }
                ],
                "store_snapshots": [],
                "weekly_digests": [],
                "pipeline_runs": [],
            }
        ),
        encoding="utf-8",
    )

    repo = BackendRepository(
        settings=BackendSettings(supabase_url="", supabase_anon_key="", supabase_service_role_key=""),
        local_store_path=local_file,
    )

    mobile_feed = repo.get_feed(sector="mobile_apps")
    assert mobile_feed.total == 1
    assert mobile_feed.items[0].company_name == "Mobil Uygulama & Platform Radarı"
    assert mobile_feed.items[0].sector == "mobile_apps"
    assert mobile_feed.items[0].region == "global"

    assert repo.get_feed(sector="gaming").total == 0
    assert repo.get_feed(sector="fintech", include_regulatory=True).total == 0


def test_insight_detail_endpoint_found_and_not_found() -> None:
    """GET /api/insights/{id} returns full insight + evidence raw items or 404."""
    client = TestClient(app)

    feed_resp = client.get("/api/feed", params={"limit": 1})
    assert feed_resp.status_code == 200
    first_insight = feed_resp.json()["items"][0]

    ok_resp = client.get(f"/api/insights/{first_insight['id']}")
    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("Cache-Control") == CACHE_CONTROL_HEADER
    detail = ok_resp.json()
    assert detail["data_source"] == "mock"
    assert detail["insight"]["id"] == first_insight["id"]
    assert len(detail["raw_items"]) >= 1
    assert any(item["url"].startswith("http") for item in detail["raw_items"])

    not_found_resp = client.get("/api/insights/nonexistent-insight-id")
    assert not_found_resp.status_code == 404

    global_feed_resp = client.get("/api/feed", params={"company": "revolut"})
    assert global_feed_resp.status_code == 200
    global_items = global_feed_resp.json()["items"]
    assert len(global_items) >= 1
    global_insight = global_items[0]
    global_detail_resp = client.get(f"/api/insights/{global_insight['id']}")
    assert global_detail_resp.status_code == 200
    global_detail = global_detail_resp.json()
    assert global_detail["insight"]["company_slug"] == "revolut"
    assert global_detail["insight"]["region"] == "global"
    assert len(global_detail["raw_items"]) >= 1
    assert any(item["url"].startswith("http") for item in global_detail["raw_items"])
