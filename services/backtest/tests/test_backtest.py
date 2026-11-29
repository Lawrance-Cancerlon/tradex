import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tradex_backtest.engine import Bar, load_bars, run_backtest
from tradex_backtest.strategies import moving_average_targets


class LoadBarsTests(unittest.TestCase):
    def test_rejects_close_only_csv(self) -> None:
        content = (
            "timestamp,close\n"
            "2026-01-01T00:00:00Z,100\n"
            "2026-01-01T01:00:00Z,101\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "open.*high.*low.*close"):
                load_bars(path)

    def test_loads_and_normalizes_timezone(self) -> None:
        content = (
            "timestamp,open,high,low,close\n"
            "2026-01-01T01:00:00+01:00,99,101,98,100\n"
            "2026-01-01T02:00:00+01:00,100,102,99,101\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(content, encoding="utf-8")
            bars = load_bars(path)

        self.assertEqual(bars[0].timestamp, datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual((bars[0].open, bars[0].high, bars[0].low), (99, 101, 98))
        self.assertEqual(bars[1].close, 101)

    def test_rejects_non_increasing_timestamps(self) -> None:
        content = (
            "timestamp,open,high,low,close\n"
            "2026-01-01T00:00:00Z,99,101,98,100\n"
            "2026-01-01T00:00:00Z,100,102,99,101\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "strictly increasing"):
                load_bars(path)

    def test_rejects_candle_with_invalid_high_low(self) -> None:
        content = (
            "timestamp,open,high,low,close\n"
            "2026-01-01T00:00:00Z,100,99,101,100\n"
            "2026-01-01T01:00:00Z,100,102,99,101\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prices.csv"
            path.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid CSV row 2"):
                load_bars(path)


class BacktestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bars = [
            Bar(datetime(2026, 1, day, tzinfo=timezone.utc), *prices)
            for day, prices in enumerate(
                (
                    (100, 101, 99, 100),
                    (100, 103, 99, 102),
                    (102, 103, 100, 101),
                    (101, 106, 100, 105),
                ),
                start=1,
            )
        ]

    def test_fills_next_bar_and_applies_spread_and_commission(self) -> None:
        result = run_backtest(
            self.bars,
            [1, 1, 0, 0],
            initial_balance=1_000,
            spread=2,
            commission_per_unit=0.5,
        )

        self.assertEqual(len(result.trades), 1)
        trade = result.trades[0]
        self.assertEqual(trade.entry_time, self.bars[1].timestamp)
        self.assertEqual(trade.exit_time, self.bars[3].timestamp)
        self.assertEqual(trade.entry_price, 103)
        self.assertEqual(trade.exit_price, 104)
        self.assertEqual(trade.pnl, 0)
        self.assertEqual(result.net_pnl, trade.pnl)
        self.assertEqual(result.final_balance, 1_000)

    def test_strategy_warmup_and_targets(self) -> None:
        targets = moving_average_targets(self.bars, fast_window=1, slow_window=2)
        self.assertEqual(targets, [0, 1, 0, 1])

    def test_rejects_invalid_targets(self) -> None:
        with self.assertRaisesRegex(ValueError, "one target per"):
            run_backtest(self.bars, [1])
        with self.assertRaisesRegex(ValueError, "Targets must"):
            run_backtest(self.bars, [0, 2, 0, 0])

    def test_rejects_naive_bar_timestamps(self) -> None:
        naive_bars = [
            Bar(datetime(2026, 1, day), 100, 101, 99, 100) for day in (1, 2)
        ]
        with self.assertRaisesRegex(ValueError, "include a timezone"):
            run_backtest(naive_bars, [0, 0])


if __name__ == "__main__":
    unittest.main()
