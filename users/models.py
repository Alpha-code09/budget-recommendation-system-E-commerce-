"""Models for the users app.

This app extends Django's auth user with profile-level data that changes
frequently (preferences and interaction history) without modifying the core
authentication model.
"""

from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Application-level profile data linked 1:1 with an auth user.

    Design notes:
    - `preferences` stores flexible, evolving user preference data (e.g. price
      sensitivity, preferred categories, favorite brands).
    - `history` stores structured interaction snapshots (e.g. recent searches,
      clicks, purchased products) used by recommendation logic.
    - Both are JSONField so schema can evolve without frequent migrations.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        help_text="The auth user this profile belongs to.",
    )
    preferences = models.JSONField(
        default=dict,
        blank=True,
        help_text="Flexible preference map used by budgeting and recommendations.",
    )
    history = models.JSONField(
        default=list,
        blank=True,
        help_text="Chronological interaction records for personalization.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["updated_at"], name="userprof_updated_idx"),
        ]
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self) -> str:
        return f"Profile<{self.user_id}>"
