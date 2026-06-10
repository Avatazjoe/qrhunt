from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import Campaign, CampaignAnchor

class CampaignAnchorInline(admin.TabularInline):
    model   = CampaignAnchor
    extra   = 0
    ordering = ["order"]

@admin.register(Campaign)
class CampaignAdmin(GISModelAdmin):
    list_display  = ("title","campaign_type","status","organization","city","starts_at","ends_at","is_active")
    list_filter   = ("campaign_type","status","city")
    search_fields = ("title","organization__name")
    readonly_fields = ("total_claims","impression_count","unique_users","conversion_rate","created_at")
    inlines = [CampaignAnchorInline]

@admin.register(CampaignAnchor)
class CampaignAnchorAdmin(admin.ModelAdmin):
    list_display = ("campaign","anchor","order","is_featured")
