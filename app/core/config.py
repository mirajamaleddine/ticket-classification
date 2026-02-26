"""Environment and app configuration."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    model: str = "gpt-4o-mini"
    temperature: float = 0.1
    top_p: float = 1.0
    llm_timeout: float = 30.0
    log_db_path: Optional[str] = None  # None = in-memory or file-based fallback


@lru_cache
def get_settings() -> Settings:
    return Settings()
