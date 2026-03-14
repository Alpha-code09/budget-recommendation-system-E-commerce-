"""Template-driven web views for recommendation display."""

from __future__ import annotations

from decimal import Decimal

from django.contrib import messages
from django.shortcuts import redirect, render

from budgets.models import BudgetRequest
from budgets.views import (
    _build_category_priorities,
    _build_preference_match_map,
    _get_global_per_item_budget,
    _pick_budget_step,
    _persist_recommendations,
)
from products.models import Product
from recommendations.models import Recommendation
from recommendations.services import optimize_products_knapsack, score_products
from users.models import UserProfile


def recommendations_page(request):
    """Render recommendations for one budget request, auto-generating when missing."""

    if not request.user.is_authenticated:
        return redirect("login")

    budget_request_id = request.GET.get("budget_request_id")
    budget_request = _resolve_budget_request(request.user.id, budget_request_id)
    recommendations = []

    if budget_request:
        recommendations = list(
            Recommendation.objects.filter(budget_request=budget_request)
            .select_related("product")
            .order_by("rank", "-score")
        )
        if not recommendations:
            try:
                _generate_for_budget_request(request.user.id, budget_request)
                recommendations = list(
                    Recommendation.objects.filter(budget_request=budget_request)
                    .select_related("product")
                    .order_by("rank", "-score")
                )
            except ValueError as exc:
                messages.error(request, str(exc))

    for recommendation in recommendations:
        recommendation.is_gift_relevant = _is_gift_relevant(recommendation, budget_request)

    total_spent = sum((rec.product.price for rec in recommendations), Decimal("0.00"))
    budget_total = budget_request.total_budget if budget_request else Decimal("0.00")
    remaining_budget = budget_total - total_spent

    context = {
        "budget_total": f"{budget_total:.2f}",
        "total_spent": f"{total_spent:.2f}",
        "remaining_budget": f"{remaining_budget:.2f}",
        "gift_mode": bool(budget_request.gift_mode) if budget_request else False,
        "recommendations": recommendations,
    }
    return render(request, "recommendations/list.html", context)


def _resolve_budget_request(user_id: int, budget_request_id: str | None) -> BudgetRequest | None:
    """Resolve target budget request by query param, else latest for user."""

    queryset = BudgetRequest.objects.filter(user_id=user_id).order_by("-created_at")
    if budget_request_id:
        return queryset.filter(id=budget_request_id).first()
    return queryset.first()


def _generate_for_budget_request(user_id: int, budget_request: BudgetRequest) -> None:
    """Generate and persist recommendations for a given budget request."""

    profile, _ = UserProfile.objects.get_or_create(user_id=user_id)
    products = list(Product.objects.all())
    preference_matches = _build_preference_match_map(
        products=products,
        profile_preferences=profile.preferences or {},
        recipient_preferences=budget_request.recipient_preferences or {},
    )
    category_priorities = _build_category_priorities(
        profile_preferences=profile.preferences or {},
        recipient_preferences=budget_request.recipient_preferences or {},
    )
    scored_products = score_products(
        products,
        preference_matches=preference_matches,
        category_priorities=category_priorities,
        default_preference_match=Decimal("0"),
        default_category_priority=Decimal("0"),
    )
    selected, _, _ = optimize_products_knapsack(
        scored_products,
        total_budget=budget_request.total_budget,
        global_per_item_budget=_get_global_per_item_budget(
            budget_request.per_item_allocations or {}
        ),
        per_item_allocations=budget_request.per_item_allocations or {},
        budget_step=_pick_budget_step(budget_request.total_budget),
        max_capacity_buckets=20000,
    )
    _persist_recommendations(budget_request=budget_request, selected=selected)


def _is_gift_relevant(recommendation: Recommendation, budget_request: BudgetRequest | None) -> bool:
    """Mark recommendation as gift-relevant based on recipient preference overlap."""

    if not budget_request or not budget_request.gift_mode:
        return False

    prefs = budget_request.recipient_preferences or {}
    preferred_categories = {
        str(v).lower() for v in (prefs.get("preferred_categories") or [])
    }
    preferred_tags = {str(v).lower() for v in (prefs.get("preferred_tags") or [])}

    if recommendation.product.category.lower() in preferred_categories:
        return True

    tags = {str(tag).lower() for tag in (recommendation.product.tags or [])}
    return bool(tags & preferred_tags)

