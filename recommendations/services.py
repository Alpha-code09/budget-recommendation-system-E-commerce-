"""Recommendation scoring and budget optimization helpers.

This module provides two core capabilities:
1) Product-level scoring using the weighted formula requested by the user.
2) A knapsack-style optimizer that maximizes total score under budget limits.

The optimizer intentionally uses a small approximation by discretizing price into
"budget buckets". This keeps runtime practical on larger product lists while
still producing strong selections in most real-world cases.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Iterable

from products.models import Product


@dataclass(frozen=True)
class ScoredProduct:
    """Container holding a product and its computed score."""

    product: Product
    score: float
    preference_match: float
    category_priority: float


def _as_decimal(value: Decimal | float | int | str) -> Decimal:
    """Safely convert numeric-like input to ``Decimal`` for money arithmetic."""

    return Decimal(str(value))


def score_product(
    *,
    rating: Decimal | float | int,
    preference_match: Decimal | float | int,
    category_priority: Decimal | float | int,
) -> float:
    """Compute a single product score using the required weighted formula.

    Formula:
        score = 0.5 * rating + 0.3 * preference_match + 0.2 * category_priority

    Notes:
    - The function intentionally applies the formula exactly as specified.
    - No extra normalization is applied here; callers should pass values in the
      scale they want reflected in the final score.
    """

    rating_f = float(rating)
    preference_f = float(preference_match)
    category_f = float(category_priority)
    return (0.5 * rating_f) + (0.3 * preference_f) + (0.2 * category_f)


def score_products(
    products: Iterable[Product],
    *,
    preference_matches: dict[int, float] | None = None,
    category_priorities: dict[str, float] | None = None,
    default_preference_match: float = 0.0,
    default_category_priority: float = 0.0,
) -> list[ScoredProduct]:
    """Score each product and return ``ScoredProduct`` entries.

    Args:
        products: Django Product objects (or any iterable of Product).
        preference_matches: Optional per-product match map keyed by product id.
        category_priorities: Optional per-category priority map keyed by category.
        default_preference_match: Fallback when a product id is missing.
        default_category_priority: Fallback when a category is missing.

    Returns:
        List of scored products in the same iteration order as input.
    """

    preference_matches = preference_matches or {}
    category_priorities = category_priorities or {}

    scored: list[ScoredProduct] = []
    for product in products:
        preference_match = preference_matches.get(product.id, default_preference_match)
        category_priority = category_priorities.get(
            product.category,
            default_category_priority,
        )
        score = score_product(
            rating=product.rating,
            preference_match=preference_match,
            category_priority=category_priority,
        )
        scored.append(
            ScoredProduct(
                product=product,
                score=score,
                preference_match=float(preference_match),
                category_priority=float(category_priority),
            )
        )
    return scored


def _resolve_item_cap(
    scored_product: ScoredProduct,
    *,
    global_per_item_budget: Decimal | None,
    per_item_allocations: dict[str, Any] | None,
) -> Decimal | None:
    """Resolve the strictest per-item cap for a product.

    Resolution order for allocation keys:
    1) product id as string (e.g. "42")
    2) product name
    3) category
    """

    cap_candidates: list[Decimal] = []
    if global_per_item_budget is not None:
        cap_candidates.append(global_per_item_budget)

    allocations = per_item_allocations or {}
    product = scored_product.product
    for key in (str(product.id), product.name, product.category):
        raw_cap = allocations.get(key)
        if raw_cap is not None:
            cap_candidates.append(_as_decimal(raw_cap))

    if not cap_candidates:
        return None
    return min(cap_candidates)


def optimize_products_knapsack(
    scored_products: Iterable[ScoredProduct],
    *,
    total_budget: Decimal | float | int,
    global_per_item_budget: Decimal | float | int | None = None,
    per_item_allocations: dict[str, Any] | None = None,
    budget_step: Decimal | float | int = Decimal("1.00"),
    max_capacity_buckets: int = 20000,
) -> tuple[list[ScoredProduct], float, Decimal]:
    """Pick products maximizing total score while respecting budgets.

    Constraints handled:
    - Total basket spend must be <= ``total_budget``.
    - Each selected item's price must be <= its resolved per-item cap.

    Approximation used:
    - Prices are converted into integer "budget buckets" using ``budget_step``.
      Example: with ``budget_step=1.00``, prices are rounded to dollar buckets.
    - This reduces DP state space significantly at the cost of slight precision
      loss around bucket boundaries.

    Returns:
        (selected_products, total_score, total_spend)
    """

    total_budget_dec = _as_decimal(total_budget)
    per_item_cap_dec = (
        _as_decimal(global_per_item_budget)
        if global_per_item_budget is not None
        else None
    )
    step_dec = _as_decimal(budget_step)
    if step_dec <= 0:
        raise ValueError("budget_step must be > 0")

    # First pass: remove items that violate per-item caps or total budget alone.
    # This pruning reduces the DP workload and keeps the feasible set clean.
    candidates: list[ScoredProduct] = []
    for scored_product in scored_products:
        price = _as_decimal(scored_product.product.price)
        cap = _resolve_item_cap(
            scored_product,
            global_per_item_budget=per_item_cap_dec,
            per_item_allocations=per_item_allocations,
        )
        if cap is not None and price > cap:
            continue
        if price > total_budget_dec:
            continue
        candidates.append(scored_product)

    if not candidates:
        return [], 0.0, Decimal("0.00")

    # Bucket capacity: integer size of the DP table.
    # Using floor means we never exceed the stated total budget.
    capacity = int(total_budget_dec / step_dec)
    if capacity <= 0:
        return [], 0.0, Decimal("0.00")
    if capacity > max_capacity_buckets:
        raise ValueError(
            "budget/search space too large for exact DP at current step; "
            "increase budget_step or reduce budget"
        )

    # dp_score[c] stores the best score achievable at bucket capacity c.
    dp_score = [0.0] * (capacity + 1)
    # dp_items[c] stores selected candidate indices for dp_score[c].
    # Using explicit paths avoids fragile backtracking pointers with 1D DP updates.
    dp_items: list[tuple[int, ...]] = [tuple() for _ in range(capacity + 1)]

    # 0/1 knapsack DP (each product at most once):
    # iterate capacities in reverse so each item is used once per transition layer.
    for idx, scored_product in enumerate(candidates):
        price = _as_decimal(scored_product.product.price)
        weight = int(price / step_dec)
        # Ensure non-zero positive weights for valid-priced items; this prevents
        # a zero-weight positive-score item from being selected infinitely.
        if weight <= 0:
            weight = 1

        value = scored_product.score
        for c in range(capacity, weight - 1, -1):
            candidate_value = dp_score[c - weight] + value
            if candidate_value > dp_score[c]:
                dp_score[c] = candidate_value
                dp_items[c] = dp_items[c - weight] + (idx,)

    # Recover chosen products from the best-capacity path.
    best_capacity = max(range(capacity + 1), key=lambda c: dp_score[c])
    selected = [candidates[i] for i in dp_items[best_capacity]]

    # Final exact-money validation:
    # if approximation picked a set that slightly exceeds total budget due to
    # bucketing artifacts, drop lowest score/price-efficiency items until valid.
    total_spend = sum(
        (_as_decimal(item.product.price) for item in selected), Decimal("0")
    )
    if total_spend > total_budget_dec:
        selected.sort(
            key=lambda item: (
                item.score / float(_as_decimal(item.product.price))
                if _as_decimal(item.product.price) > 0
                else item.score
            )
        )
        while selected and total_spend > total_budget_dec:
            removed = selected.pop(0)
            total_spend -= _as_decimal(removed.product.price)

    total_score = sum(item.score for item in selected)
    total_spend = sum(
        (_as_decimal(item.product.price) for item in selected), Decimal("0")
    )
    return selected, total_score, total_spend
