"""
apps/assets/models.py

Asset is the centralized media catalog.

Reviewer concern:
  "Anchor.asset_url will eventually need to be shared between QRHunt,
   QRDigital, and QREvents. Create Asset as an independent entity."

Migration path (non-breaking):
  - Anchor.asset_url is kept for backward compatibility
  - Anchor.asset (FK) is added as the authoritative reference
  - When asset_url is set directly (legacy), a migration script
    can backfill Asset rows and populate the FK.
"""
from django.db import models
from apps.core.models import BaseModel


class Asset(BaseModel):
    """
    A reusable media asset owned by an Organization.
    One Asset can be referenced by many Anchors, Campaigns, or Rewards.
    """

    class AssetType(models.TextChoices):
        GLB        = "glb",        "3D Model (.glb)"
        GLTF       = "gltf",       "3D Model (.gltf)"
        IMAGE      = "image",      "Image (png/jpg/webp)"
        POSTER     = "poster",     "Event Poster"
        VIDEO      = "video",      "Video"
        AUDIO      = "audio",      "Audio / Lore Narration"
        QR_TEMPLATE = "qr_template", "QR Code Template"
        ICON       = "icon",       "UI Icon"

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="assets",
        null=True, blank=True,   # null = platform-level asset (shared)
    )
    name      = models.CharField(max_length=200)
    asset_type = models.CharField(max_length=15, choices=AssetType.choices)

    # Storage
    file_url      = models.URLField()
    thumbnail_url = models.URLField(blank=True)
    file_size_bytes = models.PositiveIntegerField(default=0)
    mime_type     = models.CharField(max_length=100, blank=True)

    # 3D model metadata
    polygon_count = models.PositiveIntegerField(
        default=0, help_text="Low-poly target for mobile AR rendering."
    )
    scale_default = models.FloatField(
        default=1.0, help_text="Default A-Frame scale when placed in AR scene."
    )

    # Access control
    is_public = models.BooleanField(
        default=False,
        help_text="Public assets are available to all organizations (platform defaults)."
    )

    # Usage cache (updated by Celery)
    usage_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "assets"
        indexes = [
            models.Index(fields=["asset_type", "is_public"]),
            models.Index(fields=["organization", "asset_type"]),
        ]

    def __str__(self):
        return f"[{self.asset_type}] {self.name}"
