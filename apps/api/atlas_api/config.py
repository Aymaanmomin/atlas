"""Runtime settings, read from environment variables (see the root .env.example)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATLAS_", extra="ignore")

    env: str = "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
