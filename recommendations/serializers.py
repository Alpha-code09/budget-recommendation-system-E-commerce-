"""Serializers for recommendation API responses."""

from rest_framework import serializers

from products.serializers import ProductSerializer

from .models import Recommendation


class RecommendationSerializer(serializers.ModelSerializer):
    """Expose ranked recommendation details with nested product data."""

    product = ProductSerializer(read_only=True)

    class Meta:
        model = Recommendation
        fields = [
            "id",
            "product",
            "score",
            "rank",
            "explanation",
            "created_at",
            "updated_at",
        ]
