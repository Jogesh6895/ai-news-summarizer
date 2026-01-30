"""
Logger Module

Provides centralized logging configuration for the News Summarizer application.
Ensures consistent logging format and levels across all modules.
"""

import logging
import sys
from typing import Optional

from config import get_settings


# Cache of loggers to avoid creating duplicates
_logger_cache: dict = {}


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    Get or create a logger with the specified name.

    This function provides a centralized way to create loggers with
    consistent formatting and configuration. Loggers are cached to
    avoid duplicate creation.

    Args:
        name: Logger name (typically __name__)
        level: Optional log level override (DEBUG, INFO, WARNING, ERROR, CRITICAL)

    Returns:
        Configured logger instance

    Example:
        >>> from utils.logger import get_logger
        >>> logger = get_logger(__name__)
        >>> logger.info("Application started")
    """
    # Check cache first
    if name in _logger_cache:
        return _logger_cache[name]

    # Get settings
    try:
        settings = get_settings().get_config()
        log_level = level or settings.log_level
        log_format = settings.log_format
    except Exception:
        # Fallback defaults if settings not available
        log_level = level or "INFO"
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Create logger
    logger = logging.getLogger(name)

    # Set level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    # Remove existing handlers to avoid duplicates
    logger.handlers = []

    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)

    # Create formatter
    formatter = logging.Formatter(log_format)
    console_handler.setFormatter(formatter)

    # Add handler to logger
    logger.addHandler(console_handler)

    # Prevent propagation to root logger
    logger.propagate = False

    # Cache logger
    _logger_cache[name] = logger

    return logger


def set_global_level(level: str):
    """
    Set the logging level for all cached loggers.

    Args:
        level: Log level to set (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    for logger in _logger_cache.values():
        logger.setLevel(numeric_level)
        for handler in logger.handlers:
            handler.setLevel(numeric_level)


def clear_cache():
    """Clear the logger cache. Useful for testing."""
    global _logger_cache
    _logger_cache = {}
