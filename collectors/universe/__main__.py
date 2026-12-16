"""Load the current S&P 500 universe.

    uv run python -m collectors.universe [--dry-run]

Fetches Wikipedia's constituents table and SEC's company_tickers.json, maps every constituent to a
CIK, prints a mapping report, and applies the result in one transaction. Sanity checks abort the run
before anything is written if a source looks broken.
"""

import argparse
import logging
import sys
from collections.abc import Sequence
from zoneinfo import ZoneInfo

from atlas_api.config import get_settings
from atlas_api.db.session import session_factory
from sqlalchemy.orm import Session

from collectors._base import run
from collectors.documents import FetchedDocument, record_document, save_raw
from collectors.http import sec_client, wikipedia_client
from collectors.sources import sec_tickers, wikipedia_sp500
from collectors.sources.sec_tickers import SecTicker
from collectors.sources.wikipedia_sp500 import Constituent
from collectors.universe.load import LoadStats, Provenance, apply
from collectors.universe.resolve import Resolution, resolve

log = logging.getLogger("collectors.universe")

MIN_CONSTITUENTS, MAX_CONSTITUENTS = 490, 520
MAX_UNMAPPED = 10
MARKET_TZ = ZoneInfo("America/New_York")


class SanityCheckError(RuntimeError):
    pass


def check_sources(constituents: list[Constituent], tickers: list[SecTicker]) -> None:
    if not MIN_CONSTITUENTS <= len(constituents) <= MAX_CONSTITUENTS:
        raise SanityCheckError(
            f"{len(constituents)} constituents; expected {MIN_CONSTITUENTS}-{MAX_CONSTITUENTS}"
        )
    if len(tickers) < 5000:
        raise SanityCheckError(f"SEC ticker file has only {len(tickers)} entries")


def load_universe(
    session: Session,
    wiki_doc: FetchedDocument,
    constituents: list[Constituent],
    sec_doc: FetchedDocument,
    tickers: list[SecTicker],
) -> tuple[Resolution, LoadStats]:
    """Resolve and apply (no commit). Raises SanityCheckError if too many rows fail to map."""
    res = resolve(constituents, tickers)
    if len(res.unmapped) > MAX_UNMAPPED:
        raise SanityCheckError(f"{len(res.unmapped)} constituents unmapped (max {MAX_UNMAPPED})")
    record_document(session, wiki_doc)
    record_document(session, sec_doc)
    prov = Provenance(
        as_of=wiki_doc.retrieved_at.astimezone(MARKET_TZ).date(),
        retrieved_at=wiki_doc.retrieved_at,
        constituents_url=wiki_doc.url,
        tickers_url=sec_doc.url,
    )
    return res, apply(session, res, prov)


def report(res: Resolution, stats: LoadStats | None) -> None:
    log.info(
        "mapped %d securities -> %d companies; unmapped %d; conflicts %d",
        len(res.securities),
        len(res.companies),
        len(res.unmapped),
        len(res.conflicts),
    )
    for method, n in sorted(res.method_counts.items()):
        log.info("  method %-42s %d", method, n)
    for u in res.unmapped:
        log.warning(
            "UNMAPPED %s (%s) wikipedia_cik=%s: %s", u.symbol, u.security, u.wikipedia_cik, u.reason
        )
    for c in res.conflicts:
        log.warning(
            "CIK CONFLICT %s: SEC=%d Wikipedia=%d (SEC used)", c.ticker, c.sec_cik, c.wikipedia_cik
        )
    if stats is not None:
        log.info("changes: %s", ", ".join(f"{k}={v}" for k, v in vars(stats).items()))


def collect(args: argparse.Namespace) -> int:
    if args.backfill:
        log.info("--backfill has no effect: the universe is a current snapshot")
    settings = get_settings()
    with wikipedia_client() as wc:
        wiki_doc, constituents = wikipedia_sp500.fetch(wc)
    with sec_client(settings.sec_user_agent) as sc:
        sec_doc, tickers = sec_tickers.fetch(sc)
    log.info(
        "raw saved: %s, %s", save_raw(wiki_doc, suffix=".html"), save_raw(sec_doc, suffix=".json")
    )
    log.info(
        "source %s (%d constituents), %d SEC tickers", wiki_doc.url, len(constituents), len(tickers)
    )

    try:
        check_sources(constituents, tickers)
    except SanityCheckError as exc:
        log.error("aborting, nothing written: %s", exc)
        return 2

    with session_factory()() as session:
        try:
            res, stats = load_universe(session, wiki_doc, constituents, sec_doc, tickers)
        except SanityCheckError as exc:
            session.rollback()
            report(resolve(constituents, tickers), None)
            log.error("aborting, nothing written: %s", exc)
            return 2
        report(res, stats)
        if args.dry_run:
            session.rollback()
            log.info("dry run: rolled back")
        else:
            session.commit()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run("universe", "Load current S&P 500 constituents mapped to SEC CIKs.", collect, argv)


if __name__ == "__main__":
    sys.exit(main())
