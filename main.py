#!/usr/bin/env python3
"""
News Summarizer - Main Entry Point

This is the main entry point for the News Summarizer application.
It provides runtime mode switching between CLI, Web (Streamlit), and API modes.

Usage:
    # CLI mode (default)
    python main.py
    python main.py cli --help

    # Web mode (Streamlit)
    python main.py web

    # API mode (FastAPI)
    python main.py api
    python main.py api --port 8080

Modes:
    - cli: Command-line interface for batch processing and automation
    - web: Interactive web interface using Streamlit
    - api: REST API server for programmatic access
"""

import sys
import argparse
from typing import Optional


def run_cli(args: Optional[list] = None):
    """
    Run the CLI mode.

    Passes control to the CLI module with all arguments.
    """
    from cli import cli

    if args is None:
        args = sys.argv[2:]  # Skip 'main.py' and 'cli'

    # Add 'cli' as the command if not present
    if args and not args[0].startswith("-"):
        # First arg is a subcommand, pass through
        pass
    else:
        # No subcommand, add default 'full' command
        args = ["full"] + args

    # Run CLI with modified arguments
    sys.argv = ["cli"] + args
    cli()


def run_web(args: Optional[list] = None):
    """
    Run the Web mode (Streamlit).

    Launches the Streamlit web application.
    """
    import subprocess

    if args is None:
        args = sys.argv[2:]  # Skip 'main.py' and 'web'

    # Build streamlit command
    cmd = ["streamlit", "run", "web_app.py"]

    # Add any additional streamlit options
    if args:
        cmd.extend(args)

    print(f"Starting Streamlit web application...")
    print(f"Command: {' '.join(cmd)}")

    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\nWeb application stopped.")
    except subprocess.CalledProcessError as e:
        print(f"Error starting web application: {e}")
        sys.exit(1)


def run_api(args: Optional[list] = None):
    """
    Run the API mode (FastAPI).

    Starts the FastAPI REST API server.
    """
    from api import main as api_main

    if args is None:
        args = sys.argv[2:]  # Skip 'main.py' and 'api'

    # Parse API-specific arguments
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")

    try:
        api_args = parser.parse_args(args)
    except SystemExit:
        return

    # Import and run uvicorn
    import uvicorn

    print(f"Starting API server on {api_args.host}:{api_args.port}")
    print(f"API documentation: http://localhost:{api_args.port}/docs")

    try:
        uvicorn.run(
            "api:app", host=api_args.host, port=api_args.port, reload=api_args.reload
        )
    except KeyboardInterrupt:
        print("\nAPI server stopped.")


def show_help():
    """Display help information."""
    help_text = """
╔════════════════════════════════════════════════════════════════╗
║              NEWS SUMMARIZER - AI-Powered News                 ║
╚════════════════════════════════════════════════════════════════╝

A modular news fetching and summarization application with multiple
interface modes.

USAGE:
    python main.py <mode> [options]

MODES:
    cli      Command-line interface for batch processing
             Example: python main.py cli full --interests technology sports
    
    web      Interactive web interface (Streamlit)
             Example: python main.py web
    
    api      REST API server (FastAPI)
             Example: python main.py api --port 8080

QUICK START:
    # Run complete pipeline in CLI mode
    python main.py

    # Or explicitly:
    python main.py cli full

    # Get CLI help
    python main.py cli --help

    # Start web interface
    python main.py web

    # Start API server
    python main.py api

CONFIGURATION:
    Set environment variables in a .env file:
    - OLLAMA_BASE_URL: Ollama API endpoint (default: http://localhost:11434/v1)
    - OLLAMA_MODEL: Model name (default: llama3.2)
    - LOG_LEVEL: Logging level (default: INFO)

DIRECTORIES:
    - input_data/    : Place custom query files here
    - output_data/   : Results are saved here
    - config/        : Configuration and cache files

For more information, see README.md
"""
    print(help_text)


def main():
    """
    Main entry point with mode switching.

    Parses the first argument to determine which mode to run.
    """
    # Check if help requested
    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help", "help"]:
        show_help()
        return

    # Determine mode from first argument
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        mode = sys.argv[1].lower()
        args = sys.argv[2:]
    else:
        # Default mode: CLI with full pipeline
        mode = "cli"
        args = sys.argv[1:] if len(sys.argv) > 1 else []

    # Route to appropriate mode
    if mode == "cli":
        run_cli(args)
    elif mode == "web":
        run_web(args)
    elif mode == "api":
        run_api(args)
    else:
        print(f"Unknown mode: {mode}")
        print("\nAvailable modes: cli, web, api")
        print("\nUse --help for more information")
        sys.exit(1)


if __name__ == "__main__":
    main()
