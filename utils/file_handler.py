"""
File Handler Module

Provides utilities for reading input files and writing output files
for the News Summarizer application. Supports JSON, CSV, and text formats.
"""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

from config import get_settings
from utils.logger import get_logger


logger = get_logger(__name__)


class FileHandler:
    """
    FileHandler class for managing input/output operations.

    This class provides methods to read various input formats and write
    output data to files. It handles the input_data/ and output_data/
    directories for persistent storage.

    Attributes:
        input_dir: Path to input data directory
        output_dir: Path to output data directory
    """

    def __init__(self):
        """Initialize FileHandler with input/output directory paths."""
        self.settings = get_settings().get_config()
        self.input_dir = self.settings.input_dir
        self.output_dir = self.settings.output_dir

        # Ensure directories exist
        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"FileHandler initialized: input={self.input_dir}, output={self.output_dir}"
        )

    # ============== Input File Methods ==============

    def read_json(self, filename: str) -> Optional[Dict]:
        """
        Read JSON file from input_data directory.

        Args:
            filename: Name of the JSON file (e.g., 'queries.json')

        Returns:
            Parsed JSON data as dictionary, or None if file not found/invalid
        """
        filepath = self.input_dir / filename

        try:
            if not filepath.exists():
                logger.warning(f"Input file not found: {filepath}")
                return None

            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            logger.debug(f"Successfully read JSON file: {filename}")
            return data

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {filename}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error reading {filename}: {str(e)}")
            return None

    def read_csv(self, filename: str) -> Optional[List[Dict]]:
        """
        Read CSV file from input_data directory.

        Args:
            filename: Name of the CSV file

        Returns:
            List of dictionaries representing CSV rows, or None if error
        """
        filepath = self.input_dir / filename

        try:
            if not filepath.exists():
                logger.warning(f"Input file not found: {filepath}")
                return None

            rows = []
            with open(filepath, "r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            logger.debug(f"Successfully read CSV file: {filename} ({len(rows)} rows)")
            return rows

        except Exception as e:
            logger.error(f"Error reading CSV {filename}: {str(e)}")
            return None

    def read_text(self, filename: str) -> Optional[str]:
        """
        Read text file from input_data directory.

        Args:
            filename: Name of the text file

        Returns:
            File contents as string, or None if error
        """
        filepath = self.input_dir / filename

        try:
            if not filepath.exists():
                logger.warning(f"Input file not found: {filepath}")
                return None

            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            logger.debug(f"Successfully read text file: {filename}")
            return content

        except Exception as e:
            logger.error(f"Error reading text file {filename}: {str(e)}")
            return None

    def read_queries(self) -> List[str]:
        """
        Read custom search queries from input file.

        Looks for queries.json or queries.txt in input_data directory.

        Returns:
            List of search query strings
        """
        # Try JSON first
        data = self.read_json("queries.json")
        if data and isinstance(data, list):
            logger.info(f"Loaded {len(data)} queries from queries.json")
            return data
        elif data and "queries" in data:
            logger.info(f"Loaded {len(data['queries'])} queries from queries.json")
            return data["queries"]

        # Try text file
        text = self.read_text("queries.txt")
        if text:
            queries = [line.strip() for line in text.split("\n") if line.strip()]
            logger.info(f"Loaded {len(queries)} queries from queries.txt")
            return queries

        logger.debug("No custom queries found in input_data")
        return []

    # ============== Output File Methods ==============

    def write_json(
        self,
        data: Union[Dict, List],
        filename: Optional[str] = None,
        pretty: bool = True,
    ) -> bool:
        """
        Write data to JSON file in output_data directory.

        Args:
            data: Data to write (dict or list)
            filename: Output filename (default: timestamped name)
            pretty: Whether to format with indentation

        Returns:
            True if successful, False otherwise
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"news_summary_{timestamp}.json"

        filepath = self.output_dir / filename

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                if pretty:
                    json.dump(data, f, indent=2, ensure_ascii=False, default=str)
                else:
                    json.dump(data, f, ensure_ascii=False, default=str)

            logger.info(f"Successfully wrote JSON to {filename}")
            return True

        except Exception as e:
            logger.error(f"Error writing JSON to {filename}: {str(e)}")
            return False

    def write_csv(self, data: List[Dict], filename: Optional[str] = None) -> bool:
        """
        Write data to CSV file in output_data directory.

        Args:
            data: List of dictionaries to write
            filename: Output filename (default: timestamped name)

        Returns:
            True if successful, False otherwise
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"news_summary_{timestamp}.csv"

        filepath = self.output_dir / filename

        try:
            if not data:
                logger.warning("No data to write to CSV")
                return False

            # Get fieldnames from first item
            fieldnames = list(data[0].keys())

            with open(filepath, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)

            logger.info(f"Successfully wrote CSV to {filename} ({len(data)} rows)")
            return True

        except Exception as e:
            logger.error(f"Error writing CSV to {filename}: {str(e)}")
            return False

    def write_text(self, content: str, filename: Optional[str] = None) -> bool:
        """
        Write text content to file in output_data directory.

        Args:
            content: Text content to write
            filename: Output filename (default: timestamped name)

        Returns:
            True if successful, False otherwise
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"news_summary_{timestamp}.txt"

        filepath = self.output_dir / filename

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            logger.info(f"Successfully wrote text to {filename}")
            return True

        except Exception as e:
            logger.error(f"Error writing text to {filename}: {str(e)}")
            return False

    def save_articles(
        self, articles: List[Dict], format: str = "json", filename: Optional[str] = None
    ) -> bool:
        """
        Save articles to file in specified format.

        Args:
            articles: List of article dictionaries
            format: Output format (json, csv, txt)
            filename: Optional custom filename

        Returns:
            True if successful, False otherwise
        """
        if not articles:
            logger.warning("No articles to save")
            return False

        format = format.lower()

        if format == "json":
            return self.write_json(articles, filename)
        elif format == "csv":
            return self.write_csv(articles, filename)
        elif format == "txt" or format == "text":
            # Convert articles to readable text format
            content = self._articles_to_text(articles)
            return self.write_text(content, filename)
        else:
            logger.error(f"Unknown output format: {format}")
            return False

    def _articles_to_text(self, articles: List[Dict]) -> str:
        """
        Convert articles list to human-readable text format.

        Args:
            articles: List of article dictionaries

        Returns:
            Formatted text string
        """
        lines = []
        lines.append("=" * 80)
        lines.append("NEWS SUMMARY REPORT")
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("=" * 80)
        lines.append("")

        for i, article in enumerate(articles, 1):
            lines.append(f"{i}. {article.get('title', 'Untitled')}")
            lines.append(f"   Source: {article.get('source', 'Unknown')}")
            lines.append(f"   Published: {article.get('published', 'Unknown')}")
            lines.append(f"   Link: {article.get('link', 'N/A')}")

            if "generated_summary" in article:
                lines.append("")
                lines.append("   Summary:")
                for line in article["generated_summary"].split("\n"):
                    lines.append(f"   {line}")

            lines.append("")
            lines.append("-" * 80)
            lines.append("")

        return "\n".join(lines)

    def list_input_files(self) -> List[str]:
        """
        List all files in the input_data directory.

        Returns:
            List of filenames
        """
        try:
            return [f.name for f in self.input_dir.iterdir() if f.is_file()]
        except Exception as e:
            logger.error(f"Error listing input files: {str(e)}")
            return []

    def list_output_files(self) -> List[str]:
        """
        List all files in the output_data directory.

        Returns:
            List of filenames
        """
        try:
            return [f.name for f in self.output_dir.iterdir() if f.is_file()]
        except Exception as e:
            logger.error(f"Error listing output files: {str(e)}")
            return []
