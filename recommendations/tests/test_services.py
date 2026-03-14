"""Unit tests for scoring and knapsack optimization services."""

from decimal import Decimal

from django.test import TestCase

from products.models import Product
from recommendations.services import (
    optimize_products_knapsack,
    score_product,
    score_products,
)


class RecommendationServiceTests(TestCase):
    """Test core recommendation math and budget optimization behavior."""

    def setUp(self):
        """Create a small reusable product catalog for service tests."""

        self.phone = Product.objects.create(
            name="Phone X",
            category="electronics",
            price=Decimal("500.00"),
            rating=Decimal("4.8"),
            tags=["smartphone", "premium"],
        )
        self.headphones = Product.objects.create(
            name="Headphones Pro",
            category="audio",
            price=Decimal("150.00"),
            rating=Decimal("4.4"),
            tags=["wireless", "noise-canceling"],
        )
        self.book = Product.objects.create(
            name="Sci-Fi Novel",
            category="books",
            price=Decimal("40.00"),
            rating=Decimal("4.9"),
            tags=["fiction", "gift"],
        )

    def test_score_product_uses_requested_weighted_formula(self):
        """The formula should match the exact weighted combination requested."""

        score = score_product(rating=4.0, preference_match=0.5, category_priority=0.8)
        expected = (0.5 * 4.0) + (0.3 * 0.5) + (0.2 * 0.8)
        self.assertAlmostEqual(score, expected, places=8)

    def test_score_products_applies_input_maps_and_defaults(self):
        """Per-product preference and per-category priority should be respected."""

        scored = score_products(
            [self.phone, self.headphones],
            preference_matches={self.phone.id: 0.9},
            category_priorities={"electronics": 0.7},
            default_preference_match=0.1,
            default_category_priority=0.2,
        )

        self.assertEqual(len(scored), 2)
        phone_score = scored[0]
        headphones_score = scored[1]
        self.assertEqual(phone_score.preference_match, 0.9)
        self.assertEqual(phone_score.category_priority, 0.7)
        self.assertEqual(headphones_score.preference_match, 0.1)
        self.assertEqual(headphones_score.category_priority, 0.2)

    def test_optimize_knapsack_respects_total_budget(self):
        """Selected basket spend should never exceed total budget."""

        scored = score_products(
            [self.phone, self.headphones, self.book],
            preference_matches={
                self.phone.id: 0.9,
                self.headphones.id: 0.7,
                self.book.id: 0.5,
            },
            category_priorities={"electronics": 0.9, "audio": 0.6, "books": 0.3},
        )
        selected, total_score, total_spend = optimize_products_knapsack(
            scored,
            total_budget=Decimal("550.00"),
            budget_step=Decimal("1.00"),
        )

        self.assertGreater(len(selected), 0)
        self.assertGreater(total_score, 0)
        self.assertLessEqual(total_spend, Decimal("550.00"))

    def test_optimize_knapsack_respects_per_item_caps(self):
        """Global and item/category caps should prune non-compliant items."""

        scored = score_products([self.phone, self.headphones, self.book])
        selected, _, _ = optimize_products_knapsack(
            scored,
            total_budget=Decimal("1000.00"),
            global_per_item_budget=Decimal("200.00"),
            per_item_allocations={"books": 50},
            budget_step=Decimal("1.00"),
        )

        # Phone should be filtered out by global cap; other items can pass.
        selected_names = {item.product.name for item in selected}
        self.assertNotIn("Phone X", selected_names)
        self.assertIn("Headphones Pro", selected_names)

    def test_optimize_knapsack_rejects_non_positive_step(self):
        """A non-positive bucket size is invalid and should raise ValueError."""

        scored = score_products([self.phone])
        with self.assertRaises(ValueError):
            optimize_products_knapsack(scored, total_budget=100, budget_step=0)

    def test_optimize_knapsack_rejects_excessive_capacity(self):
        """Guardrail should raise for extreme bucket capacities."""

        scored = score_products([self.phone])
        with self.assertRaises(ValueError):
            optimize_products_knapsack(
                scored,
                total_budget=1000000,
                budget_step=1,
                max_capacity_buckets=1000,
            )
