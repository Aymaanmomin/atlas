from datetime import UTC, date, datetime

from collectors.prices.plan import (
    latest_available_date,
    plan_backfill,
    plan_incremental,
    weekdays,
)


def test_latest_available_respects_midnight_et_in_both_dst_states() -> None:
    # 23:30 ET on Tue 2026-12-15 (EST, UTC-5): Tuesday's bars aren't out yet -> Monday.
    assert latest_available_date(datetime(2026, 12, 16, 4, 30, tzinfo=UTC)) == date(2026, 12, 14)
    # 00:30 ET on Wed 2026-12-16 -> Tuesday is complete.
    assert latest_available_date(datetime(2026, 12, 16, 5, 30, tzinfo=UTC)) == date(2026, 12, 15)
    # Summer (EDT, UTC-4): 00:30 ET Wed 2026-07-15 is 04:30 UTC.
    assert latest_available_date(datetime(2026, 7, 15, 4, 30, tzinfo=UTC)) == date(2026, 7, 14)


def test_weekdays_skip_weekends() -> None:
    assert weekdays(date(2026, 12, 11), date(2026, 12, 15)) == [
        date(2026, 12, 11),
        date(2026, 12, 14),
        date(2026, 12, 15),
    ]


def test_incremental_includes_lookback() -> None:
    # Last stored Fri 12-11; 3-day lookback starts Tue 12-08.
    assert plan_incremental(date(2026, 12, 11), date(2026, 12, 15))[0] == date(2026, 12, 8)
    assert plan_incremental(date(2026, 12, 11), date(2026, 12, 15))[-1] == date(2026, 12, 15)


def test_backfill_is_newest_first_resumable_and_two_years() -> None:
    latest = date(2026, 12, 15)
    days = plan_backfill({date(2026, 12, 14)}, latest)
    assert days[0] == latest and date(2026, 12, 14) not in days
    assert days == sorted(days, reverse=True)
    assert days[-1] >= date(2024, 12, 14)
    assert 515 <= len(days) <= 525
