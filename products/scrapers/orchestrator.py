"""High-level scraping orchestration across multiple website adapters."""

from __future__ import annotations

from decimal import Decimal
import logging
from typing import Iterable

from .amazon import AmazonScraper
from .flipkart import FlipkartScraper
from .types import ScrapedProduct

# Site registry keeps scraping modular:
# adding a new site only requires creating another scraper class and registering
# it here.
SCRAPER_REGISTRY = {
    "amazon": AmazonScraper,
    "flipkart": FlipkartScraper,
}
logger = logging.getLogger(__name__)


def get_dummy_products(query: str = "sample product") -> list[ScrapedProduct]:
    """Return deterministic fallback products for local/offline testing.

    This allows testing scoring + ingestion pipelines even when:
    - the website blocks scraping
    - network access is unavailable
    - selectors need updates
    """

    base_query_tag = query.strip().lower().replace(" ", "-") or "sample-product"
    return [
        ScrapedProduct(
            external_id="DUMMY-AMZ-001",
            name=f"{query.title()} Alpha",
            category="general",
            price=Decimal("999.00"),
            rating=Decimal("4.3"),
            website="https://example.com/amazon/dummy-alpha",
            tags=["dummy", "amazon", "test", base_query_tag],
        ),
        ScrapedProduct(
            external_id="DUMMY-FLP-002",
            name=f"{query.title()} Beta",
            category="general",
            price=Decimal("1499.00"),
            rating=Decimal("4.1"),
            website="https://example.com/flipkart/dummy-beta",
            tags=["dummy", "flipkart", "test", base_query_tag],
        ),
    ]


def scrape_products(
    *,
    query: str,
    sites: Iterable[str] | None = None,
    limit_per_site: int = 20,
    use_dummy_fallback: bool = True,
) -> list[ScrapedProduct]:
    """Scrape products from selected sites using a plugin-style architecture.

    Args:
        query: Search phrase, e.g. "wireless earbuds".
        sites: Site keys from ``SCRAPER_REGISTRY``. If omitted, all are used.
        limit_per_site: Max number of products to keep per site.
        use_dummy_fallback: If True, return dummy records when all real scraping
            attempts fail or produce no results.
    """

    selected_sites = list(sites) if sites is not None else list(SCRAPER_REGISTRY.keys())
    all_products: list[ScrapedProduct] = []

    for site in selected_sites:
        scraper_cls = SCRAPER_REGISTRY.get(site)
        if scraper_cls is None:
            # Unknown keys are ignored to keep API resilient.
            continue

        scraper = scraper_cls()
        try:
            site_products = scraper.scrape(query=query, limit=limit_per_site)
            all_products.extend(site_products)
        except Exception as exc:
            # Scraping can fail for many transient reasons (blocks, selector drift,
            # temporary website issues). Continue with remaining sites.
            logger.warning(
                "Scrape failed for site=%s query=%s error=%s", site, query, exc
            )
            continue

    if all_products:
        return all_products
    if use_dummy_fallback:
        return get_dummy_products(query=query)
    return []
