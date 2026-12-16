"""Runtime settings from environment variables (documented in the root .env.example).

Locally they are loaded from the repo-root `.env`; on Vercel and GitHub Actions they come from the
platform's environment. Nothing here is required for the API to boot: features that need a value
(e.g. the database) fail with a clear error when they are used without it.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATLAS_", env_file=REPO_ROOT_ENV, env_file_encoding="utf-8", extra="ignore"
    )

    env: str = "development"
    database_url: str | None = Field(default=None, validation_alias="DATABASE_URL")
    sec_user_agent: str | None = Field(default=None, validation_alias="SEC_USER_AGENT")
    massive_api_key: str | None = Field(default=None, validation_alias="MASSIVE_API_KEY")


@lru_cache
def get_settings() -> Settings:
    return Settings()
