from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from atlas_api.db import Company, Sp500Membership
from atlas_api.db.session import get_db
from atlas_api.routes.caching import cache_eod
from atlas_api.schemas import SearchResult

router = APIRouter(tags=["companies"])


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
    prefix, then name matches."""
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
    rows = db.execute(
        select(Sp500Membership.ticker, Company.cik, Company.name, Company.sector)
        .join(Company, Company.cik == Sp500Membership.company_cik)
        .where(
            Sp500Membership.removed_date.is_(None),
            or_(
                Sp500Membership.ticker.like(ticker_prefix, escape="\\"),
                func.lower(Company.name).like(name_contains, escape="\\"),
            ),
        )
        .order_by(rank, func.length(Sp500Membership.ticker), Sp500Membership.ticker)
        .limit(limit)
    )
    return [SearchResult(ticker=t, cik=c, name=n, sector=s) for t, c, n, s in rows]
