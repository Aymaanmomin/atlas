"""HTTP client that is polite to free public APIs: rate limit, retries, honest User-Agent."""

import logging
import time
from collections.abc import Callable
from typing import Any

import httpx

log = logging.getLogger(__name__)

RETRY_STATUSES = {429, 500, 502, 503, 504}
GENERIC_USER_AGENT = "atlas-collector/0.1 (non-commercial portfolio project)"


class PoliteClient:
    """GET-only client that spaces requests by `min_interval` seconds and retries transient failures
    with exponential backoff. `sleep`/`clock`/`transport` are injectable for tests."""

    def __init__(
        self,
        user_agent: str,
        *,
        min_interval: float,
        max_retries: int = 3,
        backoff: float = 2.0,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = httpx.Client(
            headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
            timeout=timeout,
            transport=transport,
            follow_redirects=True,
        )
        self._min_interval = min_interval
        self._max_retries = max_retries
        self._backoff = backoff
        self._sleep = sleep
        self._clock = clock
        self._last: float | None = None

    def _throttle(self) -> None:
        if self._last is not None:
            wait = self._min_interval - (self._clock() - self._last)
            if wait > 0:
                self._sleep(wait)
        self._last = self._clock()

    def get(self, url: str, params: dict[str, Any] | None = None) -> httpx.Response:
        attempt = 0
        while True:
            self._throttle()
            try:
                resp = self._client.get(url, params=params)
            except httpx.TransportError as exc:
                if attempt >= self._max_retries:
                    raise
                log.warning("GET %s failed (%s); retrying", url, exc)
            else:
                if resp.status_code not in RETRY_STATUSES or attempt >= self._max_retries:
                    resp.raise_for_status()
                    return resp
                log.warning("GET %s -> %d; retrying", url, resp.status_code)
            self._sleep(self._backoff**attempt)
            attempt += 1

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PoliteClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class MissingUserAgentError(RuntimeError):
    pass


def sec_client(user_agent: str | None, **kwargs: Any) -> PoliteClient:
    """SEC requires a User-Agent with contact details and allows at most 10 requests/second."""
    if not user_agent or "@" not in user_agent:
        raise MissingUserAgentError(
            "SEC_USER_AGENT must be set and include a contact email (see .env.example)"
        )
    return PoliteClient(user_agent, min_interval=0.11, **kwargs)


def wikipedia_client(**kwargs: Any) -> PoliteClient:
    return PoliteClient(GENERIC_USER_AGENT, min_interval=1.0, **kwargs)
