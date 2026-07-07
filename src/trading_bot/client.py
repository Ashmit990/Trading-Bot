"""
Binance Futures Testnet client wrapper.

Production concerns handled here:
  - transient network errors (timeouts, connection resets) are retried
    with exponential backoff, since a single blip shouldn't kill the app
  - genuine API rejections (bad symbol, insufficient balance) are NOT
    retried — retrying a rejected order would just get rejected again
    and could cause duplicate-order confusion
  - all third-party exceptions are translated into our own exception
    types (see exceptions.py) so callers never need to import
    binance.exceptions directly
"""

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import Timeout as RequestsTimeout
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from trading_bot.config import Settings
from trading_bot.exceptions import ConfigurationError, ExchangeAPIError, NetworkError
from trading_bot.logging_config import get_logger

logger = get_logger()

_RETRYABLE_EXCEPTIONS = (RequestsConnectionError, RequestsTimeout)


class BinanceFuturesTestnetClient:
    """Thin, typed wrapper around python-binance, pinned to Futures Testnet."""

    def __init__(self, settings: Settings):
        if not settings.binance_api_key or not settings.binance_api_secret:
            raise ConfigurationError(
                "API key/secret missing. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET (see .env.example)."
            )

        # testnet=True  -> https://testnet.binancefuture.com (classic web testnet)
        # demo=True     -> https://demo-fapi.binance.com (current Demo Trading env)
        # Binance paused the classic testnet's web UI for a revamp in Aug 2025,
        # so Demo Trading is the environment actually used for this submission.
        self._client = Client(
            settings.binance_api_key,
            settings.binance_api_secret,
            testnet=settings.use_testnet,
            demo=settings.use_demo,
            requests_params={"timeout": settings.request_timeout_seconds},
        )
        self._max_retries = settings.max_retries
        env_name = "Demo Trading" if settings.use_demo else "Testnet" if settings.use_testnet else "Live"
        logger.info(f"Initialized Binance Futures client (environment: {env_name})")

    def create_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
    ) -> dict:
        """Place a MARKET, LIMIT, or STOP_LIMIT order. Returns the raw Binance response dict."""

        # Our OrderType.STOP_LIMIT maps to Binance's "STOP" futures order type
        # (a stop-limit: triggers at stopPrice, then rests as a limit at price).
        binance_type = "STOP" if order_type == "STOP_LIMIT" else order_type

        params = {
            "symbol": symbol,
            "side": side,
            "type": binance_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        elif order_type == "STOP_LIMIT":
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = "GTC"

        return self._create_order_with_retry(params)

    def _create_order_with_retry(self, params: dict) -> dict:
        @retry(
            reraise=True,
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception_type(_RETRYABLE_EXCEPTIONS),
            before_sleep=lambda retry_state: logger.warning(
                f"Transient network error, retrying "
                f"(attempt {retry_state.attempt_number}/{self._max_retries})..."
            ),
        )
        def _do_request() -> dict:
            logger.info(f"Request -> futures_create_order | params={params}")
            try:
                response = self._client.futures_create_order(**params)
                logger.info(f"Response <- futures_create_order | response={response}")
                return response

            except BinanceAPIException as e:
                # Rejected by Binance's business logic — not retryable.
                logger.error(f"Binance API error: code={e.code} message={e.message}")
                raise ExchangeAPIError(e.message, code=e.code) from e

            except BinanceRequestException as e:
                logger.error(f"Malformed request: {e}")
                raise ExchangeAPIError(str(e)) from e

            except _RETRYABLE_EXCEPTIONS as e:
                logger.warning(f"Network error (will retry if attempts remain): {e}")
                raise

            except Exception as e:
                logger.error(f"Unexpected error while placing order: {e}")
                raise NetworkError(str(e)) from e

        try:
            return _do_request()
        except _RETRYABLE_EXCEPTIONS as e:
            logger.error(f"Network error after {self._max_retries} attempts: {e}")
            raise NetworkError(
                f"Failed to reach Binance after {self._max_retries} attempts: {e}"
            ) from e
