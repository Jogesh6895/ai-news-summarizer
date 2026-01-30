"""
News Fetcher Module

This module provides functionality to fetch news articles from various sources
using DuckDuckGo search. It handles rate limiting, error handling, and
duplicate removal.
"""

import json
from typing import List, Dict, Optional
from datetime import datetime
from time import sleep
from random import uniform
import pytz
from duckduckgo_search import DDGS

from config import get_settings
from utils.logger import get_logger


logger = get_logger(__name__)


class NewsFetcher:
    """
    NewsFetcher class for retrieving news articles from DuckDuckGo search.

    This class provides methods to fetch news based on location and general
    queries. It implements rate limiting and error handling to ensure
    reliable operation.

    Attributes:
        settings: Application configuration settings
        timezone: UTC timezone for date handling
    """

    def __init__(self):
        """Initialize the NewsFetcher with configuration settings."""
        self.settings = get_settings().get_config()
        self.timezone = pytz.UTC
        logger.info("NewsFetcher initialized")

    def _fetch_duckduckgo_news(
        self, query: str, max_results: Optional[int] = None
    ) -> List[Dict]:
        """
        Fetch news using DuckDuckGo search API.

        Args:
            query: Search query string
            max_results: Maximum number of results to return (default from config)

        Returns:
            List of article dictionaries containing title, summary, link,
            published date, source, and category

        Raises:
            Exception: If DuckDuckGo search fails, returns empty list
        """
        if max_results is None:
            max_results = self.settings.max_results_per_query

        articles = []

        try:
            logger.info(f"Fetching news for query: '{query}'")

            # Initialize DuckDuckGo search API
            ddg_api = DDGS()

            # Perform the search with DuckDuckGo
            results = ddg_api.text(keywords=query, max_results=max_results)

            # Process search results
            for result in results:
                title = result.get("title", "").strip()
                link = result.get("href", "").strip()
                snippet = result.get("body", "").strip()

                # Validate required fields
                if title and link:
                    articles.append(
                        {
                            "title": title,
                            "summary": snippet,
                            "link": link,
                            "published": datetime.now(self.timezone),
                            "source": "DuckDuckGo",
                            "category": "general",
                        }
                    )
                    logger.debug(f"Added article: {title[:50]}...")

            if not articles:
                logger.warning(f"No news results found for query: '{query}'")
            else:
                logger.info(f"Found {len(articles)} articles for query: '{query}'")

        except Exception as e:
            logger.error(
                f"Error fetching news from DuckDuckGo for query '{query}': {str(e)}"
            )

        return articles

    def _get_default_feeds(self) -> Dict:
        """
        Get default search queries for general news topics.

        Returns:
            Dictionary containing default feed configurations with
            name, query, and category for each feed
        """
        return {
            "default": [
                {"name": "General News", "query": "latest news", "category": "general"},
                {
                    "name": "Technology News",
                    "query": "latest technology news",
                    "category": "technology",
                },
                {
                    "name": "Business News",
                    "query": "latest business news",
                    "category": "business",
                },
                {
                    "name": "Sports News",
                    "query": "latest sports news",
                    "category": "sports",
                },
                {
                    "name": "Health News",
                    "query": "latest health news",
                    "category": "health",
                },
                {
                    "name": "Politics News",
                    "query": "latest politics news",
                    "category": "politics",
                },
                {
                    "name": "Entertainment News",
                    "query": "latest entertainment news",
                    "category": "entertainment",
                },
            ]
        }

    def _get_location_query(self, location: Dict) -> str:
        """
        Generate a search query based on location.

        Args:
            location: Dictionary containing city and state

        Returns:
            Formatted search query string for local news
        """
        city = location.get("city", "").replace(" ", "+")
        state = location.get("state", "")

        if city and state:
            query = f"{city} {state} local news"
        elif city:
            query = f"{city} local news"
        else:
            query = "latest local news"

        logger.debug(f"Generated location query: {query}")
        return query

    def _apply_rate_limit(self):
        """Apply random delay between requests to avoid rate limiting."""
        delay = uniform(
            self.settings.rate_limit_delay_min, self.settings.rate_limit_delay_max
        )
        logger.debug(f"Applying rate limit delay: {delay:.2f}s")
        sleep(delay)

    def fetch_news(
        self,
        location: Optional[Dict] = None,
        custom_queries: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Fetch news articles based on location and/or custom queries.

        This method fetches news using multiple strategies:
        1. Location-specific search query (if location provided)
        2. Custom queries (if provided)
        3. Default general news queries (fallback)

        Args:
            location: Optional dictionary with city and state for local news
            custom_queries: Optional list of custom search queries

        Returns:
            List of unique articles sorted by publication date (newest first)
        """
        articles = []

        # Strategy 1: Use location-specific search query
        if location:
            try:
                location_query = self._get_location_query(location)
                location_articles = self._fetch_duckduckgo_news(location_query)
                articles.extend(location_articles)
                self._apply_rate_limit()
            except Exception as e:
                logger.error(f"Error fetching location-specific news: {str(e)}")

        # Strategy 2: Use custom queries
        if custom_queries:
            for query in custom_queries:
                try:
                    custom_articles = self._fetch_duckduckgo_news(query)
                    articles.extend(custom_articles)
                    self._apply_rate_limit()
                except Exception as e:
                    logger.error(f"Error fetching custom query '{query}': {str(e)}")

        # Strategy 3: Use default search queries if not enough articles
        if len(articles) < self.settings.min_articles_threshold:
            logger.info(f"Insufficient articles ({len(articles)}), fetching defaults")
            try:
                default_feeds = self._get_default_feeds()["default"]
                for feed in default_feeds:
                    query = feed["query"]
                    default_articles = self._fetch_duckduckgo_news(query)
                    articles.extend(default_articles)

                    # Stop if we have enough articles
                    if len(articles) >= self.settings.min_articles_threshold:
                        break

                    self._apply_rate_limit()
            except Exception as e:
                logger.error(f"Error fetching default news: {str(e)}")

        # Remove duplicates and sort by date
        unique_articles = self._remove_duplicates(articles)
        sorted_articles = sorted(
            unique_articles, key=lambda x: x["published"], reverse=True
        )

        logger.info(f"Total unique articles fetched: {len(sorted_articles)}")
        return sorted_articles

    def _remove_duplicates(self, articles: List[Dict]) -> List[Dict]:
        """
        Remove duplicate articles based on title similarity.

        Args:
            articles: List of article dictionaries

        Returns:
            List of unique articles
        """
        seen_titles = set()
        unique_articles = []

        for article in articles:
            # Normalize title for comparison
            title_key = article["title"].lower().strip()

            if title_key and title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_articles.append(article)

        logger.debug(f"Removed {len(articles) - len(unique_articles)} duplicates")
        return unique_articles
