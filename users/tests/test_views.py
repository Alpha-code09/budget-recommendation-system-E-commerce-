"""API tests for user profile endpoints."""

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase

from users.models import UserProfile


@override_settings(ROOT_URLCONF="api_urls")
class UserProfileViewTests(APITestCase):
    """Covers GET/PATCH flows for profile management endpoint."""

    def setUp(self):
        """Create one authenticated user for API requests."""

        self.user = get_user_model().objects.create_user(
            username="api_user",
            password="pass1234",
        )
        self.client.force_authenticate(user=self.user)

    def test_get_profile_creates_missing_profile(self):
        """GET should auto-create and return profile when absent."""

        self.assertEqual(UserProfile.objects.count(), 0)
        response = self.client.get(reverse("profile-detail"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(UserProfile.objects.count(), 1)
        self.assertEqual(response.data["user"], self.user.id)

    def test_patch_profile_updates_preferences_and_history(self):
        """PATCH should allow partial update of JSON fields."""

        UserProfile.objects.create(user=self.user)
        payload = {
            "preferences": {"preferred_categories": ["electronics"]},
            "history": [{"action": "view", "product_id": 1}],
        }
        response = self.client.patch(reverse("profile-detail"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.preferences["preferred_categories"], ["electronics"])
        self.assertEqual(profile.history[0]["action"], "view")
