"""Template-driven web views for user auth/profile pages."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic.edit import FormView

from budgets.models import BudgetRequest
from products.models import Product
from recommendations.models import Recommendation

from .models import UserProfile


class AppLoginView(LoginView):
    """Use custom Bootstrap login template."""

    template_name = "auth/login.html"
    redirect_authenticated_user = True


class RegisterView(FormView):
    """Simple registration page backed by Django's UserCreationForm."""

    template_name = "auth/register.html"
    form_class = UserCreationForm
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Account created. Please login.")
        return super().form_valid(form)


def profile_page(request):
    """Display and update profile preferences with user-friendly form fields."""

    if not request.user.is_authenticated:
        return redirect("login")

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        preferred_categories = _split_csv(request.POST.get("preferred_categories"))
        preferred_tags = _split_csv(request.POST.get("preferred_tags"))
        recent_searches = _split_lines(request.POST.get("recent_searches"))
        category_priorities = _build_priority_map(
            request.POST.getlist("priority_category"),
            request.POST.getlist("priority_score"),
        )

        preferences = {
            "preferred_categories": preferred_categories,
            "preferred_tags": preferred_tags,
            "category_priorities": category_priorities,
            "price_sensitivity": request.POST.get("price_sensitivity", "balanced"),
            "shopping_style": request.POST.get("shopping_style", "balanced"),
        }
        history = [{"action": "search", "query": query} for query in recent_searches]

        profile.preferences = preferences
        profile.history = history
        profile.save(update_fields=["preferences", "history", "updated_at"])
        messages.success(request, "Profile saved successfully.")

    preferences = profile.preferences or {}
    history = profile.history or []
    priority_rows = list((preferences.get("category_priorities") or {}).items())
    if not priority_rows:
        priority_rows = [("", ""), ("", "")]
    context = {
        "preferred_categories_value": ", ".join(preferences.get("preferred_categories") or []),
        "preferred_tags_value": ", ".join(preferences.get("preferred_tags") or []),
        "recent_searches_value": "\n".join(
            item.get("query", "")
            for item in history
            if isinstance(item, dict) and item.get("action") == "search"
        ),
        "price_sensitivity": preferences.get("price_sensitivity", "balanced"),
        "shopping_style": preferences.get("shopping_style", "balanced"),
        "priority_rows": priority_rows,
    }
    return render(request, "users/profile.html", context)


def dashboard_page(request):
    """Render the main dashboard with stats, recent activity, and quick links."""

    if not request.user.is_authenticated:
        return redirect("login")

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    budget_requests = BudgetRequest.objects.filter(user=request.user).order_by("-created_at")
    latest_budget_request = budget_requests.first()
    latest_recommendations = []
    if latest_budget_request:
        latest_recommendations = list(
            Recommendation.objects.filter(budget_request=latest_budget_request)
            .select_related("product")
            .order_by("rank", "-score")[:6]
        )

    preferences = profile.preferences or {}
    context = {
        "stats": {
            "products": Product.objects.count(),
            "budget_requests": budget_requests.count(),
            "recommendations": Recommendation.objects.filter(
                budget_request__user=request.user
            ).count(),
            "gift_requests": budget_requests.filter(gift_mode=True).count(),
        },
        "preferred_categories": preferences.get("preferred_categories") or [],
        "preferred_tags": preferences.get("preferred_tags") or [],
        "recent_budget_requests": budget_requests[:5],
        "latest_recommendations": latest_recommendations,
        "recent_products": Product.objects.all()[:8],
        "latest_budget_request": latest_budget_request,
    }
    return render(request, "users/dashboard.html", context)


def _split_csv(raw_value: str | None) -> list[str]:
    """Split comma-separated input into clean values."""

    return [item.strip() for item in (raw_value or "").split(",") if item.strip()]


def _split_lines(raw_value: str | None) -> list[str]:
    """Split newline-separated input into clean values."""

    return [item.strip() for item in (raw_value or "").splitlines() if item.strip()]


def _build_priority_map(categories: list[str], scores: list[str]) -> dict[str, float]:
    """Build category priority mapping from repeatable form rows."""

    priority_map: dict[str, float] = {}
    for category, score in zip(categories, scores):
        clean_category = category.strip()
        if not clean_category:
            continue
        try:
            priority_map[clean_category] = float(score)
        except (TypeError, ValueError):
            continue
    return priority_map
