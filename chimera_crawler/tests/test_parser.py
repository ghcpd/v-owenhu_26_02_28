import pytest
from app.parser import DataParser


class TestDataParserInit:
    """Test DataParser initialization."""

    def test_parser_init_with_llm_enabled(self):
        """DataParser should initialize with LLM enabled by default."""
        parser = DataParser(use_llm=True)
        assert parser.use_llm is True
        assert parser.xpath_rule == "//span[@class='price']/text()"

    def test_parser_init_with_llm_disabled(self):
        """DataParser should initialize with LLM disabled when specified."""
        parser = DataParser(use_llm=False)
        assert parser.use_llm is False
        assert parser.xpath_rule == "//span[@class='price']/text()"

    def test_parser_default_init(self):
        """DataParser should initialize with LLM enabled by default."""
        parser = DataParser()
        assert parser.use_llm is True


class TestDataParserXPath:
    """Test XPath parsing functionality."""

    def test_parse_with_xpath_valid_html(self):
        """DataParser should extract price using XPath from valid HTML."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">29.99</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 29.99
        assert result["method"] == "xpath"

    def test_parse_with_xpath_multiple_prices(self):
        """DataParser should extract the first price when multiple exist."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">29.99</span><span class="price">39.99</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 29.99
        assert result["method"] == "xpath"

    def test_parse_with_xpath_no_match(self):
        """DataParser should return None price when XPath doesn't match."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span>No price here</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] is None
        assert result["method"] == "failed"

    def test_parse_with_xpath_invalid_price_format(self):
        """DataParser should handle invalid price format gracefully."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">not_a_number</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] is None
        assert result["method"] == "failed"

    def test_parse_with_xpath_empty_html(self):
        """DataParser should handle empty HTML gracefully."""
        parser = DataParser(use_llm=False)
        html = ''
        result = parser._parse_with_xpath(html)
        assert result["price"] is None
        assert result["method"] == "failed"

    def test_parse_with_xpath_malformed_html(self):
        """DataParser should handle malformed HTML gracefully."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">19.99'  # Unclosed tag
        result = parser._parse_with_xpath(html)
        assert result["price"] == 19.99
        assert result["method"] == "xpath"

    def test_parse_with_xpath_integer_price(self):
        """DataParser should handle integer prices."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">50</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 50.0
        assert result["method"] == "xpath"

    def test_parse_with_xpath_whitespace_in_price(self):
        """DataParser should handle whitespace in price values."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price"> 29.99 </span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 29.99
        assert result["method"] == "xpath"


class TestDataParserLLM:
    """Test LLM parsing functionality."""

    @pytest.mark.asyncio
    async def test_parse_with_llm_success(self):
        """DataParser should successfully parse with LLM when no error keyword."""
        parser = DataParser(use_llm=True)
        html = '<html><body>Product: Widget</body></html>'
        result = await parser._parse_with_llm(html)
        assert result["price"] == 99.9
        assert result["method"] == "llm"

    @pytest.mark.asyncio
    async def test_parse_with_llm_failure_on_error_keyword(self):
        """DataParser should raise ConnectionError when 'error' keyword in HTML."""
        parser = DataParser(use_llm=True)
        html = 'There was an error processing this request'
        with pytest.raises(ConnectionError, match="LLM API Timeout"):
            await parser._parse_with_llm(html)

    @pytest.mark.asyncio
    async def test_parse_with_llm_empty_html(self):
        """DataParser should handle empty HTML in LLM parsing."""
        parser = DataParser(use_llm=True)
        html = ''
        result = await parser._parse_with_llm(html)
        assert result["price"] == 99.9
        assert result["method"] == "llm"


class TestDataParserMainParse:
    """Test the main parse method with LLM fallback."""

    @pytest.mark.asyncio
    async def test_parse_with_llm_disabled(self):
        """parse should use XPath when LLM is disabled."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">49.99</span></body></html>'
        result = await parser.parse(html)
        assert result["price"] == 49.99
        assert result["method"] == "xpath"

    @pytest.mark.asyncio
    async def test_parse_with_llm_enabled_success(self):
        """parse should use LLM when enabled and successful."""
        parser = DataParser(use_llm=True)
        html = '<html><body>Valid content</body></html>'
        result = await parser.parse(html)
        assert result["price"] == 99.9
        assert result["method"] == "llm"

    @pytest.mark.asyncio
    async def test_parse_with_llm_enabled_fallback_on_error(self):
        """parse should fallback to XPath when LLM fails."""
        parser = DataParser(use_llm=True)
        html = '<html><body><span class="price">39.99</span>error</body></html>'
        result = await parser.parse(html)
        # Should fallback to XPath
        assert result["price"] == 39.99
        assert result["method"] == "xpath"

    @pytest.mark.asyncio
    async def test_parse_with_llm_enabled_fallback_when_xpath_also_fails(self):
        """parse should return failed dict when both LLM and XPath fail."""
        parser = DataParser(use_llm=True)
        html = 'error in content with no price span'
        result = await parser.parse(html)
        # LLM fails, falls back to XPath, XPath also fails
        assert result["price"] is None
        assert result["method"] == "failed"

    @pytest.mark.asyncio
    async def test_parse_with_empty_html_llm_disabled(self):
        """parse should handle empty HTML with LLM disabled."""
        parser = DataParser(use_llm=False)
        html = ''
        result = await parser.parse(html)
        assert result["price"] is None
        assert result["method"] == "failed"

    @pytest.mark.asyncio
    async def test_parse_with_empty_html_llm_enabled(self):
        """parse should use LLM for empty HTML when LLM enabled."""
        parser = DataParser(use_llm=True)
        html = ''
        result = await parser.parse(html)
        # LLM succeeds with empty HTML (no "error" keyword), so returns LLM result
        assert result["price"] == 99.9
        assert result["method"] == "llm"


class TestDataParserEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_parse_with_xpath_zero_price(self):
        """DataParser should correctly handle zero price."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">0</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 0.0
        assert result["method"] == "xpath"

    def test_parse_with_xpath_negative_price(self):
        """DataParser should handle negative prices."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">-10.50</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == -10.50
        assert result["method"] == "xpath"

    def test_parse_with_xpath_very_large_price(self):
        """DataParser should handle very large prices."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">999999.99</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 999999.99
        assert result["method"] == "xpath"

    def test_parse_with_xpath_scientific_notation(self):
        """DataParser should handle prices in scientific notation."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">1e2</span></body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 100.0
        assert result["method"] == "xpath"

    def test_parse_with_xpath_special_characters_in_html(self):
        """DataParser should handle special characters in HTML."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">29.99</span>&nbsp;</body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 29.99
        assert result["method"] == "xpath"

    def test_parse_with_xpath_unicode_content(self):
        """DataParser should handle unicode content."""
        parser = DataParser(use_llm=False)
        html = '<html><body><span class="price">29.99</span>大売出し</body></html>'
        result = parser._parse_with_xpath(html)
        assert result["price"] == 29.99
        assert result["method"] == "xpath"


class TestDataParserIntegration:
    """Integration tests for DataParser."""

    @pytest.mark.asyncio
    async def test_parse_workflow_llm_success_path(self):
        """Integration: Verify complete LLM success workflow."""
        parser = DataParser(use_llm=True)
        html = '<html><body>Price information</body></html>'
        result = await parser.parse(html)
        assert isinstance(result, dict)
        assert "price" in result
        assert "method" in result

    @pytest.mark.asyncio
    async def test_parse_workflow_xpath_fallback_path(self):
        """Integration: Verify complete fallback to XPath workflow."""
        parser = DataParser(use_llm=True)
        html = '<html><body><span class="price">15.50</span>error occurred</body></html>'
        result = await parser.parse(html)
        assert result["price"] == 15.50
        assert result["method"] == "xpath"
