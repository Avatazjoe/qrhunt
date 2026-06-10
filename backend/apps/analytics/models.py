"""apps/analytics/models.py"""
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.conf import settings
from apps.core.models import BaseModel


class AnalyticsEvent(BaseModel):
    """
    Immutable event log for every tracked user action.
    Written async by Celery. Never updated — append-only.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="analytics_events"
    )
    session_id = models.CharField(max_length=64, blank=True, db_index=True)
    event_type = models.CharField(max_length=50, db_index=True)
    data = models.JSONField(default=dict)
    location = gis_models.PointField(srid=4326, null=True, blank=True, spatial_index=True)
    device_id = models.CharField(max_length=200, blank=True)
    app_version = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = "analytics_events"
        indexes = [
            models.Index(fields=["event_type", "created_at"]),
            models.Index(fields=["user", "event_type"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event_type} @ {self.created_at:%Y-%m-%d %H:%M}"


class DailyMetrics(BaseModel):
    """Pre-aggregated daily metrics for the dashboard."""
    date = models.DateField(unique=True, db_index=True)
    dau = models.PositiveIntegerField(default=0)
    new_users = models.PositiveIntegerField(default=0)
    anchor_claims = models.PositiveIntegerField(default=0)
    coupon_redemptions = models.PositiveIntegerField(default=0)
    stamp_completions = models.PositiveIntegerField(default=0)
    routes_completed = models.PositiveIntegerField(default=0)
    total_xp_awarded = models.PositiveIntegerField(default=0)
    total_distance_walked_km = models.FloatField(default=0.0)

    class Meta:
        db_table = "daily_metrics"
        ordering = ["-date"]

    def __str__(self):
        return f"Metrics {self.date} — DAU: {self.dau}"
