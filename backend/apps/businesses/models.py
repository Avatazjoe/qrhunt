"""
apps/businesses/models.py
Business entities that create campaigns, rewards, and loyalty programs.
"""
from django.contrib.gis.db import models as gis_models
from django.db import models
from django.conf import settings
from apps.core.models import BaseModel


class Business(BaseModel):
    """A venue or business registered on qrevents Digital."""

    class CategoryChoices(models.TextChoices):
        BAR = "bar", "Bar"
        RESTAURANT = "restaurant", "Restaurant"
        CAFE = "cafe", "Café"
        CULTURAL = "cultural", "Cultural Venue"
        MUSIC = "music", "Music Venue"
        SHOP = "shop", "Shop"
        COWORKING = "coworking", "Coworking"
        OTHER = "other", "Other"

    class SubscriptionTierChoices(models.TextChoices):
        BASIC = "basic", "Basic (€39/mo)"
        SMART = "smart_venue", "Smart Venue (€69/mo)"
        CULTURAL = "cultural_partner", "Cultural Partner (€99–149/mo)"

    # ── Reviewer: "Business is tenancy, not gameplay. Add Organization FK." ──
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="businesses",
        help_text=(
            "The organization (SaaS tenant) this venue belongs to. "
            "Null = legacy/unaffiliated venue. "
            "Migration: run backfill command to create orgs for existing businesses."
        ),
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_businesses",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CategoryChoices.choices, default=CategoryChoices.BAR)

    # Location
    location = gis_models.PointField(srid=4326, spatial_index=True)
    address = models.CharField(max_length=300)
    neighborhood = models.CharField(max_length=100, default="Lavapiés")
    city = models.CharField(max_length=100, default="Madrid")
    postal_code = models.CharField(max_length=10, blank=True)

    # Contact
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    instagram_handle = models.CharField(max_length=100, blank=True)

    # Media
    logo = models.ImageField(upload_to="business_logos/", null=True, blank=True)
    cover_image = models.ImageField(upload_to="business_covers/", null=True, blank=True)

    # Subscription & status
    subscription_tier = models.CharField(
        max_length=20,
        choices=SubscriptionTierChoices.choices,
        default=SubscriptionTierChoices.BASIC,
    )
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    subscription_expires_at = models.DateTimeField(null=True, blank=True)

    # Operational
    opening_hours = models.JSONField(default=dict, blank=True)
    # Format: { "mon": {"open": "08:00", "close": "22:00", "closed": false}, ... }

    # Analytics cache (updated by Celery)
    total_anchor_claims = models.PositiveIntegerField(default=0)
    total_coupon_redemptions = models.PositiveIntegerField(default=0)
    total_stamp_completions = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "businesses"
        verbose_name_plural = "businesses"
        indexes = [
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["neighborhood"]),
            models.Index(fields=["organization", "is_active"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.city})"

    @property
    def latitude(self):
        return self.location.y if self.location else None

    @property
    def longitude(self):
        return self.location.x if self.location else None
