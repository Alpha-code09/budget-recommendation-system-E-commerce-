"""Project-level API URL includes.

Hook this file from your Django project's root `urls.py`, for example:
    path("api/", include("api_urls"))
"""

from django.urls import include, path

urlpatterns = [
    path("", include("users.urls")),
    path("", include("products.urls")),
    path("", include("budgets.urls")),
]
