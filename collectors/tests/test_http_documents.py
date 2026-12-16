from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
from atlas_api.db import SourceDocument
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from collectors.documents import FetchedDocument, record_document, save_raw
from collectors.http import MissingUserAgentError, PoliteClient, sec_client


class FakeTime:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.now += s


def client_with(
    handler: Callable[[httpx.Request], httpx.Response], fake: FakeTime, **kw: Any
) -> PoliteClient:
    return PoliteClient(
        "ua test@example.com",
        min_interval=0.5,
        transport=httpx.MockTransport(handler),
        sleep=fake.sleep,
        clock=fake.clock,
        **kw,
    )


def test_sends_user_agent_and_spaces_requests() -> None:
    seen: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req.headers["user-agent"])
        return httpx.Response(200, text="ok")

    fake = FakeTime()
    with client_with(handler, fake) as c:
        c.get("https://x.test/a")
        c.get("https://x.test/b")
    assert seen == ["ua test@example.com"] * 2
    assert fake.sleeps == [0.5]


def test_retries_429_then_succeeds() -> None:
    codes = iter([429, 503, 200])
    fake = FakeTime()
    with client_with(lambda req: httpx.Response(next(codes)), fake, backoff=2.0) as c:
        assert c.get("https://x.test").status_code == 200
    assert 1.0 in fake.sleeps and 2.0 in fake.sleeps  # 2**0, 2**1


def test_gives_up_after_max_retries() -> None:
    fake = FakeTime()
    with (
        client_with(lambda req: httpx.Response(503), fake, max_retries=2) as c,
        pytest.raises(httpx.HTTPStatusError),
    ):
        c.get("https://x.test")


def test_does_not_retry_404() -> None:
    calls = []
    fake = FakeTime()

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    with client_with(handler, fake) as c, pytest.raises(httpx.HTTPStatusError):
        c.get("https://x.test")
    assert len(calls) == 1


@pytest.mark.parametrize("ua", [None, "", "Atlas without email"])
def test_sec_client_requires_contact_email(ua: str | None) -> None:
    with pytest.raises(MissingUserAgentError):
        sec_client(ua)


def doc(content: bytes) -> FetchedDocument:
    return FetchedDocument("k", "https://x.test/doc", content, datetime(2026, 12, 15, tzinfo=UTC))


def test_record_document_dedupes_by_url_and_hash(session: Session) -> None:
    a = record_document(session, doc(b"v1"))
    assert record_document(session, doc(b"v1")).id == a.id
    assert record_document(session, doc(b"v2")).id != a.id
    assert session.scalar(select(func.count()).select_from(SourceDocument)) == 2


def test_save_raw(tmp_path: Path) -> None:
    path = save_raw(doc(b"hello"), root=tmp_path, suffix=".txt")
    assert path.read_bytes() == b"hello" and path.parent.name == "k"
