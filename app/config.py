"""Application settings loaded from environment variables (.env supported)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Earthquake API"
    api_v1_prefix: str = "/api/v1"

    # Database
    database_url: str = "sqlite:///./earthquakes.db"

    # Security / OAuth (JWT)
    secret_key: str = "change-me-in-production-please-use-a-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24h

    # Redis cache
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 300

    # Pagination
    max_page_size: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
