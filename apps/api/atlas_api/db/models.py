"""Core schema (M1).

Conventions (see CLAUDE.md "Data rules"):
- A company is identified by its SEC CIK. Tickers, names and share classes are attributes that
  change over time.
- Every record stores `source_url` and `retrieved_at`. Rows are only rewritten when their content
  changes, so `retrieved_at` is when the current values were retrieved.
- History is kept by closing rows (`valid_to` / `removed_date`) instead of deleting them, which
  makes point-in-time queries possible.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from atlas_api.db.base import Base, BigIntPK

TICKER = String(16)


class Company(Base):
    """One row per SEC registrant (CIK). Dual-class issuers (GOOGL/GOOG) are one company."""

    __tablename__ = "companies"

    cik: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(255))
    sec_name: Mapped[str | None] = mapped_column(String(255))
    sector: Mapped[str | None] = mapped_column(String(64), index=True)
    industry: Mapped[str | None] = mapped_column(String(128))
    current_ticker: Mapped[str | None] = mapped_column(TICKER, index=True)
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())


class TickerHistory(Base):
    """Ticker -> CIK assignments over time. `valid_from` is the first date we observed it.

    At most one open row (valid_to IS NULL) per ticker, so "which company is ticker X today" is
    unique, while a recycled ticker keeps its old owner in closed rows.
    """

    __tablename__ = "ticker_history"
    __table_args__ = (
        Index(
            "uq_ticker_history_open_ticker",
            "ticker",
            unique=True,
            postgresql_where=text("valid_to IS NULL"),
            sqlite_where=text("valid_to IS NULL"),
        ),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="valid_range"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    company_cik: Mapped[int] = mapped_column(ForeignKey("companies.cik"), index=True)
    ticker: Mapped[str] = mapped_column(TICKER)
    share_class: Mapped[str | None] = mapped_column(String(8))
    valid_from: Mapped[date] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date)
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]


class Sp500Membership(Base):
    """Index membership per listed security (ticker). `added_date` comes from the source and may be
    null; `removed_date` is set when a security leaves the index. One open row per ticker."""

    __tablename__ = "sp500_membership"
    __table_args__ = (
        Index(
            "uq_sp500_membership_open_ticker",
            "ticker",
            unique=True,
            postgresql_where=text("removed_date IS NULL"),
            sqlite_where=text("removed_date IS NULL"),
        ),
        CheckConstraint(
            "removed_date IS NULL OR added_date IS NULL OR removed_date >= added_date",
            name="valid_range",
        ),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    company_cik: Mapped[int] = mapped_column(ForeignKey("companies.cik"), index=True)
    ticker: Mapped[str] = mapped_column(TICKER)
    added_date: Mapped[date | None] = mapped_column(Date)
    removed_date: Mapped[date | None] = mapped_column(Date)
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]


class SourceDocument(Base):
    """A fetched document, identified by URL + content hash. Bytes are never stored in Postgres."""

    __tablename__ = "source_documents"
    __table_args__ = (UniqueConstraint("url", "sha256"),)

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    kind: Mapped[str] = mapped_column(String(64), index=True)
    url: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    content_type: Mapped[str | None] = mapped_column(String(128))
    byte_size: Mapped[int | None] = mapped_column(Integer)
    retrieved_at: Mapped[datetime]


class Event(Base):
    """Generic dated fact about a company (insider trade, 13F change, contract, 8-K item...).

    - `event_date` is when it happened for timeline purposes, `transaction_date` the trade date if
      any, and `disclosure_date` when the public could first know it (the UI shows the delay).
    - Amendments insert a new row whose `supersedes_id` points at the row it replaces. Nothing is
      overwritten, so "as known on date D" = rows disclosed <= D, minus rows superseded by D.
    - `(type, external_id)` is the source's natural key (e.g. accession number + line) and makes
      collectors idempotent.
    """

    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("type", "external_id"),
        UniqueConstraint("supersedes_id"),
        CheckConstraint(
            "supersedes_id IS NULL OR supersedes_id <> id", name="not_self_superseding"
        ),
        Index("ix_events_company_cik_event_date", "company_cik", "event_date"),
        Index("ix_events_company_cik_disclosure_date", "company_cik", "disclosure_date"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    company_cik: Mapped[int] = mapped_column(ForeignKey("companies.cik"))
    type: Mapped[str] = mapped_column(String(64), index=True)
    external_id: Mapped[str] = mapped_column(String(128))
    event_date: Mapped[date] = mapped_column(Date)
    transaction_date: Mapped[date | None] = mapped_column(Date)
    disclosure_date: Mapped[date] = mapped_column(Date)
    source_document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.id"), index=True)
    supersedes_id: Mapped[int | None] = mapped_column(ForeignKey("events.id"))
    payload: Mapped[dict[str, Any]] = mapped_column(default=dict)
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]


PRICE = Numeric(14, 4)


class DailyPrice(Base):
    """One raw (NOT split-adjusted) end-of-day bar per listed security per trading day.

    Keyed by ticker because each share class trades separately (GOOGL vs GOOG). `company_cik` links
    the bar to its issuer. Adjustment for splits happens when the data is read (see `stock_splits`),
    so a new split never leaves stored rows on mixed bases.
    """

    __tablename__ = "daily_prices"
    __table_args__ = (
        Index("ix_daily_prices_company_cik_trade_date", "company_cik", "trade_date"),
        Index("ix_daily_prices_trade_date", "trade_date"),
    )

    ticker: Mapped[str] = mapped_column(TICKER, primary_key=True)
    trade_date: Mapped[date] = mapped_column(Date, primary_key=True)
    company_cik: Mapped[int] = mapped_column(ForeignKey("companies.cik"))
    open: Mapped[Decimal] = mapped_column(PRICE)
    high: Mapped[Decimal] = mapped_column(PRICE)
    low: Mapped[Decimal] = mapped_column(PRICE)
    close: Mapped[Decimal] = mapped_column(PRICE)
    volume: Mapped[int] = mapped_column(BigInteger)
    vwap: Mapped[Decimal | None] = mapped_column(PRICE)
    transactions: Mapped[int | None] = mapped_column(Integer)
    source_document_id: Mapped[int] = mapped_column(ForeignKey("source_documents.id"))
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]


class StockSplit(Base):
    """A split executed on `execution_date`: `split_from` old shares became `split_to` new shares.

    Bars dated before execution_date are divided by split_to/split_from when read (volume is
    multiplied by it), which keeps a price chart continuous across the event.
    """

    __tablename__ = "stock_splits"
    __table_args__ = (
        UniqueConstraint("ticker", "execution_date"),
        CheckConstraint("split_from > 0 AND split_to > 0", name="positive_ratio"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True)
    ticker: Mapped[str] = mapped_column(TICKER)
    execution_date: Mapped[date] = mapped_column(Date)
    split_from: Mapped[Decimal] = mapped_column(Numeric(18, 8))
    split_to: Mapped[Decimal] = mapped_column(Numeric(18, 8))
    # forward_split | reverse_split | stock_dividend, as Massive labels it. Massive also encodes
    # spin-off price adjustments as fractional forward splits (e.g. 1000 -> 1061).
    adjustment_type: Mapped[str | None] = mapped_column(String(32))
    source_url: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime]
