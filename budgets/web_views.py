"""Template-driven web views for budget request forms."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.shortcuts import redirect, render

from .models import BudgetRequest


def budget_request_page(request):
    """Render budget form and persist submitted budget requests."""

    if not request.user.is_authenticated:
        return redirect("login")

    if request.method == "POST":
        total_budget_raw = request.POST.get("total_budget", "0")
        item_category_list = request.POST.get("item_category_list", "").strip()
        gift_mode = request.POST.get("gift_mode") == "true"

        try:
            total_budget = Decimal(total_budget_raw)
            per_item_allocations = _build_allocations(
                global_per_item_budget=request.POST.get("global_per_item_budget"),
                categories=request.POST.getlist("allocation_name"),
                amounts=request.POST.getlist("allocation_amount"),
            )
            recipient_preferences = {
                "preferred_categories": _split_csv(
                    request.POST.get("recipient_preferred_categories")
                ),
                "preferred_tags": _split_csv(request.POST.get("recipient_preferred_tags")),
                "occasion": request.POST.get("occasion", "").strip(),
                "recipient_style": request.POST.get("recipient_style", "").strip(),
            }
            if item_category_list:
                parsed_items = [v.strip() for v in item_category_list.split(",") if v.strip()]
                recipient_preferences["item_category_list"] = parsed_items
            budget_request = BudgetRequest.objects.create(
                user=request.user,
                total_budget=total_budget,
                per_item_allocations=per_item_allocations,
                gift_mode=gift_mode,
                recipient_preferences=recipient_preferences,
            )
            messages.success(request, "Budget request saved.")
            return redirect(f"/recommendations/?budget_request_id={budget_request.id}")
        except InvalidOperation:
            messages.error(request, "Please provide valid numeric budget values.")

    context = {
        "allocation_rows": [("", ""), ("", ""), ("", "")],
    }
    return render(request, "budgets/request_form.html", context)


def _split_csv(raw_value: str | None) -> list[str]:
    """Split comma-separated text into clean values."""

    return [item.strip() for item in (raw_value or "").split(",") if item.strip()]


def _build_allocations(
    *,
    global_per_item_budget: str | None,
    categories: list[str],
    amounts: list[str],
) -> dict[str, float]:
    """Build per-item and category allocation map from UI form rows."""

    allocations: dict[str, float] = {}
    if global_per_item_budget and global_per_item_budget.strip():
        allocations["global"] = float(global_per_item_budget)

    for category, amount in zip(categories, amounts):
        clean_category = category.strip()
        clean_amount = amount.strip()
        if not clean_category or not clean_amount:
            continue
        allocations[clean_category] = float(clean_amount)
    return allocations
