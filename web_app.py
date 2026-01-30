"""
Web Application - Streamlit Interface

Provides a user-friendly web interface for the News Summarizer using Streamlit.
Users can fetch news, set preferences, and view summarized articles through
an interactive web UI.

Usage:
    streamlit run web_app.py
"""

import streamlit as st
import json
from datetime import datetime
from typing import List, Dict, Optional

from core import NewsFetcher, NewsSummarizer, ArticleFilter, LocationService
from utils import FileHandler, get_logger
from config import get_settings


logger = get_logger(__name__)


def initialize_session_state():
    """Initialize Streamlit session state variables."""
    if "articles" not in st.session_state:
        st.session_state.articles = []
    if "summarized_articles" not in st.session_state:
        st.session_state.summarized_articles = []
    if "location" not in st.session_state:
        st.session_state.location = None
    if "interests" not in st.session_state:
        st.session_state.interests = ["politics", "technology", "sports"]
    if "time_range" not in st.session_state:
        st.session_state.time_range = "week"
    if "max_articles" not in st.session_state:
        st.session_state.max_articles = 10


def load_preferences(file_handler: FileHandler) -> Dict:
    """Load user preferences from config file."""
    try:
        prefs = file_handler.read_json("config/user_preferences.json")
        if prefs:
            return prefs
    except Exception:
        pass

    # Default preferences
    return {
        "interests": ["politics", "technology", "sports"],
        "time_range": "week",
        "max_articles": 10,
    }


def save_preferences(preferences: Dict, file_handler: FileHandler):
    """Save user preferences to config file."""
    try:
        file_handler.write_json(preferences, filename="config/user_preferences.json")
        return True
    except Exception as e:
        logger.error(f"Error saving preferences: {e}")
        return False


def render_sidebar(
    location_service: LocationService,
    filter_engine: ArticleFilter,
    file_handler: FileHandler,
) -> tuple:
    """
    Render sidebar with preferences and controls.

    Returns:
        Tuple of (interests, time_range, max_articles, location)
    """
    with st.sidebar:
        st.header("⚙️ Settings")

        # Location section
        st.subheader("📍 Location")

        location_option = st.radio(
            "Location source:",
            ["Auto-detect", "Manual entry"],
            index=0 if st.session_state.location is None else 1,
        )

        if location_option == "Auto-detect":
            if st.button("🌍 Detect My Location"):
                with st.spinner("Detecting location..."):
                    st.session_state.location = location_service.get_location()
                st.success("Location detected!")
        else:
            col1, col2 = st.columns(2)
            with col1:
                city = st.text_input("City", value="New York")
            with col2:
                state = st.text_input("State", value="NY")

            if st.button("Set Location"):
                st.session_state.location = {
                    "city": city,
                    "state": state,
                    "country": "US",
                    "lat": 0.0,
                    "lng": 0.0,
                }
                st.success(f"Location set to {city}, {state}")

        # Display current location
        if st.session_state.location:
            loc = st.session_state.location
            st.info(
                f"Current: {loc.get('city', 'Unknown')}, {loc.get('state', 'Unknown')}"
            )

        st.divider()

        # Interests section
        st.subheader("🎯 Interests")

        available_interests = [
            "politics",
            "technology",
            "sports",
            "business",
            "health",
            "entertainment",
            "education",
            "science",
        ]

        interests = st.multiselect(
            "Select topics you're interested in:",
            options=available_interests,
            default=st.session_state.interests,
        )

        st.session_state.interests = interests if interests else ["general"]

        # Time range
        st.subheader("⏰ Time Range")

        time_range = st.radio(
            "Show articles from:",
            options=["today", "week", "month"],
            index=["today", "week", "month"].index(st.session_state.time_range),
            horizontal=True,
        )

        st.session_state.time_range = time_range

        # Max articles
        st.subheader("📊 Article Limit")

        max_articles = st.slider(
            "Maximum articles to display:",
            min_value=1,
            max_value=50,
            value=st.session_state.max_articles,
        )

        st.session_state.max_articles = max_articles

        st.divider()

        # Save preferences
        if st.button("💾 Save Preferences"):
            preferences = {
                "interests": st.session_state.interests,
                "time_range": st.session_state.time_range,
                "max_articles": st.session_state.max_articles,
                "location": st.session_state.location,
            }
            if save_preferences(preferences, file_handler):
                st.success("Preferences saved!")
            else:
                st.error("Failed to save preferences")

        # About section
        st.divider()
        st.markdown("---")
        st.caption("News Summarizer v1.0")
        st.caption("Powered by Ollama AI & DuckDuckGo")

    return (
        st.session_state.interests,
        st.session_state.time_range,
        st.session_state.max_articles,
        st.session_state.location,
    )


def fetch_news_callback(
    fetcher: NewsFetcher,
    filter_engine: ArticleFilter,
    location: Dict,
    interests: List[str],
    time_range: str,
    max_articles: int,
):
    """Callback function for fetching news."""
    with st.spinner("🔍 Searching for news articles..."):
        # Fetch articles
        articles = fetcher.fetch_news(location=location)
        st.session_state.articles = articles

        # Filter articles
        filtered = filter_engine.filter_articles(
            articles,
            interests=interests,
            time_range=time_range,
            max_articles=max_articles,
        )

        st.session_state.filtered_articles = filtered
        st.session_state.summarized_articles = []


def summarize_callback(summarizer: NewsSummarizer, file_handler: FileHandler):
    """Callback function for generating summaries."""
    articles = st.session_state.get("filtered_articles", [])

    if not articles:
        st.warning("Please fetch news articles first!")
        return

    with st.spinner("🤖 Generating AI summaries... This may take a moment."):
        summarized = summarizer.generate_summaries(articles)
        st.session_state.summarized_articles = summarized

        # Auto-save to output
        file_handler.save_articles(
            summarized,
            format="json",
            filename=f"web_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        )


def export_callback(file_handler: FileHandler, format: str):
    """Callback function for exporting articles."""
    articles = st.session_state.get("summarized_articles", [])

    if not articles:
        articles = st.session_state.get("filtered_articles", [])

    if not articles:
        st.warning("No articles to export!")
        return False

    filename = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    success = file_handler.save_articles(articles, format=format, filename=filename)

    if success:
        st.success(f"✓ Exported to output_data/{filename}.{format}")
        return True
    else:
        st.error("Export failed")
        return False


def render_article_card(article: Dict, with_summary: bool = False):
    """Render a single article card."""
    with st.container():
        st.markdown(f"### 📰 {article.get('title', 'Untitled')}")

        col1, col2, col3 = st.columns([2, 2, 1])

        with col1:
            st.markdown(f"**Source:** {article.get('source', 'Unknown')}")

        with col2:
            published = article.get("published")
            if published:
                if isinstance(published, datetime):
                    date_str = published.strftime("%Y-%m-%d %H:%M")
                else:
                    date_str = str(published)
                st.markdown(f"**Published:** {date_str}")

        with col3:
            category = article.get("category", "general")
            st.markdown(f"**Category:** {category}")

        # Show original summary
        with st.expander("📄 Original Summary"):
            st.write(article.get("summary", "No summary available"))

        # Show AI summary if available
        if with_summary and "generated_summary" in article:
            with st.container():
                st.markdown("**🤖 AI Summary:**")
                st.info(article["generated_summary"])

        # Link button
        link = article.get("link", "")
        if link:
            st.link_button("🔗 Read Full Article", link)

        st.divider()


def main():
    """Main function for Streamlit web application."""
    # Page configuration
    st.set_page_config(
        page_title="News Summarizer",
        page_icon="🗞️",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize components
    settings = get_settings().get_config()
    fetcher = NewsFetcher()
    summarizer = NewsSummarizer()
    filter_engine = ArticleFilter()
    location_service = LocationService()
    file_handler = FileHandler()

    # Initialize session state
    initialize_session_state()

    # Header
    st.title("🗞️ AI-Powered News Summarizer")
    st.markdown(
        "Get personalized news summaries powered by AI. "
        "Fetch news based on your location and interests."
    )

    # Sidebar
    interests, time_range, max_articles, location = render_sidebar(
        location_service, filter_engine, file_handler
    )

    # Main content area
    st.divider()

    # Action buttons
    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])

    with col1:
        if st.button("🔍 Fetch News", use_container_width=True, type="primary"):
            if not location:
                st.error("Please set your location first!")
            else:
                fetch_news_callback(
                    fetcher,
                    filter_engine,
                    location,
                    interests,
                    time_range,
                    max_articles,
                )

    with col2:
        if st.button("🤖 Generate Summaries", use_container_width=True):
            summarize_callback(summarizer, file_handler)

    with col3:
        export_format = st.selectbox(
            "Format:", options=["json", "csv", "text"], label_visibility="collapsed"
        )

    with col4:
        if st.button("💾 Export", use_container_width=True):
            export_callback(file_handler, export_format)

    # Display articles
    st.divider()

    # Check what to display
    summarized = st.session_state.get("summarized_articles", [])
    filtered = st.session_state.get("filtered_articles", [])

    if summarized:
        st.header(f"📋 Summarized Articles ({len(summarized)})")
        for article in summarized:
            render_article_card(article, with_summary=True)

    elif filtered:
        st.header(f"📰 Filtered Articles ({len(filtered)})")
        st.info("💡 Click 'Generate Summaries' to create AI-powered summaries")
        for article in filtered:
            render_article_card(article, with_summary=False)

    else:
        st.info(
            "👋 Welcome! Click '🔍 Fetch News' to get started with "
            "personalized news articles."
        )

        # Show instructions
        with st.expander("📖 How to use"):
            st.markdown("""
            ### Quick Start Guide
            
            1. **Set your location** using the sidebar (auto-detect or manual)
            2. **Select your interests** from the available topics
            3. **Choose a time range** (today, week, or month)
            4. **Click 'Fetch News'** to search for articles
            5. **Click 'Generate Summaries'** to create AI summaries
            6. **Export results** in JSON, CSV, or text format
            
            ### Tips
            
            - Save your preferences to keep settings between sessions
            - The AI summarization requires an Ollama server running locally
            - Exported files are saved to the `output_data/` directory
            - You can customize search queries by creating `input_data/queries.json`
            """)


if __name__ == "__main__":
    main()
