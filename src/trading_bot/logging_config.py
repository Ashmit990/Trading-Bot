"""
Logging setup: rotating file handler (so logs don't grow forever) plus
a clean console stream. One place to configure logging, called once at
startup.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from trading_bot.config import Settings

_LOGGER_NAME = "trading_bot"


def setup_logger(settings: Settings) -> logging.Logger:
    logger = logging.getLogger(_LOGGER_NAME)

    if logger.handlers:  # already configured (e.g. in tests) — don't duplicate
        return logger

    log_dir = os.path.dirname(settings.log_file) or "."
    os.makedirs(log_dir, exist_ok=True)

    logger.setLevel(logging.DEBUG)

    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    )
    console_formatter = logging.Formatter("%(levelname)-8s | %(message)s")

    file_handler = RotatingFileHandler(
        settings.log_file,
        maxBytes=settings.log_max_bytes,
        backupCount=settings.log_backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger() -> logging.Logger:
    """Fetch the already-configured logger from anywhere in the app."""
    return logging.getLogger(_LOGGER_NAME)
