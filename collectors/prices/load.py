"""Idempotent writes for bars and splits (INSERT ... ON CONFLICT DO UPDATE)."""

from collections.abc import Iterable, Mapping
from datetime import date, datetime
from typing import Any

from atlas_api.db import DailyPrice, SourceDocument, Sp500Membership, StockSplit, TickerHistory
from sqlalchemy import Table, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from collectors.sources.massive import Bar, Split


def sp500_ticker_map(session: Session) -> dict[str, int]:
    """Ticker -> CIK for securities currently in the index (open membership + open ticker)."""
    rows = session.execute(
        select(TickerHistory.ticker, TickerHistory.company_cik)
        .join(Sp500Membership, Sp500Membership.ticker == TickerHistory.ticker)
        .where(TickerHistory.valid_to.is_(None), Sp500Membership.removed_date.is_(None))
    )
    return {t: cik for t, cik in rows}


def stored_dates(session: Session) -> set[date]:
    return set(session.scalars(select(DailyPrice.trade_date).distinct()))


def latest_stored_date(session: Session) -> date | None:
    return session.scalar(select(DailyPrice.trade_date).order_by(DailyPrice.trade_date.desc()))


def _upsert(session: Session, table: Table, rows: list[dict[str, Any]], keys: list[str]) -> int:
    if not rows:
        return 0
    dialect = session.get_bind().dialect.name
    insert = postgresql.insert if dialect == "postgresql" else sqlite.insert
    stmt = insert(table).values(rows)
    updates = {c.name: stmt.excluded[c.name] for c in table.columns if c.name not in keys}
    session.execute(stmt.on_conflict_do_update(index_elements=keys, set_=updates))
    return len(rows)


def upsert_bars(
    session: Session,
    day: date,
    bars: Iterable[Bar],
    ticker_map: Mapping[str, int],
    doc: SourceDocument,
) -> int:
    rows = [
        {
            "ticker": b.ticker,
            "trade_date": day,
            "company_cik": ticker_map[b.ticker],
            "open": b.open,
            "high": b.high,
            "low": b.low,
            "close": b.close,
            "volume": b.volume,
            "vwap": b.vwap,
            "transactions": b.transactions,
            "source_document_id": doc.id,
            "source_url": doc.url,
            "retrieved_at": doc.retrieved_at,
        }
        for b in bars
        if b.ticker in ticker_map
    ]
    return _upsert(session, DailyPrice.__table__, rows, ["ticker", "trade_date"])  # type: ignore[arg-type]


def upsert_splits(
    session: Session,
    splits: Iterable[Split],
    tickers: set[str],
    source_url: str,
    retrieved_at: datetime,
) -> int:
    rows = [
        {
            "ticker": s.ticker,
            "execution_date": s.execution_date,
            "split_from": s.split_from,
            "split_to": s.split_to,
            "adjustment_type": s.adjustment_type,
            "source_url": source_url,
            "retrieved_at": retrieved_at,
        }
        for s in splits
        if s.ticker in tickers
    ]
    return _upsert(session, StockSplit.__table__, rows, ["ticker", "execution_date"])  # type: ignore[arg-type]
