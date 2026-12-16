"""Massive (formerly Polygon.io) Stocks Basic: grouped daily bars and splits.

Free-plan rules this module encodes:
- 5 requests/minute -> one request every 12.5 s; a 429 waits at least 60 s.
- A day's bars exist only after midnight ET.
- Only ~2 years of history. A 403 for an old date is the start of available history, not an error.
- The API key travels in the Authorization header, never the URL, so it can't leak into logs or
  stored `source_url`s.
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Any

from collectors.documents import FetchedDocument
from collectors.http import GENERIC_USER_AGENT, PoliteClient, redact_url
from collectors.sources.errors import SourceFormatError
from collectors.universe.resolve import canonical_ticker

log = logging.getLogger(__name__)

BASE_URL = "https://api.massive.com"
KIND_GROUPED = "massive_grouped_daily"
KIND_SPLITS = "massive_splits"
MIN_INTERVAL = 12.5  # seconds; 4.8 requests/minute
RATE_LIMIT_WAIT = 60.0
# A 403 means "outside the plan's history window" when Massive says so, or for dates at least
# this old. A 403 on a recent date means something else is wrong (bad key, plan change): fail.
HISTORY_BOUNDARY_MIN_AGE = timedelta(days=700)
ENTITLEMENT_MESSAGE = "past historical entitlements"


class MissingApiKeyError(RuntimeError):
    pass


class DayStatus(StrEnum):
    OK = "ok"
    EMPTY = "empty"  # weekend/holiday: request succeeded with no bars
    BEYOND_HISTORY = "beyond_history"


@dataclass(frozen=True)
class Bar:
    ticker: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    vwap: Decimal | None
    transactions: int | None


@dataclass(frozen=True)
class GroupedDay:
    day: date
    status: DayStatus
    doc: FetchedDocument | None = None
    bars: list[Bar] = field(default_factory=list)


@dataclass(frozen=True)
class Split:
    ticker: str
    execution_date: date
    split_from: Decimal
    split_to: Decimal
    adjustment_type: str | None = None


def massive_client(api_key: str | None, **kwargs: Any) -> PoliteClient:
    if not api_key:
        raise MissingApiKeyError("MASSIVE_API_KEY is not set (see .env.example)")
    return PoliteClient(
        GENERIC_USER_AGENT,
        min_interval=MIN_INTERVAL,
        rate_limit_wait=RATE_LIMIT_WAIT,
        headers={"Authorization": f"Bearer {api_key}"},
        **kwargs,
    )


def grouped_daily_url(day: date) -> str:
    # adjusted=false: Atlas stores raw bars and applies splits when reading.
    return f"{BASE_URL}/v2/aggs/grouped/locale/us/market/stocks/{day.isoformat()}?adjusted=false"


def splits_url(since: date) -> str:
    return (
        f"{BASE_URL}/stocks/v1/splits?execution_date.gte={since.isoformat()}"
        "&limit=5000&sort=execution_date.asc"
    )


def _json(content: bytes) -> dict[str, Any]:
    try:
        data = json.loads(content, parse_float=Decimal)  # exact decimals, never binary floats
    except ValueError as exc:
        raise SourceFormatError(f"invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise SourceFormatError("expected a JSON object")
    return data


def _dec(value: Any) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def parse_grouped_daily(content: bytes) -> list[Bar]:
    data = _json(content)
    if data.get("status") not in ("OK", "DELAYED"):
        raise SourceFormatError(f"unexpected status {data.get('status')!r}")
    bars: list[Bar] = []
    for r in data.get("results") or []:
        try:
            if r.get("otc"):
                continue
            bars.append(
                Bar(
                    ticker=canonical_ticker(str(r["T"])),
                    open=_dec(r["o"]),
                    high=_dec(r["h"]),
                    low=_dec(r["l"]),
                    close=_dec(r["c"]),
                    volume=int(_dec(r["v"])),
                    vwap=_dec(r["vw"]) if r.get("vw") is not None else None,
                    transactions=int(r["n"]) if r.get("n") is not None else None,
                )
            )
        except (KeyError, TypeError, ArithmeticError) as exc:
            raise SourceFormatError(f"bad bar {r!r}: {exc}") from exc
    return bars


def parse_splits(content: bytes) -> tuple[list[Split], str | None]:
    data = _json(content)
    if data.get("status") not in ("OK", None):
        raise SourceFormatError(f"unexpected status {data.get('status')!r}")
    out: list[Split] = []
    for r in data.get("results") or []:
        try:
            out.append(
                Split(
                    ticker=canonical_ticker(str(r["ticker"])),
                    execution_date=date.fromisoformat(str(r["execution_date"])),
                    split_from=_dec(r["split_from"]),
                    split_to=_dec(r["split_to"]),
                    adjustment_type=r.get("adjustment_type"),
                )
            )
        except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
            raise SourceFormatError(f"bad split {r!r}: {exc}") from exc
    next_url = data.get("next_url")
    return out, str(next_url) if next_url else None


def is_history_boundary(body: bytes, day: date, today: date) -> bool:
    try:
        message = str(json.loads(body).get("message", ""))
    except (ValueError, AttributeError):
        message = ""
    return ENTITLEMENT_MESSAGE in message or today - day >= HISTORY_BOUNDARY_MIN_AGE


def fetch_grouped_daily(client: PoliteClient, day: date, today: date) -> GroupedDay:
    url = grouped_daily_url(day)
    resp = client.get(url, passthrough=frozenset({403}))
    if resp.status_code == 403:
        if is_history_boundary(resp.content, day, today):
            log.info("history boundary: %s is outside the plan's window (403)", day)
            return GroupedDay(day, DayStatus.BEYOND_HISTORY)
        resp.raise_for_status()
    doc = FetchedDocument(
        kind=KIND_GROUPED,
        url=redact_url(url),
        content=resp.content,
        retrieved_at=datetime.now(UTC),
        content_type="application/json",
    )
    bars = parse_grouped_daily(resp.content)
    return GroupedDay(day, DayStatus.OK if bars else DayStatus.EMPTY, doc, bars)


def fetch_splits(client: PoliteClient, since: date) -> list[tuple[FetchedDocument, list[Split]]]:
    pages: list[tuple[FetchedDocument, list[Split]]] = []
    url: str | None = splits_url(since)
    while url:
        resp = client.get(url)
        doc = FetchedDocument(
            kind=KIND_SPLITS,
            url=redact_url(url),
            content=resp.content,
            retrieved_at=datetime.now(UTC),
            content_type="application/json",
        )
        splits, url = parse_splits(resp.content)
        pages.append((doc, splits))
    return pages
