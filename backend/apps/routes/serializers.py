"""apps/routes/serializers.py"""
from rest_framework import serializers
from .models import Route, RouteCheckpoint, RouteProgress


class RouteCheckpointSerializer(serializers.ModelSerializer):
    anchor_title = serializers.CharField(source="anchor.title", read_only=True)
    anchor_lat = serializers.FloatField(source="anchor.latitude", read_only=True)
    anchor_lng = serializers.FloatField(source="anchor.longitude", read_only=True)
    anchor_type = serializers.CharField(source="anchor.anchor_type", read_only=True)
    anchor_asset_url = serializers.URLField(source="anchor.asset_url", read_only=True)

    class Meta:
        model = RouteCheckpoint
        fields = (
            "id", "order", "hint_text",
            "anchor", "anchor_title", "anchor_lat", "anchor_lng",
            "anchor_type", "anchor_asset_url",
        )


class RouteSerializer(serializers.ModelSerializer):
    checkpoints = RouteCheckpointSerializer(many=True, read_only=True)
    checkpoint_count = serializers.IntegerField(source="checkpoints.count", read_only=True)
    user_progress = serializers.SerializerMethodField()

    class Meta:
        model = Route
        fields = (
            "id", "title", "description", "neighborhood",
            "thumbnail_url", "route_type", "difficulty",
            "estimated_duration_min", "estimated_distance_m",
            "is_active",
            "completion_xp", "completion_badge_key", "completion_badge_name",
            "completion_badge_emoji", "completion_gift_card_description",
            "checkpoints", "checkpoint_count", "user_progress",
        )

    def get_user_progress(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        try:
            progress = RouteProgress.objects.get(user=request.user, route=obj)
            return {
                "is_complete": progress.is_complete,
                "progress_pct": progress.progress_pct,
                "completed_checkpoints": [
                    str(c.id) for c in progress.checkpoints_completed.all()
                ],
            }
        except RouteProgress.DoesNotExist:
            return {"is_complete": False, "progress_pct": 0, "completed_checkpoints": []}
