"""
CLI entry point.

Flag mode (for scripting):
  trading-bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  trading-bot --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
  trading-bot --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.01 \
      --price 59000 --stop-price 59500

Interactive mode (menu-driven, run with no arguments):
  trading-bot
  trading-bot --interactive

(Or, without installing the package: `python -m trading_bot.cli ...`)
"""

import argparse
import sys

from pydantic import ValidationError as PydanticValidationError

from trading_bot.client import BinanceFuturesTestnetClient
from trading_bot.config import load_settings
from trading_bot.exceptions import ConfigurationError, ExchangeAPIError, NetworkError
from trading_bot.interactive import run_interactive
from trading_bot.logging_config import setup_logger
from trading_bot.models import OrderRequest, OrderResult
from trading_bot.orders import OrderService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance Futures "
        "Testnet/Demo (USDT-M). Run with no arguments for interactive mode."
    )
    parser.add_argument("--symbol", required=False, help="e.g. BTCUSDT")
    parser.add_argument("--side", required=False, help="BUY or SELL")
    parser.add_argument(
        "--type", required=False, dest="order_type", help="MARKET, LIMIT, or STOP_LIMIT"
    )
    parser.add_argument("--quantity", required=False, type=float, help="Order quantity")
    parser.add_argument(
        "--price", required=False, type=float, help="Required for LIMIT and STOP_LIMIT"
    )
    parser.add_argument(
        "--stop-price", required=False, type=float, dest="stop_price",
        help="Required for STOP_LIMIT (trigger price)",
    )
    parser.add_argument(
        "--interactive", action="store_true", help="Force menu-driven interactive mode"
    )
    return parser


def print_summary(order_request: OrderRequest) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol     : {order_request.symbol}")
    print(f"  Side       : {order_request.side.value}")
    print(f"  Type       : {order_request.order_type.value}")
    print(f"  Quantity   : {order_request.quantity}")
    if order_request.price is not None:
        print(f"  Price      : {order_request.price}")
    if order_request.stop_price is not None:
        print(f"  Stop Price : {order_request.stop_price}")
    print("------------------------------\n")


def print_result(result: OrderResult) -> None:
    print("--- Order Response ---")
    print(f"  Order ID     : {result.order_id}")
    print(f"  Status       : {result.status}")
    print(f"  Executed Qty : {result.executed_qty}")
    if result.avg_price is not None:
        print(f"  Avg Price    : {result.avg_price}")
    print("-----------------------\n")
    print("✅ Order placed successfully.\n")


def build_order_request_from_args(args: argparse.Namespace) -> OrderRequest:
    return OrderRequest(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        settings = load_settings()
    except Exception as e:
        print(f"❌ Configuration error: {e}")
        print("   Did you copy .env.example to .env and fill in your API keys?")
        sys.exit(1)

    logger = setup_logger(settings)

    # No flags given at all, or --interactive explicitly passed -> menu mode.
    no_flags_given = not any([args.symbol, args.side, args.order_type, args.quantity])
    if args.interactive or no_flags_given:
        try:
            order_request = run_interactive()
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
            sys.exit(0)
    else:
        try:
            order_request = build_order_request_from_args(args)
        except PydanticValidationError as e:
            first_error = e.errors()[0]["msg"].removeprefix("Value error, ")
            logger.error(f"Input validation failed: {first_error}")
            print(f"❌ Invalid input: {first_error}")
            sys.exit(1)

        print_summary(order_request)

    try:
        client = BinanceFuturesTestnetClient(settings)
        service = OrderService(client)
        result = service.place_order(order_request)
        print_result(result)

    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        print(f"❌ Configuration error: {e}")
        sys.exit(1)

    except ExchangeAPIError as e:
        logger.error(f"Order rejected by exchange: {e}")
        print(f"❌ Order failed (exchange rejected it): {e}")
        sys.exit(1)

    except NetworkError as e:
        logger.error(f"Network error: {e}")
        print(f"❌ Order failed (network issue): {e}")
        sys.exit(1)

    except Exception as e:  # last-resort safety net; should be rare
        logger.exception(f"Unexpected error: {e}")
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
