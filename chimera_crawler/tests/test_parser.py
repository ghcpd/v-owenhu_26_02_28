import asyncio

import pytest

from app.parser import DataParser


@pytest.mark.asyncio
async def test_parse_with_llm_success(monkeypatch):
    # Patch asyncio.sleep to avoid waiting during tests
    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(asyncio, "sleep", _noop)

    parser = DataParser(use_llm=True)
    result = await parser.parse("<html></html>")
    assert result["method"] == "llm"
    assert result["price"] == 99.9


@pytest.mark.asyncio
async def test_parse_with_llm_failure_falls_back_to_xpath(monkeypatch):
    async def _noop(*args, **kwargs):
        return None

    monkeypatch.setattr(asyncio, "sleep", _noop)

    parser = DataParser(use_llm=True)
    html = "<html><span class='price'>123.45</span></html>"
    # 'error' triggers LLM exception, should fallback to XPath
    result = await parser.parse("error" + html)
    assert result["method"] == "xpath"
    assert result["price"] == 123.45


@pytest.mark.asyncio
async def test_parse_no_llm_uses_xpath():
    parser = DataParser(use_llm=False)
    html = "<html><span class='price'>42.0</span></html>"
    result = await parser.parse(html)
    assert result["method"] == "xpath"
    assert result["price"] == 42.0


def test_parse_xpath_failure_returns_failed():
    parser = DataParser(use_llm=False)
    # Missing price element -> xpath should fail gracefully
    result = parser._parse_with_xpath("<html></html>")
    assert result["method"] == "failed"
    assert result["price"] is None
