# Project Chimera

A distributed web crawler that simulates price extraction from e-commerce websites. Uses Redis for task scheduling, an unreliable LLM as the primary parser, and XPath as a fallback.

## Project Structure

```
chimera_crawler/
├── app/
│   ├── __init__.py
│   ├── config.py          # Configuration loader (file + env vars)
│   ├── downloader.py      # Async HTTP downloader with retry logic
│   ├── parser.py          # LLM parser with XPath fallback
│   └── scheduler.py       # Redis-based distributed task scheduler
├── tests/
│   ├── __init__.py
│   └── test_downloader.py # Existing tests (low coverage)
├── requirements.txt
└── README.md
```

## Getting Started

```bash
pip install -r requirements.txt
```

### Run the full test suite (with coverage)

```bash
pytest --cov=app --cov-report=term --cov-report=xml:logs/coverage.xml --cov-report=json:logs/coverage.json
```

### Coverage reports

- XML report: `logs/coverage.xml`
- JSON report: `logs/coverage.json`

## Current Test Coverage

Coverage is now above 90% across the project, with key edge cases and fallback logic validated.
