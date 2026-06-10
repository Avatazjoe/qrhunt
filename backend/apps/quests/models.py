"""apps/quests/models.py"""
from django.db import models
from django.conf import settings
from apps.core.models import BaseModel


class Quest(BaseModel):
    """
    A structured challenge with conditions and rewards.
    e.g. "Visit 3 bars in one night", "Discover 5 lore fragments"
    """
    class QuestType(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        EVENT = "event", "Event"
        PERMANENT = "permanent", "Permanent"
        FACTION = "faction", "Faction"

    title = models.CharField(max_length=200)
    description = models.TextField()
    quest_type = models.CharField(max_length=15, choices=QuestType.choices, default=QuestType.DAILY)
    conditions = models.JSONField(
        help_text='e.g. {"type": "anchor_claims", "count": 3, "anchor_type": "reward"}'
    )
    reward_xp = models.PositiveIntegerField(default=50)
    reward_badge_key = models.CharField(max_length=64, blank=True)
    reward_coupon_description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    active_from = models.DateTimeField(null=True, blank=True)
    active_until = models.DateTimeField(null=True, blank=True)
    faction_restriction = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = "quests"

    def __str__(self):
        return f"[{self.quest_type}] {self.title}"


class QuestProgress(BaseModel):
    """Track how far a user is through a quest."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quest_progress")
    quest = models.ForeignKey(Quest, on_delete=models.CASCADE, related_name="progress")
    current_count = models.PositiveIntegerField(default=0)
    is_complete = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "quest_progress"
        unique_together = ("user", "quest")

    @property
    def target_count(self):
        return self.quest.conditions.get("count", 1)

    @property
    def progress_pct(self):
        target = self.target_count
        return min((self.current_count / target) * 100, 100) if target else 0
