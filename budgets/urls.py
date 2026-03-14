"""URL routing for budget and recommendation APIs."""

from django.urls import path

from .views import (
    BudgetRecommendationGenerateView,
    BudgetRecommendationView,
    BudgetRequestCreateView,
)

urlpatterns = [
    path("budget-requests/", BudgetRequestCreateView.as_view(), name="budget-create"),
    path(
        "budget-requests/<int:budget_request_id>/recommendations/",
        BudgetRecommendationView.as_view(),
        name="budget-recommendations",
    ),
    path(
        "budget-requests/<int:budget_request_id>/recommendations/generate/",
        BudgetRecommendationGenerateView.as_view(),
        name="budget-recommendations-generate",
    ),
]
