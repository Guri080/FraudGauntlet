"""Vision service settings.

Minimal — just what `main.py` needs to boot. Teammate B can extend this
for OCR_BACKEND, ENABLE_FACE_MATCH, ENABLE_LLM_REASONER etc. when
wiring their endpoints. Relevant env keys are already in
`vision/.env.example`.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "dev"
    log_level: str = "INFO"
    bind_host: str = "0.0.0.0"
    bind_port: int = 9000
    max_upload_mb: int = 8


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
