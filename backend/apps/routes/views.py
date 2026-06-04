"""apps/routes/views.py"""
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from apps.users.models import UserProfile, UserBadge
from .models import Route, RouteProgress, RouteCheckpoint
from .serializers import RouteSerializer


class RouteViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Route.objects.filter(is_active=True).prefetch_related(
        "checkpoints__anchor"
    )
    serializer_class = RouteSerializer
    permission_classes = [AllowAny]
    filterset_fields = ["route_type", "neighborhood", "difficulty"]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def complete_checkpoint(self, request, pk=None):
        """
        POST /routes/{id}/complete_checkpoint/
        { "checkpoint_id": "uuid" }
        Mark a checkpoint as completed and check for route completion.
        """
        route = self.get_object()
        checkpoint_id = request.data.get("checkpoint_id")
        if not checkpoint_id:
            return Response({"error": "checkpoint_id required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            checkpoint = RouteCheckpoint.objects.get(pk=checkpoint_id, route=route)
        except RouteCheckpoint.DoesNotExist:
            return Response({"error": "Checkpoint not found."}, status=status.HTTP_404_NOT_FOUND)

        progress, _ = RouteProgress.objects.get_or_create(user=request.user, route=route)
        if progress.is_complete:
            return Response({"message": "Route already completed.", "is_complete": True})

        progress.checkpoints_completed.add(checkpoint)

        total = route.checkpoints.count()
        done = progress.checkpoints_completed.count()

        payload = {"checkpoints_done": done, "total": total, "is_complete": False}

        if done >= total:
            progress.is_complete = True
            progress.completed_at = timezone.now()
            progress.save(update_fields=["is_complete", "completed_at"])

            # Award XP and badge
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.xp += route.completion_xp
            profile.routes_completed += 1
            profile.save(update_fields=["xp", "routes_completed"])

            if route.completion_badge_key:
                UserBadge.objects.get_or_create(
                    user=request.user,
                    badge_key=route.completion_badge_key,
                    defaults={
                        "badge_name": route.completion_badge_name,
                        "badge_emoji": route.completion_badge_emoji,
                        "route": route,
                    },
                )

            payload.update({
                "is_complete": True,
                "xp_awarded": route.completion_xp,
                "badge": route.completion_badge_name,
            })

        return Response(payload)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def my_progress(self, request):
        """List all routes the user has started or completed."""
        progress_qs = RouteProgress.objects.filter(
            user=request.user
        ).select_related("route").prefetch_related("checkpoints_completed")

        data = [
            {
                "route_id": str(p.route.id),
                "route_title": p.route.title,
                "is_complete": p.is_complete,
                "progress_pct": p.progress_pct,
                "completed_at": p.completed_at,
            }
            for p in progress_qs
        ]
        return Response(data)
