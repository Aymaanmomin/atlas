import json
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
import pytest

from collectors.http import PoliteClient, redact_url
from collectors.sources.errors import SourceFormatError
from collectors.sources.massive import (
    DayStatus,
    MissingApiKeyError,
    fetch_grouped_daily,
    fetch_splits,
    is_history_boundary,
    massive_client,
    parse_grouped_daily,
    parse_splits,
)
from collectors.tests.conftest import FIXTURES

GROUPED = (FIXTURES / "massive_grouped_daily_2026-12-15.json").read_bytes()
SPLITS = (FIXTURES / "massive_splits_since_2024-12-14.json").read_bytes()
FORBIDDEN = (FIXTURES / "massive_403_beyond_history.json").read_bytes()
KEY = "test-key-123"


def client(handler: Callable[[httpx.Request], httpx.Response], **kw: Any) -> PoliteClient:
    return massive_client(KEY, transport=httpx.MockTransport(handler), sleep=lambda s: None, **kw)


def test_parses_recorded_grouped_daily_with_exact_decimals() -> None:
    bars = {b.ticker: b for b in parse_grouped_daily(GROUPED)}
    assert len(bars) == 508  # 503 S&P + 5 others kept in the fixture
    assert "BRK.B" in bars and "GOOG" in bars and "GOOGL" in bars
    raw = next(r for r in json.loads(GROUPED, parse_float=Decimal)["results"] if r["T"] == "AAPL")
    aapl = bars["AAPL"]
    assert aapl.close == raw["c"] and isinstance(aapl.close, Decimal)
    assert isinstance(aapl.volume, int) and aapl.volume == int(raw["v"])


def test_skips_otc_and_rejects_bad_status() -> None:
    body = {
        "status": "OK",
        "results": [{"T": "X", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1, "otc": True}],
    }
    assert parse_grouped_daily(json.dumps(body).encode()) == []
    with pytest.raises(SourceFormatError):
        parse_grouped_daily(b'{"status": "ERROR"}')


def test_holiday_has_no_results() -> None:
    assert parse_grouped_daily(b'{"status": "OK", "resultsCount": 0}') == []


def test_parses_recorded_splits() -> None:
    splits, next_url = parse_splits(SPLITS)
    assert next_url is None
    nflx = next(s for s in splits if s.ticker == "NFLX")
    assert nflx.execution_date == date(2025, 11, 17)
    assert (nflx.split_from, nflx.split_to) == (Decimal("1.0"), Decimal("10.0"))
    assert nflx.adjustment_type == "forward_split"
    assert {s.adjustment_type for s in splits} >= {
        "forward_split",
        "reverse_split",
        "stock_dividend",
    }


def test_key_goes_in_header_never_in_url() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, content=GROUPED)

    with client(handler) as c:
        day = fetch_grouped_daily(c, date(2026, 12, 15), today=date(2026, 12, 16))
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"
    assert KEY not in str(seen[0].url)
    assert day.status is DayStatus.OK and day.doc is not None
    assert KEY not in day.doc.url and day.doc.url.endswith("/2026-12-15?adjusted=false")


def test_redact_url_strips_credentials() -> None:
    assert redact_url("https://x.test/a?apiKey=s3cret&cursor=2") == "https://x.test/a?cursor=2"


def test_missing_key_fails_fast() -> None:
    with pytest.raises(MissingApiKeyError):
        massive_client(None)


def test_recorded_403_is_the_history_boundary_without_retry() -> None:
    calls: list[int] = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(403, content=FORBIDDEN)

    with client(handler) as c:
        day = fetch_grouped_daily(c, date(2024, 11, 15), today=date(2026, 12, 16))
    assert day.status is DayStatus.BEYOND_HISTORY and day.doc is None
    assert calls == [1]  # no retries


def test_403_on_a_recent_date_without_entitlement_message_is_an_error() -> None:
    with (
        client(
            lambda req: httpx.Response(
                403, json={"status": "NOT_AUTHORIZED", "message": "Unknown API Key"}
            )
        ) as c,
        pytest.raises(httpx.HTTPStatusError),
    ):
        fetch_grouped_daily(c, date(2026, 12, 15), today=date(2026, 12, 16))


@pytest.mark.parametrize(
    ("body", "day", "expected"),
    [
        (FORBIDDEN, date(2026, 12, 1), True),  # Massive says so explicitly
        (b'{"message": "nope"}', date(2024, 11, 1), True),  # old enough
        (b'{"message": "Unknown API Key"}', date(2026, 12, 1), False),
        (b"not json", date(2026, 12, 1), False),
    ],
)
def test_is_history_boundary(body: bytes, day: date, expected: bool) -> None:
    assert is_history_boundary(body, day, today=date(2026, 12, 16)) is expected


def test_429_waits_at_least_a_minute() -> None:
    codes = iter([429, 200])
    sleeps: list[float] = []
    handler = lambda req: httpx.Response(next(codes), content=GROUPED)  # noqa: E731
    with massive_client(KEY, transport=httpx.MockTransport(handler), sleep=sleeps.append) as c:
        fetch_grouped_daily(c, date(2026, 12, 15), today=date(2026, 12, 16))
    assert max(sleeps) >= 60


def test_splits_follow_next_url_and_redact_it() -> None:
    page1 = json.dumps(
        {
            "status": "OK",
            "results": [],
            "next_url": "https://api.massive.com/stocks/v1/splits?cursor=abc&apiKey=leak",
        }
    )

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=SPLITS if "cursor" in str(req.url) else page1.encode())

    with client(handler) as c:
        pages = fetch_splits(c, date(2024, 12, 14))
    assert len(pages) == 2
    assert all("leak" not in doc.url for doc, _ in pages)
    assert len(pages[1][1]) == 28
