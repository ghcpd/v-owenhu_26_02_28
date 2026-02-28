import httpx
import asyncio

class AsyncDownloader:
    async def fetch(self, url: str, retries=3):
        """
        Fetch URL content with retry logic.
        
        Args:
            url: URL to fetch
            retries: Number of retry attempts (minimum 1)
            
        Returns:
            Response text content
            
        Raises:
            Exception: If all retries are exhausted or retries < 1
        """
        if retries < 1:
            raise ValueError("retries must be at least 1")
            
        async with httpx.AsyncClient() as client:
            for i in range(retries):
                try:
                    resp = await client.get(url, timeout=5.0)
                    resp.raise_for_status()
                    return resp.text
                except Exception as e:
                    if i == retries - 1:
                        raise e
                    await asyncio.sleep(1)

