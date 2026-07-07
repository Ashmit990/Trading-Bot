"""
Interactive CLI mode: menu-driven prompts with inline validation and
retry-on-error, for people who'd rather not memorize flag syntax.

Triggered automatically when the CLI is run with no arguments, or
explicitly via `--interactive`.
"""

from pydantic import ValidationError as PydanticValidationError

from trading_bot.models import OrderRequest, OrderSide, OrderType

_DIVIDER = "-" * 40


def _prompt_choice(label: str, options: list[str]) -> str:
    """Show a numbered menu and keep asking until a valid choice is made."""
    while True:
        print(f"\n{label}")
        for i, option in enumerate(options, start=1):
            print(f"  {i}. {option}")
        raw = input(f"Choose 1-{len(options)}: ").strip()

        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]

        # Also accept typing the option name directly (e.g. "BUY")
        if raw.upper() in [o.upper() for o in options]:
            return next(o for o in options if o.upper() == raw.upper())

        print(f"❌ '{raw}' isn't a valid choice — pick a number from the list.")


def _prompt_text(label: str) -> str:
    while True:
        value = input(f"{label}: ").strip()
        if value:
            return value
        print("❌ This field can't be empty.")


def _prompt_positive_float(label: str) -> float:
    while True:
        raw = input(f"{label}: ").strip()
        try:
            value = float(raw)
        except ValueError:
            print(f"❌ '{raw}' isn't a valid number.")
            continue
        if value <= 0:
            print("❌ Must be greater than 0.")
            continue
        return value


def run_interactive() -> OrderRequest:
    """
    Walk the user through building a valid OrderRequest step by step.
    Re-prompts on any validation failure instead of exiting.
    """
    print(_DIVIDER)
    print("  Binance Futures Trading Bot — Interactive Mode")
    print(_DIVIDER)

    while True:
        symbol = _prompt_text("Symbol (e.g. BTCUSDT)").upper()
        side = _prompt_choice("Side", [s.value for s in OrderSide])
        order_type = _prompt_choice("Order type", [t.value for t in OrderType])
        quantity = _prompt_positive_float("Quantity")

        price = None
        stop_price = None
        if order_type in (OrderType.LIMIT.value, OrderType.STOP_LIMIT.value):
            price = _prompt_positive_float("Price")
        if order_type == OrderType.STOP_LIMIT.value:
            stop_price = _prompt_positive_float("Stop price (trigger price)")

        try:
            order_request = OrderRequest(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
        except PydanticValidationError as e:
            first_error = e.errors()[0]["msg"].removeprefix("Value error, ")
            print(f"\n❌ {first_error}\nLet's try again.\n")
            continue

        print("\n--- Review your order ---")
        print(f"  Symbol     : {order_request.symbol}")
        print(f"  Side       : {order_request.side.value}")
        print(f"  Type       : {order_request.order_type.value}")
        print(f"  Quantity   : {order_request.quantity}")
        if order_request.price is not None:
            print(f"  Price      : {order_request.price}")
        if order_request.stop_price is not None:
            print(f"  Stop Price : {order_request.stop_price}")

        confirm = input("\nSubmit this order? [y/N]: ").strip().lower()
        if confirm == "y":
            return order_request

        print("Cancelled. Let's start over.\n")
