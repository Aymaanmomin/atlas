from datetime import date
from decimal import Decimal

from atlas_api.prices import RawBar, SplitEvent, split_adjust


def bar(d: date, price: str, volume: int = 100) -> RawBar:
    p = Decimal(price)
    return RawBar(d, p, p, p, p, volume)


def test_forward_split_divides_earlier_prices_and_multiplies_volume() -> None:
    bars = [bar(date(2026, 6, 9), "1000"), bar(date(2026, 6, 10), "100")]
    out = split_adjust(bars, [SplitEvent(date(2026, 6, 10), Decimal(1), Decimal(10))])
    assert out[0].close == Decimal("100.0000") and out[0].volume == 1000
    assert out[1] == bars[1]  # on/after the execution date: unchanged


def test_reverse_split() -> None:
    out = split_adjust(
        [bar(date(2026, 1, 14), "2")], [SplitEvent(date(2026, 1, 15), Decimal(5), Decimal(1))]
    )
    assert out[0].close == Decimal("10.0000") and out[0].volume == 20


def test_splits_compound_and_fractional_ratios_round_to_4dp() -> None:
    events = [
        SplitEvent(date(2025, 1, 1), Decimal(1), Decimal(2)),
        SplitEvent(date(2025, 10, 30), Decimal(1000), Decimal(1061)),  # spin-off style factor
    ]
    out = split_adjust([bar(date(2024, 12, 31), "212.20"), bar(date(2025, 6, 1), "106.10")], events)
    assert out[0].close == Decimal("100.0000")  # 212.20 / 2 / 1.061
    assert out[1].close == Decimal("100.0000")  # 106.10 / 1.061


def test_no_splits_is_identity() -> None:
    bars = [bar(date(2026, 1, 2), "1.2345")]
    assert split_adjust(bars, []) == bars


def test_close_to_close_change_across_a_split_is_the_real_return() -> None:
    # Raw $1,000 -> $105 across a 1-for-10 split is a +5% move, not -89.5%. The chart's
    # drag-to-measure computes changes from these adjusted closes.
    bars = [bar(date(2026, 6, 9), "1000"), bar(date(2026, 6, 11), "105")]
    first, last = split_adjust(bars, [SplitEvent(date(2026, 6, 10), Decimal(1), Decimal(10))])
    assert (last.close - first.close) / first.close == Decimal("0.05")
