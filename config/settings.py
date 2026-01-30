"""
Configuration module for News Summarizer application.
Handles all application settings and configuration management.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict


@dataclass
class AppConfig:
    """Application configuration class."""

    # Paths
    base_dir: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    config_dir: Path = field(init=False)
    input_dir: Path = field(init=False)
    output_dir: Path = field(init=False)

    # API Settings
    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_model: str = "llama3.2"

    # Search Settings
    max_results_per_query: int = 5
    rate_limit_delay_min: float = 1.0
    rate_limit_delay_max: float = 2.0
    min_articles_threshold: int = 10

    # Filtering Settings
    default_time_range: str = "week"
    default_max_articles: int = 10
    available_time_ranges: List[str] = field(
        default_factory=lambda: ["today", "week", "month"]
    )

    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    def __post_init__(self):
        """Initialize derived paths after dataclass initialization."""
        self.config_dir = self.base_dir / "config"
        self.input_dir = self.base_dir / "input_data"
        self.output_dir = self.base_dir / "output_data"

        # Create directories if they don't exist
        self.config_dir.mkdir(exist_ok=True)
        self.input_dir.mkdir(exist_ok=True)
        self.output_dir.mkdir(exist_ok=True)


class Settings:
    """
    Settings manager for the News Summarizer application.

    This class handles loading and saving configuration from environment variables
    and configuration files. No secrets are stored in code - all sensitive values
    must be provided via environment variables or .env file.
    """

    def __init__(self):
        """Initialize settings with environment variables and defaults."""
        self.config = AppConfig()

        # Override with environment variables
        self._load_from_env()

    def _load_from_env(self):
        """Load configuration from environment variables."""
        # API Settings
        self.config.ollama_base_url = os.getenv(
            "OLLAMA_BASE_URL", self.config.ollama_base_url
        )
        self.config.ollama_model = os.getenv("OLLAMA_MODEL", self.config.ollama_model)

        # Search Settings
        self.config.max_results_per_query = int(
            os.getenv("MAX_RESULTS_PER_QUERY", self.config.max_results_per_query)
        )
        self.config.min_articles_threshold = int(
            os.getenv("MIN_ARTICLES_THRESHOLD", self.config.min_articles_threshold)
        )

        # Filtering Settings
        self.config.default_time_range = os.getenv(
            "DEFAULT_TIME_RANGE", self.config.default_time_range
        )
        self.config.default_max_articles = int(
            os.getenv("DEFAULT_MAX_ARTICLES", self.config.default_max_articles)
        )

        # Logging
        self.config.log_level = os.getenv("LOG_LEVEL", self.config.log_level)

    def get_config(self) -> AppConfig:
        """Get the current application configuration."""
        return self.config

    def get_config_dict(self) -> Dict[str, Any]:
        """Get configuration as a dictionary (for serialization)."""
        return asdict(self.config)


# Global settings instance
_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the global settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
