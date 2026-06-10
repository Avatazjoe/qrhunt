"""
apps/campaigns/models.py

Campaign is the aggregate root that the reviewer identified as missing.

Architecture:
    Organization
        └── Campaign          ← aggregate root
                ├── Anchors   (via CampaignAnchor M2M)
                ├── Stories
                ├── Routes
                ├── Rewards   (via CampaignReward M2M)
                └── Analytics (events tagged with campaign_id)

Without Campaign as a first-class model, business logic bleeds into:
- AnchorClaim (which campaign does this belong to?)
- Analytics (filter by what?)
- Billing (charge for which campaign's impressions?)

CampaignType maps to the product's use cases:
    EXPLORATION  → qrevents Hunt (walk, discover, collect)
    LOYALTY      → stamp cards, cashback, memberships
    EVENT        → time-boxed event promotion
    PROMOTION    → coupon/discount distribution
    CULTURAL     → lore/story-driven trail
"""
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel


class Campaign(BaseModel):

    class CampaignType(models.TextChoices):
        EXPLORATION = "exploration", "Exploration (Hunt)"
        LOYALTY     = "loyalty",     "Loyalty Programme"
        EVENT       = "event",       "Event Promotion"
        PROMOTION   = "promotion",   "Discount / Coupon"
        CULTURAL    = "cultural",    "Cultural / Storytelling"

    class StatusChoices(models.TextChoices):
        DRAFT   = "draft",   "Draft"
        ACTIVE  = "active",  "Active"
        PAUSED  = "paused",  "Paused"
        ENDED   = "ended",   "Ended"
        ARCHIVED = "archived", "Archived"

    organization  = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="campaigns",
    )
    title         = models.CharField(max_length=200)
    description   = models.TextField(blank=True)
    campaign_type = models.CharField(max_length=20, choices=CampaignType.choices)
    status        = models.CharField(
        max_length=10, choices=StatusChoices.choices,
        default=StatusChoices.DRAFT, db_index=True,
    )

    # Schedule
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at   = models.DateTimeField(null=True, blank=True)

    # Geographic coverage (optional polygon — if null, unconstrained)
    coverage_zone = gis_models.PolygonField(
        srid=4326, null=True, blank=True,
        help_text="Optional geographic boundary. Anchors outside this zone are excluded."
    )
    city    = models.CharField(max_length=100, default="Madrid")
    country = models.CharField(max_length=3,   default="ESP")

    # Budget / inventory
    max_total_claims = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Campaign-level claim cap across all anchors. Null = no cap."
    )
    total_claims = models.PositiveIntegerField(default=0)

    # Cover image / asset
    cover_asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="campaign_covers",
    )

    # Analytics cache (updated by Celery every hour)
    impression_count  = models.PositiveIntegerField(default=0)
    unique_users      = models.PositiveIntegerField(default=0)
    conversion_rate   = models.FloatField(default=0.0)

    class Meta:
        db_table = "campaigns"
        indexes  = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["status", "starts_at", "ends_at"]),
            models.Index(fields=["city", "status"]),
        ]

    def __str__(self):
        return f"[{self.campaign_type}] {self.title} ({self.status})"

    @property
    def is_active(self) -> bool:
        now = timezone.now()
        if self.status != self.StatusChoices.ACTIVE:
            return False
        if now < self.starts_at:
            return False
        if self.ends_at and now > self.ends_at:
            return False
        if self.max_total_claims and self.total_claims >= self.max_total_claims:
            return False
        return True


class CampaignAnchor(BaseModel):
    """
    Explicit join table linking Anchors to Campaigns.
    Using an explicit through-model (not a simple ManyToManyField) so we can
    attach per-link metadata: ordering, overridden XP reward, activation rules.
    """
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="campaign_anchors")
    anchor   = models.ForeignKey("anchors.Anchor", on_delete=models.CASCADE, related_name="campaign_anchors")
    order    = models.PositiveSmallIntegerField(default=0)
    xp_override = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Override the anchor's default XP for this campaign. Null = use anchor default."
    )
    is_featured = models.BooleanField(default=False)

    class Meta:
        db_table      = "campaign_anchors"
        unique_together = ("campaign", "anchor")
        ordering      = ["order"]

    def __str__(self):
        return f"{self.campaign.title} → {self.anchor.title}"
