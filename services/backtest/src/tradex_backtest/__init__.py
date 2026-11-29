"""Historical backtesting tools for TradeX."""

from .engine import BacktestResult, Bar, Trade, load_bars, run_backtest
from .strategies import moving_average_targets

__all__ = [
    "BacktestResult",
    "Bar",
    "Trade",
    "load_bars",
    "moving_average_targets",
    "run_backtest",
]
