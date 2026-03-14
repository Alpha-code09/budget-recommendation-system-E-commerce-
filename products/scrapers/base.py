"""Base abstractions and shared helpers for all site scrapers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Iterable

import requests
from bs4 import BeautifulSoup

from .types import ScrapedProduct


class BaseScraper(ABC):
    """Common scraper contract.

    Each new website should subclass this and implement:
    - ``website_key``: short source identifier (e.g., "amazon")
    - ``search_url``: URL template that accepts a query string
    - ``parse``: extraction logic for that site's markup
    """

    website_key: str
    search_url: str

    def __init__(self, timeout_seconds: int = 10) -> None:
        self.timeout_seconds = timeout_seconds
        self.session = requests.Session()
        # A realistic user-agent reduces immediate blocks on basic pages.
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                )
            }
        )

    def fetch_html(self, query: str) -> str:
        """Download search result HTML for the given query."""

        url = self.search_url.format(query=query.replace(" ", "+"))
        response = self.session.get(url, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.text

    def scrape(self, query: str, *, limit: int = 20) -> list[ScrapedProduct]:
        """Fetch + parse convenience wrapper used by orchestrator functions."""

        html = self.fetch_html(query=query)
        return self.parse(html=html, limit=limit)

    @abstractmethod
    def parse(self, *, html: str, limit: int = 20) -> list[ScrapedProduct]:
        """Parse website-specific HTML and return normalized products."""

    @staticmethod
    def soup(html: str) -> BeautifulSoup:
        """Create a BeautifulSoup instance with a consistent parser choice."""

        return BeautifulSoup(html, "html.parser")

    @staticmethod
    def clean_price(raw_value: str | None) -> Decimal:
        """Convert a textual price to ``Decimal``.

        This removes common currency symbols and separators. If conversion
        fails, it returns 0 so callers can choose to filter it later.
        """

        if not raw_value:
            return Decimal("0")
        cleaned = raw_value.replace("₹", "").replace("$", "").replace(",", "").strip()
        try:
            return Decimal(cleaned)
        except Exception:
            return Decimal("0")

    @staticmethod
    def clean_rating(raw_value: str | None) -> Decimal:
        """Extract numeric rating from free text like '4.3 out of 5 stars'."""

        if not raw_value:
            return Decimal("0")
        token = raw_value.strip().split(" ")[0]
        try:
            return Decimal(token)
        except Exception:
            return Decimal("0")

    @staticmethod
    def unique_tags(tags: Iterable[str]) -> list[str]:
        """Deduplicate and normalize tags while preserving insertion order."""

        seen: set[str] = set()
        output: list[str] = []
        for tag in tags:
            normalized = tag.strip().lower()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            output.append(normalized)
        return output
