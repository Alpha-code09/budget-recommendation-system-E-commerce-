"""Flipkart scraper adapter."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

from .base import BaseScraper
from .types import ScrapedProduct


class FlipkartScraper(BaseScraper):
    website_key = "flipkart"
    search_url = "https://www.flipkart.com/search?q={query}"

    def parse(self, *, html: str, limit: int = 20) -> list[ScrapedProduct]:
        """Parse Flipkart search results into normalized products.

        Flipkart uses multiple card templates, so the extraction is intentionally
        defensive with alternate selectors for product title/rating/price.
        """

        soup = self.soup(html)
        cards = soup.select("div[data-id], a[href*='/p/']")
        products: list[ScrapedProduct] = []

        for card in cards:
            data_id = (card.get("data-id") or "").strip()
            link = card if card.name == "a" else card.select_one("a[href]")
            href = (link.get("href") if link else "") or ""
            if not data_id:
                data_id = self._extract_product_id_from_href(href)
            if not data_id:
                continue

            # Try title selectors seen across different result templates.
            name_node = (
                card.select_one("div.KzDlHZ")
                or card.select_one("a.wjcEIp")
                or card.select_one("div._4rR01T")
            )
            rating_node = card.select_one("div.XQDdHH, div._3LWZlK")
            price_node = card.select_one("div.Nx9bqj, div._30jeq3")

            name = name_node.get_text(strip=True) if name_node else ""
            rating = self.clean_rating(
                rating_node.get_text(strip=True) if rating_node else None
            )
            price = self.clean_price(
                price_node.get_text(strip=True) if price_node else None
            )
            if not name:
                continue

            absolute_url = (
                f"https://www.flipkart.com{href}" if href.startswith("/") else href
            )
            tags = self.unique_tags(["flipkart", "ecommerce", *name.split()[:5]])
            products.append(
                ScrapedProduct(
                    external_id=data_id,
                    name=name,
                    category="general",
                    price=price,
                    rating=rating,
                    website=absolute_url,
                    tags=tags,
                )
            )
            if len(products) >= limit:
                break

        return products

    @staticmethod
    def _extract_product_id_from_href(href: str) -> str:
        """Extract likely product id from link query string, if available."""

        if not href:
            return ""
        parsed = urlparse(href)
        params = parse_qs(parsed.query)
        if "pid" in params and params["pid"]:
            return params["pid"][0]
        return ""
