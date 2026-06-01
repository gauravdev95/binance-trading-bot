import re
from decimal import Decimal, InvalidOperation
from typing import Any


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")


def validate_order_inputs(
    symbol: str | None,
    side: str | None,
    order_type: str | None,
    quantity: str | None,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict[str, Any]:
    """Validate and normalize CLI order input."""
    normalized_symbol = _validate_symbol(symbol)
    normalized_side = _validate_choice(side, VALID_SIDES, "side")
    normalized_type = _validate_choice(order_type, VALID_ORDER_TYPES, "type")
    normalized_quantity = _validate_positive_decimal(quantity, "qty")

    normalized_price = None
    normalized_stop_price = None

    if normalized_type == "LIMIT":
        if price is None:
            raise ValueError("--price is required for LIMIT orders")
        normalized_price = _validate_positive_decimal(price, "price")

    if normalized_type == "STOP_LIMIT":
        if price is None:
            raise ValueError("--price is required for STOP_LIMIT orders")
        if stop_price is None:
            raise ValueError("--stop-price is required for STOP_LIMIT orders")
        normalized_price = _validate_positive_decimal(price, "price")
        normalized_stop_price = _validate_positive_decimal(stop_price, "stop-price")

    if normalized_type == "MARKET" and price is not None:
        raise ValueError("--price is not valid for MARKET orders")

    if normalized_type != "STOP_LIMIT" and stop_price is not None:
        raise ValueError("--stop-price is only valid for STOP_LIMIT orders")

    return {
        "symbol": normalized_symbol,
        "side": normalized_side,
        "type": normalized_type,
        "quantity": normalized_quantity,
        "price": normalized_price,
        "stop_price": normalized_stop_price,
    }


def _validate_symbol(symbol: str | None) -> str:
    if not symbol:
        raise ValueError("--symbol is required")

    normalized_symbol = symbol.strip().upper()
    if not SYMBOL_PATTERN.fullmatch(normalized_symbol):
        raise ValueError(
            "--symbol must be 5-20 letters or digits, for example BTCUSDT"
        )

    return normalized_symbol


def _validate_choice(value: str | None, allowed_values: set[str], field_name: str) -> str:
    if not value:
        raise ValueError(f"--{field_name} is required")

    normalized_value = value.strip().upper()
    if normalized_value not in allowed_values:
        choices = ", ".join(sorted(allowed_values))
        raise ValueError(f"--{field_name} must be one of: {choices}")

    return normalized_value


def _validate_positive_decimal(value: str | None, field_name: str) -> str:
    if value is None:
        raise ValueError(f"--{field_name} is required")

    raw_value = value.strip()
    if not raw_value:
        raise ValueError(f"--{field_name} cannot be empty")

    try:
        decimal_value = Decimal(raw_value)
    except InvalidOperation as exc:
        raise ValueError(f"--{field_name} must be a valid decimal number") from exc

    if decimal_value <= 0:
        raise ValueError(f"--{field_name} must be greater than zero")

    return format(decimal_value.normalize(), "f")
