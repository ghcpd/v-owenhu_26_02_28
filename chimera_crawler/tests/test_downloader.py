import httpx
import pytest

from app.downloader import AsyncDownloader


@pytest.mark.asyncio
async def test_fetch_success(monkeypatch):
    # Fake httpx response so no real network call is made
    async def fake_get(self, url, timeout):
        request = httpx.Request("GET", url)
        return httpx.Response(200, request=request, text="<html></html>")

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

    downloader = AsyncDownloader()
    result = await downloader.fetch("http://example.com")
    assert "<html>" in result
