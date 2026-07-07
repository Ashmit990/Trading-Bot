"""
Custom exception hierarchy.

Wrapping third-party exceptions (BinanceAPIException, requests errors, etc.)
in our own types means the CLI layer only needs to know about *our*
exceptions, not the internals of whichever HTTP/SDK library we're using
underneath. If we ever swap python-binance for direct REST calls, callers
of the client don't need to change.
"""


class TradingBotError(Exception):
    """Base class for all trading-bot errors."""


class ValidationError(TradingBotError):
    """Raised when user-provided input fails validation."""


class ExchangeAPIError(TradingBotError):
    """
    Raised when Binance rejects a request (bad symbol, insufficient
    balance, invalid params, etc.). Carries the exchange's error code
    where available.
    """

    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


class NetworkError(TradingBotError):
    """Raised for connection failures, timeouts, or DNS issues."""


class ConfigurationError(TradingBotError):
    """Raised when required configuration (e.g. API keys) is missing/invalid."""
