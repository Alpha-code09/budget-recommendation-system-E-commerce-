"""Amazon scraper adapter.

Important: Markup on Amazon changes frequently and anti-bot protections can
block direct scraping. Keep selectors small and easy to update.
"""

from __future__ import annotations

from .base import BaseScraper
from .types import ScrapedProduct


class AmazonScraper(BaseScraper):
    website_key = "amazon"
    search_url = "https://www.amazon.in/s?k={query}"

    def parse(self, *, html: str, limit: int = 20) -> list[ScrapedProduct]:
        """Parse Amazon search results into normalized products.

        Selector notes:
        - Containers are usually under ``div[data-component-type='s-search-result']``.
        - Product id can often be read from the ``data-asin`` attribute.
        """

        soup = self.soup(html)
        cards = soup.select("div[data-component-type='s-search-result']")
        products: list[ScrapedProduct] = []

        for card in cards:
            asin = (card.get("data-asin") or "").strip()
            if not asin:
                continue

            name_node = card.select_one("h2 span")
            price_node = card.select_one("span.a-price > span.a-offscreen")
            rating_node = card.select_one("span.a-icon-alt")

            name = name_node.get_text(strip=True) if name_node else ""
            price = self.clean_price(
                price_node.get_text(strip=True) if price_node else None
            )
            rating = self.clean_rating(
                rating_node.get_text(strip=True) if rating_node else None
            )
            if not name:
                continue

            tags = self.unique_tags(
                [
                    "amazon",
                    "ecommerce",
                    *name.split()[:5],
                ]
            )
            products.append(
                ScrapedProduct(
                    external_id=asin,
                    name=name,
                    category="general",
                    price=price,
                    rating=rating,
                    website=f"https://www.amazon.in/dp/{asin}",
                    tags=tags,
                )
            )
            if len(products) >= limit:
                break
        return products
