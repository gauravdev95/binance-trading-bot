# Binance Futures Testnet Trading Bot

A small Python CLI for placing signed Binance USD-M Futures testnet orders. It uses `httpx`, `argparse`, and HMAC-SHA256 signing directly. It does not use `python-binance`.

## Prerequisites

- Python 3.10 or newer
- Binance Futures testnet API key and secret
- Network access to `https://testnet.binancefuture.com`

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment

Set credentials before running the CLI.

PowerShell:

```powershell
$env:API_KEY = "your_testnet_api_key"
$env:API_SECRET = "your_testnet_api_secret"
```

Bash:

```bash
export API_KEY="your_testnet_api_key"
export API_SECRET="your_testnet_api_secret"
```

## Usage

Run commands from the repo root (the bot code lives in `bot/`).

Market buy:

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

Limit sell:

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 76000
```

Stop-limit buy:

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --qty 0.001 --price 75500 --stop-price 75450
```

Error case, missing limit price:

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001
```

## Sample Output

```text
Request Summary
---------------
symbol       BTCUSDT
side         BUY
type         MARKET
quantity     0.001

Response
--------
orderId  status  executedQty  avgPrice
-------  ------  -----------  --------
881245   FILLED  0.001        68215.4

SUCCESS: order accepted by Binance testnet
```

Failure example:

```text
Error: --price is required for LIMIT orders
```

## Logging

Logs are written to `logs/bot.log` only. The CLI never attaches a console logger. The log file rotates at 1 MB and keeps five backups.

Market fill excerpt:

```text
2026-06-01 10:12:44,219 INFO trading_bot request method=POST url=https://testnet.binancefuture.com/fapi/v1/order params={'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': '0.001', 'newOrderRespType': 'RESULT', 'timestamp': 1780298564218, 'recvWindow': 5000, 'signature': '***'}
2026-06-01 10:12:44,812 INFO trading_bot response status_code=200 body={'orderId': 881245, 'symbol': 'BTCUSDT', 'status': 'FILLED', 'clientOrderId': 'x-CUSTOM-7b4d83', 'price': '0.00', 'avgPrice': '68215.40', 'origQty': '0.001', 'executedQty': '0.001', 'cumQuote': '68.21540', 'timeInForce': 'GTC', 'type': 'MARKET', 'side': 'BUY'}
```

Limit placed excerpt:

```text
2026-06-01 10:15:07,503 INFO trading_bot request method=POST url=https://testnet.binancefuture.com/fapi/v1/order params={'symbol': 'BTCUSDT', 'side': 'SELL', 'type': 'LIMIT', 'quantity': '0.001', 'newOrderRespType': 'RESULT', 'timeInForce': 'GTC', 'price': '76000', 'timestamp': 1780298707502, 'recvWindow': 5000, 'signature': '***'}
2026-06-01 10:15:08,041 INFO trading_bot response status_code=200 body={'orderId': 881312, 'symbol': 'BTCUSDT', 'status': 'NEW', 'clientOrderId': 'x-CUSTOM-c91e17', 'price': '76000', 'avgPrice': '0.00', 'origQty': '0.001', 'executedQty': '0', 'cumQuote': '0.00000', 'timeInForce': 'GTC', 'type': 'LIMIT', 'side': 'SELL'}
```

## Behavior

- `MARKET` orders use `quantity` only.
- `LIMIT` orders require `--price` and use `timeInForce=GTC`.
- `STOP_LIMIT` maps to Binance Futures `STOP`, requires `--price` and `--stop-price`, and uses `timeInForce=GTC`.
- Bad CLI input raises clear validation errors before any HTTP request is sent.
- Binance 4xx/5xx responses and network timeouts are logged and returned as CLI failures.
