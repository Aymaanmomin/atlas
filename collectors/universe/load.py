"""Apply a Resolution to the database idempotently, keeping history instead of overwriting it.

- companies: upsert by CIK. Rows are only touched when a value changes. Companies that leave the
  index are kept.
- sp500_membership: one open row per listed ticker. A security that disappears gets removed_date =
  as_of. If an issuer swaps exactly one ticker for another (a rename, e.g. FB -> META), the open row
  is renamed instead, because the company never left the index.
- ticker_history: one open row per ticker. A ticker that moves to another CIK closes the old row.
  A company's ticker that we no longer see is closed.
Closures are flushed before inserts so the partial unique indexes ("one open row per ticker")
always hold.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime

from atlas_api.db import Company, Sp500Membership, TickerHistory
from sqlalchemy import select
from sqlalchemy.orm import Session

from collectors.universe.resolve import Resolution


@dataclass
class LoadStats:
    companies_inserted: int = 0
    companies_updated: int = 0
    memberships_added: int = 0
    memberships_removed: int = 0
    memberships_renamed: int = 0
    tickers_opened: int = 0
    tickers_closed: int = 0

    @property
    def changed(self) -> bool:
        return any(vars(self).values())


@dataclass(frozen=True)
class Provenance:
    as_of: date
    retrieved_at: datetime
    constituents_url: str  # Wikipedia revision permalink
    tickers_url: str  # SEC company_tickers.json


def apply(session: Session, res: Resolution, prov: Provenance) -> LoadStats:
    stats = LoadStats()
    _upsert_companies(session, res, prov, stats)
    session.flush()
    _sync_membership(session, res, prov, stats)
    _sync_ticker_history(session, res, prov, stats)
    session.flush()
    return stats


def _upsert_companies(
    session: Session, res: Resolution, prov: Provenance, stats: LoadStats
) -> None:
    existing = {
        c.cik: c
        for c in session.scalars(select(Company).where(Company.cik.in_(list(res.companies))))
    }
    for cik, rec in res.companies.items():
        values = {
            "name": rec.name,
            "sec_name": rec.sec_name,
            "sector": rec.sector,
            "industry": rec.industry,
            "current_ticker": rec.primary_ticker,
        }
        row = existing.get(cik)
        if row is None:
            session.add(
                Company(
                    cik=cik,
                    **values,
                    source_url=prov.constituents_url,
                    retrieved_at=prov.retrieved_at,
                )
            )
            stats.companies_inserted += 1
        elif any(getattr(row, k) != v for k, v in values.items()):
            for k, v in values.items():
                setattr(row, k, v)
            row.source_url = prov.constituents_url
            row.retrieved_at = prov.retrieved_at
            stats.companies_updated += 1


def _sync_membership(session: Session, res: Resolution, prov: Provenance, stats: LoadStats) -> None:
    open_rows: dict[int, dict[str, Sp500Membership]] = defaultdict(dict)
    for m in session.scalars(select(Sp500Membership).where(Sp500Membership.removed_date.is_(None))):
        open_rows[m.company_cik][m.ticker] = m
    current: dict[int, dict[str, date | None]] = defaultdict(dict)
    for s in res.securities:
        current[s.cik][s.ticker] = s.added_date

    to_add: list[Sp500Membership] = []
    for cik in open_rows.keys() | current.keys():
        have, want = open_rows.get(cik, {}), current.get(cik, {})
        gone = sorted(have.keys() - want.keys())
        new = sorted(want.keys() - have.keys())
        if len(gone) == 1 and len(new) == 1:
            row = have[gone[0]]
            row.ticker = new[0]
            row.source_url, row.retrieved_at = prov.constituents_url, prov.retrieved_at
            stats.memberships_renamed += 1
            continue
        for t in gone:
            have[t].removed_date = prov.as_of
            have[t].source_url, have[t].retrieved_at = prov.constituents_url, prov.retrieved_at
            stats.memberships_removed += 1
        for t in new:
            to_add.append(
                Sp500Membership(
                    company_cik=cik,
                    ticker=t,
                    added_date=want[t],
                    source_url=prov.constituents_url,
                    retrieved_at=prov.retrieved_at,
                )
            )
    session.flush()  # closures/renames first, so the open-ticker unique index never collides
    session.add_all(to_add)
    stats.memberships_added += len(to_add)


def _sync_ticker_history(
    session: Session, res: Resolution, prov: Provenance, stats: LoadStats
) -> None:
    open_by_ticker = {
        t.ticker: t
        for t in session.scalars(select(TickerHistory).where(TickerHistory.valid_to.is_(None)))
    }
    observed = {s.ticker: s for s in res.securities}
    observed_ciks = {s.cik for s in res.securities}

    def close(row: TickerHistory) -> None:
        row.valid_to = prov.as_of
        row.source_url, row.retrieved_at = prov.tickers_url, prov.retrieved_at
        stats.tickers_closed += 1

    for ticker, row in open_by_ticker.items():
        sec = observed.get(ticker)
        if sec is not None and sec.cik != row.company_cik:
            close(row)  # ticker reassigned to another issuer
        elif sec is None and row.company_cik in observed_ciks:
            close(row)  # issuer still observed, but no longer under this ticker
    session.flush()

    still_open = {t for t, r in open_by_ticker.items() if r.valid_to is None}
    for ticker, sec in observed.items():
        if ticker in still_open:
            continue
        session.add(
            TickerHistory(
                company_cik=sec.cik,
                ticker=ticker,
                share_class=sec.share_class,
                valid_from=prov.as_of,
                source_url=prov.tickers_url,
                retrieved_at=prov.retrieved_at,
            )
        )
        stats.tickers_opened += 1
