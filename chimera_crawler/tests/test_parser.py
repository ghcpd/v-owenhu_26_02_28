import pytest

from app.parser import DataParser


@pytest.mark.asyncio
async def test_llm_parse_success():
    parser = DataParser(use_llm=True)
    result = await parser.parse("<html><body></body></html>")

    assert result["method"] == "llm"
    assert result["price"] == 99.9


@pytest.mark.asyncio
async def test_llm_parse_falls_back_to_xpath_on_error():
    parser = DataParser(use_llm=True)
    html = "<span class=\"price\">12.34</span> error"

    result = await parser.parse(html)

    assert result["method"] == "xpath"
    assert result["price"] == 12.34


@pytest.mark.asyncio
async def test_xpath_parse_when_llm_disabled():
    parser = DataParser(use_llm=False)
    html = "<span class=\"price\">7.77</span>"

    result = await parser.parse(html)

    assert result["method"] == "xpath"
    assert result["price"] == 7.77


@pytest.mark.asyncio
async def test_xpath_parse_failure_reports_failed():
    parser = DataParser(use_llm=False)
    result = await parser.parse("<html><body>No price here</body></html>")

    assert result == {"price": None, "method": "failed"}
