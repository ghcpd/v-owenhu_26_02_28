import logging
import asyncio
from lxml import etree

class DataParser:
    def __init__(self, use_llm=True):
        self.use_llm = use_llm
        self.xpath_rule = "//span[@class='price']/text()"

    async def parse(self, html_content: str) -> dict:
        """Primary entry point: attempts LLM parsing, falls back to XPath on failure."""
        if self.use_llm:
            try:
                return await self._parse_with_llm(html_content)
            except Exception as e:
                logging.warning(f"LLM parsing failed: {e}. Falling back to XPath.")
                # Fallback path
                return self._parse_with_xpath(html_content)
        return self._parse_with_xpath(html_content)

    async def _parse_with_llm(self, html: str) -> dict:
        # Simulate an async LLM API call
        await asyncio.sleep(0.5)
        if "error" in html:
            raise ConnectionError("LLM API Timeout")
        return {"price": 99.9, "method": "llm"}

    def _parse_with_xpath(self, html: str) -> dict:
        # Traditional XPath-based parsing
        try:
            tree = etree.HTML(html)
            price = tree.xpath(self.xpath_rule)[0]
            return {"price": float(price), "method": "xpath"}
        except Exception:
            return {"price": None, "method": "failed"}
