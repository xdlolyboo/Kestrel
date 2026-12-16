"""FastAPI application entrypoint for Kestrel Competitive Intelligence API."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .config import get_settings
from .database import BackendRepository
from .models import (
    CompaniesResponse,
    CompanySnapshotsResponse,
    DigestSector,
    DigestsResponse,
    FeedResponse,
    HealthResponse,
    InsightDetailResponse,
    PipelineHealthResponse,
    Region,
    Sector,
    SignalType,
    StatsSummaryResponse,
    TargetMetric,
)

CACHE_CONTROL_HEADER = "public, max-age=60, s-maxage=300, stale-while-revalidate=600"

settings = get_settings()

app = FastAPI(
    title="Kestrel Competitive Intelligence API",
    version="0.1.0",
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex.strip() or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def get_repository() -> BackendRepository:
    """Return cached BackendRepository instance."""
    return BackendRepository(settings=get_settings())


RepoDep = Annotated[BackendRepository, Depends(get_repository)]


def _apply_cache_headers(response: Response) -> None:
    """Set CDN/SWR cache headers on read endpoints."""
    response.headers["Cache-Control"] = CACHE_CONTROL_HEADER


@app.get("/")
def root() -> dict[str, str]:
    """Service discovery root payload."""
    return {
        "service": "kestrel-api",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health", response_model=HealthResponse)
def health(repo: RepoDep) -> HealthResponse:
    """Return API liveness and active storage backend ('mock' or 'supabase')."""
    return repo.get_health()


@app.get("/api/feed", response_model=FeedResponse)
def feed(
    response: Response,
    repo: RepoDep,
    sector: Sector | None = None,
    region: Region | None = None,
    company: str | None = None,
    signal_type: SignalType | None = None,
    target_metric: TargetMetric | None = None,
    min_impact: int | None = Query(default=None, ge=1, le=5),
    include_regulatory: bool = False,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> FeedResponse:
    """Return filtered, paginated competitive intelligence feed."""
    _apply_cache_headers(response)
    return repo.get_feed(
        sector=sector,
        region=region,
        company=company,
        signal_type=signal_type,
        target_metric=target_metric,
        min_impact=min_impact,
        include_regulatory=include_regulatory,
        q=q,
        limit=limit,
        offset=offset,
    )


@app.get("/api/companies", response_model=CompaniesResponse)
def companies(
    response: Response,
    repo: RepoDep,
    sector: Sector | None = None,
    region: Region | None = None,
    enabled_only: bool = False,
) -> CompaniesResponse:
    """Return tracked competitor companies with latest metrics."""
    _apply_cache_headers(response)
    return repo.get_companies(
        sector=sector,
        region=region,
        enabled_only=enabled_only,
    )


@app.get("/api/companies/{slug}/snapshots", response_model=CompanySnapshotsResponse)
def company_snapshots(
    slug: str,
    response: Response,
    repo: RepoDep,
    days: int = Query(default=30, ge=1, le=90),
) -> CompanySnapshotsResponse:
    """Return store snapshot history and recent insights for a specific company."""
    _apply_cache_headers(response)
    data = repo.get_company_snapshots(slug, days=days)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Company '{slug}' not found")
    return data


@app.get("/api/digests", response_model=DigestsResponse)
def digests(
    response: Response,
    repo: RepoDep,
    sector: DigestSector | None = None,
    limit: int = Query(default=10, ge=1, le=100),
) -> DigestsResponse:
    """Return weekly executive digests."""
    _apply_cache_headers(response)
    return repo.get_digests(sector=sector, limit=limit)


@app.get("/api/stats/summary", response_model=StatsSummaryResponse)
def stats_summary(
    response: Response,
    repo: RepoDep,
    days: int = Query(default=7, ge=1, le=90),
    sector: Sector | None = None,
) -> StatsSummaryResponse:
    """Return aggregated KPI stats across recent insights and companies."""
    _apply_cache_headers(response)
    return repo.get_stats_summary(days=days, sector=sector)


@app.get("/api/pipeline/health", response_model=PipelineHealthResponse)
def pipeline_health(
    response: Response,
    repo: RepoDep,
    limit: int = Query(default=10, ge=1, le=100),
    refresh: bool = False,
) -> PipelineHealthResponse:
    """Return recent pipeline run execution telemetry."""
    if refresh:
        response.headers["Cache-Control"] = "no-store"
    else:
        _apply_cache_headers(response)
    return repo.get_pipeline_health(limit=limit, refresh=refresh)


@app.get("/api/insights/{insight_id}", response_model=InsightDetailResponse)
def insight_detail(
    insight_id: str,
    response: Response,
    repo: RepoDep,
) -> InsightDetailResponse:
    """Return full insight details and untruncated source raw items."""
    _apply_cache_headers(response)
    data = repo.get_insight_detail(insight_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Insight '{insight_id}' not found")
    return data
