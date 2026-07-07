import pytest

from trading_bot.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(
        binance_api_key="test_key",
        binance_api_secret="test_secret",
        use_testnet=True,
        log_file="logs/test.log",
        max_retries=2,
    )
