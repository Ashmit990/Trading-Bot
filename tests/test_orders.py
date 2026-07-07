from unittest.mock import MagicMock

from trading_bot.models import OrderRequest, OrderResult
from trading_bot.orders import OrderService


def test_place_order_returns_typed_order_result():
    fake_client = MagicMock()
    fake_client.create_order.return_value = {
        "orderId": 42,
        "symbol": "BTCUSDT",
        "status": "FILLED",
        "side": "BUY",
        "type": "MARKET",
        "executedQty": "0.01",
        "avgPrice": "61000.00",
    }

    service = OrderService(fake_client)
    order_request = OrderRequest(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01)

    result = service.place_order(order_request)

    assert isinstance(result, OrderResult)
    assert result.order_id == 42
    assert result.avg_price == 61000.00
    fake_client.create_order.assert_called_once_with(
        symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01, price=None, stop_price=None
    )
