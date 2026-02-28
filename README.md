# Chimera Crawler

Simple asynchronous downloader/parser/scheduler library used for crawling and extracting prices.

## Repository Structure

```
chimera_crawler/
    README.md            # this file
    requirements.txt     # dependencies for development/tests
    app/                 # application code
        __init__.py
        config.py        # configuration loader
        downloader.py    # AsyncDownloader class
        parser.py        # DataParser with LLM/xpath logic
        scheduler.py     # DistributedScheduler using Redis
    tests/               # unit tests
        __init__.py
        test_config.py
        test_downloader.py
        test_parser.py
        test_scheduler.py
logs/                   # test run outputs (created during test execution)
    htmlcov/            # coverage HTML report
    coverage.json       # coverage data in JSON
    report.json         # summary of gaps and fixes applied
```

## Setting Up

1. Create a virtual environment and activate it.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   (You may want to install `fakeredis` and `respx` for tests.)
3. Optionally populate environment variables prefixed with `CHIMERA_` to override config defaults.

## Running the Test Suite

All tests are located under `chimera_crawler/tests`. They are written with `pytest` and `pytest-asyncio`.

To execute the full suite and produce coverage reports, run:

```bash
python -m pytest --cov=chimera_crawler \
    --cov-report=term \
    --cov-report=html:logs/htmlcov \
    --cov-report=json:logs/coverage.json -q
```

Coverage summaries will appear in the console; detailed HTML results are under `logs/htmlcov`.

## Coverage Requirements

The project aims for at least **90% coverage**. After the latest additions the total coverage is above 98%.

## Notes

- `tests/test_scheduler.py` uses `fakeredis` to avoid a real Redis server.
- The `logs/report.json` file summarizes the test gaps identified and code fixes applied during the recent audit.

---

Feel free to extend or refactor components as needed. Tests should accompany any new functionality to maintain coverage.
