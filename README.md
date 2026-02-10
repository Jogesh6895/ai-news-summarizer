# AI-Powered News Summarizer

A modular, multi-interface news aggregation and summarization application powered by AI.

[![Python](https://img.shields.io/badge/Python-3.8+-green)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)
[![Open Source](https://img.shields.io/badge/Open%20Source-%E2%9D%A4-brightgreen)](#-contributing)
[![Ollama](https://img.shields.io/badge/Ollama-AI%20Summaries-purple)](https://ollama.ai/)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-teal)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-red)](https://streamlit.io/)
[![DuckDuckGo](https://img.shields.io/badge/DuckDuckGo-News%20Search-orange)](https://duckduckgo.com/)
[![Contributions Welcome](https://img.shields.io/badge/Contributions-Welcome-blueviolet)](#contributing)

## Overview

The News Summarizer fetches local and global news articles using DuckDuckGo search, filters them based on your interests, and generates AI-powered summaries using locally-running Ollama LLMs.

## Features

- **Multi-Interface Support**: Run as CLI, Web App (Streamlit), or REST API
- **AI-Powered Summaries**: Generate intelligent article summaries using Ollama
- **Location-Based News**: Automatic geolocation for local news
- **Interest Filtering**: Filter articles by topics (politics, technology, sports, etc.)
- **Time Range Filtering**: Today, week, or month views
- **Multiple Output Formats**: JSON, CSV, and text exports
- **Rate Limiting**: Respects API limits with intelligent delays
- **Comprehensive Logging**: Debug and monitor all operations
- **No Secrets Exposed**: All sensitive config via environment variables

## Project Structure

```
ai_news_summarizer/
├── main.py              # Entry point with mode switching
├── cli.py               # Command-line interface
├── web_app.py           # Streamlit web application
├── api.py               # FastAPI REST API
├── config/
│   ├── __init__.py
│   ├── settings.py      # Configuration management
│   └── news_sources.json    # News source definitions
├── core/
│   ├── __init__.py
│   ├── news_fetcher.py  # DuckDuckGo news fetching
│   ├── summarizer.py    # AI summarization (Ollama)
│   ├── filter_engine.py # Article filtering
│   └── location_service.py # IP geolocation
├── utils/
│   ├── __init__.py
│   ├── file_handler.py  # Input/output operations
│   └── logger.py        # Logging configuration
├── input_data/          # Custom query files
│   ├── queries.json
│   └── queries.txt
├── requirements.txt     # Python dependencies
├── .gitignore          # Git ignore rules
├── LICENSE
├── README.md           # This file
└── AGENTS.md           # Guide for AI assistants
```

## Prerequisites

1. **Python 3.8+**
2. **Ollama** - Local LLM server (for AI summaries)
   - Install: https://ollama.ai/
   - Pull a model: `ollama pull llama3.2`

## Installation

### 1. Clone and Navigate

```bash
cd ai_news_summarizer
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download NLTK Data

```python
import nltk
nltk.download('punkt')
```

### 5. Configure Environment (Optional)

Create a `.env` file:

```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2

# App Settings
LOG_LEVEL=INFO
DEFAULT_TIME_RANGE=week
DEFAULT_MAX_ARTICLES=10
```

## Usage

### Quick Start - CLI Mode

```bash
# Run complete pipeline (fetch, filter, summarize)
python main.py

# Fetch news for detected location
python main.py cli fetch

# Fetch with custom location and interests
python main.py cli fetch \
    --location "San Francisco, CA" \
    --interests technology sports \
    --max-articles 5

# Full pipeline with all options
python main.py cli full \
    --interests politics technology \
    --time-range week \
    --max-articles 10 \
    --output json

# Get CLI help
python main.py cli --help
python main.py cli fetch --help
```

### Web Mode (Streamlit)

```bash
# Start web interface
python main.py web

# Or directly with Streamlit
streamlit run web_app.py
```

The web interface provides:
- Interactive location selection (auto-detect or manual)
- Interest selection via checkboxes
- Real-time article fetching and filtering
- AI summary generation
- Export to JSON/CSV/text

### API Mode (FastAPI)

```bash
# Start API server
python main.py api

# Custom port
python main.py api --port 8080

# Or with uvicorn
uvicorn api:app --reload --port 8000
```

API endpoints:
- `GET /` - API info
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation (Swagger UI)
- `POST /news` - Fetch and filter news
- `POST /summarize` - Generate summary for an article
- `GET /location` - Get current location
- `GET /config` - Get configuration

Example API call:

```bash
curl -X POST "http://localhost:8000/news" \
  -H "Content-Type: application/json" \
  -d '{
    "interests": ["technology", "sports"],
    "time_range": "week",
    "max_articles": 5,
    "generate_summaries": true
  }'
```

### Custom Input Queries

Place a `queries.json` or `queries.txt` file in `input_data/`:

**queries.json:**
```json
[
  "artificial intelligence news",
  "climate change updates",
  "space exploration"
]
```

**queries.txt:**
```
artificial intelligence news
climate change updates
space exploration
```

Then use with:
```bash
python main.py cli fetch --use-input-queries
```

## Output Files

Results are saved to `output_data/` directory:

- `news_summary_YYYYMMDD_HHMMSS.json` - JSON format
- `news_summary_YYYYMMDD_HHMMSS.csv` - CSV format
- `news_summary_YYYYMMDD_HHMMSS.txt` - Human-readable text

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OLLAMA_BASE_URL` | Ollama API endpoint | `http://localhost:11434/v1` |
| `OLLAMA_MODEL` | LLM model name | `llama3.2` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `DEFAULT_TIME_RANGE` | Default filter period | `week` |
| `DEFAULT_MAX_ARTICLES` | Default article limit | `10` |

### Available Interests

- politics
- technology
- sports
- business
- health
- entertainment
- education
- science

### Time Ranges

- `today` - Last 24 hours
- `week` - Last 7 days
- `month` - Last 30 days

## Development

### Running Tests

```bash
# Add test command when implemented
pytest tests/
```

### Code Structure

- **Core Modules** (`core/`): Main business logic
  - `news_fetcher.py`: DuckDuckGo API integration
  - `summarizer.py`: Ollama LLM integration
  - `filter_engine.py`: Article filtering logic
  - `location_service.py`: Geolocation services

- **Utilities** (`utils/`): Helper functions
  - `file_handler.py`: File I/O operations
  - `logger.py`: Centralized logging

- **Configuration** (`config/`): Settings management
  - Environment-based configuration
  - No hardcoded secrets

## Troubleshooting

### Ollama Connection Issues

```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Pull required model
ollama pull llama3.2
```

### DuckDuckGo Rate Limiting

The app includes built-in rate limiting (1-2 second delays between requests).
If you hit limits, the app will automatically retry with exponential backoff.

### Location Not Detected

- Check your internet connection
- The app will fall back to default location (New York)
- Use manual location entry in web interface or CLI `--location` flag

## Security

- **No secrets in code**: All sensitive configuration via environment variables
- **Input validation**: All user inputs are validated
- **Safe file operations**: Paths are sanitized before file access
- **No data retention**: Articles are processed in-memory unless explicitly saved

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For issues and feature requests, please use the GitHub issue tracker.

---

**Note**: This application requires Ollama to be running locally for AI summarization. News fetching works without Ollama, but summaries will not be generated.
