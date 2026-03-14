"""Utilities to map scraped products into the Django Product model."""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from products.models import Product

from .types import ScrapedProduct


def _normalize_rating(rating: Decimal) -> Decimal:
    """Clamp rating to Product model bounds [0, 5]."""

    if rating < Decimal("0"):
        return Decimal("0")
    if rating > Decimal("5"):
        return Decimal("5")
    return rating


def _merge_tags(*tag_lists: Iterable[str]) -> list[str]:
    """Merge tags while preserving order and removing duplicates."""

    seen: set[str] = set()
    output: list[str] = []
    for tags in tag_lists:
        for tag in tags:
            normalized = tag.strip().lower()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            output.append(normalized)
    return output


def upsert_scraped_products(
    scraped_products: Iterable[ScrapedProduct],
) -> list[Product]:
    """Create or update Product rows from normalized scraped records.

    Mapping strategy with current model:
    - ``external_id`` is preserved in ``tags`` as ``external_id:<value>``.
    - ``website`` is used as the primary lookup when available.
    - Fallback lookup is ``(name, category)`` when website is missing.
    """

    saved_products: list[Product] = []
    for item in scraped_products:
        external_id_tag = f"external_id:{item.external_id}"
        source_tag = f"source:{_source_from_url(item.website)}"
        tags = _merge_tags(item.tags, [external_id_tag, source_tag])

        defaults = {
            "name": item.name[:255],
            "category": (item.category or "general")[:120],
            "price": item.price if item.price >= 0 else Decimal("0"),
            "rating": _normalize_rating(item.rating),
            "website": (item.website or "")[:500],
            "tags": tags,
        }

        if defaults["website"]:
            product, _ = Product.objects.update_or_create(
                website=defaults["website"],
                defaults=defaults,
            )
        else:
            # If there is no stable URL, use a softer lookup and refresh fields.
            product, _ = Product.objects.update_or_create(
                name=defaults["name"],
                category=defaults["category"],
                defaults=defaults,
            )
        saved_products.append(product)
    return saved_products


def _source_from_url(url: str) -> str:
    """Infer source tag from website URL."""

    lowered = (url or "").lower()
    if "amazon" in lowered:
        return "amazon"
    if "flipkart" in lowered:
        return "flipkart"
    return "unknown"
