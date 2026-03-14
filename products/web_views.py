"""Template-driven web views for product import and browsing."""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import redirect, render

from products.models import Product
from products.scrapers.orchestrator import SCRAPER_REGISTRY
from products.seed import seed_products_from_query


def import_products_page(request):
    """Render a product import form and run the scraper pipeline from the UI."""

    if not request.user.is_authenticated:
        return redirect("login")

    imported_products = []
    initial_query = "wireless earbuds"
    initial_limit = 10
    initial_sites = list(SCRAPER_REGISTRY.keys())
    use_dummy_fallback = True

    if request.method == "POST":
        initial_query = request.POST.get("query", initial_query).strip() or initial_query
        try:
            initial_limit = max(1, min(int(request.POST.get("limit_per_site", initial_limit)), 25))
        except ValueError:
            initial_limit = 10

        initial_sites = request.POST.getlist("sites") or list(SCRAPER_REGISTRY.keys())
        use_dummy_fallback = request.POST.get("use_dummy_fallback") == "on"

        imported_products = seed_products_from_query(
            query=initial_query,
            sites=initial_sites,
            limit_per_site=initial_limit,
            use_dummy_fallback=use_dummy_fallback,
        )
        messages.success(
            request,
            f"Imported or refreshed {len(imported_products)} products for '{initial_query}'.",
        )

    context = {
        "available_sites": list(SCRAPER_REGISTRY.keys()),
        "imported_products": imported_products,
        "recent_products": Product.objects.all()[:12],
        "query_value": initial_query,
        "limit_value": initial_limit,
        "selected_sites": initial_sites,
        "use_dummy_fallback": use_dummy_fallback,
    }
    return render(request, "products/import.html", context)

