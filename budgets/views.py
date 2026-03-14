"""Views for budget request creation and recommendation retrieval."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import Product
from recommendations.models import Recommendation
from recommendations.serializers import RecommendationSerializer
from recommendations.services import optimize_products_knapsack, score_products
from users.models import UserProfile

from .models import BudgetRequest
from .serializers import BudgetRequestCreateSerializer, BudgetRequestSerializer


class BudgetRequestCreateView(generics.CreateAPIView):
    """Create a new budget request for the authenticated user.

    Endpoint:
    - POST /api/budget-requests/
    """

    serializer_class = BudgetRequestCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BudgetRecommendationView(APIView):
    """Return stored recommendations for one budget request.

    Endpoint:
    - GET /api/budget-requests/<budget_request_id>/recommendations/
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, budget_request_id: int):
        budget_request = get_object_or_404(
            BudgetRequest.objects.select_related("user"),
            pk=budget_request_id,
            user=request.user,
        )
        recommendations = list(
            Recommendation.objects.filter(budget_request=budget_request)
            .select_related("product")
            .order_by("rank", "-score")
        )
        payload = _build_recommendation_payload(
            budget_request=budget_request,
            recommendations=recommendations,
        )
        return Response(payload, status=status.HTTP_200_OK)


class BudgetRecommendationGenerateView(APIView):
    """Generate recommendations and persist them.

    Endpoint:
    - POST /api/budget-requests/<budget_request_id>/recommendations/generate/

    Behavior:
    - Reads user's profile preferences.
    - Scores candidate products via weighted formula.
    - Optimizes selected basket under total/per-item budget caps.
    - Persists ranked rows in Recommendation table.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, budget_request_id: int):
        budget_request = get_object_or_404(
            BudgetRequest.objects.select_related("user"),
            pk=budget_request_id,
            user=request.user,
        )

        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        all_products = list(Product.objects.all())

        preference_matches = _build_preference_match_map(
            products=all_products,
            profile_preferences=profile.preferences or {},
            recipient_preferences=budget_request.recipient_preferences or {},
        )
        category_priorities = _build_category_priorities(
            profile_preferences=profile.preferences or {},
            recipient_preferences=budget_request.recipient_preferences or {},
        )

        scored_products = score_products(
            all_products,
            preference_matches=preference_matches,
            category_priorities=category_priorities,
            default_preference_match=Decimal("0"),
            default_category_priority=Decimal("0"),
        )

        global_per_item_budget = _get_global_per_item_budget(
            budget_request.per_item_allocations or {}
        )
        budget_step = _pick_budget_step(budget_request.total_budget)
        try:
            selected, _, _ = optimize_products_knapsack(
                scored_products,
                total_budget=budget_request.total_budget,
                global_per_item_budget=global_per_item_budget,
                per_item_allocations=budget_request.per_item_allocations or {},
                budget_step=budget_step,
                max_capacity_buckets=20000,
            )
        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        recommendations = _persist_recommendations(
            budget_request=budget_request,
            selected=selected,
        )
        payload = _build_recommendation_payload(
            budget_request=budget_request,
            recommendations=recommendations,
        )
        return Response(payload, status=status.HTTP_200_OK)


def _build_preference_match_map(
    *,
    products: list[Product],
    profile_preferences: dict,
    recipient_preferences: dict,
) -> dict[int, float]:
    """Build per-product match in [0, 1] using profile + recipient preferences."""

    preferred_categories = set(
        str(v).lower()
        for v in (
            profile_preferences.get("preferred_categories")
            or recipient_preferences.get("preferred_categories")
            or []
        )
    )
    preferred_tags = set(
        str(v).lower()
        for v in (
            profile_preferences.get("preferred_tags")
            or recipient_preferences.get("preferred_tags")
            or []
        )
    )

    match_map: dict[int, float] = {}
    for product in products:
        score = 0.0
        if product.category.lower() in preferred_categories:
            score += 0.6

        product_tags = set(str(tag).lower() for tag in (product.tags or []))
        if preferred_tags and product_tags:
            overlap_ratio = len(product_tags & preferred_tags) / len(preferred_tags)
            score += 0.4 * overlap_ratio

        # Clip to [0, 1] so preference signal remains bounded.
        match_map[product.id] = max(0.0, min(1.0, score))
    return match_map


def _build_category_priorities(
    *,
    profile_preferences: dict,
    recipient_preferences: dict,
) -> dict[str, float]:
    """Merge category priorities from profile and recipient preference maps.

    Recipient values override profile values for gift flows.
    """

    profile_map = profile_preferences.get("category_priorities") or {}
    recipient_map = recipient_preferences.get("category_priorities") or {}

    merged = {}
    for key, value in {**profile_map, **recipient_map}.items():
        try:
            merged[str(key)] = float(value)
        except (TypeError, ValueError):
            continue
    return merged


def _get_global_per_item_budget(per_item_allocations: dict) -> Decimal | None:
    """Optional global per-item cap from allocation map.

    Supported keys: `global`, `_global`, `__global__`, `per_item_budget`.
    """

    for key in ("global", "_global", "__global__", "per_item_budget"):
        if key in per_item_allocations:
            try:
                return Decimal(str(per_item_allocations[key]))
            except Exception:
                return None
    return None


def _pick_budget_step(total_budget: Decimal) -> Decimal:
    """Select a coarser budget step for large budgets to cap DP complexity."""

    if total_budget <= Decimal("5000"):
        return Decimal("1.00")
    if total_budget <= Decimal("50000"):
        return Decimal("5.00")
    if total_budget <= Decimal("500000"):
        return Decimal("25.00")
    return Decimal("100.00")


def _build_recommendation_payload(
    *,
    budget_request: BudgetRequest,
    recommendations: list[Recommendation],
) -> dict:
    """Build a consistent API payload for recommendation responses."""

    serializer = RecommendationSerializer(recommendations, many=True)
    total_score = round(sum(float(r.score) for r in recommendations), 4)
    total_spend = sum((r.product.price for r in recommendations), Decimal("0.00"))
    return {
        "budget_request": BudgetRequestSerializer(budget_request).data,
        "summary": {
            "selected_count": len(recommendations),
            "total_score": total_score,
            "total_spend": str(total_spend),
            "total_budget": str(budget_request.total_budget),
        },
        "recommendations": serializer.data,
    }


@transaction.atomic
def _persist_recommendations(
    *,
    budget_request: BudgetRequest,
    selected,
) -> list[Recommendation]:
    """Replace stored recommendations for the given request.

    Recommendation model expects score in [0, 1], so we normalize selected item
    scores relative to the best selected score.
    """

    Recommendation.objects.filter(budget_request=budget_request).delete()
    if not selected:
        return []

    max_score = max(item.score for item in selected) or 1.0
    created: list[Recommendation] = []
    rank = 1

    for item in sorted(selected, key=lambda s: s.score, reverse=True):
        normalized_score = Decimal(str(item.score / max_score)).quantize(
            Decimal("0.0001")
        )
        recommendation = Recommendation.objects.create(
            budget_request=budget_request,
            product=item.product,
            score=normalized_score,
            rank=rank,
            explanation=(
                f"rating={item.product.rating}, "
                f"preference_match={item.preference_match:.3f}, "
                f"category_priority={item.category_priority:.3f}"
            ),
        )
        created.append(recommendation)
        rank += 1

    return created
