"""
Order service: the business-logic layer between the CLI and the API client.

Deliberately does no printing — a production service layer returns typed
data and lets the caller (CLI today, maybe a REST API or Slack bot
tomorrow) decide how to present it. This is what "reusable structure"
means in practice.
"""

from trading_bot.client import BinanceFuturesTestnetClient
from trading_bot.logging_config import get_logger
from trading_bot.models import OrderRequest, OrderResult

logger = get_logger()


class OrderService:
    def __init__(self, client: BinanceFuturesTestnetClient):
        self._client = client

    def place_order(self, order_request: OrderRequest) -> OrderResult:
        logger.info(
            f"Placing {order_request.order_type.value} {order_request.side.value} order for "
            f"{order_request.quantity} {order_request.symbol}"
            + (f" @ {order_request.price}" if order_request.price else "")
            + (f" (stop @ {order_request.stop_price})" if order_request.stop_price else "")
        )

        raw_response = self._client.create_order(
            symbol=order_request.symbol,
            side=order_request.side.value,
            order_type=order_request.order_type.value,
            quantity=order_request.quantity,
            price=order_request.price,
            stop_price=order_request.stop_price,
        )

        return OrderResult.from_binance_response(raw_response)
