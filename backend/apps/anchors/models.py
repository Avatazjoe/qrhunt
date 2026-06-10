"""
apps/anchors/models.py
The Anchor is the core entity of qrevents Hunt.
Every interactive object in the world is an Anchor.
"""
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.conf import settings
from django.utils import timezone

from apps.core.models import BaseModel


class Anchor(BaseModel):
    """
    A geolocated interactive object in the real world.
    Spawns as an AR entity when the user is within range.
    """

    class AnchorType(models.TextChoices):
        REWARD = "reward", "Reward"
        LORE = "lore", "Lore Fragment"
        ROUTE_CHECKPOINT = "route_checkpoint", "Route Checkpoint"
        FACTION_NODE = "faction_node", "Faction Node"
        EVENT_TRIGGER = "event_trigger", "Event Trigger"
        COLLECTIBLE = "collectible", "Collectible"
        LOYALTY_STAMP = "loyalty_stamp", "Loyalty Stamp Station"
        COUPON_DISPENSER = "coupon_dispenser", "Coupon Dispenser"
        MEMBERSHIP_GATE = "membership_gate", "Membership Gate"
        REFERRAL_POINT = "referral_point", "Referral Activation Point"

    class RarityChoices(models.TextChoices):
        COMMON = "common", "Common"
        UNCOMMON = "uncommon", "Uncommon"
        RARE = "rare", "Rare"
        EPIC = "epic", "Epic"
        LEGENDARY = "legendary", "Legendary"

    # Core
    anchor_type = models.CharField(max_length=30, choices=AnchorType.choices)
    subtype = models.CharField(max_length=50, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    # Geospatial (PostGIS)
    location = gis_models.PointField(srid=4326, spatial_index=True)
    radius = models.PositiveSmallIntegerField(
        default=20,
        help_text="Activation geofence radius in metres (10–30)."
    )
    neighborhood = models.CharField(max_length=100, default="Lavapiés")

    # Gamification
    rarity = models.CharField(max_length=15, choices=RarityChoices.choices, default=RarityChoices.COMMON)
    xp_reward = models.PositiveIntegerField(default=10)

    # Time window
    active_from = models.DateTimeField(default=timezone.now)
    active_until = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    # Inventory
    max_claims = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Max total claims. Null = unlimited."
    )
    remaining_claims = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Auto-decremented on each claim."
    )
    total_claims = models.PositiveIntegerField(default=0)

    # Relations
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="anchors",
    )
    # ── Aggregate-root FK (reviewer: "Campaign is the true root") ──────────
    campaign = models.ForeignKey(
        "campaigns.Campaign",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="anchors",
        help_text="The campaign this anchor belongs to. Null = platform/admin anchor.",
    )
    # ── Centralized asset (reviewer: "asset_url will be shared across products") ─
    asset = models.ForeignKey(
        "assets.Asset",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="anchors",
        help_text="Preferred over asset_url. asset_url kept for backward compatibility.",
    )
    story_fragment = models.ForeignKey(
        "stories.StoryFragment",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="anchors",
    )

    # AR Asset
    asset_url = models.URLField(
        blank=True,
        help_text="URL to the .glb / .gltf 3D model asset."
    )
    asset_scale = models.FloatField(default=1.0)
    thumbnail_url = models.URLField(blank=True)

    # Geohash for channel group routing (computed on save)
    geohash = models.CharField(max_length=12, blank=True, db_index=True)

    # ── Geographic context (reviewer: "neighborhood won't survive multi-city scale") ─
    # neighborhood kept for backward compat; city/country are the authoritative fields
    city    = models.CharField(max_length=100, default="Madrid", db_index=True)
    country = models.CharField(max_length=3,   default="ESP",    db_index=True)

    # ── Capabilities (reviewer: "AnchorType will become 30 values — use plugins") ──
    # capabilities is a list of additional behaviour tags, e.g.:
    # ["double_xp", "time_limited", "weather_triggered", "faction_exclusive"]
    # anchor_type remains the primary classifier; capabilities extend it without
    # adding new TextChoices values.
    capabilities = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "Additional behaviour tags beyond anchor_type. "
            "Migration path toward an AnchorCapability plugin model. "
            "Example: [\"double_xp\", \"members_only\"]"
        ),
    )

    class Meta:
        db_table = "anchors"
        indexes = [
            models.Index(fields=["anchor_type", "is_active"]),
            models.Index(fields=["rarity", "is_active"]),
            models.Index(fields=["active_from", "active_until"]),
            models.Index(fields=["geohash"]),
            models.Index(fields=["campaign", "is_active"]),
            models.Index(fields=["city", "is_active"]),
        ]

    def __str__(self):
        return f"[{self.anchor_type}] {self.title}"

    @property
    def latitude(self):
        return self.location.y if self.location else None

    @property
    def longitude(self):
        return self.location.x if self.location else None

    @property
    def is_currently_active(self):
        now = timezone.now()
        if not self.is_active:
            return False
        if self.active_until and now > self.active_until:
            return False
        if now < self.active_from:
            return False
        if self.max_claims is not None and self.remaining_claims == 0:
            return False
        return True

    def save(self, *args, **kwargs):
        # Auto-compute geohash for channel group routing
        if self.location:
            from apps.core.geospatial import encode_geohash
            self.geohash = encode_geohash(self.location.y, self.location.x, precision=6)
        # Sync remaining_claims with max_claims on first save
        if self.max_claims is not None and self.remaining_claims is None:
            self.remaining_claims = self.max_claims
        super().save(*args, **kwargs)


class AnchorClaim(BaseModel):
    """Records each time a user claims an anchor reward."""

    class ClaimStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        REJECTED = "rejected", "Rejected"

    anchor = models.ForeignKey(Anchor, on_delete=models.CASCADE, related_name="claims")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="anchor_claims")
    status = models.CharField(max_length=15, choices=ClaimStatus.choices, default=ClaimStatus.PENDING)

    # Location at time of claim (for fraud detection)
    claim_lat = models.FloatField()
    claim_lng = models.FloatField()
    distance_at_claim_m = models.FloatField(help_text="Distance from anchor at claim time (metres).")

    xp_awarded = models.PositiveIntegerField(default=0)
    device_id = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "anchor_claims"
        unique_together = ("anchor", "user")  # prevent double claims
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["anchor", "status"]),
        ]

    def __str__(self):
        return f"{self.user.email} → {self.anchor.title} ({self.status})"
