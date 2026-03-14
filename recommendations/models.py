"""Models for the recommendations app."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Recommendation(models.Model):
    """A scored product recommendation for a specific budget request.

    This table is the join between `BudgetRequest` and `Product` with
    recommendation metadata and timestamps for ranking, auditing, and refresh.
    """

    budget_request = models.ForeignKey(
        "budgets.BudgetRequest",
        on_delete=models.CASCADE,
        related_name="recommendations",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.CASCADE,
        related_name="recommendations",
    )
    score = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        help_text="Normalized ranking score in range [0, 1].",
    )
    rank = models.PositiveIntegerField(
        default=1,
        help_text="Display order among recommendations for a given budget request.",
    )
    explanation = models.TextField(
        blank=True,
        help_text="Optional human-readable reason for the recommendation.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["budget_request", "product"],
                name="uniq_budget_product_reco",
            ),
        ]
        indexes = [
            models.Index(
                fields=["budget_request", "score"], name="reco_budget_score_idx"
            ),
            models.Index(
                fields=["budget_request", "rank"], name="reco_budget_rank_idx"
            ),
            models.Index(
                fields=["product", "created_at"], name="reco_product_created_idx"
            ),
        ]
        ordering = ["budget_request_id", "rank", "-score"]

    def __str__(self) -> str:
        return (
            f"Recommendation<budget={self.budget_request_id}, "
            f"product={self.product_id}, score={self.score}>"
        )
