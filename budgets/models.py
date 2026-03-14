"""Models for the budgets app."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

class BudgetRequest(models.Model):
    """Represents a budget planning request submitted by a user.

    Design notes:
    - `total_budget` is the hard cap used by recommendation scoring.
    - `per_item_allocations` stores category/item-level allocations in JSON,
      enabling variable shopping lists without rigid schema.
    - `gift_mode` and `recipient_preferences` support gift-specific filtering.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budget_requests",
        help_text="Owner of this budget request.",
    )
    total_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Total budget cap for this request.",
    )
    per_item_allocations = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Optional per-item or per-category allocations, e.g. "
            "{'laptop': 700, 'accessories': 100}."
        ),
    )
    gift_mode = models.BooleanField(
        default=False,
        help_text="Whether this request is for gift recommendations.",
    )
    recipient_preferences = models.JSONField(
        default=dict,
        blank=True,
        help_text="Recipient constraints/preferences (age, interests, exclusions, etc.).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "created_at"], name="budget_user_created_idx"),
            models.Index(
                fields=["gift_mode", "created_at"], name="budget_gift_created_idx"
            ),
            models.Index(fields=["total_budget"], name="budget_total_idx"),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"BudgetRequest<{self.pk}> by User<{self.user_id}>"
