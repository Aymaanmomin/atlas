"""Split adjustment, applied when bars are read (bars are stored raw)."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

FOUR_DP = Decimal("0.0001")


@dataclass(frozen=True)
class RawBar:
    trade_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


@dataclass(frozen=True)
class SplitEvent:
    execution_date: date
    split_from: Decimal
    split_to: Decimal


def split_adjust(bars: Sequence[RawBar], splits: Iterable[SplitEvent]) -> list[RawBar]:
    """Express every bar in today's share basis: a bar before a 1->10 split has its prices divided
    by 10 and its volume multiplied by 10. Bars on/after the execution date are unchanged."""
    events = sorted(splits, key=lambda s: s.execution_date)
    out: list[RawBar] = []
    for bar in bars:
        factor = Decimal(1)
        for s in events:
            if s.execution_date > bar.trade_date:
                factor *= s.split_to / s.split_from
        if factor == 1:
            out.append(bar)
            continue
        out.append(
            RawBar(
                trade_date=bar.trade_date,
                open=(bar.open / factor).quantize(FOUR_DP, ROUND_HALF_UP),
                high=(bar.high / factor).quantize(FOUR_DP, ROUND_HALF_UP),
                low=(bar.low / factor).quantize(FOUR_DP, ROUND_HALF_UP),
                close=(bar.close / factor).quantize(FOUR_DP, ROUND_HALF_UP),
                volume=int((bar.volume * factor).to_integral_value(ROUND_HALF_UP)),
            )
        )
    return out
