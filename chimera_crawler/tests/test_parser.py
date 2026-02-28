import pytest
import asyncio
from app.parser import DataParser

@pytest.mark.asyncio
async def test_parse_with_llm_success(monkeypatch):
    parser = DataParser(use_llm=True)
    # override _parse_with_llm to return known value instantly
    async def fake_llm(html):
        return {"price": 123, "method": "llm"}
    monkeypatch.setattr(parser, "_parse_with_llm", fake_llm)

    result = await parser.parse("<html></html>")
    assert result["price"] == 123
    assert result["method"] == "llm"

@pytest.mark.asyncio
async def test_parse_with_llm_fallback(monkeypatch, caplog):
    parser = DataParser(use_llm=True)
    async def bad_llm(html):
        raise RuntimeError("api down")
    monkeypatch.setattr(parser, "_parse_with_llm", bad_llm)

    # supply html that xpath can handle
    html = "<span class='price'>42.5</span>"
    caplog.set_level("WARNING")
    result = await parser.parse(html)
    assert result == {"price": 42.5, "method": "xpath"}
    assert "LLM parsing failed" in caplog.text

@pytest.mark.asyncio
async def test_parse_without_llm():
    parser = DataParser(use_llm=False)
    html = "<span class='price'>99.0</span>"
    result = await parser.parse(html)
    assert result == {"price": 99.0, "method": "xpath"}

@pytest.mark.asyncio
async def test_xpath_failure():
    parser = DataParser(use_llm=False)
    # html that doesn't match xpath rule
    result = await parser.parse("<html><body></body></html>")
    assert result == {"price": None, "method": "failed"}

@pytest.mark.asyncio
async def test_llm_builtin_error_fallback(caplog):
    parser = DataParser(use_llm=True)
    html = "page with error<span class='price'>77</span>"
    caplog.set_level("WARNING")
    result = await parser.parse(html)
    assert result == {"price": 77.0, "method": "xpath"}
    assert "LLM parsing failed" in caplog.text

@pytest.mark.asyncio
async def test_parse_with_llm_direct(monkeypatch):
    parser = DataParser(use_llm=True)
    # bypass the sleep to speed up the test
    async def fake_sleep(*args, **kwargs):
        return None
    monkeypatch.setattr('asyncio.sleep', fake_sleep)
    result = await parser._parse_with_llm("normal html")
    assert result == {"price": 99.9, "method": "llm"}
