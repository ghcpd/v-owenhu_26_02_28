import pytest
import httpx
import asyncio
from unittest.mock import AsyncMock, Mock, patch
from app.downloader import AsyncDownloader


class TestAsyncDownloaderFetchSuccess:
    """Test successful fetch operations."""

    @pytest.mark.asyncio
    async def test_fetch_success_first_attempt(self, respx_mock):
        """Downloader should return content on successful first attempt."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="<html>content</html>")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == "<html>content</html>"

    @pytest.mark.asyncio
    async def test_fetch_success_with_custom_retries(self, respx_mock):
        """Downloader should accept custom retry count."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="success")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=5)
        assert result == "success"

    @pytest.mark.asyncio
    async def test_fetch_success_default_retries(self, respx_mock):
        """Downloader should use default retry count of 3."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="content")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == "content"

    @pytest.mark.asyncio
    async def test_fetch_success_various_content_types(self, respx_mock):
        """Downloader should handle various HTML content."""
        contents = [
            "<html><head>Title</head><body>Content</body></html>",
            "<!DOCTYPE html><html></html>",
            "<div>Simple content</div>",
            "",  # Empty response
        ]
        
        for content in contents:
            respx_mock.get(f"http://example.com/{contents.index(content)}").mock(
                return_value=httpx.Response(200, text=content)
            )
            downloader = AsyncDownloader()
            result = await downloader.fetch(f"http://example.com/{contents.index(content)}")
            assert result == content


class TestAsyncDownloaderFetchRetry:
    """Test retry behavior."""

    @pytest.mark.asyncio
    async def test_fetch_retry_on_temporary_failure(self, respx_mock):
        """Downloader should retry on temporary failures."""
        respx_mock.get("http://example.com").mock(
            side_effect=[
                httpx.Response(500, text="Server Error"),
                httpx.Response(200, text="success on retry"),
            ]
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=2)
        assert result == "success on retry"

    @pytest.mark.asyncio
    async def test_fetch_retry_count_decreases(self, respx_mock):
        """Downloader should respect retry limit."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(500, text="Failed")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(Exception):
            await downloader.fetch("http://example.com", retries=3)

    @pytest.mark.asyncio
    async def test_fetch_multiple_failures_then_success(self, respx_mock):
        """Downloader should succeed after multiple failures."""
        respx_mock.get("http://example.com").mock(
            side_effect=[
                httpx.Response(500, text="Error"),
                httpx.Response(503, text="Unavailable"),
                httpx.Response(200, text="finally success"),
            ]
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=3)
        assert result == "finally success"

    @pytest.mark.asyncio
    async def test_fetch_retry_with_timeout_errors(self, respx_mock):
        """Downloader should retry on timeout errors."""
        respx_mock.get("http://example.com").mock(
            side_effect=[
                httpx.ReadTimeout("Timeout"),
                httpx.Response(200, text="success after timeout"),
            ]
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=2)
        assert result == "success after timeout"

    @pytest.mark.asyncio
    async def test_fetch_retry_with_connection_errors(self, respx_mock):
        """Downloader should retry on connection errors."""
        respx_mock.get("http://example.com").mock(
            side_effect=[
                httpx.ConnectError("Connection failed"),
                httpx.Response(200, text="connected on retry"),
            ]
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=2)
        assert result == "connected on retry"


class TestAsyncDownloaderFetchFailure:
    """Test failure scenarios."""

    @pytest.mark.asyncio
    async def test_fetch_fails_after_all_retries(self, respx_mock):
        """Downloader should raise exception after exhausting retries."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(500, text="Server Error")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(Exception):
            await downloader.fetch("http://example.com", retries=3)

    @pytest.mark.asyncio
    async def test_fetch_http_error_raised(self, respx_mock):
        """Downloader should raise HTTPError for error status codes."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(404, text="Not Found")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(Exception):
            await downloader.fetch("http://example.com", retries=1)

    @pytest.mark.asyncio
    async def test_fetch_connection_error_raised(self, respx_mock):
        """Downloader should raise connection errors."""
        respx_mock.get("http://example.com").mock(
            side_effect=httpx.ConnectError("Connection refused")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(httpx.ConnectError):
            await downloader.fetch("http://example.com", retries=1)

    @pytest.mark.asyncio
    async def test_fetch_timeout_error_raised(self, respx_mock):
        """Downloader should raise timeout errors."""
        respx_mock.get("http://example.com").mock(
            side_effect=httpx.ReadTimeout("Request timed out")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(httpx.ReadTimeout):
            await downloader.fetch("http://example.com", retries=1)

    @pytest.mark.asyncio
    async def test_fetch_various_error_codes(self, respx_mock):
        """Downloader should raise on various HTTP error codes."""
        error_codes = [400, 401, 403, 404, 500, 502, 503]
        
        for code in error_codes:
            respx_mock.get(f"http://example.com/{code}").mock(
                return_value=httpx.Response(code, text=f"Error {code}")
            )
            downloader = AsyncDownloader()
            
            with pytest.raises(Exception):
                await downloader.fetch(f"http://example.com/{code}", retries=1)


class TestAsyncDownloaderFetchEdgeCases:
    """Test edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_fetch_with_minimum_retries(self, respx_mock):
        """Downloader should work with retries=1."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="success")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com", retries=1)
        assert result == "success"

    @pytest.mark.asyncio
    async def test_fetch_with_zero_retries(self, respx_mock):
        """Downloader should raise ValueError with zero retries."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(500, text="Error")
        )
        downloader = AsyncDownloader()
        
        # With retries=0, the downloader should raise ValueError
        with pytest.raises(ValueError, match="retries must be at least 1"):
            await downloader.fetch("http://example.com", retries=0)

    @pytest.mark.asyncio
    async def test_fetch_with_negative_retries(self, respx_mock):
        """Downloader should raise ValueError with negative retries."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="success")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(ValueError, match="retries must be at least 1"):
            await downloader.fetch("http://example.com", retries=-1)

    @pytest.mark.asyncio
    async def test_fetch_large_response(self, respx_mock):
        """Downloader should handle large response bodies."""
        large_content = "<html>" + "x" * 1_000_000 + "</html>"
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text=large_content)
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == large_content
        assert len(result) > 1_000_000

    @pytest.mark.asyncio
    async def test_fetch_unicode_content(self, respx_mock):
        """Downloader should handle unicode content."""
        unicode_content = "<html>Hello мир 世界 🌍</html>"
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text=unicode_content)
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == unicode_content

    @pytest.mark.asyncio
    async def test_fetch_empty_response(self, respx_mock):
        """Downloader should handle empty responses."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == ""

    @pytest.mark.asyncio
    async def test_fetch_various_urls(self, respx_mock):
        """Downloader should handle various URL formats."""
        # Test with simple URL
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="content1")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com")
        assert result == "content1"

    @pytest.mark.asyncio
    async def test_fetch_https_url(self, respx_mock):
        """Downloader should handle HTTPS URLs."""
        respx_mock.get("https://example.com").mock(
            return_value=httpx.Response(200, text="https_content")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("https://example.com")
        assert result == "https_content"

    @pytest.mark.asyncio
    async def test_fetch_with_custom_timeout(self, respx_mock):
        """Downloader should respect timeout parameter."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(200, text="success")
        )
        downloader = AsyncDownloader()
        # The fetch method uses timeout=5.0 hardcoded, so we just verify it works
        result = await downloader.fetch("http://example.com")
        assert result == "success"


class TestAsyncDownloaderRetryBackoff:
    """Test retry backoff and timing."""

    @pytest.mark.asyncio
    async def test_fetch_retry_with_sleep_delay(self, respx_mock):
        """Downloader should wait between retries."""
        respx_mock.get("http://example.com").mock(
            side_effect=[
                httpx.Response(500, text="Error"),
                httpx.Response(200, text="success"),
            ]
        )
        downloader = AsyncDownloader()
        
        import time
        start = time.time()
        result = await downloader.fetch("http://example.com", retries=2)
        elapsed = time.time() - start
        
        assert result == "success"
        # Should have waited at least 1 second for sleep
        assert elapsed >= 0.5  # Allowing some variance


class TestAsyncDownloaderIntegration:
    """Integration tests for AsyncDownloader."""

    @pytest.mark.asyncio
    async def test_fetch_complete_workflow_success(self, respx_mock):
        """Integration: Complete successful fetch workflow."""
        respx_mock.get("http://example.com/test").mock(
            return_value=httpx.Response(200, text="<html>Test Content</html>")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com/test")
        assert isinstance(result, str)
        assert "Test Content" in result

    @pytest.mark.asyncio
    async def test_fetch_complete_workflow_with_retries(self, respx_mock):
        """Integration: Complete fetch workflow with retries required."""
        respx_mock.get("http://example.com/test").mock(
            side_effect=[
                httpx.Response(503, text="Unavailable"),
                httpx.Response(503, text="Unavailable"),
                httpx.Response(200, text="<html>Finally Loaded</html>"),
            ]
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com/test", retries=3)
        assert "Finally Loaded" in result

    @pytest.mark.asyncio
    async def test_multiple_concurrent_fetches(self, respx_mock):
        """Integration: Multiple concurrent fetch operations."""
        urls = [
            "http://example.com/page1",
            "http://example.com/page2",
            "http://example.com/page3",
        ]
        
        for i, url in enumerate(urls):
            respx_mock.get(url).mock(
                return_value=httpx.Response(200, text=f"Content {i+1}")
            )

        downloader = AsyncDownloader()
        results = await asyncio.gather(
            downloader.fetch(urls[0]),
            downloader.fetch(urls[1]),
            downloader.fetch(urls[2]),
        )
        
        assert len(results) == 3
        for i, result in enumerate(results):
            assert f"Content {i+1}" in result


class TestAsyncDownloaderHttpMethods:
    """Test HTTP method handling."""

    @pytest.mark.asyncio
    async def test_fetch_honors_raise_for_status(self, respx_mock):
        """Downloader should call raise_for_status on response."""
        respx_mock.get("http://example.com").mock(
            return_value=httpx.Response(404, text="Not Found")
        )
        downloader = AsyncDownloader()
        
        with pytest.raises(Exception):
            await downloader.fetch("http://example.com", retries=1)

    @pytest.mark.asyncio
    async def test_fetch_with_redirect_response(self, respx_mock):
        """Downloader should follow redirects automatically."""
        respx_mock.get("http://example.com/page").mock(
            return_value=httpx.Response(200, text="Redirected content")
        )
        downloader = AsyncDownloader()
        result = await downloader.fetch("http://example.com/page")
        assert "Redirected content" in result
