from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "MuryaHausa API"
    app_version: str = "0.2.0"
    database_url: str = "postgresql+asyncpg://murya:murya_dev_password@localhost:5432/muryahausa"

    @field_validator("database_url", mode="before")
    @classmethod
    def ensure_asyncpg_driver(cls, value: str) -> str:
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+asyncpg://" + value[len("postgres://") :]
            if value.startswith("postgresql://"):
                return "postgresql+asyncpg://" + value[len("postgresql://") :]
        return value

    jwt_secret_key: str = "dev-only-change-me-in-production-muryahausa"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days for mobile 3G sessions

    storage_backend: Literal["s3", "local"] = "s3"
    local_storage_dir: str = "./local_audio_store"
    public_api_base_url: str = "http://localhost:8000"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_public_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "muryahausa-audio"
    s3_region: str = "us-east-1"
    s3_presign_ttl_seconds: int = 900

    cors_origins: str = "http://localhost:3000"
    auto_seed: bool = False
    consensus_threshold: int = 2
    max_clip_duration_sec: float = 60.0
    min_clip_duration_sec: float = 0.3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
