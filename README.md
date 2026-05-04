# Upstocks AI Starter

This project is a safe starter for an AI-assisted Upstox trading workflow.

It does four things:

1. Reads NIFTY 50 tick prices from a CSV file.
2. Streams live NIFTY 50 ticks from Upstox using the official `MarketDataStreamerV3`.
3. Scores short-term momentum and trend to decide `BUY_CE`, `BUY_PE`, or `HOLD`.
4. Chooses a CE or PE dynamically from the live option chain and sends the order to a paper broker by default.
5. Can optionally ask an LLM to recommend the strategy, with local guardrails enforcing delivery product and a stop-loss on every trade.

## Important note

This is not financial advice. It is a developer starter with guardrails.

Keep `UPSTOX_ORDER_ENABLED=false` until you have:

- verified your access token and market data permissions
- confirmed option contract selection logic against live chain data
- validated position sizing
- paper-tested the strategy over enough sessions

No model can guarantee profit. The LLM layer should be treated as a structured research assistant, not a profit engine.

## Project layout

- `main.py`: entry point
- `app/config.py`: environment-based settings
- `app/data_sources.py`: tick loaders
- `app/live_feed.py`: official Upstox websocket streaming
- `app/strategy.py`: signal engine
- `app/option_selector.py`: dynamic CE/PE selection from the option chain
- `app/risk.py`: risk checks
- `app/broker.py`: paper broker and Upstox broker client
- `app/upstox_api.py`: REST client for contracts and chain data
- `app/backtest.py`: offline evaluation
- `app/trade_logger.py`: CSV signal and trade logs
- `app/service.py`: orchestration

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Then update `.env` with your values.

`UPSTOX_OPTION_EXPIRY_DATE` is optional. If blank, the app fetches option contracts and automatically uses the nearest available expiry.

To enable the LLM advisor, set:

```env
ENABLE_LLM_ADVISOR=true
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-5.2
```

The app will still:

- hold when LLM confidence is below `LLM_MIN_CONFIDENCE`
- hold when the rules engine and LLM strongly disagree
- place the entry order with product `D`
- place a protective `SL-M` stop-loss order for every live trade

## Tick input format

The CSV file should look like this:

```csv
timestamp,price
2026-04-12T09:15:00,22345.10
2026-04-12T09:15:01,22345.60
2026-04-12T09:15:02,22346.05
```

## Run

CSV paper mode:

```powershell
python main.py
```

Live paper trading from the websocket feed:

```powershell
python main.py --mode live
```

Backtest on your CSV ticks:

```powershell
python main.py --mode backtest
```

Dashboard UI:

```powershell
streamlit run dashboard.py
```

The app will print:

- the latest decision
- the confidence score
- the selected option contract
- the strategy source and name
- the stop-loss and target reference
- whether the order was paper-traded or sent to Upstox

Logs are written to:

- `logs/signals.csv`
- `logs/trades.csv`
- `logs/backtest_trades.csv`

The dashboard shows:

- current run result and execution status
- tick trend chart from your CSV input
- recent signals and trades
- backtest trade ledger and PnL summary
- quick environment status for live/paper mode

## How option selection works

For a bullish signal, the app fetches the current NIFTY option chain and picks a liquid CE near the underlying spot with delta near `PREFERRED_DELTA`.

For a bearish signal, it does the same for PE with delta near `-PREFERRED_DELTA`.

Filters:

- minimum volume
- minimum open interest
- near-ATM strike distance

These are configurable in `.env`.

## LLM recommendation

If `ENABLE_LLM_ADVISOR=true`, the app sends recent ticks plus a compact indicator summary to the OpenAI Responses API and expects structured JSON back with:

- `BUY_CE`, `BUY_PE`, or `HOLD`
- confidence
- strategy name
- rationale
- stop-loss percent
- target percent

The current default model is `gpt-5.2`, because OpenAI's reasoning-model guidance recommends GPT-5 class reasoning models for complex multi-step analysis and agentic workflows.

## Stop-loss and delivery product

Live trades are built as:

- entry order: `MARKET` `BUY` with product `D`
- protective stop-loss: `SL-M` `SELL` with product `D`

The Upstox order docs currently list `product` values `I`, `D`, and `MTF`, and `SL-M` as a valid order type:

- https://upstox.com/developer/api-documentation/place-order/

## Backtest note

The included backtest uses the underlying tick path and a synthetic option PnL approximation. It is useful for validating signal frequency, stop/target behavior, and logging flow before live deployment, but it is not a substitute for historical option premium backtesting.

## Next upgrade ideas

- Persist trades and signals to SQLite or Postgres
- Add historical option premium backtests instead of synthetic option pricing
