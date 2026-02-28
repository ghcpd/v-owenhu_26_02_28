import asyncio

import httpx
import pytest

from app.downloader import AsyncDownloader


@pytest.mark.asyncio
async def test_fetch_retries_until_success(monkeypatch):
    # Avoid real sleep delays
    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(asyncio, "sleep", _noop)

    call_count = {"n": 0}

    async def fake_get(self, url, timeout):
        call_count["n"] += 1
        request = httpx.Request("GET", url)
        if call_count["n"] == 1:
            return httpx.Response(500, request=request)
        return httpx.Response(200, request=request, text="<html>ok</html>")

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

    downloader = AsyncDownloader()
    result = await downloader.fetch("http://example.com", retries=2)
    assert "ok" in result


@pytest.mark.asyncio
async def test_fetch_retries_exhausted_raises(monkeypatch):
    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(asyncio, "sleep", _noop)

    async def fake_get(self, url, timeout):
        request = httpx.Request("GET", url)
        return httpx.Response(500, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

    downloader = AsyncDownloader()
    with pytest.raises(httpx.HTTPStatusError):
        await downloader.fetch("http://example.com", retries=2)
