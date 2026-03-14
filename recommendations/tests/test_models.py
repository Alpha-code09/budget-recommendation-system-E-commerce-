"""Unit tests for recommendations app models."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from budgets.models import BudgetRequest
from products.models import Product
from recommendations.models import Recommendation


class RecommendationModelTests(TestCase):
    """Validate Recommendation model essentials."""

    def test_string_representation_contains_budget_and_product(self):
        """`__str__` should include key FK identifiers and score."""

        user = get_user_model().objects.create_user(
            username="carol", password="pass1234"
        )
        budget_request = BudgetRequest.objects.create(
            user=user, total_budget=Decimal("900.00")
        )
        product = Product.objects.create(
            name="Gaming Mouse",
            category="electronics",
            price=Decimal("59.99"),
            rating=Decimal("4.20"),
        )
        recommendation = Recommendation.objects.create(
            budget_request=budget_request,
            product=product,
            score=Decimal("0.8123"),
            rank=1,
        )

        value = str(recommendation)
        self.assertIn(str(budget_request.id), value)
        self.assertIn(str(product.id), value)
        self.assertIn("0.8123", value)
