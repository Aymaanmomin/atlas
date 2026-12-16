from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from atlas_api.db import Company, DailyPrice, Sp500Membership, StockSplit, TickerHistory
from atlas_api.db.session import get_db
from atlas_api.prices import RawBar, SplitEvent, split_adjust
from atlas_api.routes.caching import cache_eod
from atlas_api.schemas import CompanyDetail, PriceBar, PriceRange, PriceSeries

router = APIRouter(prefix="/companies", tags=["companies"])

RANGE_DAYS: dict[str, int] = {"1M": 31, "6M": 183, "1Y": 366, "2Y": 731}
TickerParam = Annotated[str, Path(min_length=1, max_length=16, pattern=r"^[A-Za-z0-9.\-]+$")]


def _canonical(ticker: str) -> str:
    return ticker.strip().upper().replace("-", ".")


def _current_listing(db: Session, ticker: str) -> TickerHistory:
    row = db.scalar(
        select(TickerHistory).where(
            TickerHistory.ticker == ticker, TickerHistory.valid_to.is_(None)
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"Unknown ticker {ticker}")
    return row


def _lineage(db: Session, listing: TickerHistory) -> list[str]:
    """This security's tickers over time (same issuer, same share class): renames keep history."""
    rows = db.scalars(
        select(TickerHistory.ticker).where(
            TickerHistory.company_cik == listing.company_cik,
            TickerHistory.share_class.is_(None)
            if listing.share_class is None
            else TickerHistory.share_class == listing.share_class,
        )
    )
    return sorted({listing.ticker, *rows})


@router.get("/{ticker}", response_model=CompanyDetail)
def company(
    ticker: TickerParam, response: Response, db: Annotated[Session, Depends(get_db)]
) -> CompanyDetail:
    cache_eod(response)
    t = _canonical(ticker)
    listing = _current_listing(db, t)
    co = db.get(Company, listing.company_cik)
    if co is None:  # FK makes this impossible; keeps the type checker honest
        raise HTTPException(status_code=404, detail=f"Unknown ticker {t}")
    sp_tickers = sorted(
        db.scalars(
            select(Sp500Membership.ticker).where(
                Sp500Membership.company_cik == co.cik, Sp500Membership.removed_date.is_(None)
            )
        )
    )
    latest = db.scalar(select(func.max(DailyPrice.trade_date)).where(DailyPrice.ticker == t))
    return CompanyDetail(
        cik=co.cik,
        name=co.name,
        sec_name=co.sec_name,
        sector=co.sector,
        industry=co.industry,
        ticker=t,
        share_class=listing.share_class,
        primary_ticker=co.current_ticker,
        tickers=sp_tickers,
        in_sp500=t in sp_tickers,
        latest_trade_date=latest,
        source_url=co.source_url,
        retrieved_at=co.retrieved_at,
    )


@router.get("/{ticker}/prices", response_model=PriceSeries)
def prices(
    ticker: TickerParam,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    range: Annotated[PriceRange, Query()] = "1Y",
) -> PriceSeries:
    """Daily bars, split-adjusted to today's share basis. End-of-day data, never real time."""
    cache_eod(response)
    t = _canonical(ticker)
    listing = _current_listing(db, t)
    tickers = _lineage(db, listing)
    as_of: date | None = db.scalar(
        select(func.max(DailyPrice.trade_date)).where(DailyPrice.ticker.in_(tickers))
    )
    if as_of is None:
        return PriceSeries(ticker=t, range=range, as_of=None, bars=[])
    start = as_of - timedelta(days=RANGE_DAYS[range])
    rows = db.scalars(
        select(DailyPrice)
        .where(DailyPrice.ticker.in_(tickers), DailyPrice.trade_date > start)
        .order_by(DailyPrice.trade_date)
    ).all()
    splits = db.scalars(select(StockSplit).where(StockSplit.ticker.in_(tickers))).all()
    adjusted = split_adjust(
        [RawBar(r.trade_date, r.open, r.high, r.low, r.close, r.volume) for r in rows],
        [SplitEvent(s.execution_date, s.split_from, s.split_to) for s in splits],
    )
    return PriceSeries(
        ticker=t,
        range=range,
        as_of=as_of,
        bars=[
            PriceBar(
                date=b.trade_date,
                open=float(b.open),
                high=float(b.high),
                low=float(b.low),
                close=float(b.close),
                volume=b.volume,
            )
            for b in adjusted
        ],
    )
