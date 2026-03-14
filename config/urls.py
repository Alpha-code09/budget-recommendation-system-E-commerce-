"""Root URL configuration for web pages and APIs."""

from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path

from budgets.web_views import budget_request_page
from products.web_views import import_products_page
from recommendations.web_views import recommendations_page
from users.web_views import AppLoginView, RegisterView, dashboard_page, profile_page

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", dashboard_page, name="dashboard"),
    path("dashboard/", dashboard_page, name="dashboard-page"),
    path("login/", AppLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # Registration + template-driven pages.
    path("register/", RegisterView.as_view(), name="register"),
    path("profile/", profile_page, name="profile-page"),
    path("budget/", budget_request_page, name="budget-page"),
    path("import-products/", import_products_page, name="import-products-page"),
    path("recommendations/", recommendations_page, name="recommendations-page"),
    # API endpoints.
    path("api/", include("api_urls")),
]
