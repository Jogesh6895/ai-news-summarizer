#!/usr/bin/env python3
"""
Command Line Interface (CLI) for News Summarizer

Provides command-line access to news fetching, filtering, and summarization
functionality. Supports various options for customization and output.

Usage:
    python cli.py --help
    python cli.py fetch --interests technology sports
    python cli.py summarize --input-file articles.json
"""

import click
import json
from typing import List, Optional
from datetime import datetime

from core import NewsFetcher, NewsSummarizer, ArticleFilter, LocationService
from utils import FileHandler, get_logger
from config import get_settings


logger = get_logger(__name__)


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.option("--quiet", "-q", is_flag=True, help="Suppress non-error output")
@click.pass_context
def cli(ctx, verbose: bool, quiet: bool):
    """
    News Summarizer CLI - Fetch and summarize news articles.

    Use subcommands to perform specific operations:

    \b
    - fetch: Fetch news articles
    - filter: Filter articles by interests
    - summarize: Generate AI summaries
    - full: Complete fetch-filter-summarize pipeline
    """
    # Ensure context object exists
    ctx.ensure_object(dict)

    # Set log level based on options
    if quiet:
        # Suppress INFO and DEBUG
        import logging

        logging.getLogger().setLevel(logging.WARNING)
    elif verbose:
        # Enable DEBUG
        import logging

        logging.getLogger().setLevel(logging.DEBUG)

    # Initialize components
    ctx.obj["fetcher"] = NewsFetcher()
    ctx.obj["summarizer"] = NewsSummarizer()
    ctx.obj["filter"] = ArticleFilter()
    ctx.obj["location"] = LocationService()
    ctx.obj["file_handler"] = FileHandler()


@cli.command()
@click.option(
    "--location", "-l", help='Location in format "City, State" (e.g., "New York, NY")'
)
@click.option(
    "--interests",
    "-i",
    multiple=True,
    help="Interest categories to filter by (can specify multiple)",
)
@click.option(
    "--time-range",
    "-t",
    type=click.Choice(["today", "week", "month"]),
    default="week",
    help="Time range for articles",
)
@click.option(
    "--max-articles",
    "-m",
    type=int,
    default=10,
    help="Maximum number of articles to fetch",
)
@click.option(
    "--output",
    "-o",
    type=click.Choice(["json", "csv", "text", "none"]),
    default="json",
    help="Output format",
)
@click.option("--output-file", "-f", help="Custom output filename")
@click.option(
    "--use-input-queries",
    is_flag=True,
    help="Read custom queries from input_data/queries.json or queries.txt",
)
@click.pass_context
def fetch(
    ctx,
    location: Optional[str],
    interests: tuple,
    time_range: str,
    max_articles: int,
    output: str,
    output_file: Optional[str],
    use_input_queries: bool,
):
    """
    Fetch news articles based on location and interests.

    Examples:

        \b
        # Fetch local news for detected location
        python cli.py fetch

        \b
        # Fetch technology news for specific location
        python cli.py fetch --location "San Francisco, CA" --interests technology

        \b
        # Fetch with custom output
        python cli.py fetch --output csv --output-file my_news.csv
    """
    fetcher = ctx.obj["fetcher"]
    filter_engine = ctx.obj["filter"]
    file_handler = ctx.obj["file_handler"]
    location_service = ctx.obj["location"]

    # Determine location
    if location:
        # Parse location string
        parts = location.split(",")
        if len(parts) >= 2:
            loc_dict = {
                "city": parts[0].strip(),
                "state": parts[1].strip(),
                "country": "US",
            }
        else:
            loc_dict = {"city": location.strip(), "state": "", "country": "US"}
        click.echo(f"Using specified location: {location}")
    else:
        # Get location from service
        loc_dict = location_service.get_location()
        click.echo(
            f"Detected location: {loc_dict.get('city')}, {loc_dict.get('state')}"
        )

    # Get custom queries if requested
    custom_queries = None
    if use_input_queries:
        custom_queries = file_handler.read_queries()
        if custom_queries:
            click.echo(f"Loaded {len(custom_queries)} custom queries from input_data")

    # Fetch news
    click.echo("Fetching news articles...")
    articles = fetcher.fetch_news(location=loc_dict, custom_queries=custom_queries)
    click.echo(f"Fetched {len(articles)} articles")

    # Filter if interests specified
    if interests:
        interests_list = list(interests)
        click.echo(f"Filtering by interests: {', '.join(interests_list)}")
        articles = filter_engine.filter_articles(
            articles,
            interests=interests_list,
            time_range=time_range,
            max_articles=max_articles,
        )
        click.echo(f"Filtered to {len(articles)} articles")

    # Output results
    if output != "none":
        if output_file is None:
            output_file = f"fetched_news_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        success = file_handler.save_articles(
            articles, format=output, filename=output_file
        )
        if success:
            click.echo(f"Saved results to output_data/{output_file}")
        else:
            click.echo("Failed to save results", err=True)

    # Display summary
    click.echo("\nArticles found:")
    for i, article in enumerate(articles[:5], 1):
        click.echo(f"{i}. {article.get('title', 'Untitled')}")
        click.echo(f"   Source: {article.get('source', 'Unknown')}")
        click.echo()


@cli.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--interests", "-i", multiple=True, help="Interest categories to filter by"
)
@click.option(
    "--time-range",
    "-t",
    type=click.Choice(["today", "week", "month"]),
    default="week",
    help="Time range for articles",
)
@click.option(
    "--max-articles",
    "-m",
    type=int,
    default=10,
    help="Maximum number of articles to return",
)
@click.option(
    "--output",
    "-o",
    type=click.Choice(["json", "csv", "text"]),
    default="json",
    help="Output format",
)
@click.option("--output-file", "-f", help="Custom output filename")
@click.pass_context
def filter_articles(
    ctx,
    input_file: str,
    interests: tuple,
    time_range: str,
    max_articles: int,
    output: str,
    output_file: Optional[str],
):
    """
    Filter articles from a JSON file by interests and time range.

    INPUT_FILE should be a JSON file containing articles.

    Example:

        python cli.py filter articles.json --interests sports politics
    """
    filter_engine = ctx.obj["filter"]
    file_handler = ctx.obj["file_handler"]

    # Read input file
    try:
        with open(input_file, "r") as f:
            articles = json.load(f)
    except Exception as e:
        click.echo(f"Error reading input file: {str(e)}", err=True)
        return

    click.echo(f"Loaded {len(articles)} articles from {input_file}")

    # Filter articles
    interests_list = list(interests) if interests else []
    filtered = filter_engine.filter_articles(
        articles,
        interests=interests_list,
        time_range=time_range,
        max_articles=max_articles,
    )

    click.echo(f"Filtered to {len(filtered)} articles")

    # Save output
    if output_file is None:
        output_file = f"filtered_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    success = file_handler.save_articles(filtered, format=output, filename=output_file)
    if success:
        click.echo(f"Saved filtered results to output_data/{output_file}")


@cli.command()
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "--output",
    "-o",
    type=click.Choice(["json", "csv", "text"]),
    default="json",
    help="Output format",
)
@click.option("--output-file", "-f", help="Custom output filename")
@click.option(
    "--temperature", "-t", type=float, default=0.7, help="LLM temperature (0.0-1.0)"
)
@click.option(
    "--max-tokens", "-m", type=int, default=300, help="Maximum tokens per summary"
)
@click.pass_context
def summarize(
    ctx,
    input_file: str,
    output: str,
    output_file: Optional[str],
    temperature: float,
    max_tokens: int,
):
    """
    Generate AI summaries for articles in a JSON file.

    INPUT_FILE should be a JSON file containing articles.

    Example:

        python cli.py summarize articles.json --temperature 0.5
    """
    summarizer = ctx.obj["summarizer"]
    file_handler = ctx.obj["file_handler"]

    # Read input file
    try:
        with open(input_file, "r") as f:
            articles = json.load(f)
    except Exception as e:
        click.echo(f"Error reading input file: {str(e)}", err=True)
        return

    click.echo(f"Loaded {len(articles)} articles from {input_file}")
    click.echo("Generating summaries (this may take a while)...")

    # Generate summaries
    summarized = []
    for i, article in enumerate(articles, 1):
        click.echo(
            f"Processing article {i}/{len(articles)}: {article.get('title', 'Untitled')[:50]}..."
        )

        summary = summarizer.generate_summary(
            article, temperature=temperature, max_tokens=max_tokens
        )

        article_copy = article.copy()
        article_copy["generated_summary"] = summary
        summarized.append(article_copy)

    click.echo(f"Generated {len(summarized)} summaries")

    # Save output
    if output_file is None:
        output_file = f"summarized_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    success = file_handler.save_articles(
        summarized, format=output, filename=output_file
    )
    if success:
        click.echo(f"Saved summaries to output_data/{output_file}")


@cli.command()
@click.option("--location", "-l", help='Location in format "City, State"')
@click.option(
    "--interests",
    "-i",
    multiple=True,
    default=["politics", "technology", "sports"],
    help="Interest categories (default: politics, technology, sports)",
)
@click.option(
    "--time-range",
    "-t",
    type=click.Choice(["today", "week", "month"]),
    default="week",
    help="Time range for articles",
)
@click.option(
    "--max-articles",
    "-m",
    type=int,
    default=10,
    help="Maximum number of articles to process",
)
@click.option(
    "--output",
    "-o",
    type=click.Choice(["json", "csv", "text"]),
    default="json",
    help="Output format",
)
@click.option("--output-file", "-f", help="Custom output filename")
@click.option(
    "--skip-summaries",
    is_flag=True,
    help="Skip generating AI summaries (fetch and filter only)",
)
@click.option(
    "--use-input-queries", is_flag=True, help="Read custom queries from input_data/"
)
@click.pass_context
def full(
    ctx,
    location: Optional[str],
    interests: tuple,
    time_range: str,
    max_articles: int,
    output: str,
    output_file: Optional[str],
    skip_summaries: bool,
    use_input_queries: bool,
):
    """
    Complete pipeline: fetch, filter, and summarize news articles.

    This command runs the entire news processing pipeline in one step.

    Example:

        \b
        # Full pipeline with default settings
        python cli.py full

        \b
        # Full pipeline with custom interests
        python cli.py full --interests business health --max-articles 5
    """
    fetcher = ctx.obj["fetcher"]
    summarizer = ctx.obj["summarizer"]
    filter_engine = ctx.obj["filter"]
    location_service = ctx.obj["location"]
    file_handler = ctx.obj["file_handler"]

    interests_list = list(interests)

    # Step 1: Get location
    if location:
        parts = location.split(",")
        if len(parts) >= 2:
            loc_dict = {
                "city": parts[0].strip(),
                "state": parts[1].strip(),
                "country": "US",
            }
        else:
            loc_dict = {"city": location.strip(), "state": "", "country": "US"}
        click.echo(f"Using specified location: {location}")
    else:
        loc_dict = location_service.get_location()
        click.echo(
            f"Detected location: {loc_dict.get('city')}, {loc_dict.get('state')}"
        )

    # Step 2: Get custom queries
    custom_queries = None
    if use_input_queries:
        custom_queries = file_handler.read_queries()
        if custom_queries:
            click.echo(f"Loaded {len(custom_queries)} custom queries")

    # Step 3: Fetch news
    click.echo(f"\n[1/3] Fetching news articles...")
    articles = fetcher.fetch_news(location=loc_dict, custom_queries=custom_queries)
    click.echo(f"  Fetched {len(articles)} articles")

    # Step 4: Filter
    click.echo(f"\n[2/3] Filtering by interests: {', '.join(interests_list)}")
    filtered = filter_engine.filter_articles(
        articles,
        interests=interests_list,
        time_range=time_range,
        max_articles=max_articles,
    )
    click.echo(f"  Filtered to {len(filtered)} articles")

    if not filtered:
        click.echo("No articles found matching criteria")
        return

    # Step 5: Summarize
    if not skip_summaries:
        click.echo(f"\n[3/3] Generating AI summaries...")
        final_articles = summarizer.generate_summaries(filtered)
        click.echo(f"  Generated {len(final_articles)} summaries")
    else:
        final_articles = filtered
        click.echo("\n[3/3] Skipping summaries (--skip-summaries)")

    # Step 6: Save output
    if output_file is None:
        output_file = f"news_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    success = file_handler.save_articles(
        final_articles, format=output, filename=output_file
    )
    if success:
        click.echo(f"\n✓ Saved results to output_data/{output_file}")

    # Display preview
    click.echo("\n" + "=" * 60)
    click.echo("SUMMARY")
    click.echo("=" * 60)
    click.echo(f"Articles processed: {len(final_articles)}")
    click.echo(f"Interests: {', '.join(interests_list)}")
    click.echo(f"Time range: {time_range}")
    click.echo(f"Location: {loc_dict.get('city')}, {loc_dict.get('state')}")
    click.echo("\nTop articles:")
    for i, article in enumerate(final_articles[:3], 1):
        click.echo(f"{i}. {article.get('title', 'Untitled')}")


@cli.command()
def config():
    """
    Display current configuration settings.

    Shows the current application configuration including
    paths, API settings, and defaults.
    """
    settings = get_settings().get_config()

    click.echo("=" * 60)
    click.echo("NEWS SUMMARIZER CONFIGURATION")
    click.echo("=" * 60)
    click.echo()
    click.echo("Paths:")
    click.echo(f"  Base directory: {settings.base_dir}")
    click.echo(f"  Config directory: {settings.config_dir}")
    click.echo(f"  Input directory: {settings.input_dir}")
    click.echo(f"  Output directory: {settings.output_dir}")
    click.echo()
    click.echo("API Settings:")
    click.echo(f"  Ollama base URL: {settings.ollama_base_url}")
    click.echo(f"  Ollama model: {settings.ollama_model}")
    click.echo()
    click.echo("Search Settings:")
    click.echo(f"  Max results per query: {settings.max_results_per_query}")
    click.echo(f"  Min articles threshold: {settings.min_articles_threshold}")
    click.echo()
    click.echo("Filter Settings:")
    click.echo(f"  Default time range: {settings.default_time_range}")
    click.echo(f"  Default max articles: {settings.default_max_articles}")
    click.echo(f"  Available time ranges: {', '.join(settings.available_time_ranges)}")
    click.echo()
    click.echo("Environment Variables:")
    click.echo("  Set these to override defaults:")
    click.echo("  - OLLAMA_BASE_URL: Ollama API endpoint")
    click.echo("  - OLLAMA_MODEL: Model to use (e.g., llama3.2)")
    click.echo("  - LOG_LEVEL: Logging level (DEBUG, INFO, WARNING)")


if __name__ == "__main__":
    cli()
