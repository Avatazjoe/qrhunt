"""apps/routes/models.py"""
from django.db import models
from django.conf import settings
from apps.core.models import BaseModel


class Route(BaseModel):
    """
    A sequential quest chain linking multiple anchors.
    e.g. Lavapiés Graffiti Route, Historical Plaques Trail.
    """
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    neighborhood = models.CharField(max_length=100, default="Lavapiés")
    thumbnail_url = models.URLField(blank=True)
    route_type = models.CharField(
        max_length=30,
        choices=[
            ("graffiti", "Graffiti"), ("sculpture", "Sculpture"),
            ("historical", "Historical"), ("cultural", "Cultural"),
            ("food", "Food Trail"), ("nightlife", "Nightlife"),
        ],
        default="cultural",
    )
    estimated_duration_min = models.PositiveSmallIntegerField(default=30)
    estimated_distance_m = models.PositiveIntegerField(default=1000)
    difficulty = models.CharField(
        max_length=10,
        choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")],
        default="easy",
    )
    is_active = models.BooleanField(default=True)

    # Completion rewards
    completion_xp = models.PositiveIntegerField(default=500)
    completion_badge_key = models.CharField(max_length=64, blank=True)
    completion_badge_name = models.CharField(max_length=128, blank=True)
    completion_badge_emoji = models.CharField(max_length=8, default="🏆")
    completion_gift_card_description = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "routes"

    def __str__(self):
        return self.title


class RouteCheckpoint(BaseModel):
    """Ordered anchor within a route."""
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="checkpoints")
    anchor = models.ForeignKey("anchors.Anchor", on_delete=models.CASCADE, related_name="route_checkpoints")
    order = models.PositiveSmallIntegerField(default=0)
    hint_text = models.CharField(max_length=300, blank=True)

    class Meta:
        db_table = "route_checkpoints"
        unique_together = ("route", "anchor")
        ordering = ["order"]

    def __str__(self):
        return f"{self.route.title} — step {self.order}: {self.anchor.title}"


class RouteProgress(BaseModel):
    """Tracks a user's progress through a route."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="route_progress")
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="progress")
    checkpoints_completed = models.ManyToManyField(RouteCheckpoint, blank=True)
    is_complete = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "route_progress"
        unique_together = ("user", "route")

    def __str__(self):
        return f"{self.user.email} → {self.route.title} ({'done' if self.is_complete else 'in progress'})"

    @property
    def progress_pct(self) -> float:
        total = self.route.checkpoints.count()
        if not total:
            return 0
        return (self.checkpoints_completed.count() / total) * 100
