"""Unit tests for products app models."""

from decimal import Decimal

from django.test import TestCase

from products.models import Product


class ProductModelTests(TestCase):
    """Covers core Product model use cases."""

    def test_product_defaults_and_string_representation(self):
        """Product should preserve defaults and render as its name."""

        product = Product.objects.create(
            name="Noise Cancelling Headphones",
            category="electronics",
            price=Decimal("129.99"),
            rating=Decimal("4.50"),
        )

        self.assertEqual(str(product), "Noise Cancelling Headphones")
        self.assertEqual(product.tags, [])
