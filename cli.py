import argparse
import os
import sys

from bot.client import BinanceFuturesClient
from bot.logging_config import configure_logging
from bot.orders import is_successful_order, place_order
from bot.validators import validate_order_inputs


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        description="Place Binance Futures testnet orders.",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, for example BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", required=True, help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--qty", required=True, help="Order quantity")
    parser.add_argument("--price", help="Required for LIMIT and STOP_LIMIT orders")
    parser.add_argument("--stop-price", help="Required for STOP_LIMIT orders")
    return parser


def main() -> int:
    """CLI entrypoint."""
    logger = configure_logging()
    parser = build_parser()
    args = parser.parse_args()

    try:
        order = validate_order_inputs(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.qty,
            price=args.price,
            stop_price=args.stop_price,
        )

        client = BinanceFuturesClient(
            api_key=os.environ.get("API_KEY", ""),
            api_secret=os.environ.get("API_SECRET", ""),
        )
        result = place_order(client, order)
    except ValueError as exc:
        logger.error("validation_error error=%s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        logger.error("cli_error error=%s", exc)
        print_request_failure(args)
        print(f"FAIL: {exc}")
        return 1

    print_request_summary(result["request"])
    print_response_table(result["response"])

    if is_successful_order(result["response"]):
        print("SUCCESS: order accepted by Binance testnet")
        return 0

    print("FAIL: order was not accepted")
    return 1


def print_request_summary(summary: dict[str, str]) -> None:
    """Print request fields."""
    print("Request Summary")
    print("-" * 15)
    for key, value in summary.items():
        print(f"{key:12} {value}")
    print()


def print_response_table(response: dict[str, str]) -> None:
    """Print selected response fields."""
    headers = ["orderId", "status", "executedQty", "avgPrice"]
    widths = {
        header: max(len(header), len(response.get(header, "")))
        for header in headers
    }

    header_line = "  ".join(header.ljust(widths[header]) for header in headers)
    divider = "  ".join("-" * widths[header] for header in headers)
    value_line = "  ".join(response.get(header, "").ljust(widths[header]) for header in headers)

    print("Response")
    print("-" * 8)
    print(header_line)
    print(divider)
    print(value_line)
    print()


def print_request_failure(args: argparse.Namespace) -> None:
    """Print a minimal request summary when submission fails."""
    fields = {
        "symbol": args.symbol,
        "side": args.side,
        "type": args.type,
        "quantity": args.qty,
    }

    if args.price:
        fields["price"] = args.price
    if args.stop_price:
        fields["stopPrice"] = args.stop_price

    print_request_summary({key: str(value) for key, value in fields.items()})


if __name__ == "__main__":
    raise SystemExit(main())
