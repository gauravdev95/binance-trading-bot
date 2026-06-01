from typing import Any

from .logging_config import configure_logging


ORDER_ENDPOINT = "/fapi/v1/order"


def place_order(client: Any, order: dict[str, Any]) -> dict[str, Any]:
    """Build an order payload, submit it, and return formatted output."""
    logger = configure_logging()

    try:
        payload = build_order_payload(order)
        response = client.request("POST", ORDER_ENDPOINT, params=payload, signed=True)
        return {
            "request": request_summary(payload),
            "response": format_order_response(response),
            "raw": response,
        }
    except Exception as exc:
        symbol = order.get("symbol", "UNKNOWN")
        order_type = order.get("type", "UNKNOWN")
        message = f"Failed to place {order_type} order for {symbol}: {exc}"
        logger.error("order_error message=%s", message)
        raise RuntimeError(message) from exc


def build_order_payload(order: dict[str, Any]) -> dict[str, Any]:
    """Create a Binance order payload from validated input."""
    order_type = order["type"]
    payload = {
        "symbol": order["symbol"],
        "side": order["side"],
        "type": "STOP" if order_type == "STOP_LIMIT" else order_type,
        "quantity": order["quantity"],
        "newOrderRespType": "RESULT",
    }

    if order_type == "LIMIT":
        payload["timeInForce"] = "GTC"
        payload["price"] = order["price"]

    if order_type == "STOP_LIMIT":
        payload["timeInForce"] = "GTC"
        payload["price"] = order["price"]
        payload["stopPrice"] = order["stop_price"]

    return payload


def request_summary(payload: dict[str, Any]) -> dict[str, str]:
    """Return human-readable request fields."""
    fields = {
        "symbol": str(payload.get("symbol", "")),
        "side": str(payload.get("side", "")),
        "type": str(payload.get("type", "")),
        "quantity": str(payload.get("quantity", "")),
    }

    if "price" in payload:
        fields["price"] = str(payload["price"])
    if "stopPrice" in payload:
        fields["stopPrice"] = str(payload["stopPrice"])
    if "timeInForce" in payload:
        fields["timeInForce"] = str(payload["timeInForce"])

    return fields


def format_order_response(response: dict[str, Any]) -> dict[str, str]:
    """Extract the fields printed by the CLI."""
    average_price = response.get("avgPrice")
    if average_price in (None, "", "0") and response.get("cumQuote") and response.get("executedQty"):
        average_price = _calculate_average_price(
            response.get("cumQuote"),
            response.get("executedQty"),
        )

    return {
        "orderId": str(response.get("orderId", "")),
        "status": str(response.get("status", "")),
        "executedQty": str(response.get("executedQty", "")),
        "avgPrice": str(average_price or ""),
    }


def is_successful_order(response_fields: dict[str, str]) -> bool:
    """Return whether Binance accepted or filled the order."""
    return bool(response_fields.get("orderId")) and response_fields.get("status") in {
        "NEW",
        "PARTIALLY_FILLED",
        "FILLED",
    }


def _calculate_average_price(cum_quote: Any, executed_quantity: Any) -> str:
    try:
        quote_value = float(cum_quote)
        quantity_value = float(executed_quantity)
    except (TypeError, ValueError):
        return ""

    if quantity_value <= 0:
        return ""

    return f"{quote_value / quantity_value:.8f}".rstrip("0").rstrip(".")
