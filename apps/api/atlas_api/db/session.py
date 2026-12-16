"""Engine and session factories. Imported lazily so the API boots without DATABASE_URL."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from atlas_api.config import get_settings


class DatabaseNotConfiguredError(RuntimeError):
    pass


def normalize_database_url(url: str) -> str:
    """Use the psycopg 3 driver for plain postgres URLs (Supabase hands out `postgresql://...`)."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def make_engine(url: str) -> Engine:
    """No client-side pool: Vercel functions and batch jobs are short-lived, and Supabase's pooler
    already pools server-side. Server-side prepared statements are off, so the same code also works
    through a transaction-mode pooler."""
    url = normalize_database_url(url)
    connect_args: dict[str, Any] = {}
    if url.startswith("postgresql+psycopg://"):
        connect_args["prepare_threshold"] = None
    return create_engine(url, poolclass=NullPool, connect_args=connect_args)


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if not url:
        raise DatabaseNotConfiguredError("DATABASE_URL is not set (see .env.example)")
    return make_engine(url)


def session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    return sessionmaker(bind=engine or get_engine(), expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one read-only unit of work per request."""
    with session_factory()() as session:
        yield session
