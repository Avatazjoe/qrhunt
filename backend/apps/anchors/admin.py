"""apps/anchors/admin.py"""
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import Anchor, AnchorClaim


@admin.register(Anchor)
class AnchorAdmin(GISModelAdmin):
    list_display  = ("title", "anchor_type", "rarity", "xp_reward", "remaining_claims",
                     "is_active", "city", "campaign")
    list_filter   = ("anchor_type", "rarity", "is_active", "city", "country")
    search_fields = ("title", "business__name", "campaign__title")
    readonly_fields = ("geohash", "total_claims", "created_at", "updated_at")
    ordering = ("-created_at",)
    fieldsets = (
        ("Identity",  {"fields": ("anchor_type", "subtype", "title", "description", "rarity", "capabilities")}),
        ("Location",  {"fields": ("location", "radius", "neighborhood", "city", "country", "geohash")}),
        ("Gameplay",  {"fields": ("xp_reward", "active_from", "active_until", "is_active")}),
        ("Inventory", {"fields": ("max_claims", "remaining_claims", "total_claims")}),
        ("Relations", {"fields": ("campaign", "business", "story_fragment")}),
        ("Assets",    {"fields": ("asset", "asset_url", "asset_scale", "thumbnail_url")}),
    )


@admin.register(AnchorClaim)
class AnchorClaimAdmin(admin.ModelAdmin):
    list_display = ("user", "anchor", "status", "xp_awarded", "distance_at_claim_m", "created_at")
    list_filter = ("status",)
    search_fields = ("user__email", "anchor__title")
    readonly_fields = ("created_at", "updated_at")
