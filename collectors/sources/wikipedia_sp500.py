"""Current S&P 500 constituents from Wikipedia's "List of S&P 500 companies" (CC BY-SA).

Fetched through the MediaWiki parse API so each run is pinned to an exact page revision; that
revision's permanent link is the `source_url` stored with every row.
"""

import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup, Tag

from collectors.documents import FetchedDocument
from collectors.http import PoliteClient
from collectors.sources.errors import SourceFormatError

PAGE = "List_of_S&P_500_companies"
API_URL = "https://en.wikipedia.org/w/api.php"
KIND = "wikipedia_sp500"

REQUIRED_COLUMNS = {
    "symbol": "Symbol",
    "security": "Security",
    "sector": "GICS Sector",
    "industry": "GICS Sub-Industry",
    "date_added": "Date added",
    "cik": "CIK",
}


@dataclass(frozen=True)
class Constituent:
    symbol: str
    security: str
    sector: str
    industry: str
    date_added: date | None
    cik: int | None


def revision_url(revid: int) -> str:
    return "https://en.wikipedia.org/w/index.php?" + urlencode({"title": PAGE, "oldid": revid})


def fetch(client: PoliteClient) -> tuple[FetchedDocument, list[Constituent]]:
    params = {
        "action": "parse",
        "page": PAGE,
        "prop": "text|revid",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
    }
    resp = client.get(API_URL, params=params)
    revid, html = parse_api_response(resp.content)
    doc = FetchedDocument(
        kind=KIND,
        url=revision_url(revid),
        content=html.encode(),
        retrieved_at=datetime.now(UTC),
        content_type="text/html",
    )
    return doc, parse_constituents(html)


def parse_api_response(content: bytes) -> tuple[int, str]:
    try:
        parsed = json.loads(content)["parse"]
        return int(parsed["revid"]), str(parsed["text"])
    except (ValueError, KeyError, TypeError) as exc:
        raise SourceFormatError(f"unexpected MediaWiki response: {exc}") from exc


def _cell_text(cell: Tag) -> str:
    return re.sub(r"\s+", " ", cell.get_text(" ", strip=True)).strip()


def _parse_date(text: str) -> date | None:
    match = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    return date.fromisoformat(match.group(1)) if match else None


def _parse_cik(text: str) -> int | None:
    digits = re.sub(r"\D", "", text)
    return int(digits) if digits else None


def parse_constituents(html: str) -> list[Constituent]:
    table = BeautifulSoup(html, "html.parser").find("table", id="constituents")
    if not isinstance(table, Tag):
        raise SourceFormatError("constituents table not found")
    rows = table.find_all("tr")
    if not rows:
        raise SourceFormatError("constituents table is empty")

    headers = [_cell_text(th) for th in rows[0].find_all(["th", "td"])]
    index: dict[str, int] = {}
    for key, label in REQUIRED_COLUMNS.items():
        if label not in headers:
            raise SourceFormatError(f"column {label!r} missing; got {headers}")
        index[key] = headers.index(label)

    out: list[Constituent] = []
    for row in rows[1:]:
        cells = [_cell_text(td) for td in row.find_all(["td", "th"])]
        if len(cells) != len(headers):
            raise SourceFormatError(f"row has {len(cells)} cells, expected {len(headers)}: {cells}")
        out.append(
            Constituent(
                symbol=cells[index["symbol"]],
                security=cells[index["security"]],
                sector=cells[index["sector"]],
                industry=cells[index["industry"]],
                date_added=_parse_date(cells[index["date_added"]]),
                cik=_parse_cik(cells[index["cik"]]),
            )
        )
    return out
