"""Shared CLI plumbing so every collector has the same flags, logging and exit codes."""

import argparse
import logging
from collections.abc import Callable, Sequence

log = logging.getLogger("collectors")

CollectorFn = Callable[[argparse.Namespace], int]


def build_parser(name: str, description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=f"python -m collectors.{name}", description=description)
    parser.add_argument(
        "--backfill",
        action="store_true",
        help="load full history instead of the incremental nightly window",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="fetch and parse but do not write to the database"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    return parser


def run(name: str, description: str, fn: CollectorFn, argv: Sequence[str] | None = None) -> int:
    args = build_parser(name, description).parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    mode = "backfill" if args.backfill else "incremental"
    log.info("collector=%s mode=%s dry_run=%s start", name, mode, args.dry_run)
    code = fn(args)
    log.info("collector=%s exit=%d", name, code)
    return code
