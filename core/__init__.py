"""
Core module initialization.

Exports main classes for news fetching, summarization, filtering, and location services.
"""

from .news_fetcher import NewsFetcher
from .summarizer import NewsSummarizer
from .filter_engine import ArticleFilter
from .location_service import LocationService

__all__ = [
    "NewsFetcher",
    "NewsSummarizer",
    "ArticleFilter",
    "LocationService",
]
