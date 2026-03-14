"""Public exports for product scraping and ingestion helpers."""

from .ingest import upsert_scraped_products
from .orchestrator import SCRAPER_REGISTRY, get_dummy_products, scrape_products
from .types import ScrapedProduct

__all__ = [
    "SCRAPER_REGISTRY",
    "ScrapedProduct",
    "get_dummy_products",
    "scrape_products",
    "upsert_scraped_products",
]
