"""Models for the products app."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Product(models.Model):
    """A catalog item that can be recommended against budget requests.

    Field coverage matches requested requirements:
    - id
    - name
    - category
    - price
    - rating
    - website
    - tags/keywords
    """

    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=120, db_index=True)
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Current product price in the system currency.",
    )
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        help_text="Normalized rating on a 0-5 scale.",
    )
    website = models.URLField(
        max_length=500,
        blank=True,
        help_text="Canonical product URL or source listing URL.",
    )
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text="List of tags/keywords used for filtering and matching.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["name"], name="product_name_idx"),
            models.Index(fields=["category", "price"], name="prod_cat_price_idx"),
            models.Index(fields=["rating"], name="product_rating_idx"),
            models.Index(fields=["updated_at"], name="product_updated_idx"),
        ]
        ordering = ["-rating", "price", "name"]

    def __str__(self) -> str:
        return self.name
