"""Serializers for budget request APIs."""

from rest_framework import serializers

from .models import BudgetRequest


class BudgetRequestCreateSerializer(serializers.ModelSerializer):
    """Input serializer for creating budget requests."""

    class Meta:
        model = BudgetRequest
        fields = [
            "id",
            "total_budget",
            "per_item_allocations",
            "gift_mode",
            "recipient_preferences",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class BudgetRequestSerializer(serializers.ModelSerializer):
    """Read serializer for budget request details."""

    class Meta:
        model = BudgetRequest
        fields = [
            "id",
            "user",
            "total_budget",
            "per_item_allocations",
            "gift_mode",
            "recipient_preferences",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]
