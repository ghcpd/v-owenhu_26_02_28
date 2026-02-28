import httpx
import asyncio

class AsyncDownloader:
    async def fetch(self, url: str, retries=3):
        async with httpx.AsyncClient() as client:
            for i in range(retries):
                try:
                    resp = await client.get(url, timeout=5.0)
                    resp.raise_for_status()
                    return resp.text
                except Exception as e:
                    if i == retries - 1: raise e
                    await asyncio.sleep(1)
