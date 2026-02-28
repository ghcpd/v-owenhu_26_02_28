import httpx
import pytest


class _MockRoute:
    def __init__(self, url: str):
        self.url = url
        self.call_count = 0
        self.return_value = None

    def mock(self, return_value):
        self.return_value = return_value
        return self


class _RespxMock:
    def __init__(self):
        self._routes: dict[str, _MockRoute] = {}

    def get(self, url: str) -> _MockRoute:
        if url not in self._routes:
            self._routes[url] = _MockRoute(url)
        return self._routes[url]


@pytest.fixture
def respx_mock(monkeypatch):
    """Minimal replacement for the respx_mock fixture used in existing tests."""

    router = _RespxMock()

    async def _get(self, url: str, *args, **kwargs):
        route = router._routes.get(url)
        if route is None:
            raise AssertionError(f"No mock registered for {url}")

        route.call_count += 1
        rv = route.return_value
        if isinstance(rv, httpx.Response):
            return rv
        if isinstance(rv, dict):
            request = httpx.Request("GET", url)
            return httpx.Response(
                status_code=rv.get("status_code", 200),
                content=str(rv.get("text", "")).encode("utf-8"),
                request=request,
            )
        raise TypeError("Unsupported return value for respx_mock")

    monkeypatch.setattr("httpx.AsyncClient.get", _get, raising=True)
    return router
