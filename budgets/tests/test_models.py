"""Unit tests for budgets app models."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from budgets.models import BudgetRequest


class BudgetRequestModelTests(TestCase):
    """Verify basic BudgetRequest behavior."""

    def test_string_representation_contains_ids(self):
        """`__str__` should include both budget and user ids for traceability."""

        user = get_user_model().objects.create_user(username="bob", password="pass1234")
        request = BudgetRequest.objects.create(
            user=user, total_budget=Decimal("500.00")
        )
        value = str(request)
        self.assertIn(str(request.pk), value)
        self.assertIn(str(user.id), value)
