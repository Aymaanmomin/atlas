"""Response models for the public API (the source of the frontend's generated TypeScript types)."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

PriceRange = Literal["1M", "6M", "1Y", "2Y"]


class SearchResult(BaseModel):
    ticker: str
    cik: int
    name: str
    sector: str | None
    last_date: date | None = Field(default=None, description="Trade date of last_close")
    last_close: float | None = Field(
        default=None, description="Latest end-of-day close, split-adjusted; null without bars"
    )
    change_pct: float | None = Field(
        default=None,
        description="Percent change from the previous close to the latest, split-adjusted; "
        "null with fewer than two bars",
    )


class CompanyDetail(BaseModel):
    cik: int = Field(description="SEC Central Index Key: Atlas's company identifier")
    name: str
    sec_name: str | None
    sector: str | None
    industry: str | None
    ticker: str = Field(description="The ticker this page was requested by")
    share_class: str | None
    primary_ticker: str | None
    tickers: list[str] = Field(description="All S&P 500 tickers of this company (share classes)")
    in_sp500: bool
    latest_trade_date: date | None
    source_url: str
    retrieved_at: datetime


class PriceBar(BaseModel):
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class PriceSeries(BaseModel):
    ticker: str
    range: PriceRange
    as_of: date | None = Field(
        description="Latest trading day with data (end of day, not real time)"
    )
    adjustment: Literal["split"] = "split"
    bars: list[PriceBar]
