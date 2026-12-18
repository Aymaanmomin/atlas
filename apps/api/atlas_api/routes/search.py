from collections import defaultdict
from collections.abc import Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from atlas_api.db import Company, DailyPrice, Sp500Membership, StockSplit
from atlas_api.db.session import get_db
from atlas_api.prices import RawBar, SplitEvent, split_adjust
from atlas_api.routes.caching import cache_eod
from atlas_api.schemas import SearchResult

router = APIRouter(tags=["companies"])


TWO_DP = Decimal("0.01")


def _latest_moves(
    db: Session, tickers: Sequence[str]
) -> dict[str, tuple[date, Decimal, Decimal | None]]:
    """Latest close and % change vs the previous bar for each ticker, split-adjusted so a split
    between the two days doesn't read as a crash. One query for the two newest bars per ticker."""
    if not tickers:
        return {}
    row_no = (
        func.row_number()
        .over(partition_by=DailyPrice.ticker, order_by=DailyPrice.trade_date.desc())
        .label("row_no")
    )
    latest = (
        select(DailyPrice.ticker, DailyPrice.trade_date, DailyPrice.close, row_no)
        .where(DailyPrice.ticker.in_(tickers))
        .subquery()
    )
    bars: dict[str, list[RawBar]] = defaultdict(list)
    for ticker, day, close, _ in db.execute(
        select(latest).where(latest.c.row_no <= 2).order_by(latest.c.ticker, latest.c.trade_date)
    ):
        bars[ticker].append(RawBar(day, close, close, close, close, 0))
    splits: dict[str, list[SplitEvent]] = defaultdict(list)
    for sp in db.scalars(select(StockSplit).where(StockSplit.ticker.in_(list(bars)))):
        splits[sp.ticker].append(SplitEvent(sp.execution_date, sp.split_from, sp.split_to))

    out: dict[str, tuple[date, Decimal, Decimal | None]] = {}
    for ticker, raw in bars.items():
        adjusted = split_adjust(raw, splits[ticker])
        last = adjusted[-1].close
        change = None
        if len(adjusted) == 2 and adjusted[0].close > 0:
            prev = adjusted[0].close
            change = ((last - prev) / prev * 100).quantize(TWO_DP, rounding=ROUND_HALF_UP)
        out[ticker] = (adjusted[-1].trade_date, last, change)
    return out


def _like_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get("/search", response_model=list[SearchResult])
def search(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str, Query(min_length=1, max_length=40)],
    limit: Annotated[int, Query(ge=1, le=25)] = 10,
) -> list[SearchResult]:
    """Current S&P 500 securities by ticker or company name. Exact ticker first, then ticker
    prefix, then name matches; ties go to the most traded security. Each result carries its latest
    close and daily % change."""
    cache_eod(response)
    term = q.strip()
    if not term:
        return []
    upper = term.upper()
    ticker_prefix = _like_escape(upper) + "%"
    name_contains = "%" + _like_escape(term.lower()) + "%"
    rank = case(
        (Sp500Membership.ticker == upper, 0),
        (Sp500Membership.ticker.like(ticker_prefix, escape="\\"), 1),
        else_=2,
    )
    # Within a rank, the most traded security (latest day's dollar volume) comes first, so "nv"
    # puts NVDA before NVR. Securities without a bar that day sort after those with one.
    latest_day = select(func.max(DailyPrice.trade_date)).scalar_subquery()
    dollar_volume = DailyPrice.close * DailyPrice.volume
    rows = db.execute(
        select(Sp500Membership.ticker, Company.cik, Company.name, Company.sector)
        .join(Company, Company.cik == Sp500Membership.company_cik)
        .outerjoin(
            DailyPrice,
            and_(
                DailyPrice.ticker == Sp500Membership.ticker,
                DailyPrice.trade_date == latest_day,
            ),
        )
        .where(
            Sp500Membership.removed_date.is_(None),
            or_(
                Sp500Membership.ticker.like(ticker_prefix, escape="\\"),
                func.lower(Company.name).like(name_contains, escape="\\"),
            ),
        )
        .order_by(
            rank,
            dollar_volume.desc().nulls_last(),
            func.length(Sp500Membership.ticker),
            Sp500Membership.ticker,
        )
        .limit(limit)
    )
    found = list(rows)
    moves = _latest_moves(db, [t for t, *_ in found])
    results = []
    for t, c, n, s in found:
        day, last, change = moves.get(t, (None, None, None))
        results.append(
            SearchResult(
                ticker=t,
                cik=c,
                name=n,
                sector=s,
                last_date=day,
                last_close=None if last is None else float(last),
                change_pct=None if change is None else float(change),
            )
        )
    return results
