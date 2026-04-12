"""Application settings loaded from environment / .env."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Values come from environment or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "dev"
    log_level: str = "INFO"

    bind_host: str = "0.0.0.0"
    bind_port: int = 8000

    vision_base_url: str = "http://localhost:9000"
    use_mock_vision: bool = True
    # Vision calls (OCR, face-match) can legitimately take 30–60s on CPU.
    # Holding the frontend connection open that long isn't viable, so
    # /verify/async + polling is the real fix — this timeout just needs
    # to exceed the slowest vision call so the backend itself doesn't
    # give up prematurely.
    vision_timeout_seconds: int = 180

    max_upload_mb: int = 8

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    pii_hash_salt: str = "change-me"

    scoring_weights_path: str = "./app/scoring_weights.json"

    # Verification storage (Supabase / Postgres).
    # Accepts a libpq URL (`postgresql://user:pw@host:5432/db`) or a
    # SQLAlchemy-style `postgresql+asyncpg://...` — the `+asyncpg` suffix is
    # stripped before being passed to asyncpg. Use the Supabase *direct*
    # connection (port 5432) for long-lived Uvicorn workers; use the
    # *pooled* connection (port 6543, pgBouncer transaction mode) for
    # serverless-style deployments.
    database_url: str = ""
    store_verifications: bool = True
    store_media: bool = True
    redact_stored_pii: bool = True
    verification_retention_hours: int = 24
    verification_sweep_interval_seconds: int = 300

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors_origins(cls, v: object) -> object:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the memoized Settings singleton."""
    return Settings()
