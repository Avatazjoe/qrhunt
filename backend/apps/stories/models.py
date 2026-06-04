"""apps/stories/models.py"""
from django.db import models
from apps.core.models import BaseModel


class StoryFragment(BaseModel):
    """A narrative piece tied to an anchor — cultural lore, urban myths."""

    class FactionChoices(models.TextChoices):
        NONE = "none", "None"
        EXPLORERS = "explorers", "Explorers"
        FOODIES = "foodies", "Foodies"
        ARTISTS = "artists", "Artists"
        HISTORIANS = "historians", "Historians"

    title = models.CharField(max_length=200)
    content = models.TextField()
    audio_url = models.URLField(blank=True)
    image_url = models.URLField(blank=True)
    faction = models.CharField(max_length=20, choices=FactionChoices.choices, default=FactionChoices.NONE)
    order_in_arc = models.PositiveSmallIntegerField(default=0)
    unlocks_next = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="unlocked_by"
    )
    neighborhood = models.CharField(max_length=100, default="Lavapiés")
    is_published = models.BooleanField(default=True)

    class Meta:
        db_table = "story_fragments"
        ordering = ["order_in_arc"]

    def __str__(self):
        return f"[{self.faction}] {self.title}"
