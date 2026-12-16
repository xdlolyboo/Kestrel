"""Worker configuration loaded from environment variables and .env."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import dotenv_values
from pydantic import BaseModel, field_validator

try:
    from pydantic_settings import BaseSettings as _PydanticBaseSettings
    from pydantic_settings import SettingsConfigDict

    _HAS_PYDANTIC_SETTINGS = True
except ImportError:  # pragma: no cover
    _HAS_PYDANTIC_SETTINGS = False
    _PydanticBaseSettings = BaseModel  # type: ignore[misc, assignment]
    SettingsConfigDict = dict  # type: ignore[misc, assignment]


class _EnvFallbackBase(BaseModel):
    """Minimal BaseSettings fallback when pydantic-settings is unavailable."""

    def __init__(self, **values: Any) -> None:
        env_values: dict[str, str] = {}
        for env_path in (_ROOT_ENV_PATH, Path(".env")):
            if env_path.is_file():
                for key, val in dotenv_values(env_path).items():
                    if val is not None:
                        env_values[key.lower()] = val
        for key, val in os.environ.items():
            env_values[key.lower()] = val

        merged: dict[str, Any] = {}
        for field_name in type(self).model_fields:
            if field_name in values:
                merged[field_name] = values[field_name]
            elif field_name.lower() in env_values:
                merged[field_name] = env_values[field_name.lower()]
        super().__init__(**merged)


_BaseSettings = _PydanticBaseSettings if _HAS_PYDANTIC_SETTINGS else _EnvFallbackBase
_REPO_ROOT = Path(__file__).resolve().parent.parent
_ROOT_ENV_PATH = _REPO_ROOT / ".env"


class WorkerSettings(_BaseSettings):  # type: ignore[misc, valid-type]
    """Runtime settings for scraping, analysis, and digest generation."""

    if _HAS_PYDANTIC_SETTINGS:
        model_config = SettingsConfigDict(
            env_file=(str(_ROOT_ENV_PATH), ".env"),
            env_file_encoding="utf-8",
            extra="ignore",
        )
    else:
        model_config = {"extra": "ignore"}

    supabase_url: str = ""
    supabase_service_role_key: str = ""

    @field_validator("supabase_url", mode="after")
    @classmethod
    def _normalize_supabase_url(cls, value: str) -> str:
        """Strip trailing slashes and accidental /rest/v1 suffix from Supabase project URL."""
        cleaned = value.strip().rstrip("/")
        if cleaned.lower().endswith("/rest/v1"):
            cleaned = cleaned[:-8].rstrip("/")
        return cleaned
    openrouter_api_key: str = ""
    openrouter_models: str = (
        "nvidia/nemotron-3.5-lightning:free,"
        "z-ai/glm-5.3:free,"
        "google/gemma-4-26b-a4b-it:free,"
        "openrouter/free"
    )
    max_llm_requests_per_run: int = 25
    jina_api_key: str = ""
    slack_webhook_url: str = ""
    discord_webhook_url: str = ""
    review_lookback_days: int = 7
    news_lookback_hours: int = 48
    youtube_lookback_days: int = 14
    rating_drop_threshold: float = -0.15

    @property
    def model_list(self) -> list[str]:
        """Return ordered OpenRouter model identifiers."""
        return [m.strip() for m in self.openrouter_models.split(",") if m.strip()]


@lru_cache(maxsize=1)
def get_settings() -> WorkerSettings:
    """Return cached worker settings instance."""
    return WorkerSettings()
