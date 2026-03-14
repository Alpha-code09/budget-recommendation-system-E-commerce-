"""API tests for budget creation and recommendation retrieval endpoints."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from budgets.models import BudgetRequest
from products.models import Product
from recommendations.models import Recommendation
from users.models import UserProfile


@override_settings(ROOT_URLCONF="api_urls")
class BudgetApiViewTests(APITestCase):
    """Covers authenticated budget request and recommendation flows."""

    def setUp(self):
        """Create users and seed base products for recommendation tests."""

        self.user = get_user_model().objects.create_user(
            username="dora", password="pass1234"
        )
        self.other_user = get_user_model().objects.create_user(
            username="other",
            password="pass1234",
        )
        self.client.force_authenticate(user=self.user)

        Product.objects.create(
            name="Laptop Lite",
            category="electronics",
            price=Decimal("700.00"),
            rating=Decimal("4.6"),
            tags=["work", "portable"],
        )
        Product.objects.create(
            name="Gaming Keyboard",
            category="electronics",
            price=Decimal("120.00"),
            rating=Decimal("4.5"),
            tags=["gaming", "rgb"],
        )
        Product.objects.create(
            name="Office Chair",
            category="furniture",
            price=Decimal("180.00"),
            rating=Decimal("4.2"),
            tags=["comfort", "work"],
        )

    def test_create_budget_request_for_authenticated_user(self):
        """POST should create a budget request owned by current user."""

        payload = {
            "total_budget": "1000.00",
            "per_item_allocations": {"global": 800},
            "gift_mode": False,
            "recipient_preferences": {},
        }
        response = self.client.post(reverse("budget-create"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = BudgetRequest.objects.get(pk=response.data["id"])
        self.assertEqual(created.user_id, self.user.id)

    def test_generate_then_get_recommendations_returns_ranked_items_and_summary(self):
        """POST generate should persist recs; GET should return stored recs."""

        UserProfile.objects.create(
            user=self.user,
            preferences={
                "preferred_categories": ["electronics"],
                "preferred_tags": ["gaming"],
                "category_priorities": {"electronics": 1.0, "furniture": 0.2},
            },
        )
        budget_request = BudgetRequest.objects.create(
            user=self.user,
            total_budget=Decimal("850.00"),
            per_item_allocations={"global": 800},
            gift_mode=False,
            recipient_preferences={},
        )

        generate_url = reverse(
            "budget-recommendations-generate",
            kwargs={"budget_request_id": budget_request.id},
        )
        generate_response = self.client.post(generate_url, {}, format="json")
        self.assertEqual(generate_response.status_code, status.HTTP_200_OK)

        url = reverse(
            "budget-recommendations", kwargs={"budget_request_id": budget_request.id}
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.data
        self.assertIn("summary", data)
        self.assertIn("recommendations", data)
        self.assertGreaterEqual(data["summary"]["selected_count"], 1)

        total_spend = Decimal(data["summary"]["total_spend"])
        self.assertLessEqual(total_spend, budget_request.total_budget)
        self.assertEqual(
            Recommendation.objects.filter(budget_request=budget_request).count(),
            data["summary"]["selected_count"],
        )

    def test_recommendation_endpoint_hides_other_users_budget_requests(self):
        """A user should not retrieve recommendations for someone else's request."""

        other_budget = BudgetRequest.objects.create(
            user=self.other_user,
            total_budget=Decimal("300.00"),
        )
        url = reverse(
            "budget-recommendations", kwargs={"budget_request_id": other_budget.id}
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_recommendations_is_read_only_when_not_generated(self):
        """GET endpoint should return empty list instead of generating side effects."""

        budget_request = BudgetRequest.objects.create(
            user=self.user,
            total_budget=Decimal("300.00"),
        )
        url = reverse(
            "budget-recommendations", kwargs={"budget_request_id": budget_request.id}
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["selected_count"], 0)
        self.assertEqual(
            Recommendation.objects.filter(budget_request=budget_request).count(), 0
        )
