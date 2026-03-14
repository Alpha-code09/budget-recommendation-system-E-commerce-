"""Helpers for scraping and seeding Product data into the database."""

from __future__ import annotations

from typing import Iterable

from products.models import Product
from products.scrapers import scrape_products, upsert_scraped_products


def seed_products_from_query(
    *,
    query: str,
    sites: Iterable[str] | None = None,
    limit_per_site: int = 20,
    use_dummy_fallback: bool = True,
) -> list[Product]:
    """Scrape products for a query and upsert them into ``Product``.

    This is the main utility used by management commands and shell workflows.
    """

    scraped = scrape_products(
        query=query,
        sites=sites,
        limit_per_site=limit_per_site,
        use_dummy_fallback=use_dummy_fallback,
    )
    return upsert_scraped_products(scraped)
