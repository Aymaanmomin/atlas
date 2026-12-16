"""Load end-of-day bars for S&P 500 securities.

    uv run python -m collectors.prices               # nightly: last few days up to yesterday (ET)
    uv run python -m collectors.prices --backfill    # ~2 years, newest first, resumable
    options: --dry-run, --save-raw, --max-days N

Each trading day is one request (every US stock) and one transaction, so an interrupted backfill
keeps what it loaded. Splits for the window are refreshed at the end of every run.
"""

import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from atlas_api.config import get_settings
from atlas_api.db.session import session_factory
from sqlalchemy.orm import Session, sessionmaker

from collectors._base import build_parser, run
from collectors.documents import record_document, save_raw
from collectors.http import PoliteClient
from collectors.prices.load import (
    latest_stored_date,
    sp500_ticker_map,
    stored_dates,
    upsert_bars,
    upsert_splits,
)
from collectors.prices.plan import (
    HISTORY_DAYS,
    latest_available_date,
    plan_backfill,
    plan_incremental,
)
from collectors.sources.massive import DayStatus, fetch_grouped_daily, fetch_splits, massive_client

log = logging.getLogger("collectors.prices")


def run_prices(
    sessions: sessionmaker[Session],
    client: PoliteClient,
    *,
    backfill: bool,
    now: datetime,
    dry_run: bool = False,
    save: bool = False,
    max_days: int | None = None,
) -> int:
    with sessions() as session:
        ticker_map = sp500_ticker_map(session)
        if not ticker_map:
            log.error("no S&P 500 securities in the database; run collectors.universe first")
            return 2
        latest = latest_available_date(now)
        if backfill:
            days = plan_backfill(stored_dates(session), latest)
        else:
            last = latest_stored_date(session)
            if last is None:
                log.error("no prices stored yet; run with --backfill first")
                return 2
            days = plan_incremental(last, latest)
    if max_days is not None:
        days = days[:max_days]
    log.info(
        "%d S&P securities; %d dates to fetch (newest available %s)",
        len(ticker_map),
        len(days),
        latest,
    )

    loaded = empty = 0
    for day in days:
        result = fetch_grouped_daily(client, day, today=now.date())
        if result.status is DayStatus.BEYOND_HISTORY:
            log.info("reached the start of available history at %s; stopping", day)
            break
        if result.doc is None or result.status is DayStatus.EMPTY:
            log.info("%s: no bars (market closed)", day)
            empty += 1
            continue
        if save:
            save_raw(result.doc, suffix=".json")
        with sessions() as session:
            doc = record_document(session, result.doc)
            n = upsert_bars(session, day, result.bars, ticker_map, doc)
            missing = len(ticker_map) - n
            log.info(
                "%s: %d bars stored%s",
                day,
                n,
                f" ({missing} S&P tickers absent)" if missing else "",
            )
            if dry_run:
                session.rollback()
            else:
                session.commit()
        loaded += 1

    since = latest - timedelta(days=HISTORY_DAYS)
    split_count = 0
    with sessions() as session:
        for page, splits in fetch_splits(client, since):
            record_document(session, page)
            if save:
                save_raw(page, suffix=".json")
            split_count += upsert_splits(
                session, splits, set(ticker_map), page.url, page.retrieved_at
            )
        if dry_run:
            session.rollback()
        else:
            session.commit()
    log.info(
        "done: %d days loaded, %d closed, %d S&P splits since %s%s",
        loaded,
        empty,
        split_count,
        since,
        " (dry run, rolled back)" if dry_run else "",
    )
    return 0


def collect(args: argparse.Namespace) -> int:
    settings = get_settings()
    with massive_client(settings.massive_api_key) as client:
        return run_prices(
            session_factory(),
            client,
            backfill=args.backfill,
            now=datetime.now(UTC),
            dry_run=args.dry_run,
            save=args.save_raw,
            max_days=args.max_days,
        )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser("prices", "Load daily bars for S&P 500 securities from Massive.")
    parser.add_argument("--save-raw", action="store_true", help="keep responses in data/raw/")
    parser.add_argument("--max-days", type=int, default=None, help="fetch at most N dates")
    return run("prices", "", collect, argv, parser=parser)


if __name__ == "__main__":
    sys.exit(main())
