import httpx

# NOTE: some test fixtures (and older respx versions) set route return values using
# plain dicts (e.g. {"status_code": 200, "text": "..."}). Modern respx expects
# an httpx.Response instance. Patch the respx Route.return_value setter to accept
# dicts and convert them into httpx.Response objects.
try:
    import respx
    from respx import models

    _orig_setter = models.Route.return_value.fset

    def _patched_return_value_setter(self, return_value):
        if return_value is not None and not isinstance(return_value, httpx.Response):
            if isinstance(return_value, dict):
                return_value = httpx.Response(
                    status_code=return_value.get("status_code", 200),
                    content=str(return_value.get("text", "")).encode("utf-8"),
                )
        return _orig_setter(self, return_value)

    models.Route.return_value = property(models.Route.return_value.fget, _patched_return_value_setter)
except Exception:
    # If respx is not installed or the internal API changes, just continue.
    pass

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
