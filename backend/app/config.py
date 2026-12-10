"""Backend configuration loaded from environment variables and .env."""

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
    """Minimal BaseSettings fallback when pydantic-settings is not installed."""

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
_BASE_PARENTS = Path(__file__).resolve().parents
_REPO_ROOT = _BASE_PARENTS[2] if len(_BASE_PARENTS) > 2 else _BASE_PARENTS[-1]
_ROOT_ENV_PATH = _REPO_ROOT / ".env"


class BackendSettings(_BaseSettings):  # type: ignore[misc, valid-type]
    """Runtime settings for the FastAPI REST API."""

    if _HAS_PYDANTIC_SETTINGS:
        model_config = SettingsConfigDict(
            env_file=(str(_ROOT_ENV_PATH), ".env"),
            env_file_encoding="utf-8",
            extra="ignore",
        )
    else:
        model_config = {"extra": "ignore"}

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    cors_origins: str = "http://localhost:5173"
    cors_origin_regex: str = ""

    @field_validator("supabase_url", mode="after")
    @classmethod
    def _normalize_supabase_url(cls, value: str) -> str:
        """Strip trailing slashes and accidental /rest/v1 suffix from Supabase project URL."""
        cleaned = value.strip().rstrip("/")
        if cleaned.lower().endswith("/rest/v1"):
            cleaned = cleaned[:-8].rstrip("/")
        return cleaned

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def supabase_key(self) -> str:
        """Return preferred Supabase key (service role if set, else anon)."""
        return self.supabase_service_role_key or self.supabase_anon_key

    @property
    def use_supabase(self) -> bool:
        """Return True when non-placeholder Supabase credentials are configured."""
        url = self.supabase_url.strip()
        key = self.supabase_key.strip()
        if not url or not key:
            return False
        lowered_url = url.lower()
        if not lowered_url.startswith(("http://", "https://")):
            return False
        if any(marker in lowered_url for marker in ("your-project-ref", "your_project", "<")):
            return False
        if key.lower().startswith("your-"):
            return False
        return True


@lru_cache(maxsize=1)
def get_settings() -> BackendSettings:
    """Return cached BackendSettings instance."""
    return BackendSettings()
