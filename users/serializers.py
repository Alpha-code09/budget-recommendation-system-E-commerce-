"""Serializers for user profile endpoints."""

from rest_framework import serializers

from .models import UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    """Expose profile data used by recommendation and budgeting flows."""

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "preferences",
            "history",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]
