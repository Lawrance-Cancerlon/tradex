"""Command-line entry point for running an example historical backtest."""

import argparse

from .engine import load_bars, run_backtest
from .strategies import moving_average_targets


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a simple historical backtest.")
    parser.add_argument(
        "csv", help="CSV file with timezone-aware timestamp and OHLC candle columns"
    )
    parser.add_argument("--fast-window", type=int, default=3)
    parser.add_argument("--slow-window", type=int, default=5)
    parser.add_argument(
        "--spread",
        type=float,
        default=0.0,
        help="Full bid/ask spread in price units",
    )
    parser.add_argument(
        "--commission-per-unit",
        type=float,
        default=0.0,
        help="Commission per one-unit transaction side, in account-currency units",
    )
    args = parser.parse_args()

    bars = load_bars(args.csv)
    targets = moving_average_targets(
        bars, fast_window=args.fast_window, slow_window=args.slow_window
    )
    result = run_backtest(
        bars,
        targets,
        spread=args.spread,
        commission_per_unit=args.commission_per_unit,
    )
    print(f"Bars: {len(bars)}")
    print(f"Closed trades: {len(result.trades)}")
    print(f"Net P&L: {result.net_pnl:.2f}")
    print(f"Final balance: {result.final_balance:.2f}")
    print(f"Maximum drawdown: {result.max_drawdown:.2f}")


if __name__ == "__main__":
    main()
