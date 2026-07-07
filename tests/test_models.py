import pytest
from pydantic import ValidationError

from trading_bot.models import OrderRequest, OrderResult, OrderSide, OrderType


class TestOrderRequestValidation:
    def test_valid_market_order(self):
        order = OrderRequest(symbol="btcusdt", side="buy", order_type="market", quantity=0.01)
        assert order.symbol == "BTCUSDT"
        assert order.side == OrderSide.BUY
        assert order.order_type == OrderType.MARKET
        assert order.price is None

    def test_valid_limit_order_requires_price(self):
        order = OrderRequest(
            symbol="ETHUSDT", side="SELL", order_type="LIMIT", quantity=1.5, price=3000
        )
        assert order.price == 3000

    def test_limit_order_without_price_is_rejected(self):
        with pytest.raises(ValidationError, match="Price is required for LIMIT orders"):
            OrderRequest(symbol="BTCUSDT", side="BUY", order_type="LIMIT", quantity=0.01)

    def test_invalid_symbol_is_rejected(self):
        with pytest.raises(ValidationError, match="Invalid symbol"):
            OrderRequest(symbol="!!", side="BUY", order_type="MARKET", quantity=0.01)

    def test_invalid_side_is_rejected(self):
        with pytest.raises(ValidationError):
            OrderRequest(symbol="BTCUSDT", side="HOLD", order_type="MARKET", quantity=0.01)

    def test_zero_quantity_is_rejected(self):
        with pytest.raises(ValidationError, match="greater than 0"):
            OrderRequest(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0)

    def test_negative_price_is_rejected(self):
        with pytest.raises(ValidationError, match="greater than 0"):
            OrderRequest(
                symbol="BTCUSDT", side="BUY", order_type="LIMIT", quantity=0.01, price=-5
            )

    def test_valid_stop_limit_order(self):
        order = OrderRequest(
            symbol="BTCUSDT", side="SELL", order_type="STOP_LIMIT",
            quantity=0.01, price=59000, stop_price=59500,
        )
        assert order.order_type == OrderType.STOP_LIMIT
        assert order.price == 59000
        assert order.stop_price == 59500

    def test_stop_limit_without_price_is_rejected(self):
        with pytest.raises(ValidationError, match="Price is required for STOP_LIMIT"):
            OrderRequest(
                symbol="BTCUSDT", side="SELL", order_type="STOP_LIMIT",
                quantity=0.01, stop_price=59500,
            )

    def test_stop_limit_without_stop_price_is_rejected(self):
        with pytest.raises(ValidationError, match="Stop price is required"):
            OrderRequest(
                symbol="BTCUSDT", side="SELL", order_type="STOP_LIMIT",
                quantity=0.01, price=59000,
            )


class TestOrderResult:
    def test_from_binance_response_parses_avg_price(self):
        response = {
            "orderId": 123456,
            "symbol": "BTCUSDT",
            "status": "FILLED",
            "side": "BUY",
            "type": "MARKET",
            "executedQty": "0.010",
            "avgPrice": "60123.50",
        }
        result = OrderResult.from_binance_response(response)
        assert result.order_id == 123456
        assert result.executed_qty == 0.01
        assert result.avg_price == 60123.50

    def test_from_binance_response_handles_missing_avg_price(self):
        response = {
            "orderId": 1,
            "symbol": "BTCUSDT",
            "status": "NEW",
            "side": "BUY",
            "type": "LIMIT",
            "executedQty": "0",
            "avgPrice": "0.00000",
        }
        result = OrderResult.from_binance_response(response)
        assert result.avg_price is None
