"""Views for profile management endpoints."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import UserProfile
from .serializers import UserProfileSerializer


class UserProfileView(APIView):
    """Manage the authenticated user's profile.

    Endpoints:
    - GET /api/profile/
      Returns the current user's profile (creates one if missing).
    - PATCH /api/profile/
      Partially updates `preferences` and/or `history`.
    - PUT /api/profile/
      Replaces editable profile fields.
    """

    permission_classes = [IsAuthenticated]

    def get_object(self, request) -> UserProfile:
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return profile

    def get(self, request):
        profile = self.get_object(request)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)

    def patch(self, request):
        profile = self.get_object(request)
        serializer = UserProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def put(self, request):
        profile = self.get_object(request)
        serializer = UserProfileSerializer(profile, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
