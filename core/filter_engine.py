"""
Filter Engine Module

This module provides article filtering capabilities based on time ranges
and user interests. It helps users find relevant news articles matching
their preferences.
"""

from typing import List, Dict, Callable, Optional
from datetime import datetime, timedelta
import pytz

from config import get_settings
from utils.logger import get_logger


logger = get_logger(__name__)


class ArticleFilter:
    """
    ArticleFilter class for filtering news articles.

    This class provides methods to filter articles based on:
    - Time range (today, week, month)
    - User interests/categories
    - Maximum article limit

    Attributes:
        timezone: UTC timezone for date handling
        settings: Application configuration settings
    """

    def __init__(self):
        """Initialize the ArticleFilter with timezone and settings."""
        self.timezone = pytz.UTC
        self.settings = get_settings().get_config()

        # Define time filter functions
        self._init_time_filters()

        logger.info("ArticleFilter initialized")

    def _init_time_filters(self):
        """Initialize time range filter functions."""
        now = datetime.now(self.timezone)

        self.time_filters: Dict[str, Callable[[Dict], bool]] = {
            "today": lambda x: self._to_utc(
                x.get("published", datetime.now(self.timezone))
            ).date()
            == now.date(),
            "week": lambda x: self._to_utc(
                x.get("published", datetime.now(self.timezone))
            )
            >= now - timedelta(days=7),
            "month": lambda x: self._to_utc(
                x.get("published", datetime.now(self.timezone))
            )
            >= now - timedelta(days=30),
        }

    def _to_utc(self, dt: datetime) -> datetime:
        """
        Convert datetime to UTC timezone-aware datetime.

        Args:
            dt: Datetime object (may or may not be timezone-aware)

        Returns:
            Timezone-aware datetime in UTC
        """
        if dt.tzinfo is None:
            return self.timezone.localize(dt)
        return dt.astimezone(self.timezone)

    def _matches_interests(self, article: Dict, interests: List[str]) -> bool:
        """
        Check if article matches any of the user interests.

        Args:
            article: Article dictionary
            interests: List of interest keywords

        Returns:
            True if article matches at least one interest
        """
        if not interests:
            return True  # No interests specified = match all

        # Combine title and summary for searching
        content = f"{article.get('title', '')} {article.get('summary', '')}".lower()
        category = article.get("category", "").lower()

        # Check if any interest keyword appears in content
        for interest in interests:
            interest_lower = interest.lower()
            if interest_lower in content or interest_lower == category:
                return True

        return False

    def filter_by_time(self, articles: List[Dict], time_range: str) -> List[Dict]:
        """
        Filter articles by time range.

        Args:
            articles: List of article dictionaries
            time_range: Time range key (today, week, month)

        Returns:
            Filtered list of articles within the time range
        """
        # Get time filter function
        time_filter = self.time_filters.get(
            time_range,
            self.time_filters["week"],  # Default to week
        )

        # Apply filter
        filtered = [article for article in articles if time_filter(article)]

        logger.debug(
            f"Time filter '{time_range}': {len(filtered)}/{len(articles)} articles"
        )

        return filtered

    def filter_by_interests(
        self, articles: List[Dict], interests: List[str]
    ) -> List[Dict]:
        """
        Filter articles by user interests.

        Args:
            articles: List of article dictionaries
            interests: List of interest keywords

        Returns:
            Filtered list of articles matching interests
        """
        if not interests:
            logger.debug("No interests specified, returning all articles")
            return articles

        filtered = [
            article
            for article in articles
            if self._matches_interests(article, interests)
        ]

        logger.debug(f"Interest filter: {len(filtered)}/{len(articles)} articles match")

        return filtered

    def filter_articles(
        self,
        articles: List[Dict],
        interests: Optional[List[str]] = None,
        time_range: Optional[str] = None,
        max_articles: Optional[int] = None,
    ) -> List[Dict]:
        """
        Filter articles by multiple criteria.

        This is the main filtering method that applies time range filtering,
        interest filtering, and limits the number of results.

        Args:
            articles: List of article dictionaries
            interests: List of interest keywords (optional)
            time_range: Time range key - today/week/month (optional)
            max_articles: Maximum number of articles to return (optional)

        Returns:
            Filtered and sorted list of articles (newest first)
        """
        # Use defaults if not provided
        if interests is None:
            interests = self.settings.default_interests
        if time_range is None:
            time_range = self.settings.default_time_range
        if max_articles is None:
            max_articles = self.settings.default_max_articles

        logger.info(
            f"Filtering {len(articles)} articles with "
            f"interests={interests}, time_range={time_range}, max={max_articles}"
        )

        # Step 1: Filter by time range
        time_filtered = self.filter_by_time(articles, time_range)

        # Step 2: Filter by interests
        interest_filtered = self.filter_by_interests(time_filtered, interests)

        # Step 3: Sort by date (newest first)
        sorted_articles = sorted(
            interest_filtered,
            key=lambda x: x.get("published", datetime.min),
            reverse=True,
        )

        # Step 4: Limit results
        final_articles = sorted_articles[:max_articles]

        logger.info(
            f"Filter complete: {len(final_articles)}/{len(articles)} articles returned"
        )

        return final_articles

    def get_available_time_ranges(self) -> List[str]:
        """
        Get list of available time range options.

        Returns:
            List of time range keys
        """
        return list(self.time_filters.keys())
