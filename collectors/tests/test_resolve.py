from datetime import date

import pytest

from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent
from collectors.universe.resolve import (
    Method,
    canonical_ticker,
    company_name,
    resolve,
    sec_ticker_key,
    share_class,
)


def con(symbol: str, cik: int | None, security: str | None = None) -> Constituent:
    return Constituent(
        symbol, security or f"{symbol} Inc.", "Industrials", "Machinery", date(2020, 1, 2), cik
    )


@pytest.mark.parametrize(
    ("raw", "canonical", "sec"),
    [("BRK.B", "BRK.B", "BRK-B"), ("brk-b", "BRK.B", "BRK-B"), (" aapl ", "AAPL", "AAPL")],
)
def test_ticker_normalization(raw: str, canonical: str, sec: str) -> None:
    assert canonical_ticker(raw) == canonical
    assert sec_ticker_key(raw) == sec


def test_share_class_and_name() -> None:
    assert share_class("Alphabet Inc. (Class C)", "GOOG") == "C"
    assert share_class("Berkshire Hathaway", "BRK.B") == "B"
    assert share_class("Apple Inc.", "AAPL") is None
    assert company_name("Fox Corporation (Class B)") == "Fox Corporation"


def test_recorded_constituents_against_sample(
    constituents: list[Constituent], tickers: list[SecTicker]
) -> None:
    in_sample = {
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
    res = resolve([c for c in constituents if c.symbol in in_sample], tickers)
    assert res.unmapped == [] and res.conflicts == []
    assert {s.method for s in res.securities} == {Method.AGREE}
    assert len(res.securities) == 12 and len(res.companies) == 9

    alphabet = res.companies[1652044]
    assert (alphabet.name, alphabet.primary_ticker) == ("Alphabet Inc.", "GOOGL")
    assert res.companies[1754301].primary_ticker == "FOXA"
    assert res.companies[1067983].primary_ticker == "BRK.B"  # stored with a dot, matched as BRK-B
    assert res.companies[320193].sec_name == "Apple Inc."


def test_every_recorded_constituent_maps(
    constituents: list[Constituent], tickers: list[SecTicker]
) -> None:
    """Recorded Wikipedia revision vs recorded SEC file (2026-12-16): all 503 agree."""
    res = resolve(constituents, tickers)
    assert res.unmapped == [] and res.conflicts == []
    assert len(res.securities) == 503 and len(res.companies) == 500
    assert res.method_counts == {Method.AGREE.value: 503}
    # Preferred-share tickers in SEC's file (BAC-PB...) must not displace common stock.
    assert res.companies[70858].primary_ticker == "BAC"


def test_conflict_uses_sec_and_is_reported() -> None:
    res = resolve([con("AAA", cik=999)], [SecTicker(111, "AAA", "AAA CORP")])
    assert res.securities[0].cik == 111
    assert res.securities[0].method is Method.CONFLICT
    assert res.conflicts[0].wikipedia_cik == 999


def test_fallback_to_wikipedia_cik_when_sec_lacks_ticker() -> None:
    # e.g. a rename SEC's file hasn't picked up yet: CIK 111 is known under its old ticker.
    res = resolve([con("NEW", cik=111)], [SecTicker(111, "OLD", "RENAMED CORP")])
    assert res.securities[0].method is Method.WIKIPEDIA_FALLBACK
    assert res.companies[111].sec_name == "RENAMED CORP"


def test_unmapped_is_reported_not_loaded() -> None:
    res = resolve([con("ZZZ", cik=555), con("YYY", cik=None)], [SecTicker(111, "AAA", "A")])
    assert res.securities == []
    assert [u.symbol for u in res.unmapped] == ["ZZZ", "YYY"]
    assert "555" in res.unmapped[0].reason


def test_no_wikipedia_cik_still_maps_by_ticker() -> None:
    res = resolve([con("AAA", cik=None)], [SecTicker(111, "AAA", "A")])
    assert res.securities[0].method is Method.SEC_TICKER_ONLY


def test_duplicate_source_ticker_is_flagged() -> None:
    res = resolve([con("AAA", 111), con("AAA", 111)], [SecTicker(111, "AAA", "A")])
    assert len(res.securities) == 1
    assert res.unmapped[0].reason == "duplicate ticker in source"
