import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from atlas_api.db import Base
from atlas_api.db.session import normalize_database_url
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session

from collectors.documents import FetchedDocument
from collectors.sources import sec_tickers, wikipedia_sp500

FIXTURES = Path(__file__).parent / "fixtures"


def _sqlite_engine() -> Engine:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn: Any, _: Any) -> None:
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return engine


@pytest.fixture(params=["sqlite", "postgres"])
def session(request: pytest.FixtureRequest) -> Iterator[Session]:
    """A fresh schema per test. Postgres runs only when TEST_DATABASE_URL is set (CI)."""
    if request.param == "postgres":
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("TEST_DATABASE_URL not set")
        engine = create_engine(normalize_database_url(url))
    else:
        engine = _sqlite_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as s:
        yield s
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="session")
def wiki_html() -> str:
    data = json.loads((FIXTURES / "wikipedia_sp500_parse.json").read_text())
    return str(data["parse"]["text"])


@pytest.fixture(scope="session")
def wiki_revid() -> int:
    return int(json.loads((FIXTURES / "wikipedia_sp500_parse.json").read_text())["parse"]["revid"])


@pytest.fixture(scope="session")
def constituents(wiki_html: str) -> list[wikipedia_sp500.Constituent]:
    return wikipedia_sp500.parse_constituents(wiki_html)


@pytest.fixture(scope="session")
def sec_bytes() -> bytes:
    return (FIXTURES / "sec_company_tickers_sample.json").read_bytes()


@pytest.fixture(scope="session")
def tickers(sec_bytes: bytes) -> list[sec_tickers.SecTicker]:
    return sec_tickers.parse_company_tickers(sec_bytes)


RETRIEVED = datetime(2026, 12, 15, 20, 0, tzinfo=UTC)


def make_docs(
    wiki_html: str, revid: int, sec_bytes: bytes, at: datetime = RETRIEVED
) -> tuple[FetchedDocument, FetchedDocument]:
    wiki = FetchedDocument(
        wikipedia_sp500.KIND, wikipedia_sp500.revision_url(revid), wiki_html.encode(), at
    )
    sec = FetchedDocument(sec_tickers.KIND, sec_tickers.URL, sec_bytes, at)
    return wiki, sec
