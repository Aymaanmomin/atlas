"""End-to-end: recorded fixtures -> resolve -> database, without the network."""

from datetime import UTC, datetime, timedelta

import pytest
from atlas_api.db import Company, SourceDocument, Sp500Membership
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent
from collectors.tests.conftest import make_docs
from collectors.universe.__main__ import SanityCheckError, check_sources, load_universe

SAMPLE = {
    "MMM",
    "AAPL",
    "MSFT",
    "NVDA",
    "GOOGL",
    "GOOG",
    "BRK.B",
    "BF.B",
    "FOXA",
    "FOX",
    "NWSA",
    "NWS",
}


def test_load_universe_from_fixtures(
    session: Session,
    constituents: list[Constituent],
    tickers: list[SecTicker],
    wiki_html: str,
    wiki_revid: int,
    sec_bytes: bytes,
) -> None:
    wiki, sec = make_docs(wiki_html, wiki_revid, sec_bytes)
    subset = [c for c in constituents if c.symbol in SAMPLE]
    _, stats = load_universe(session, wiki, subset, sec, tickers)
    session.commit()

    assert session.scalar(select(func.count()).select_from(Company)) == 9
    assert session.scalar(select(func.count()).select_from(Sp500Membership)) == 12
    assert stats.companies_inserted == 9
    docs = session.scalars(select(SourceDocument).order_by(SourceDocument.kind)).all()
    assert [d.kind for d in docs] == ["sec_company_tickers", "wikipedia_sp500"]
    assert docs[1].url.endswith(f"oldid={wiki_revid}")
    assert docs[1].sha256 == wiki.sha256 and docs[1].byte_size == len(wiki.content)
    brk = session.get(Company, 1067983)
    assert brk is not None and brk.current_ticker == "BRK.B" and brk.sector == "Financials"

    # Same content an hour later: no new document rows, no data changes.
    wiki2, sec2 = make_docs(
        wiki_html, wiki_revid, sec_bytes, datetime.now(UTC) + timedelta(hours=1)
    )
    _, stats2 = load_universe(session, wiki2, subset, sec2, tickers)
    assert not stats2.changed
    assert session.scalar(select(func.count()).select_from(SourceDocument)) == 2


def test_too_many_unmapped_aborts_before_writing(
    session: Session,
    constituents: list[Constituent],
    tickers: list[SecTicker],
    wiki_html: str,
    wiki_revid: int,
    sec_bytes: bytes,
) -> None:
    wiki, sec = make_docs(wiki_html, wiki_revid, sec_bytes)
    dropped = {c.cik for c in constituents[:11]}  # SEC file missing 11 issuers -> 11+ unmapped
    partial = [t for t in tickers if t.cik not in dropped]
    with pytest.raises(SanityCheckError, match="unmapped"):
        load_universe(session, wiki, constituents, sec, partial)
    assert session.scalar(select(func.count()).select_from(Company)) == 0


def test_check_sources_rejects_truncated_input(
    constituents: list[Constituent], tickers: list[SecTicker]
) -> None:
    with pytest.raises(SanityCheckError, match="constituents"):
        check_sources(constituents[:100], tickers * 1000)
    with pytest.raises(SanityCheckError, match="SEC ticker file"):
        check_sources(constituents, tickers)
    check_sources(constituents, tickers * 1000)
