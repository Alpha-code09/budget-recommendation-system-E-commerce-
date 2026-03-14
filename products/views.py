"""Views for product browsing endpoints."""

from decimal import Decimal, InvalidOperation

from django.db.models import Q, QuerySet
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Product
from .serializers import ProductSerializer


class ProductListView(generics.ListAPIView):
    """List products with lightweight searching and filtering.

    Endpoint:
    - GET /api/products/

    Supported query params:
    - q: text search over product name/category
    - category: exact case-insensitive category filter
    - min_price, max_price: decimal price bounds
    - min_rating: decimal threshold
    - ordering: one of `price`, `-price`, `rating`, `-rating`, `name`, `-name`
    """

    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self) -> QuerySet[Product]:
        queryset = Product.objects.all()
        params = self.request.query_params

        query_text = params.get("q")
        if query_text:
            queryset = queryset.filter(
                Q(name__icontains=query_text) | Q(category__icontains=query_text)
            )

        category = params.get("category")
        if category:
            queryset = queryset.filter(category__iexact=category)

        min_price = self._parse_decimal(params.get("min_price"))
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)

        max_price = self._parse_decimal(params.get("max_price"))
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)

        min_rating = self._parse_decimal(params.get("min_rating"))
        if min_rating is not None:
            queryset = queryset.filter(rating__gte=min_rating)

        ordering = params.get("ordering")
        allowed_ordering = {"price", "-price", "rating", "-rating", "name", "-name"}
        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)
        return queryset

    @staticmethod
    def _parse_decimal(value: str | None) -> Decimal | None:
        if value in (None, ""):
            return None
        try:
            return Decimal(value)
        except (InvalidOperation, ValueError):
            return None
