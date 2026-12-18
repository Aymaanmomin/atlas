"""API tests run against in-memory SQLite seeded with a few hand-made rows, using the production
SQLAlchemy metadata. External API responses are tested on recorded fixtures in collectors/tests."""

import os
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from atlas_api.db import (
    Base,
    Company,
    DailyPrice,
    SourceDocument,
    Sp500Membership,
    StockSplit,
    TickerHistory,
)
from atlas_api.db.session import get_db, make_engine
from atlas_api.main import app

AT = datetime(2026, 12, 16, 7, tzinfo=UTC)
AS_OF = date(2026, 12, 15)
SRC = "https://example.test/source"


def _bars(
    ticker: str, cik: int, start: date, end: date, price: str, doc_id: int
) -> list[DailyPrice]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            p = Decimal(price)
            out.append(
                DailyPrice(
                    ticker=ticker,
                    trade_date=d,
                    company_cik=cik,
                    open=p,
                    high=p + 1,
                    low=p - 1,
                    close=p,
                    volume=1000,
                    source_document_id=doc_id,
                    source_url=SRC,
                    retrieved_at=AT,
                )
            )
        d += timedelta(days=1)
    return out


def seed(s: Session) -> None:
    common = {"source_url": SRC, "retrieved_at": AT}
    s.add_all(
        [
            Company(
                cik=1652044,
                name="Alphabet Inc.",
                sec_name="Alphabet Inc.",
                sector="Communication Services",
                industry="Interactive Media",
                current_ticker="GOOGL",
                **common,
            ),
            Company(
                cik=1045810,
                name="Nvidia",
                sec_name="NVIDIA CORP",
                sector="Information Technology",
                industry="Semiconductors",
                current_ticker="NVDA",
                **common,
            ),
            Company(
                cik=1067983,
                name="Berkshire Hathaway",
                sec_name="BERKSHIRE HATHAWAY INC",
                sector="Financials",
                industry="Multi-Sector Holdings",
                current_ticker="BRK.B",
                **common,
            ),
            Company(
                cik=1326380,
                name="Meta 100% Fun_Co",
                sec_name=None,
                sector="Energy",
                industry=None,
                current_ticker="NEWT",
                **common,
            ),
            Company(
                cik=999,
                name="Gone Corp",
                sec_name=None,
                sector="Energy",
                industry=None,
                current_ticker="GONE",
                **common,
            ),
        ]
    )
    s.flush()
    for t, cik, cls in [
        ("GOOGL", 1652044, "A"),
        ("GOOG", 1652044, "C"),
        ("NVDA", 1045810, None),
        ("BRK.B", 1067983, "B"),
        ("NEWT", 1326380, None),
    ]:
        s.add(
            TickerHistory(
                company_cik=cik, ticker=t, share_class=cls, valid_from=date(2026, 1, 1), **common
            )
        )
        s.add(Sp500Membership(company_cik=cik, ticker=t, added_date=date(2010, 1, 4), **common))
    # NEWT was renamed from OLDT on 2026-12-01: same issuer, same (no) share class.
    s.add(
        TickerHistory(
            company_cik=1326380,
            ticker="OLDT",
            valid_from=date(2025, 1, 1),
            valid_to=date(2026, 12, 1),
            **common,
        )
    )
    s.add(TickerHistory(company_cik=999, ticker="GONE", valid_from=date(2025, 1, 1), **common))
    s.add(
        Sp500Membership(
            company_cik=999,
            ticker="GONE",
            added_date=date(2010, 1, 4),
            removed_date=date(2026, 6, 1),
            **common,
        )
    )
    doc = SourceDocument(kind="test", url=SRC, sha256="0" * 64, retrieved_at=AT)
    s.add(doc)
    s.flush()
    # NVDA: 2 years of flat $100 raw bars and a 1->10 split on 2026-06-10 (raw $1000 before it).
    s.add_all(_bars("NVDA", 1045810, date(2024, 12, 16), date(2026, 6, 9), "1000", doc.id))
    s.add_all(_bars("NVDA", 1045810, date(2026, 6, 10), AS_OF, "100", doc.id))
    s.add(
        StockSplit(
            ticker="NVDA",
            execution_date=date(2026, 6, 10),
            split_from=Decimal(1),
            split_to=Decimal(10),
            adjustment_type="forward_split",
            **common,
        )
    )
    # GOOGL: raw $400 -> $210 across a 1->2 split on the latest day: a +5% day, not a crash.
    s.add_all(_bars("GOOGL", 1652044, date(2026, 12, 14), date(2026, 12, 14), "400", doc.id))
    s.add_all(_bars("GOOGL", 1652044, AS_OF, AS_OF, "210", doc.id))
    s.add(
        StockSplit(
            ticker="GOOGL",
            execution_date=AS_OF,
            split_from=Decimal(1),
            split_to=Decimal(2),
            adjustment_type="forward_split",
            **common,
        )
    )
    # BRK.B: a single bar, so there is no previous close to compare with.
    s.add_all(_bars("BRK.B", 1067983, AS_OF, AS_OF, "500", doc.id))
    s.add_all(_bars("OLDT", 1326380, date(2026, 11, 2), date(2026, 11, 30), "20", doc.id))
    s.add_all(_bars("NEWT", 1326380, date(2026, 12, 1), AS_OF, "21", doc.id))
    s.commit()


@pytest.fixture(params=["sqlite", "postgres"])
def client(request: pytest.FixtureRequest) -> Iterator[TestClient]:
    if request.param == "postgres":
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("TEST_DATABASE_URL not set")
        engine = make_engine(url)
    else:
        engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    with sessions() as s:
        seed(s)

    def override() -> Iterator[Session]:
        with sessions() as s:
            yield s

    app.dependency_overrides[get_db] = override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
