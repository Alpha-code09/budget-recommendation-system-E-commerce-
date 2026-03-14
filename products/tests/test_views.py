"""API tests for product listing/search endpoint."""

from decimal import Decimal

from django.test import override_settings
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from products.models import Product


@override_settings(ROOT_URLCONF="api_urls")
class ProductListViewTests(APITestCase):
    """Validate filtering and ordering behavior for product list API."""

    def setUp(self):
        """Insert representative products spanning multiple categories/prices."""

        Product.objects.create(
            name="Budget Earbuds",
            category="audio",
            price=Decimal("29.99"),
            rating=Decimal("4.10"),
            tags=["wireless", "entry"],
        )
        Product.objects.create(
            name="Premium Earbuds",
            category="audio",
            price=Decimal("199.99"),
            rating=Decimal("4.80"),
            tags=["wireless", "premium"],
        )
        Product.objects.create(
            name="Productivity Book",
            category="books",
            price=Decimal("15.00"),
            rating=Decimal("3.90"),
            tags=["reading"],
        )

    def test_filter_by_category_and_min_rating(self):
        """Endpoint should combine category and rating filters correctly."""

        url = reverse("product-list")
        response = self.client.get(url, {"category": "audio", "min_rating": "4.5"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "Premium Earbuds")

    def test_ordering_by_price_ascending(self):
        """Ordering query param should return data in requested sort order."""

        url = reverse("product-list")
        response = self.client.get(url, {"ordering": "price"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        prices = [Decimal(item["price"]) for item in response.data]
        self.assertEqual(prices, sorted(prices))
