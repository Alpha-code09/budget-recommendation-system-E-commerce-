"""Serializers for product APIs."""

from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    """Read serializer for product listing/search results."""

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "category",
            "price",
            "rating",
            "website",
            "tags",
            "created_at",
            "updated_at",
        ]
