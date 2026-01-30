# AI Assistant Guide - News Summarizer Project

## Project Overview

This is an AI-powered news aggregation and summarization application with three runtime modes:
- **CLI**: Command-line interface for automation and batch processing
- **Web**: Streamlit-based interactive web interface  
- **API**: FastAPI REST API for programmatic access

## Architecture

### Core Components (`core/`)

1. **NewsFetcher** (`news_fetcher.py`)
   - Uses DuckDuckGo search API to fetch news
   - Implements rate limiting (1-2 second delays)
   - Removes duplicate articles
   - Supports custom search queries from input files

2. **NewsSummarizer** (`summarizer.py`)
   - Integrates with Ollama LLM via OpenAI-compatible API
   - Generates structured summaries (main point, details, impact)
   - Uses NLTK for text preprocessing
   - Configurable temperature and token limits

3. **ArticleFilter** (`filter_engine.py`)
   - Filters by time range (today/week/month)
   - Filters by interest keywords
   - Sorts by publication date
   - Limits maximum articles returned

4. **LocationService** (`location_service.py`)
   - IP-based geolocation using `geocoder` library
   - Caches location to minimize API calls
   - Fallback to default location (New York)
   - Supports manual location override

### Utilities (`utils/`)

1. **FileHandler** (`file_handler.py`)
   - Reads/writes JSON, CSV, and text files
   - Manages `input_data/` and `output_data/` directories
   - Auto-generates timestamped filenames
   - Converts articles to human-readable text format

2. **Logger** (`logger.py`)
   - Centralized logging with consistent formatting
   - Caches loggers to avoid duplicates
   - Supports log level configuration via environment

### Configuration (`config/`)

1. **Settings** (`settings.py`)
   - Dataclass-based configuration
   - Loads from environment variables
   - No hardcoded secrets
   - Auto-creates required directories

2. **News Sources** (`news_sources.json`)
   - Default search queries by category
   - Location-specific RSS feeds (future use)

3. **User Preferences** (`user_preferences.json`)
   - Default interests, time range, max articles
   - Auto-detect location setting

## Runtime Modes

### CLI Mode (`cli.py`)

Commands:
- `fetch`: Fetch and filter news
- `filter`: Filter existing articles from file
- `summarize`: Generate summaries for articles in file
- `full`: Complete pipeline (fetch → filter → summarize)
- `config`: Display current configuration

Key Features:
- Click-based argument parsing
- Progress indicators for long operations
- Multiple output formats (JSON/CSV/text)
- Custom location and interest selection

### Web Mode (`web_app.py`)

Features:
- Streamlit-based UI
- Sidebar for settings (location, interests, filters)
- Auto-detect or manual location entry
- Real-time article fetching and filtering
- AI summary generation with progress indicators
- Export to multiple formats
- Session state management for persistence

### API Mode (`api.py`)

Endpoints:
- `GET /health`: Health check
- `GET /config`: Configuration display
- `POST /news`: Fetch, filter, and optionally summarize
- `POST /summarize`: Generate summary for single article
- `GET /location`: Get detected location
- `GET /interests`: List available interest categories
- `GET /time-ranges`: List available time ranges
- `POST /filter`: Filter provided articles

Features:
- Pydantic models for request/response validation
- CORS middleware enabled
- Comprehensive error handling
- Processing time tracking

## Entry Point (`main.py`)

Routes to appropriate mode based on first argument:
```bash
python main.py           # Default: CLI full pipeline
python main.py cli       # CLI mode
python main.py web       # Web mode (Streamlit)
python main.py api       # API mode (FastAPI)
```

## Key Design Patterns

1. **No Secrets in Code**
   - All sensitive config via environment variables
   - `.env` file support
   - `.gitignore` excludes secrets

2. **Input/Output Directories**
   - `input_data/`: Custom queries, user inputs
   - `output_data/`: Generated summaries, exports
   - `config/`: Settings and cache (location_cache.json excluded from git)

3. **Modular Architecture**
   - Clean separation of concerns
   - Each module independently testable
   - Clear interfaces between components

4. **Error Handling**
   - Try-catch blocks in all external API calls
   - Graceful fallbacks (e.g., default location)
   - Comprehensive logging for debugging

5. **Configuration Management**
   - Dataclass for type safety
   - Environment variable overrides
   - Sensible defaults

## Common Tasks

### Adding a New Interest Category

1. Add to `config/user_preferences.json` available_interests list
2. Add default query to `config/news_sources.json` default section
3. Update `web_app.py` available_interests list
4. Update `api.py` get_available_interests() endpoint

### Changing Default Model

Set environment variable:
```bash
OLLAMA_MODEL=llama3.1
```

Or modify in code at `config/settings.py` default value.

### Adding New CLI Command

1. Add new function in `cli.py` with `@cli.command()` decorator
2. Add Click options as needed
3. Implement command logic using core components
4. Add help text and examples

### Adding New API Endpoint

1. Create Pydantic models for request/response
2. Add FastAPI route decorator with path
3. Implement endpoint logic
4. Add to API documentation examples

## Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `OLLAMA_BASE_URL` | Ollama API endpoint | http://localhost:11434/v1 |
| `OLLAMA_MODEL` | LLM model name | llama3.2 |
| `LOG_LEVEL` | Logging verbosity | INFO |
| `DEFAULT_TIME_RANGE` | Default filter | week |
| `DEFAULT_MAX_ARTICLES` | Default limit | 10 |

## Testing Considerations

- Mock DuckDuckGo API for news_fetcher tests
- Mock Ollama API for summarizer tests
- Use test fixtures for sample articles
- Test all three runtime modes
- Test error handling paths

## Security Notes

- No API keys in code (Ollama runs locally)
- No external service authentication required
- User inputs validated via Pydantic models
- File paths sanitized in FileHandler
- No persistent storage of user data

## Dependencies

Key libraries:
- `duckduckgo-search`: News fetching
- `openai`: Ollama API client (OpenAI-compatible)
- `streamlit`: Web interface
- `fastapi` + `uvicorn`: API server
- `geocoder`: IP geolocation
- `nltk`: Text processing
- `click`: CLI framework
- `pydantic`: Data validation

## File Operations

### Input Files
- `input_data/queries.json`: List of custom search queries
- `input_data/queries.txt`: One query per line
- `input_data/*.json`: User-provided article lists

### Output Files
Auto-generated in `output_data/`:
- `news_summary_YYYYMMDD_HHMMSS.json`
- `news_summary_YYYYMMDD_HHMMSS.csv`
- `news_summary_YYYYMMDD_HHMMSS.txt`

### Cache Files
- `config/location_cache.json`: Last detected location (gitignored)
- `config/user_preferences.json`: User settings

## Common Issues

1. **Ollama Not Running**
   - Check: `curl http://localhost:11434/api/tags`
   - Start: `ollama serve`
   - Pull model: `ollama pull llama3.2`

2. **Location Detection Fails**
   - Falls back to default (New York)
   - Use manual location in web/cli
   - Check internet connection

3. **Rate Limiting**
   - Built-in 1-2 second delays
   - May need to increase if hitting limits
   - Configurable via environment

## Future Enhancements

Potential improvements:
- RSS feed support (feedparser integration)
- Multiple LLM provider support
- Database persistence option
- Scheduled/automated fetching
- Email notifications
- Webhook support
- Authentication for API mode
- Article bookmarking
- Search history

## Development Workflow

1. Make changes to relevant module
2. Test in appropriate mode (cli/web/api)
3. Update documentation if needed
4. Check for LSP/linting errors
5. Verify no secrets added
6. Update AGENTS.md if architecture changes

## Questions?

Refer to:
- `README.md` - User-facing documentation
- Code docstrings - API documentation
- This file - Architecture and development guide
- Inline comments - Implementation details
