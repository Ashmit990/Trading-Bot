"""
Centralized, validated configuration.

Production apps shouldn't sprinkle `os.getenv(...)` calls across the
codebase — one Settings object, loaded once, validated at startup, and
passed to whatever needs it. If a required setting is missing or malformed,
the app fails fast at startup with a clear error instead of failing deep
inside an API call.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    binance_api_key: str = Field(..., description="Binance Futures Testnet/Demo API key")
    binance_api_secret: str = Field(..., description="Binance Futures Testnet/Demo API secret")
    use_testnet: bool = Field(
        default=False,
        description="Classic testnet (testnet.binancefuture.com). Mutually exclusive with use_demo.",
    )
    use_demo: bool = Field(
        default=True,
        description="Binance Demo Trading (demo-fapi.binance.com) — the current replacement "
        "for the classic web testnet, which Binance paused for a revamp in Aug 2025.",
    )

    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/trading_bot.log")
    log_max_bytes: int = Field(default=5_000_000, description="Rotate log after this many bytes")
    log_backup_count: int = Field(default=3, description="Number of rotated log files to keep")

    request_timeout_seconds: int = Field(default=10)
    max_retries: int = Field(default=3, description="Retries for transient network errors")


def load_settings() -> Settings:
    """
    Load settings from environment / .env file.
    Raising here (instead of deep in the client) means missing config is
    caught immediately, with a clear pydantic validation error.
    """
    return Settings()
