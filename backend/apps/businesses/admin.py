"""apps/businesses/admin.py"""
from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import Business


@admin.register(Business)
class BusinessAdmin(GISModelAdmin):
    list_display = ("name", "category", "neighborhood", "subscription_tier", "is_active", "is_verified")
    list_filter = ("category", "subscription_tier", "is_active", "is_verified", "neighborhood")
    search_fields = ("name", "address", "owner__email")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("total_anchor_claims", "total_coupon_redemptions", "total_stamp_completions")
