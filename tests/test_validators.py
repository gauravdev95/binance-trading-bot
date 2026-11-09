"""Validator unit tests — pure functions, no network, no Binance keys.

Run:  python -m pytest tests/test_validators.py -v
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bot.validators import validate_order_inputs


def test_market_buy_valid():
    out = validate_order_inputs("btcusdt", "buy", "market", "0.001")
    assert out == {"symbol": "BTCUSDT", "side": "BUY", "type": "MARKET",
                   "quantity": "0.001", "price": None, "stop_price": None}


def test_limit_sell_requires_price():
    with pytest.raises(ValueError, match="--price is required"):
        validate_order_inputs("BTCUSDT", "SELL", "LIMIT", "0.001")
    out = validate_order_inputs("BTCUSDT", "SELL", "LIMIT", "0.001", price="76000")
    assert out["price"] == "76000"


def test_stop_limit_requires_price_and_stop_price():
    with pytest.raises(ValueError, match="--stop-price is required"):
        validate_order_inputs("BTCUSDT", "SELL", "STOP_LIMIT", "0.001", price="76000")
    out = validate_order_inputs("BTCUSDT", "SELL", "STOP_LIMIT", "0.001",
                                price="76000", stop_price="75000")
    assert out["stop_price"] == "75000"


def test_market_rejects_price():
    with pytest.raises(ValueError, match="not valid for MARKET"):
        validate_order_inputs("BTCUSDT", "BUY", "MARKET", "0.001", price="70000")


def test_stop_price_only_for_stop_limit():
    with pytest.raises(ValueError, match="only valid for STOP_LIMIT"):
        validate_order_inputs("BTCUSDT", "SELL", "LIMIT", "0.001",
                              price="76000", stop_price="75000")


def test_invalid_symbol_side_type_quantity():
    with pytest.raises(ValueError, match="--symbol must be"):
        validate_order_inputs("btc", "BUY", "MARKET", "0.001")
    with pytest.raises(ValueError, match="--side must be one of"):
        validate_order_inputs("BTCUSDT", "HOLD", "MARKET", "0.001")
    with pytest.raises(ValueError, match="--type must be one of"):
        validate_order_inputs("BTCUSDT", "BUY", "TRAILING", "0.001")
    with pytest.raises(ValueError, match="greater than zero"):
        validate_order_inputs("BTCUSDT", "BUY", "MARKET", "0")
    with pytest.raises(ValueError, match="valid decimal"):
        validate_order_inputs("BTCUSDT", "BUY", "MARKET", "abc")


def test_missing_fields():
    with pytest.raises(ValueError, match="--symbol is required"):
        validate_order_inputs(None, "BUY", "MARKET", "0.001")
    with pytest.raises(ValueError, match="--qty is required"):
        validate_order_inputs("BTCUSDT", "BUY", "MARKET", None)
