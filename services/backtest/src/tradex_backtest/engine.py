"""A small, deterministic, long-only historical backtest engine."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class Bar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True)
class Trade:
    entry_time: datetime
    exit_time: datetime
    entry_price: float
    exit_price: float
    pnl: float


@dataclass(frozen=True)
class BacktestResult:
    initial_balance: float
    final_balance: float
    net_pnl: float
    max_drawdown: float
    trades: tuple[Trade, ...]


def _validate_ohlc(open_price: float, high: float, low: float, close: float) -> None:
    prices = (open_price, high, low, close)
    if any(not math.isfinite(price) or price <= 0 for price in prices):
        raise ValueError("OHLC prices must be finite positive numbers")
    if high < max(open_price, close) or low > min(open_price, close):
        raise ValueError(
            "high must be at least open and close; low must be at most open and close"
        )


def load_bars(path: str | Path) -> list[Bar]:
    """Load timezone-aware OHLC candle data from a CSV file."""
    bars: list[Bar] = []
    with Path(path).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        required_columns = {"timestamp", "open", "high", "low", "close"}
        if reader.fieldnames is None or not required_columns.issubset(
            reader.fieldnames
        ):
            raise ValueError(
                "CSV must contain 'timestamp', 'open', 'high', 'low', and 'close' columns"
            )

        for row_number, row in enumerate(reader, start=2):
            try:
                timestamp = datetime.fromisoformat(row["timestamp"])
                if timestamp.tzinfo is None or timestamp.utcoffset() is None:
                    raise ValueError("timestamp must include a timezone")
                timestamp = timestamp.astimezone(timezone.utc)
                open_price = float(row["open"])
                high = float(row["high"])
                low = float(row["low"])
                close = float(row["close"])
                _validate_ohlc(open_price, high, low, close)
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid CSV row {row_number}: {error}") from error

            if bars and timestamp <= bars[-1].timestamp:
                raise ValueError(
                    f"Invalid CSV row {row_number}: timestamps must be strictly increasing"
                )
            bars.append(
                Bar(
                    timestamp=timestamp,
                    open=open_price,
                    high=high,
                    low=low,
                    close=close,
                )
            )

    if len(bars) < 2:
        raise ValueError("CSV must contain at least two price bars")
    return bars


def run_backtest(
    bars: Iterable[Bar],
    targets: Iterable[int],
    *,
    initial_balance: float = 10_000.0,
    spread: float = 0.0,
    commission_per_unit: float = 0.0,
) -> BacktestResult:
    """Run a one-unit long/flat backtest, filling each signal on the next bar close."""
    bars = tuple(bars)
    targets = tuple(targets)
    if len(bars) < 2:
        raise ValueError("At least two price bars are required")
    if len(targets) != len(bars):
        raise ValueError("There must be one target per price bar")
    if any(target not in (0, 1) for target in targets):
        raise ValueError("Targets must be 0 (flat) or 1 (long)")
    if not math.isfinite(initial_balance) or initial_balance <= 0:
        raise ValueError("initial_balance must be a finite positive number")
    if not math.isfinite(spread) or spread < 0:
        raise ValueError("spread must be a finite non-negative number")
    if not math.isfinite(commission_per_unit) or commission_per_unit < 0:
        raise ValueError("commission_per_unit must be a finite non-negative number")
    for bar in bars:
        if bar.timestamp.tzinfo is None or bar.timestamp.utcoffset() is None:
            raise ValueError("Bar timestamps must include a timezone")
        _validate_ohlc(bar.open, bar.high, bar.low, bar.close)
    for previous, current in zip(bars, bars[1:]):
        if current.timestamp <= previous.timestamp:
            raise ValueError("Bar timestamps must be strictly increasing")

    balance = initial_balance
    position_entry: tuple[datetime, float] | None = None
    trades: list[Trade] = []
    equity_curve: list[float] = [initial_balance]
    half_spread = spread / 2

    for index in range(1, len(bars)):
        bar = bars[index]
        target = targets[index - 1]

        if position_entry is None and target == 1:
            entry_price = bar.close + half_spread
            balance -= commission_per_unit
            position_entry = (bar.timestamp, entry_price)
        elif position_entry is not None and target == 0:
            entry_time, entry_price = position_entry
            exit_price = bar.close - half_spread
            gross_pnl = exit_price - entry_price
            pnl = gross_pnl - 2 * commission_per_unit
            balance += gross_pnl - commission_per_unit
            trades.append(
                Trade(entry_time, bar.timestamp, entry_price, exit_price, pnl)
            )
            position_entry = None

        if position_entry is None:
            equity_curve.append(balance)
        else:
            _, entry_price = position_entry
            marked_exit = bar.close - half_spread
            equity_curve.append(balance + marked_exit - entry_price)

    if position_entry is not None:
        entry_time, entry_price = position_entry
        last_bar = bars[-1]
        exit_price = last_bar.close - half_spread
        gross_pnl = exit_price - entry_price
        pnl = gross_pnl - 2 * commission_per_unit
        balance += gross_pnl - commission_per_unit
        trades.append(Trade(entry_time, last_bar.timestamp, entry_price, exit_price, pnl))
        equity_curve[-1] = balance

    peak = initial_balance
    max_drawdown = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)

    return BacktestResult(
        initial_balance=initial_balance,
        final_balance=balance,
        net_pnl=balance - initial_balance,
        max_drawdown=max_drawdown,
        trades=tuple(trades),
    )
