"""Entity resolution: S&P 500 constituents (Wikipedia) -> SEC CIK (company_tickers.json).

Strategy, in order:
1. Normalize the ticker (BRK.B on Wikipedia is BRK-B at SEC) and look it up in SEC's file.
   SEC is authoritative for ticker -> CIK. If Wikipedia's own CIK column disagrees, we still use
   SEC's CIK but report a conflict for review.
2. If SEC doesn't list the ticker (renames lag by a few days), fall back to Wikipedia's CIK, but
   only if that CIK exists in SEC's file.
3. Anything else is reported as unmapped and not loaded.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent

CLASS_SUFFIX = re.compile(r"\s*\(Class ([A-Z])\)\s*$")


class Method(StrEnum):
    AGREE = "sec_ticker_and_wikipedia_cik_agree"
    SEC_TICKER_ONLY = "sec_ticker"  # Wikipedia had no CIK
    CONFLICT = "sec_ticker_conflicts_with_wikipedia_cik"
    WIKIPEDIA_FALLBACK = "wikipedia_cik_fallback"


def canonical_ticker(raw: str) -> str:
    """Atlas stores tickers in the exchange/market-data form with a dot: BRK.B, BF.B."""
    return raw.strip().upper().replace("-", ".").replace("/", ".")


def sec_ticker_key(ticker: str) -> str:
    return canonical_ticker(ticker).replace(".", "-")


def share_class(security: str, ticker: str) -> str | None:
    if m := CLASS_SUFFIX.search(security):
        return m.group(1)
    if "." in ticker:
        return ticker.rsplit(".", 1)[1]
    return None


def company_name(security: str) -> str:
    return CLASS_SUFFIX.sub("", security).strip()


@dataclass(frozen=True)
class Security:
    """One listed S&P 500 security mapped to its issuer."""

    cik: int
    ticker: str
    share_class: str | None
    added_date: date | None
    method: Method


@dataclass(frozen=True)
class CompanyRecord:
    cik: int
    name: str
    sec_name: str | None
    sector: str
    industry: str
    primary_ticker: str


@dataclass(frozen=True)
class Unmapped:
    symbol: str
    security: str
    wikipedia_cik: int | None
    reason: str


@dataclass(frozen=True)
class Conflict:
    ticker: str
    sec_cik: int
    wikipedia_cik: int


@dataclass
class Resolution:
    securities: list[Security] = field(default_factory=list)
    companies: dict[int, CompanyRecord] = field(default_factory=dict)
    unmapped: list[Unmapped] = field(default_factory=list)
    conflicts: list[Conflict] = field(default_factory=list)

    @property
    def method_counts(self) -> Counter[str]:
        return Counter(s.method.value for s in self.securities)


def _primary_sort_key(sec: Security) -> tuple[str, str]:
    # Class A before B/C (GOOGL over GOOG, FOXA over FOX); single-class issuers have one ticker.
    return (sec.share_class or "", sec.ticker)


def resolve(constituents: list[Constituent], sec_tickers: list[SecTicker]) -> Resolution:
    by_ticker: dict[str, SecTicker] = {}
    for st in sec_tickers:
        by_ticker.setdefault(sec_ticker_key(st.ticker), st)  # first occurrence wins
    sec_title_by_cik: dict[int, str] = {}
    for st in sec_tickers:
        sec_title_by_cik.setdefault(st.cik, st.title)

    res = Resolution()
    rows_by_cik: dict[int, list[tuple[Security, Constituent]]] = defaultdict(list)
    seen: set[str] = set()

    for c in constituents:
        ticker = canonical_ticker(c.symbol)
        if ticker in seen:
            res.unmapped.append(Unmapped(c.symbol, c.security, c.cik, "duplicate ticker in source"))
            continue
        seen.add(ticker)

        hit = by_ticker.get(sec_ticker_key(ticker))
        if hit is not None:
            if c.cik is None:
                method = Method.SEC_TICKER_ONLY
            elif c.cik == hit.cik:
                method = Method.AGREE
            else:
                method = Method.CONFLICT
                res.conflicts.append(Conflict(ticker, hit.cik, c.cik))
            cik = hit.cik
        elif c.cik is not None and c.cik in sec_title_by_cik:
            method, cik = Method.WIKIPEDIA_FALLBACK, c.cik
        else:
            reason = "ticker not in SEC file" + (
                "" if c.cik is None else f"; Wikipedia CIK {c.cik} not in SEC file either"
            )
            res.unmapped.append(Unmapped(c.symbol, c.security, c.cik, reason))
            continue

        sec = Security(cik, ticker, share_class(c.security, ticker), c.date_added, method)
        res.securities.append(sec)
        rows_by_cik[cik].append((sec, c))

    for cik, rows in rows_by_cik.items():
        primary, row = min(rows, key=lambda r: _primary_sort_key(r[0]))
        res.companies[cik] = CompanyRecord(
            cik=cik,
            name=company_name(row.security),
            sec_name=sec_title_by_cik.get(cik),
            sector=row.sector,
            industry=row.industry,
            primary_ticker=primary.ticker,
        )
    return res
