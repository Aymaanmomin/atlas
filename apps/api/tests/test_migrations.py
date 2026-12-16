"""Migrations must apply cleanly and match the SQLAlchemy models exactly.

Runs on SQLite always, and on Postgres when TEST_DATABASE_URL is set (CI provides a service DB).
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect

from atlas_api.db import Base
from atlas_api.db.session import normalize_database_url

API_DIR = Path(__file__).resolve().parent.parent

EXPECTED_TABLES = {
    "companies",
    "ticker_history",
    "sp500_membership",
    "source_documents",
    "events",
    "daily_prices",
    "stock_splits",
}


def _alembic(engine: Engine, *args: str) -> None:
    cfg = Config(str(API_DIR / "alembic.ini"))
    with engine.begin() as conn:
        cfg.attributes["connection"] = conn
        getattr(command, args[0])(cfg, *args[1:])


@pytest.fixture(params=["sqlite", "postgres"])
def engine(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Engine]:
    if request.param == "postgres":
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("TEST_DATABASE_URL not set")
        eng = create_engine(normalize_database_url(url))
    else:
        eng = create_engine(f"sqlite:///{tmp_path / 'migrations.db'}")
    _alembic(eng, "downgrade", "base")
    yield eng
    _alembic(eng, "downgrade", "base")
    eng.dispose()


def test_upgrade_creates_tables_and_matches_models(engine: Engine) -> None:
    _alembic(engine, "upgrade", "head")
    assert set(inspect(engine).get_table_names()) >= EXPECTED_TABLES
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        assert compare_metadata(ctx, Base.metadata) == []


def test_downgrade_removes_everything(engine: Engine) -> None:
    _alembic(engine, "upgrade", "head")
    _alembic(engine, "downgrade", "base")
    assert not EXPECTED_TABLES & set(inspect(engine).get_table_names())
