"""Loader across successive snapshots: idempotency, removals, renames, recycled tickers."""

from datetime import UTC, date, datetime

from atlas_api.db import Company, Sp500Membership, TickerHistory
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent
from collectors.universe.load import LoadStats, Provenance, apply
from collectors.universe.resolve import resolve

D1, D2 = date(2026, 12, 1), date(2026, 12, 15)


def prov(as_of: date) -> Provenance:
    return Provenance(
        as_of=as_of,
        retrieved_at=datetime(as_of.year, as_of.month, as_of.day, 22, tzinfo=UTC),
        constituents_url=f"https://wiki/rev-{as_of}",
        tickers_url="https://sec/company_tickers.json",
    )


def con(symbol: str, cik: int, security: str | None = None) -> Constituent:
    return Constituent(symbol, security or f"{symbol} Corp", "Energy", "Oil", date(2010, 5, 3), cik)


def snapshot(
    session: Session, as_of: date, rows: list[tuple[str, int]], names: dict[str, str] | None = None
) -> LoadStats:
    names = names or {}
    consts = [con(t, cik, names.get(t)) for t, cik in rows]
    secs = [SecTicker(cik, t.replace(".", "-"), f"{t} CORP") for t, cik in rows]
    stats = apply(session, resolve(consts, secs), prov(as_of))
    session.commit()
    return stats


def open_members(session: Session) -> dict[str, int]:
    rows = session.scalars(select(Sp500Membership).where(Sp500Membership.removed_date.is_(None)))
    return {m.ticker: m.company_cik for m in rows}


def open_tickers(session: Session) -> dict[str, int]:
    rows = session.scalars(select(TickerHistory).where(TickerHistory.valid_to.is_(None)))
    return {t.ticker: t.company_cik for t in rows}


def test_initial_load(session: Session) -> None:
    stats = snapshot(
        session,
        D1,
        [("AAA", 1), ("BBB", 2), ("GOOGL", 3), ("GOOG", 3)],
        {"GOOGL": "Alpha (Class A)", "GOOG": "Alpha (Class C)"},
    )
    assert (stats.companies_inserted, stats.memberships_added, stats.tickers_opened) == (3, 4, 4)
    alpha = session.get(Company, 3)
    assert alpha is not None
    assert (alpha.name, alpha.current_ticker) == ("Alpha", "GOOGL")
    assert alpha.source_url == f"https://wiki/rev-{D1}"
    goog = session.scalar(select(TickerHistory).where(TickerHistory.ticker == "GOOG"))
    assert goog is not None and goog.share_class == "C" and goog.valid_from == D1


def test_rerun_is_a_no_op(session: Session) -> None:
    rows = [("AAA", 1), ("BBB", 2)]
    snapshot(session, D1, rows)
    stats = snapshot(session, D2, rows)
    assert not stats.changed
    assert session.scalar(select(func.count()).select_from(Sp500Membership)) == 2
    assert session.scalar(select(func.count()).select_from(TickerHistory)) == 2


def test_removed_company_is_closed_not_deleted(session: Session) -> None:
    snapshot(session, D1, [("AAA", 1), ("BBB", 2)])
    stats = snapshot(session, D2, [("AAA", 1), ("CCC", 3)])
    assert (stats.memberships_removed, stats.memberships_added) == (1, 1)
    assert open_members(session) == {"AAA": 1, "CCC": 3}
    bbb = session.scalar(select(Sp500Membership).where(Sp500Membership.ticker == "BBB"))
    assert bbb is not None and bbb.removed_date == D2 and bbb.added_date == date(2010, 5, 3)
    assert session.get(Company, 2) is not None  # history kept


def test_rename_keeps_membership_and_records_ticker_history(session: Session) -> None:
    snapshot(session, D1, [("FB", 10)])
    stats = snapshot(session, D2, [("META", 10)])
    assert (stats.memberships_renamed, stats.memberships_removed, stats.memberships_added) == (
        1,
        0,
        0,
    )
    assert open_members(session) == {"META": 10}
    assert (stats.tickers_closed, stats.tickers_opened) == (1, 1)
    history = session.scalars(select(TickerHistory).order_by(TickerHistory.valid_from)).all()
    assert [(h.ticker, h.valid_from, h.valid_to) for h in history] == [
        ("FB", D1, D2),
        ("META", D2, None),
    ]
    company = session.get(Company, 10)
    assert company is not None and company.current_ticker == "META"


def test_recycled_ticker_moves_to_new_issuer(session: Session) -> None:
    snapshot(session, D1, [("XYZ", 1), ("AAA", 2)])
    snapshot(session, D2, [("XYZ", 3), ("AAA", 2)])  # issuer 1 left, ticker XYZ now belongs to 3
    assert open_tickers(session) == {"XYZ": 3, "AAA": 2}
    old = session.scalar(select(TickerHistory).where(TickerHistory.company_cik == 1))
    assert old is not None and old.valid_to == D2
    assert open_members(session) == {"XYZ": 3, "AAA": 2}


def test_attribute_change_updates_company(session: Session) -> None:
    snapshot(session, D1, [("AAA", 1)], {"AAA": "Old Name"})
    stats = snapshot(session, D2, [("AAA", 1)], {"AAA": "New Name"})
    assert stats.companies_updated == 1
    company = session.get(Company, 1)
    assert company is not None and company.name == "New Name"
    assert company.source_url == f"https://wiki/rev-{D2}"
