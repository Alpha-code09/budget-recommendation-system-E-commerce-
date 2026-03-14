"""Shared data structures for the scraping layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class ScrapedProduct:
    """Normalized representation of a scraped product across all websites.

    All site-specific scrapers must map raw HTML/API fields into this schema so
    downstream ingestion into Django models can stay site-agnostic.
    """

    external_id: str
    name: str
    category: str
    price: Decimal
    rating: Decimal
    website: str
    tags: list[str] = field(default_factory=list)
