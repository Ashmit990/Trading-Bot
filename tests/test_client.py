import pytest
from binance.exceptions import BinanceAPIException
from requests.exceptions import ConnectionError as RequestsConnectionError

from trading_bot.client import BinanceFuturesTestnetClient
from trading_bot.exceptions import ConfigurationError, ExchangeAPIError, NetworkError


@pytest.fixture
def mock_binance_client_class(mocker):
    """Patch the underlying python-binance Client so no real network call happens."""
    return mocker.patch("trading_bot.client.Client")


class TestBinanceFuturesTestnetClient:
    def test_missing_credentials_raises_configuration_error(self, settings):
        settings.binance_api_key = ""
        with pytest.raises(ConfigurationError):
            BinanceFuturesTestnetClient(settings)

    def test_successful_order_returns_raw_response(self, settings, mock_binance_client_class):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.return_value = {
            "orderId": 1,
            "status": "FILLED",
            "executedQty": "0.01",
        }

        client = BinanceFuturesTestnetClient(settings)
        result = client.create_order(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01)

        assert result["orderId"] == 1
        mock_instance.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01
        )

    def test_limit_order_includes_price_and_time_in_force(
        self, settings, mock_binance_client_class
    ):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.return_value = {"orderId": 2, "status": "NEW"}

        client = BinanceFuturesTestnetClient(settings)
        client.create_order(symbol="BTCUSDT", side="SELL", order_type="LIMIT",
                             quantity=0.01, price=60000)

        mock_instance.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT", side="SELL", type="LIMIT", quantity=0.01,
            price=60000, timeInForce="GTC",
        )

    def test_stop_limit_order_maps_to_binance_stop_type(
        self, settings, mock_binance_client_class
    ):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.return_value = {"orderId": 3, "status": "NEW"}

        client = BinanceFuturesTestnetClient(settings)
        client.create_order(
            symbol="BTCUSDT", side="SELL", order_type="STOP_LIMIT",
            quantity=0.01, price=59000, stop_price=59500,
        )

        mock_instance.futures_create_order.assert_called_once_with(
            symbol="BTCUSDT", side="SELL", type="STOP", quantity=0.01,
            price=59000, stopPrice=59500, timeInForce="GTC",
        )

    def test_exchange_rejection_is_not_retried_and_translated(
        self, settings, mock_binance_client_class
    ):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.side_effect = BinanceAPIException(
            response=None, status_code=400, text='{"code":-1121,"msg":"Invalid symbol."}'
        )

        client = BinanceFuturesTestnetClient(settings)
        with pytest.raises(ExchangeAPIError):
            client.create_order(symbol="BADSYMBOL", side="BUY", order_type="MARKET", quantity=1)

        # Should NOT retry business-logic rejections
        assert mock_instance.futures_create_order.call_count == 1

    def test_network_error_is_retried_then_raises_network_error(
        self, settings, mock_binance_client_class
    ):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.side_effect = RequestsConnectionError("boom")

        client = BinanceFuturesTestnetClient(settings)
        with pytest.raises(NetworkError):
            client.create_order(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01)

        # settings fixture sets max_retries=2
        assert mock_instance.futures_create_order.call_count == settings.max_retries

    def test_network_error_succeeds_after_transient_failure(
        self, settings, mock_binance_client_class
    ):
        mock_instance = mock_binance_client_class.return_value
        mock_instance.futures_create_order.side_effect = [
            RequestsConnectionError("boom"),
            {"orderId": 5, "status": "FILLED"},
        ]

        client = BinanceFuturesTestnetClient(settings)
        result = client.create_order(symbol="BTCUSDT", side="BUY", order_type="MARKET", quantity=0.01)

        assert result["orderId"] == 5
        assert mock_instance.futures_create_order.call_count == 2
