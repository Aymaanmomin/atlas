"""Placeholder collector proving the CLI/scheduling wiring. Replaced by real collectors from M1."""

import argparse
import logging
import sys
from collections.abc import Sequence

from atlas_api import __version__ as api_version

from collectors._base import run

log = logging.getLogger("collectors.hello")


def collect(args: argparse.Namespace) -> int:
    log.info("hello from collectors (shared atlas_api %s, backfill=%s)", api_version, args.backfill)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return run("hello", "No-op collector used to verify wiring.", collect, argv)


if __name__ == "__main__":
    sys.exit(main())
