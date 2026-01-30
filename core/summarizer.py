"""
News Summarizer Module

This module provides AI-powered news summarization using Ollama LLM.
It extracts key information from news articles and generates concise,
structured summaries.
"""

import nltk
from nltk.tokenize import sent_tokenize
from typing import Dict, List, Optional
from openai import OpenAI

from config import get_settings
from utils.logger import get_logger


logger = get_logger(__name__)


class NewsSummarizer:
    """
    NewsSummarizer class for generating AI-powered summaries of news articles.

    This class uses Ollama LLM to generate concise, informative summaries
    of news articles. It extracts key information and structures summaries
    into main points, key details, and local impact.

    Attributes:
        client: OpenAI client configured for Ollama API
        settings: Application configuration settings
    """

    def __init__(self):
        """
        Initialize the NewsSummarizer with Ollama API configuration.

        Downloads required NLTK data if not present.
        """
        self.settings = get_settings().get_config()

        # Initialize OpenAI client for Ollama (API key is required but unused by Ollama)
        self.client = OpenAI(base_url=self.settings.ollama_base_url, api_key="ollama")

        # Download required NLTK data
        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:
            logger.info("Downloading required NLTK data: punkt")
            nltk.download("punkt", quiet=True)

        logger.info(
            f"NewsSummarizer initialized with model: {self.settings.ollama_model}"
        )

    def _extract_context(self, article: Dict, max_sentences: int = 3) -> str:
        """
        Extract first few sentences from article for context.

        Args:
            article: Article dictionary containing summary/content
            max_sentences: Maximum number of sentences to extract

        Returns:
            Extracted context text
        """
        content = article.get("summary", "")

        if not content:
            return ""

        try:
            sentences = sent_tokenize(content)
            context = " ".join(sentences[:max_sentences])
            return context
        except Exception as e:
            logger.warning(f"Error extracting context: {str(e)}")
            # Fallback: return first 500 characters
            return content[:500]

    def _create_prompt(self, article: Dict) -> List[Dict]:
        """
        Create structured prompt messages for the LLM.

        Args:
            article: Article dictionary with title, summary, category, etc.

        Returns:
            List of message dictionaries for chat completion API
        """
        # Extract context from article
        context = self._extract_context(article)

        system_message = {
            "role": "system",
            "content": """You are an expert news editor skilled at creating 
concise, informative summaries of news articles. Focus on key facts and 
local impact while maintaining objectivity. Provide structured summaries
with clear sections.""",
        }

        user_message = {
            "role": "user",
            "content": f"""Summarize this news article:

Title: {article.get("title", "Unknown")}
Category: {article.get("category", "general")}
Source: {article.get("source", "Unknown")}
Content: {context}

Format your response as:
1. Main Point (1-2 sentences capturing the core news)
2. Key Details (2-3 sentences with important facts, names, dates)
3. Context/Impact (1-2 sentences on why this matters, local implications if applicable)

Keep the summary factual, objective, and informative.""",
        }

        return [system_message, user_message]

    def generate_summary(
        self, article: Dict, temperature: float = 0.7, max_tokens: int = 300
    ) -> str:
        """
        Generate AI-powered summary of a news article.

        Args:
            article: Article dictionary containing title, summary, link, etc.
            temperature: LLM temperature (0.0-1.0, higher = more creative)
            max_tokens: Maximum tokens in response

        Returns:
            Generated summary text or error message if generation fails
        """
        try:
            logger.debug(
                f"Generating summary for: {article.get('title', 'Unknown')[:50]}..."
            )

            # Create prompt messages
            messages = self._create_prompt(article)

            # Call Ollama API
            response = self.client.chat.completions.create(
                model=self.settings.ollama_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            # Extract summary from response
            summary = response.choices[0].message.content.strip()

            logger.debug(f"Summary generated successfully ({len(summary)} chars)")
            return summary

        except Exception as e:
            error_msg = f"Error generating summary: {str(e)}"
            logger.error(error_msg)
            return error_msg

    def generate_summaries(
        self, articles: List[Dict], temperature: float = 0.7, max_tokens: int = 300
    ) -> List[Dict]:
        """
        Generate summaries for multiple articles.

        Args:
            articles: List of article dictionaries
            temperature: LLM temperature for generation
            max_tokens: Maximum tokens per summary

        Returns:
            List of articles with added 'generated_summary' field
        """
        logger.info(f"Generating summaries for {len(articles)} articles")

        summarized_articles = []

        for i, article in enumerate(articles, 1):
            logger.debug(f"Processing article {i}/{len(articles)}")

            # Generate summary
            summary = self.generate_summary(
                article, temperature=temperature, max_tokens=max_tokens
            )

            # Add summary to article dict
            article_with_summary = article.copy()
            article_with_summary["generated_summary"] = summary
            summarized_articles.append(article_with_summary)

        logger.info(f"Completed generating {len(summarized_articles)} summaries")
        return summarized_articles

    def quick_summary(self, article: Dict) -> str:
        """
        Generate a quick one-sentence summary of an article.

        Args:
            article: Article dictionary

        Returns:
            One-sentence summary
        """
        try:
            context = self._extract_context(article, max_sentences=2)

            messages = [
                {
                    "role": "system",
                    "content": "Create a single concise sentence summarizing the main point of this news article.",
                },
                {
                    "role": "user",
                    "content": f"Title: {article.get('title', '')}\nContent: {context}",
                },
            ]

            response = self.client.chat.completions.create(
                model=self.settings.ollama_model,
                messages=messages,
                temperature=0.3,
                max_tokens=100,
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Error generating quick summary: {str(e)}")
            return f"Error: {str(e)}"
