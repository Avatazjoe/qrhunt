"""apps/users/views.py"""
import logging
from django.utils import timezone
from rest_framework import status, generics
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User, UserProfile
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    UserUpdateSerializer,
    UpdateOneSignalPlayerIdSerializer,
    UpdateLocationSerializer,
    CustomTokenObtainPairSerializer,
)

logger = logging.getLogger(__name__)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"message": "Registration successful. Please verify your email.", "user_id": str(user.id)},
            status=status.HTTP_201_CREATED,
        )


class UserViewSet(GenericViewSet):
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

    @action(detail=False, methods=["get"])
    def me(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=["patch"])
    def update_profile(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)

    @action(detail=False, methods=["post"], url_path="onesignal")
    def update_onesignal(self, request):
        serializer = UpdateOneSignalPlayerIdSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request.user.onesignal_player_id = serializer.validated_data["player_id"]
        request.user.save(update_fields=["onesignal_player_id"])
        return Response({"message": "Push notification ID registered."})

    @action(detail=False, methods=["post"], url_path="location")
    def update_location(self, request):
        """
        Store user's last known location in their profile.
        Used by the proximity notification system.
        NOT stored long-term — only last known position.
        """
        serializer = UpdateLocationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.last_lat = serializer.validated_data["latitude"]
        profile.last_lng = serializer.validated_data["longitude"]
        profile.last_location_at = timezone.now()
        profile.save(update_fields=["last_lat", "last_lng", "last_location_at"])

        return Response({"message": "Location updated."}, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="leaderboard")
    def leaderboard(self, request):
        """Top 20 users by XP."""
        top_profiles = (
            UserProfile.objects.select_related("user")
            .order_by("-xp")[:20]
        )
        data = [
            {
                "rank": i + 1,
                "username": p.user.username,
                "xp": p.xp,
                "faction": p.user.faction,
                "anchors_discovered": p.anchors_discovered,
            }
            for i, p in enumerate(top_profiles)
        ]
        return Response(data)
