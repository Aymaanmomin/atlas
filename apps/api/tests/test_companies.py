from fastapi.testclient import TestClient

from atlas_api.routes.caching import EOD_CACHE_CONTROL


def tickers(client: TestClient, q: str) -> list[str]:
    resp = client.get("/api/v1/search", params={"q": q})
    assert resp.status_code == 200
    return [r["ticker"] for r in resp.json()]


def test_search_ranks_exact_ticker_then_prefix_then_name(client: TestClient) -> None:
    assert tickers(client, "goog") == ["GOOG", "GOOGL"]
    assert tickers(client, "nv")[0] == "NVDA"
    # Same rank: larger latest dollar volume first (GOOGL has a bar, GOOG none).
    assert tickers(client, "goo") == ["GOOGL", "GOOG"]
    assert tickers(client, "alphabet") == ["GOOGL", "GOOG"]
    assert tickers(client, "berk") == ["BRK.B"]


def test_search_excludes_former_members_and_escapes_wildcards(client: TestClient) -> None:
    assert tickers(client, "gone") == []
    # Unescaped, "%" and "_" would match every company; escaped, only the name containing them.
    assert tickers(client, "%") == ["NEWT"]
    assert tickers(client, "_") == ["NEWT"]
    assert tickers(client, "fun_co") == ["NEWT"]


def test_search_validates_and_caches(client: TestClient) -> None:
    assert client.get("/api/v1/search", params={"q": ""}).status_code == 422
    resp = client.get("/api/v1/search", params={"q": "nvda"})
    assert resp.headers["cache-control"] == EOD_CACHE_CONTROL
    assert resp.json()[0] == {
        "ticker": "NVDA",
        "cik": 1045810,
        "name": "Nvidia",
        "sector": "Information Technology",
        "last_date": "2026-12-15",
        "last_close": 100.0,
        "change_pct": 0.0,
    }


def moves(client: TestClient, q: str) -> dict[str, tuple[float | None, float | None]]:
    rows = client.get("/api/v1/search", params={"q": q}).json()
    return {r["ticker"]: (r["last_close"], r["change_pct"]) for r in rows}


def test_search_daily_change_is_split_adjusted(client: TestClient) -> None:
    # GOOGL went $400 -> $210 raw across a 1->2 split: +5%, not -47.5%.
    assert moves(client, "googl")["GOOGL"] == (210.0, 5.0)


def test_search_daily_change_null_without_two_bars(client: TestClient) -> None:
    assert moves(client, "brk")["BRK.B"] == (500.0, None)  # one bar
    assert moves(client, "goog")["GOOG"] == (None, None)  # no bars


def test_company_detail(client: TestClient) -> None:
    body = client.get("/api/v1/companies/goog").json()
    assert body["cik"] == 1652044 and body["ticker"] == "GOOG" and body["share_class"] == "C"
    assert body["primary_ticker"] == "GOOGL" and body["tickers"] == ["GOOG", "GOOGL"]
    assert body["in_sp500"] is True


def test_company_accepts_dash_tickers_and_404s(client: TestClient) -> None:
    assert client.get("/api/v1/companies/BRK-B").json()["cik"] == 1067983
    assert client.get("/api/v1/companies/NOPE").status_code == 404
    assert client.get("/api/v1/companies/OLDT").status_code == 404  # not a current ticker


def test_prices_are_split_adjusted_and_ranged(client: TestClient) -> None:
    body = client.get("/api/v1/companies/NVDA/prices", params={"range": "2Y"}).json()
    assert body["as_of"] == "2026-12-15" and body["adjustment"] == "split"
    closes = {b["date"]: b["close"] for b in body["bars"]}
    assert closes["2026-06-09"] == 100.0  # raw 1000 before the 1->10 split
    assert closes["2026-06-10"] == 100.0
    assert body["bars"][0]["date"] > "2024-12-14"
    vol = {b["date"]: b["volume"] for b in body["bars"]}
    assert vol["2026-06-09"] == 10000 and vol["2026-06-10"] == 1000

    one_month = client.get("/api/v1/companies/NVDA/prices", params={"range": "1M"}).json()["bars"]
    assert one_month[0]["date"] > "2026-11-14" and one_month[-1]["date"] == "2026-12-15"
    assert client.get("/api/v1/companies/NVDA/prices", params={"range": "5Y"}).status_code == 422


def test_prices_follow_a_rename(client: TestClient) -> None:
    bars = client.get("/api/v1/companies/NEWT/prices", params={"range": "6M"}).json()["bars"]
    assert bars[0]["date"] == "2026-11-02" and bars[0]["close"] == 20.0  # from OLDT
    assert bars[-1]["close"] == 21.0


def test_prices_empty_when_no_data(client: TestClient) -> None:
    body = client.get("/api/v1/companies/GOOG/prices").json()
    assert body == {
        "ticker": "GOOG",
        "range": "1Y",
        "as_of": None,
        "adjustment": "split",
        "bars": [],
    }
