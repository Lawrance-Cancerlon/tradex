"""Built-in example strategies."""

from collections.abc import Sequence

from .engine import Bar


def moving_average_targets(
    bars: Sequence[Bar], *, fast_window: int, slow_window: int
) -> list[int]:
    """Return long/flat targets from a simple moving-average comparison."""
    if fast_window < 1 or slow_window < 1:
        raise ValueError("Moving-average windows must be positive")
    if fast_window >= slow_window:
        raise ValueError("fast_window must be smaller than slow_window")

    closes = [bar.close for bar in bars]
    targets = [0] * len(closes)
    for index in range(slow_window - 1, len(closes)):
        fast_average = sum(closes[index - fast_window + 1 : index + 1]) / fast_window
        slow_average = sum(closes[index - slow_window + 1 : index + 1]) / slow_window
        targets[index] = int(fast_average > slow_average)
    return targets
