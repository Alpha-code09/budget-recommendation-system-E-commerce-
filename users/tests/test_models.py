"""Unit tests for users app models."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from users.models import UserProfile


class UserProfileModelTests(TestCase):
    """Validate basic model behavior for ``UserProfile``."""

    def test_profile_string_representation_contains_user_id(self):
        """`__str__` should expose user id for easy debugging in admin/shell."""

        user = get_user_model().objects.create_user(
            username="alice", password="pass1234"
        )
        profile = UserProfile.objects.create(user=user, preferences={"theme": "light"})
        self.assertIn(str(user.id), str(profile))
