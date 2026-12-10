"""Pydantic v2 schemas for LLM outputs and structured PM insights."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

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


class SentimentBreakdown(BaseModel):
    """Structured user sentiment summary correlated with a product signal."""

    model_config = ConfigDict(extra="ignore")

    dominant_sentiment: DominantSentiment
    sentiment_score: float = Field(..., ge=0.0, le=1.0)
    top_complaints: list[str] = Field(default_factory=list)
    top_praises: list[str] = Field(default_factory=list)

    @field_validator("top_complaints", "top_praises", mode="before")
    @classmethod
    def _coerce_str_list(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        return [str(value).strip()] if str(value).strip() else []


class InsightLLMOutput(BaseModel):
    """Single synthesized competitive intelligence insight produced by the LLM."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=1)
    signal_type: SignalType
    feature_summary: str = Field(..., min_length=1)
    target_metric: TargetMetric
    sentiment_breakdown: SentimentBreakdown
    pm_takeaway: str = Field(..., min_length=1)
    impact_score: int = Field(..., ge=1, le=5)
    correlated_version: str | None = None
    rating_delta: float | None = None
    evidence_item_ids: list[str] = Field(default_factory=list)

    @field_validator("evidence_item_ids", mode="before")
    @classmethod
    def _coerce_evidence_ids(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, list):
            return [str(v).strip() for v in value if str(v).strip()]
        return [str(value).strip()] if str(value).strip() else []

    @field_validator("correlated_version", mode="before")
    @classmethod
    def _clean_version(cls, value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None


class BatchAnalysisResponse(BaseModel):
    """Top-level response envelope returned by LLM batch analysis."""

    model_config = ConfigDict(extra="ignore")

    insights: list[InsightLLMOutput] = Field(default_factory=list)


class DigestHighlight(BaseModel):
    """Highlighted insight entry within a weekly executive digest."""

    model_config = ConfigDict(extra="ignore")

    company_slug: str = Field(..., min_length=1)
    company_name: str = Field(..., min_length=1)
    headline: str = Field(..., min_length=1)
    impact_score: int = Field(..., ge=1, le=5)
    signal_type: SignalType
    takeaway: str = Field(..., min_length=1)

    @field_validator("company_slug", mode="before")
    @classmethod
    def _default_company_slug(cls, value: object) -> str:
        if value is None or not str(value).strip():
            return "regulatory"
        return str(value).strip()

    @field_validator("company_name", mode="before")
    @classmethod
    def _default_company_name(cls, value: object) -> str:
        if value is None or not str(value).strip():
            return "Regülasyon Radarı"
        return str(value).strip()


class WeeklyDigestLLMOutput(BaseModel):
    """Executive weekly digest synthesized from recent insights."""

    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=1)
    summary_markdown: str = Field(..., min_length=1)
    highlights: list[DigestHighlight] = Field(default_factory=list)


__all__ = [
    "BatchAnalysisResponse",
    "BusinessModel",
    "DigestHighlight",
    "DigestSector",
    "DominantSentiment",
    "InsightLLMOutput",
    "ItemType",
    "Region",
    "RunStatus",
    "RunType",
    "Sector",
    "SentimentBreakdown",
    "SignalType",
    "TargetMetric",
    "WeeklyDigestLLMOutput",
]
