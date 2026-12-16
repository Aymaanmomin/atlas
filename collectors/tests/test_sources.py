import json
from collections import Counter
from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest

from collectors.sources import sec_tickers, wikipedia_sp500
from collectors.sources.errors import SourceFormatError
from collectors.sources.wikipedia_sp500 import Constituent


def test_parses_every_recorded_constituent(constituents: list[Constituent]) -> None:
    assert len(constituents) == 503
    assert len({c.cik for c in constituents}) == 500  # three dual-class issuers
    assert all(c.cik for c in constituents)
    assert len({c.sector for c in constituents}) == 11  # GICS sectors


def test_parses_fields(constituents: list[Constituent]) -> None:
    mmm = next(c for c in constituents if c.symbol == "MMM")
    assert mmm == Constituent(
        symbol="MMM",
        security="3M",
        sector="Industrials",
        industry="Industrial Conglomerates",
        date_added=date(1957, 3, 4),
        cik=66740,
    )


def test_dual_class_rows_share_a_cik(constituents: list[Constituent]) -> None:
    ciks = Counter(c.cik for c in constituents)
    dual = sorted(c.symbol for c in constituents if ciks[c.cik] > 1)
    assert dual == ["FOX", "FOXA", "GOOG", "GOOGL", "NWS", "NWSA"]


def test_missing_column_fails_loudly(wiki_html: str) -> None:
    with pytest.raises(SourceFormatError, match="CIK"):
        wikipedia_sp500.parse_constituents(wiki_html.replace(">CIK<", ">Key<"))


def test_missing_table_fails_loudly() -> None:
    with pytest.raises(SourceFormatError):
        wikipedia_sp500.parse_constituents("<html><table id='other'></table></html>")


def test_parse_api_response(wiki_html: str) -> None:
    body = json.dumps({"parse": {"revid": 42, "text": wiki_html}}).encode()
    assert wikipedia_sp500.parse_api_response(body) == (42, wiki_html)
    with pytest.raises(SourceFormatError):
        wikipedia_sp500.parse_api_response(b'{"error": {"code": "missingtitle"}}')


def test_revision_url_is_a_valid_permalink() -> None:
    url = wikipedia_sp500.revision_url(7)
    assert url == "https://en.wikipedia.org/w/index.php?title=List_of_S%26P_500_companies&oldid=7"
    assert parse_qs(urlsplit(url).query) == {"title": ["List_of_S&P_500_companies"], "oldid": ["7"]}


def test_sec_tickers_keep_file_order(tickers: list[sec_tickers.SecTicker]) -> None:
    assert [t.ticker for t in tickers[:3]] == ["AAPL", "GOOGL", "MSFT"]
    assert tickers[0] == sec_tickers.SecTicker(cik=320193, ticker="AAPL", title="Apple Inc.")


def test_sec_tickers_bad_shape() -> None:
    with pytest.raises(SourceFormatError):
        sec_tickers.parse_company_tickers(b'{"0": {"ticker": "X"}}')
