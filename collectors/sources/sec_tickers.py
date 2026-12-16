"""SEC's ticker -> CIK map (https://www.sec.gov/files/company_tickers.json)."""

import json
from dataclasses import dataclass
from datetime import UTC, datetime

from collectors.documents import FetchedDocument
from collectors.http import PoliteClient
from collectors.sources.errors import SourceFormatError

URL = "https://www.sec.gov/files/company_tickers.json"
KIND = "sec_company_tickers"


@dataclass(frozen=True)
class SecTicker:
    cik: int
    ticker: str
    title: str


def fetch(client: PoliteClient) -> tuple[FetchedDocument, list[SecTicker]]:
    resp = client.get(URL)
    doc = FetchedDocument(
        kind=KIND,
        url=URL,
        content=resp.content,
        retrieved_at=datetime.now(UTC),
        content_type="application/json",
    )
    return doc, parse_company_tickers(resp.content)


def parse_company_tickers(content: bytes) -> list[SecTicker]:
    """Returns entries in file order (the keys are "0", "1", ...)."""
    try:
        data = json.loads(content)
        items = sorted(data.items(), key=lambda kv: int(kv[0]))
        return [
            SecTicker(cik=int(v["cik_str"]), ticker=str(v["ticker"]).upper(), title=str(v["title"]))
            for _, v in items
        ]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise SourceFormatError(f"unexpected company_tickers.json shape: {exc}") from exc
