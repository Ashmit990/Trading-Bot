# Trading Bot — Binance Futures Demo Trading (USDT-M)

A production-grade Python trading bot for Binance Futures Demo Trading with:
- CLI scripting support
- Interactive menu mode
- Lightweight Flask web UI
- Typed validation and error handling
- Retry/backoff for transient network failures
- Rotating structured logging
- Fully mocked pytest suite

> **Note:** Binance paused the classic web-based Futures Testnet UI in August 2025.
> This project uses Binance Demo Trading (`demo-fapi.binance.com`) via `USE_DEMO=true`.

## Features

- Place `MARKET`, `LIMIT`, and `STOP_LIMIT` orders on Binance Futures
- Centralized validation with `pydantic` models
- Typed exception hierarchy for safe error handling
- Transient network retry with exponential backoff
- Interactive CLI with inline validation and confirmation
- Reusable service layer for CLI and web UI
- Container-ready with Docker

## Repository layout

```
src/trading_bot/
  config.py          # settings loader, single validated config object
  exceptions.py      # application errors: ConfigurationError, ExchangeAPIError, NetworkError
  models.py          # pydantic models: OrderRequest, OrderResult
  client.py          # Binance wrapper with retries and SDK translation
  orders.py          # business logic, order creation, response normalization
  cli.py             # argparse CLI and process orchestration
  interactive.py     # menu-driven CLI experience
  webapp.py          # Flask web UI
  logging_config.py  # rotating file and console logging

tests/               # pytest suite with mocked Binance API behavior
Dockerfile           # containerized runtime
Makefile             # convenience commands: test, run market, etc.
```

## Quickstart

### 1. Generate Demo Trading API keys

1. Open **https://demo.binance.com** and sign in.
2. Go to **Account → API Management**.
3. Create a new API key and enable **Reading** and **Futures**.
4. Copy the API Key and Secret Key immediately.

### 2. Install dependencies

```powershell
python -m venv venv
venv\Scripts\activate
make install
```

Or manually:

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

### 3. Configure credentials

```powershell
copy .env.example .env
```

Then edit `.env` and set:

- `BINANCE_API_KEY`
- `BINANCE_API_SECRET`
- `USE_DEMO=true`

## Usage

### CLI mode

Market order:

```powershell
trading-bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

Limit order:

```powershell
trading-bot --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

Stop-limit order:

```powershell
trading-bot --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 --price 59000 --stop-price 59500
```

Without installing the console script:

```powershell
python -m trading_bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Interactive mode

Run with no arguments or pass `--interactive` for guided prompts and review:

```powershell
trading-bot
# or
trading-bot --interactive
```

### Web UI

Start the Flask app:

```powershell
python -m trading_bot.webapp
```

Open `http://127.0.0.1:5000` in your browser.

### Docker

```powershell
docker build -t trading-bot .
docker run --rm --env-file .env -v %cd%\logs:/app/logs trading-bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

## Testing

```powershell
make test
```

The tests mock Binance API calls, so no live network or real credentials are required.

## Notes

- This project targets Binance Demo Trading instead of the older Futures Testnet UI.
- `STOP_LIMIT` orders map to Binance conditional futures stop order flow.
- Logs are written to `logs/trading_bot.log` with rotation enabled.

## Bonus features

- `STOP_LIMIT` order support with validation for both `price` and `stop_price`
- Interactive CLI with input validation and confirmation
- Lightweight Flask web UI sharing the same service layer
- Centralized typed validation and exception handling
- Retry logic for transient network errors

## Error handling summary

- Missing or invalid input is rejected before submission via `models.py`
- Missing credentials raise `ConfigurationError` at startup
- Binance order rejections raise `ExchangeAPIError` and are not retried
- Transient network failures are retried and can raise `NetworkError` after retries
- Unexpected failures are logged and surfaced with exit code `1`
