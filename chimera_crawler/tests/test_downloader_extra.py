import asyncio

import httpx
import pytest

from app.downloader import AsyncDownloader


@pytest.mark.asyncio
async def test_fetch_retries_and_finally_fails(respx_mock, monkeypatch):
    # Ensure `asyncio.sleep` doesn't slow down the test
    async def _noop_sleep(_):
        return None

    monkeypatch.setattr("app.downloader.asyncio.sleep", _noop_sleep)

    # Return 500 on every attempt
    route = respx_mock.get("http://example.com").mock(return_value={"status_code": 500, "text": ""})

    downloader = AsyncDownloader()

    with pytest.raises(httpx.HTTPStatusError):
        await downloader.fetch("http://example.com", retries=2)

    # Expect the route was called once per retry
    assert route.call_count == 2
