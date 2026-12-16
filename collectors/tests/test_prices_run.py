"""Prices collector end to end on recorded fixtures: fake clock, mock transport, real schema."""

import logging
from datetime import UTC, date, datetime

import httpx
import pytest
from atlas_api.db import DailyPrice, SourceDocument, StockSplit
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from collectors.prices.__main__ import run_prices
from collectors.sources.massive import massive_client
from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent
from collectors.tests.conftest import FIXTURES, make_docs
from collectors.universe.__main__ import load_universe

GROUPED = (FIXTURES / "massive_grouped_daily_2026-12-15.json").read_bytes()
SPLITS = (FIXTURES / "massive_splits_since_2024-12-14.json").read_bytes()
FORBIDDEN = (FIXTURES / "massive_403_beyond_history.json").read_bytes()
NOW = datetime(2026, 12, 16, 7, 0, tzinfo=UTC)  # 02:00 ET -> newest available day is 12-15
KEY = "secret-key-xyz"


@pytest.fixture
def sessions(
    session: Session,
    constituents: list[Constituent],
    tickers: list[SecTicker],
    wiki_html: str,
    wiki_revid: int,
    sec_bytes: bytes,
) -> sessionmaker[Session]:
    wiki, sec = make_docs(wiki_html, wiki_revid, sec_bytes)
    load_universe(session, wiki, constituents, sec, tickers)
    session.commit()
    return sessionmaker(bind=session.get_bind(), expire_on_commit=False)


class FakeMassive:
    """Serves the recorded day for 2026-12-15, a holiday for 12-14, and 403 before 12-11."""

    def __init__(self) -> None:
        self.days: list[str] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        path = req.url.path
        if path.startswith("/stocks/v1/splits"):
            return httpx.Response(200, content=SPLITS)
        day = path.rsplit("/", 1)[1]
        self.days.append(day)
        if day == "2026-12-15":
            return httpx.Response(200, content=GROUPED)
        if day == "2026-12-14":
            return httpx.Response(200, json={"status": "OK", "resultsCount": 0})
        if day < "2026-12-11":
            return httpx.Response(403, content=FORBIDDEN)
        return httpx.Response(200, content=GROUPED.replace(b"2026-12-15", day.encode()))


def run(sessions: sessionmaker[Session], fake: FakeMassive, **kw) -> int:  # type: ignore[no-untyped-def]
    with massive_client(KEY, transport=httpx.MockTransport(fake), sleep=lambda s: None) as c:
        return run_prices(sessions, c, now=NOW, **kw)


def count(sessions: sessionmaker[Session], model: type) -> int:
    with sessions() as s:
        return int(s.scalar(select(func.count()).select_from(model)) or 0)


def test_backfill_walks_back_to_history_boundary(
    sessions: sessionmaker[Session], caplog: pytest.LogCaptureFixture
) -> None:
    fake = FakeMassive()
    with caplog.at_level(logging.INFO):
        assert run(sessions, fake, backfill=True) == 0
    # 12-15 ok, 12-14 holiday, 12-11 ok, 12-10 -> 403 boundary: stop (nothing older requested).
    assert fake.days == ["2026-12-15", "2026-12-14", "2026-12-11", "2026-12-10"]
    assert count(sessions, DailyPrice) == 2 * 503
    assert count(sessions, StockSplit) == 25  # S&P splits only
    assert "start of available history at 2026-12-10" in caplog.text
    assert KEY not in caplog.text
    with sessions() as s:
        urls = [
            *s.scalars(select(SourceDocument.url)),
            *s.scalars(select(DailyPrice.source_url).distinct()),
        ]
    assert urls and all(KEY not in u for u in urls)


def test_backfill_resumes_and_incremental_is_idempotent(sessions: sessionmaker[Session]) -> None:
    run(sessions, FakeMassive(), backfill=True)
    again = FakeMassive()
    run(sessions, again, backfill=True)
    assert "2026-12-15" not in again.days and "2026-12-11" not in again.days  # resumed

    inc = FakeMassive()
    assert run(sessions, inc, backfill=False) == 0
    # Newest stored is 12-15; 3-day lookback starts Sat 12-12, so Mon 12-14 and Tue 12-15.
    assert inc.days == ["2026-12-14", "2026-12-15"]
    assert count(sessions, DailyPrice) == 2 * 503  # upserts, no duplicates


def test_stored_bar_values(sessions: sessionmaker[Session]) -> None:
    run(sessions, FakeMassive(), backfill=True, max_days=1)
    with sessions() as s:
        bar = s.get(DailyPrice, ("BRK.B", date(2026, 12, 15)))
        assert bar is not None and bar.company_cik == 1067983
        assert bar.low <= bar.open <= bar.high and bar.volume > 0


def test_incremental_needs_a_backfill_first(sessions: sessionmaker[Session]) -> None:
    assert run(sessions, FakeMassive(), backfill=False) == 2


def test_dry_run_writes_nothing(sessions: sessionmaker[Session]) -> None:
    assert run(sessions, FakeMassive(), backfill=True, dry_run=True) == 0
    assert count(sessions, DailyPrice) == 0 and count(sessions, StockSplit) == 0
