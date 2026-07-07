from unittest.mock import patch

from trading_bot.interactive import run_interactive
from trading_bot.models import OrderType


def test_interactive_market_order_happy_path():
    # symbol, side (by number), type (by number), quantity, confirm
    inputs = iter(["BTCUSDT", "1", "1", "0.01", "y"])
    with patch("builtins.input", lambda _: next(inputs)):
        order = run_interactive()

    assert order.symbol == "BTCUSDT"
    assert order.order_type == OrderType.MARKET


def test_interactive_limit_order_prompts_for_price():
    # symbol, side, type=LIMIT(2), quantity, price, confirm
    inputs = iter(["ETHUSDT", "SELL", "LIMIT", "1.5", "3000", "y"])
    with patch("builtins.input", lambda _: next(inputs)):
        order = run_interactive()

    assert order.order_type == OrderType.LIMIT
    assert order.price == 3000


def test_interactive_stop_limit_prompts_for_both_prices():
    inputs = iter(["BTCUSDT", "SELL", "STOP_LIMIT", "0.01", "59000", "59500", "y"])
    with patch("builtins.input", lambda _: next(inputs)):
        order = run_interactive()

    assert order.order_type == OrderType.STOP_LIMIT
    assert order.price == 59000
    assert order.stop_price == 59500


def test_interactive_rejects_bad_quantity_then_recovers():
    # First quantity attempt is invalid ("abc"), then "0", then a valid one
    inputs = iter(["BTCUSDT", "BUY", "MARKET", "abc", "0", "0.01", "y"])
    with patch("builtins.input", lambda _: next(inputs)):
        order = run_interactive()

    assert order.quantity == 0.01


def test_interactive_declining_confirmation_restarts():
    # First pass: builds a valid order but says "n" -> should loop and ask again
    inputs = iter(
        ["BTCUSDT", "BUY", "MARKET", "0.01", "n", "ETHUSDT", "SELL", "MARKET", "0.02", "y"]
    )
    with patch("builtins.input", lambda _: next(inputs)):
        order = run_interactive()

    assert order.symbol == "ETHUSDT"
    assert order.quantity == 0.02
