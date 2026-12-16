"""Which trading dates to request. Pure functions, so they are easy to test."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MARKET_TZ = ZoneInfo("America/New_York")
HISTORY_DAYS = 731  # ~2 years, the free plan's window
LOOKBACK_DAYS = 3  # re-fetch recent days to pick up late corrections


def latest_available_date(now: datetime) -> date:
    """Bars for day D are published after midnight ET: the newest complete day is yesterday (ET)."""
    return now.astimezone(MARKET_TZ).date() - timedelta(days=1)


def weekdays(start: date, end: date) -> list[date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def plan_incremental(latest_stored: date, latest_available: date) -> list[date]:
    """Oldest first: from a few days before the newest stored bar up to the newest available day."""
    return weekdays(latest_stored - timedelta(days=LOOKBACK_DAYS), latest_available)


def plan_backfill(stored: set[date], latest_available: date) -> list[date]:
    """Newest first, skipping dates already stored, so an interrupted backfill resumes and a
    history-boundary 403 ends the walk."""
    start = latest_available - timedelta(days=HISTORY_DAYS)
    return [d for d in reversed(weekdays(start, latest_available)) if d not in stored]
