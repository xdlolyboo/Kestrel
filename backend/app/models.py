"""Pydantic v2 response schemas matching docs/contracts.md."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

Sector = Literal["fintech", "gaming", "mobile_apps"]
Region = Literal["tr", "global"]
BusinessModel = Literal["b2c", "b2b", "hybrid"]
ItemType = Literal[
    "news",
    "release_note",
    "store_review",
    "blog_post",
    "page_diff",
    "youtube_video",
    "regulatory",
]
StoreType = Literal["play_store", "app_store"]
SignalType = Literal[
    "feature_launch",
    "ux_friction",
    "monetization",
    "pricing_change",
    "regulatory",
    "liveops",
    "market_move",
]
TargetMetric = Literal[
    "Acquisition",
    "Activation",
    "Retention",
    "Monetization",
    "Engagement",
    "Trust/Compliance",
]
DominantSentiment = Literal["positive", "mixed", "negative"]
DigestSector = Literal["all", "fintech", "gaming", "mobile_apps"]
RunType = Literal["scrape_and_analyze", "weekly_digest", "validate"]
RunStatus = Literal["running", "success", "partial", "failed"]
DataSource = Literal["mock", "local", "supabase"]


class HealthResponse(BaseModel):
    """Response schema for GET /api/health."""

    status: str = "ok"
    data_source: DataSource
    version: str = "0.1.0"


class AppInfo(BaseModel):
    """Tracked mobile application metadata."""

    name: str
    play_store_id: str | None = None
    app_store_id: str | None = None
    country: str = "tr"
    lang: str = "tr"


class CompanyOut(BaseModel):
    """Company summary item returned by /api/companies and /api/companies/{slug}/snapshots."""

    id: str
    slug: str
    name: str
    sector: Sector
    region: Region
    business_model: BusinessModel
    enabled: bool
    apps: list[AppInfo] = Field(default_factory=list)
    latest_version: str | None = None
    latest_rating: float | None = None
    latest_chart_rank: int | None = None
    insight_count: int = 0


class CompaniesResponse(BaseModel):
    """Response schema for GET /api/companies."""

    items: list[CompanyOut]
    total: int
    data_source: DataSource


class EvidenceSnippetOut(BaseModel):
    """Supporting evidence snippet attached to an InsightOut."""

    item_id: str
    item_type: ItemType
    source_name: str
    title: str
    excerpt: str
    url: str = ""
    rating: int | float | None = None
    published_at: datetime


class SentimentBreakdownOut(BaseModel):
    """Aggregated sentiment breakdown for an insight."""

    dominant_sentiment: DominantSentiment
    sentiment_score: float
    top_complaints: list[str] = Field(default_factory=list)
    top_praises: list[str] = Field(default_factory=list)


class InsightOut(BaseModel):
    """Synthesized competitive intelligence insight."""

    id: str
    company_id: str | None = None
    company_slug: str | None = None
    company_name: str
    sector: Sector | None = None
    region: Region | None = None
    business_model: BusinessModel | None = None
    title: str
    signal_type: SignalType
    feature_summary: str
    target_metric: TargetMetric
    sentiment_breakdown: SentimentBreakdownOut
    pm_takeaway: str
    impact_score: int = Field(..., ge=1, le=5)
    correlated_version: str | None = None
    rating_delta: float | None = None
    evidence_item_ids: list[str] = Field(default_factory=list)
    evidence_snippets: list[EvidenceSnippetOut] = Field(default_factory=list)
    model_used: str
    created_at: datetime


class FeedResponse(BaseModel):
    """Response schema for GET /api/feed."""

    items: list[InsightOut]
    total: int
    limit: int
    offset: int
    data_source: DataSource


class StoreSnapshotOut(BaseModel):
    """Store rating, version, and chart rank snapshot."""

    id: str
    company_id: str
    app_identifier: str
    app_name: str
    store: StoreType
    country: str
    version: str = ""
    release_notes: str = ""
    avg_rating: float | None = None
    rating_count: int | None = None
    chart_name: str | None = None
    chart_rank: int | None = None
    captured_at: datetime


class CompanySnapshotsResponse(BaseModel):
    """Response schema for GET /api/companies/{slug}/snapshots."""

    company: CompanyOut
    snapshots: list[StoreSnapshotOut]
    recent_insights: list[InsightOut]
    data_source: DataSource


class DigestHighlightOut(BaseModel):
    """Highlight entry inside a weekly digest."""

    company_slug: str | None = None
    company_name: str
    headline: str
    impact_score: int = Field(..., ge=1, le=5)
    signal_type: SignalType
    takeaway: str


class WeeklyDigestOut(BaseModel):
    """Weekly executive digest record."""

    id: str
    week_start: date
    week_end: date
    sector: DigestSector
    title: str
    summary_markdown: str
    highlights: list[DigestHighlightOut] = Field(default_factory=list)
    insight_ids: list[str] = Field(default_factory=list)
    webhook_sent_at: datetime | None = None
    created_at: datetime


class DigestsResponse(BaseModel):
    """Response schema for GET /api/digests."""

    items: list[WeeklyDigestOut]
    total: int
    data_source: DataSource


class TopCompanyCount(BaseModel):
    """Company insight count for summary stats."""

    slug: str
    name: str
    count: int


class StatsSummaryResponse(BaseModel):
    """Response schema for GET /api/stats/summary."""

    total_insights: int
    high_impact_count: int
    anomaly_count: int
    tracked_companies: int
    enabled_companies: int
    by_signal_type: dict[str, int]
    by_target_metric: dict[str, int]
    top_companies: list[TopCompanyCount]
    data_source: DataSource


class PipelineRunOut(BaseModel):
    """Pipeline execution telemetry log."""

    id: str
    run_type: RunType
    status: RunStatus
    started_at: datetime
    finished_at: datetime | None = None
    items_fetched: int = 0
    items_inserted: int = 0
    insights_created: int = 0
    llm_requests_used: int = 0
    source_stats: dict[str, Any] = Field(default_factory=dict)
    errors: list[Any] = Field(default_factory=list)


class PipelineHealthResponse(BaseModel):
    """Response schema for GET /api/pipeline/health."""

    runs: list[PipelineRunOut]
    data_source: DataSource


class RawEvidenceOut(BaseModel):
    """Full untruncated source raw item backing an insight."""

    id: str
    item_type: ItemType
    source_name: str
    title: str
    content: str
    url: str = ""
    published_at: datetime
    rating: int | float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class InsightDetailResponse(BaseModel):
    """Response schema for GET /api/insights/{insight_id}."""

    insight: InsightOut
    raw_items: list[RawEvidenceOut] = Field(default_factory=list)
    data_source: DataSource
