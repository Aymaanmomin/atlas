import logging

import pytest

from collectors import hello
from collectors._base import build_parser


def test_parser_defaults_to_incremental() -> None:
    args = build_parser("x", "d").parse_args([])
    assert args.backfill is False
    assert args.dry_run is False


def test_parser_accepts_backfill() -> None:
    assert build_parser("x", "d").parse_args(["--backfill"]).backfill is True


def test_hello_runs_and_exits_zero(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        assert hello.main(["--backfill"]) == 0
    assert "mode=backfill" in caplog.text
