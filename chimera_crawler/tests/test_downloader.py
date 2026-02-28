import pytest
import httpx
from app.downloader import AsyncDownloader

@pytest.mark.asyncio
async def test_fetch_success(respx_mock):
    # Simulate a successful download using a real httpx.Response
    response = httpx.Response(status_code=200, content=b"<html></html>")
    respx_mock.get("http://example.com").mock(return_value=response)

    downloader = AsyncDownloader()
    result = await downloader.fetch("http://example.com")
    assert "<html>" in result

@pytest.mark.asyncio
async def test_fetch_with_retry(respx_mock):
    # first two attempts raise timeouts, third returns successfully
    call_count = {'n': 0}

    async def raise_timeout(request):
        call_count['n'] += 1
        if call_count['n'] < 3:
            raise httpx.ReadTimeout("timeout")
        return httpx.Response(status_code=200, content=b"ok")

    respx_mock.get("http://retry.example").mock(side_effect=raise_timeout)

    downloader = AsyncDownloader()
    result = await downloader.fetch("http://retry.example", retries=3)
    assert result == "ok"
    assert call_count['n'] == 3

@pytest.mark.asyncio
async def test_fetch_failure_after_retries(respx_mock):
    # always fail so the last exception bubbles out
    respx_mock.get("http://fail.example").mock(side_effect=httpx.HTTPError("bad"))
    downloader = AsyncDownloader()
    with pytest.raises(httpx.HTTPError):
        await downloader.fetch("http://fail.example", retries=2)

