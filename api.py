"""
REST API - FastAPI Interface

Provides a RESTful API for programmatic access to the News Summarizer.
Supports fetching news, filtering articles, and generating summaries
via HTTP endpoints.

Usage:
    python api.py              # Start server on default port 8000
    python api.py --port 8080  # Start on custom port

    # Or using uvicorn directly:
    uvicorn api:app --reload --port 8000

API Documentation:
    - Interactive docs: http://localhost:8000/docs
    - Alternative docs: http://localhost:8000/redoc
"""

from typing import List, Dict, Optional, Any
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from core import NewsFetcher, NewsSummarizer, ArticleFilter, LocationService
from utils import FileHandler, get_logger
from config import get_settings


logger = get_logger(__name__)


# ============== Pydantic Models ==============


class LocationInput(BaseModel):
    """Location input model."""

    city: str = Field(..., description="City name")
    state: str = Field(..., description="State or province code")
    country: str = Field(default="US", description="Country code")


class NewsRequest(BaseModel):
    """News fetch request model."""

    location: Optional[LocationInput] = Field(
        None, description="Location for local news"
    )
    interests: List[str] = Field(
        default=["politics", "technology", "sports"], description="Topics of interest"
    )
    time_range: str = Field(
        default="week", description="Time range: today, week, or month"
    )
    max_articles: int = Field(
        default=10, ge=1, le=50, description="Maximum articles to return"
    )
    custom_queries: Optional[List[str]] = Field(
        None, description="Custom search queries"
    )
    generate_summaries: bool = Field(
        default=False, description="Whether to generate AI summaries"
    )


class ArticleResponse(BaseModel):
    """Article response model."""

    title: str
    summary: str
    link: str
    published: datetime
    source: str
    category: str
    generated_summary: Optional[str] = None


class NewsResponse(BaseModel):
    """News response model."""

    status: str
    total_articles: int
    location: Optional[Dict[str, Any]]
    interests: List[str]
    time_range: str
    articles: List[ArticleResponse]
    processing_time_ms: float


class SummaryRequest(BaseModel):
    """Summary generation request model."""

    title: str
    summary: str
    link: str
    category: str = "general"
    source: str = "Unknown"


class SummaryResponse(BaseModel):
    """Summary response model."""

    title: str
    original_summary: str
    generated_summary: str
    link: str


class HealthResponse(BaseModel):
    """Health check response model."""

    status: str
    version: str = "1.0.0"
    timestamp: datetime


class ConfigResponse(BaseModel):
    """Configuration response model."""

    ollama_base_url: str
    ollama_model: str
    default_time_range: str
    default_max_articles: int
    available_time_ranges: List[str]


# ============== FastAPI Application ==============


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - initialize components."""
    logger.info("Starting News Summarizer API")

    # Initialize components
    app.state.fetcher = NewsFetcher()
    app.state.summarizer = NewsSummarizer()
    app.state.filter = ArticleFilter()
    app.state.location = LocationService()
    app.state.file_handler = FileHandler()

    yield

    # Cleanup
    logger.info("Shutting down News Summarizer API")


app = FastAPI(
    title="News Summarizer API",
    description="AI-powered news fetching and summarization API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============== API Endpoints ==============


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "News Summarizer API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", timestamp=datetime.now())


@app.get("/config", response_model=ConfigResponse)
async def get_config():
    """Get current configuration settings."""
    settings = get_settings().get_config()
    return ConfigResponse(
        ollama_base_url=settings.ollama_base_url,
        ollama_model=settings.ollama_model,
        default_time_range=settings.default_time_range,
        default_max_articles=settings.default_max_articles,
        available_time_ranges=settings.available_time_ranges,
    )


@app.post("/news", response_model=NewsResponse)
async def fetch_news(request: NewsRequest):
    """
    Fetch news articles based on location and interests.

    This endpoint performs the complete pipeline:
    1. Fetches news articles
    2. Filters by interests and time range
    3. Optionally generates AI summaries

    Returns a list of articles with metadata.
    """
    import time

    start_time = time.time()

    try:
        # Get components from app state
        fetcher = app.state.fetcher
        filter_engine = app.state.filter
        summarizer = app.state.summarizer
        location_service = app.state.location

        # Determine location
        if request.location:
            location = {
                "city": request.location.city,
                "state": request.location.state,
                "country": request.location.country,
                "lat": 0.0,
                "lng": 0.0,
            }
        else:
            location = location_service.get_location()

        # Fetch news
        articles = fetcher.fetch_news(
            location=location, custom_queries=request.custom_queries
        )

        # Filter articles
        filtered = filter_engine.filter_articles(
            articles,
            interests=request.interests,
            time_range=request.time_range,
            max_articles=request.max_articles,
        )

        # Generate summaries if requested
        if request.generate_summaries and filtered:
            filtered = summarizer.generate_summaries(filtered)

        processing_time = (time.time() - start_time) * 1000

        return NewsResponse(
            status="success",
            total_articles=len(filtered),
            location=location,
            interests=request.interests,
            time_range=request.time_range,
            articles=filtered,
            processing_time_ms=processing_time,
        )

    except Exception as e:
        logger.error(f"Error in fetch_news: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/summarize", response_model=SummaryResponse)
async def summarize_article(request: SummaryRequest):
    """
    Generate AI summary for a single article.

    Provide article details and receive an AI-generated summary.
    """
    try:
        summarizer = app.state.summarizer

        article = {
            "title": request.title,
            "summary": request.summary,
            "link": request.link,
            "category": request.category,
            "source": request.source,
        }

        generated = summarizer.generate_summary(article)

        return SummaryResponse(
            title=request.title,
            original_summary=request.summary,
            generated_summary=generated,
            link=request.link,
        )

    except Exception as e:
        logger.error(f"Error in summarize_article: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/location", response_model=Dict[str, Any])
async def get_current_location():
    """
    Get current detected location.

    Returns the user's location based on IP geolocation.
    """
    try:
        location_service = app.state.location
        location = location_service.get_location()
        return location
    except Exception as e:
        logger.error(f"Error getting location: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/interests", response_model=List[str])
async def get_available_interests():
    """
    Get list of available interest categories.

    Returns all supported topic categories for filtering.
    """
    return [
        "politics",
        "technology",
        "sports",
        "business",
        "health",
        "entertainment",
        "education",
        "science",
    ]


@app.get("/time-ranges", response_model=List[str])
async def get_time_ranges():
    """
    Get list of available time range options.

    Returns supported time range filters.
    """
    filter_engine = app.state.filter
    return filter_engine.get_available_time_ranges()


@app.post("/filter")
async def filter_articles(
    articles: List[Dict],
    interests: List[str] = Query(default=["politics", "technology"]),
    time_range: str = Query(default="week"),
    max_articles: int = Query(default=10, ge=1, le=50),
):
    """
    Filter existing articles by interests and time range.

    Provide a list of articles and filter criteria.
    Returns filtered list of articles.
    """
    try:
        filter_engine = app.state.filter

        filtered = filter_engine.filter_articles(
            articles,
            interests=interests,
            time_range=time_range,
            max_articles=max_articles,
        )

        return {
            "status": "success",
            "total_filtered": len(filtered),
            "articles": filtered,
        }

    except Exception as e:
        logger.error(f"Error in filter_articles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== Main Entry Point ==============


def main():
    """Main function to start the API server."""
    import argparse

    parser = argparse.ArgumentParser(description="News Summarizer API Server")
    parser.add_argument(
        "--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="Port to bind to (default: 8000)"
    )
    parser.add_argument(
        "--reload", action="store_true", help="Enable auto-reload for development"
    )

    args = parser.parse_args()

    logger.info(f"Starting API server on {args.host}:{args.port}")

    uvicorn.run("api:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
