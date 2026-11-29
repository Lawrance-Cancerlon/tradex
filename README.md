# TradeX

TradeX is a forex portfolio management project for researching, monitoring, and
running algorithmic trading strategies. The initial focus includes instruments
such as XAUUSD, subject to the selected broker's symbol definitions and trading
conditions.

> **Status:** Early planning/scaffolding. Features and integrations described
> here are intended direction, not a statement that they are already implemented.

## Project goals

- Display live and historical market data with charts.
- Develop and test versioned trading strategies.
- Support backtesting and paper trading before live deployment.
- Track portfolios, positions, orders, and execution events.
- Apply risk checks before any order reaches a broker.

## Planned architecture

```text
Market-data provider
        │
        ▼
Market-data service ──► event stream ──► strategy runner
                                             │ order intent
                                             ▼
                                      risk checks
                                             │ approved order
                                             ▼
                                        execution
                                             │
                                             ▼
                                           broker

Web dashboard ──► API ──► configuration, portfolio, and monitoring
```

Strategies should emit order intents rather than submit broker orders directly.
The risk and execution components remain separate from strategy code.

## Planned technology

- **Web app:** React and TypeScript
- **Backend API:** Python and FastAPI
- **Persistence:** PostgreSQL
- **Market-data and service messaging:** provider adapters and a message broker
- **Charts and code editor:** a browser charting library and Monaco Editor
- **Local development:** Docker Compose

Specific providers, libraries, and deployment choices are still to be selected.

## Repository layout

```text
apps/web/                 Web dashboard
services/api/             HTTP API and application configuration
services/market-data/     Provider connections and normalized market events
services/strategy-runner/ Isolated strategy execution
services/risk/            Portfolio and order risk checks
services/execution/       Broker orders and reconciliation
packages/contracts/       Shared API and event schemas
strategies/examples/      Example strategies
migrations/               Database migrations
tests/                    Unit and integration tests
infra/                    Local development and deployment configuration
```

This layout is a target structure; folders and services may be introduced
incrementally as the project is implemented.

## Private remote access

The web app should be reachable from the owner's phone and PC over the internet
without requiring a VPN, while remaining unavailable to unauthenticated users.
A possible deployment is to run the app on a private host and use an outbound
tunnel with an identity-aware access gateway (for example, Cloudflare Tunnel
and Access). The tunnel and access provider are not yet selected.

Require HTTPS and strong authentication, preferably with multi-factor
authentication. Keep the database, message broker, and internal service
endpoints off the public internet; only expose the protected web entry point.
Store credentials and signing keys outside the repository, and do not expose
broker secrets to the browser.

## Development

The first backend MVP is a dependency-free historical backtester. It accepts
OHLC candlesticks in a CSV with timezone-aware `timestamp`, `open`, `high`,
`low`, and `close` columns and runs a simple moving-average example strategy.
Each candle is validated so its high and low contain its open and close. Signals
execute at the next bar's close; the simulator supports a full bid/ask spread
and per-unit commissions. Strategies can currently use the close series; the
full candle is available for future strategy logic and chart rendering.

Run its tests from the repository root:

```bash
PYTHONPATH=services/backtest/src python3 -m unittest discover \
  -s services/backtest/tests -v
```

Run the sample:

```bash
PYTHONPATH=services/backtest/src python3 -m tradex_backtest.cli \
  services/backtest/examples/xauusd_sample.csv \
  --fast-window 2 --slow-window 3 --spread 0.5 --commission-per-unit 0.1
```

This is a minimal research tool, not a broker integration or chart UI. It
models one unit of a long/flat position and does not account for contract
sizing, financing, intrabar fills, slippage beyond the configured spread, or
live execution behavior.

## Safety

Trading involves substantial financial risk. Start with historical testing and
paper trading. Live trading should only be enabled with explicit risk limits,
secure broker credential handling, monitoring, and a way to stop trading.
Backtest results do not guarantee future performance.