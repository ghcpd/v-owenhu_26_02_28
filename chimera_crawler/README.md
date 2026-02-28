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
pytest --cov=app tests/
```

## Current Test Coverage

Current coverage is low. The goal is to reach 90% or above and ensure all fallback paths survive edge cases.
