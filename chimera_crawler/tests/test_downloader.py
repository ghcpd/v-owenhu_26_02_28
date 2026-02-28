import pytest
from app.downloader import AsyncDownloader

@pytest.mark.asyncio
async def test_fetch_success(respx_mock):
    # Simulate a successful download
    respx_mock.get("http://example.com").mock(return_value={"status_code": 200, "text": "<html></html>"})
    downloader = AsyncDownloader()
    result = await downloader.fetch("http://example.com")
    assert "<html>" in result
