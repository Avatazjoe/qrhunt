from django.contrib import admin
from .models import AnalyticsEvent, DailyMetrics

@admin.register(AnalyticsEvent)
class AnalyticsEventAdmin(admin.ModelAdmin):
    list_display = ("event_type", "user", "created_at")
    list_filter = ("event_type",)
    search_fields = ("user__email", "event_type")
    readonly_fields = ("created_at",)

@admin.register(DailyMetrics)
class DailyMetricsAdmin(admin.ModelAdmin):
    list_display = ("date", "dau", "new_users", "anchor_claims", "coupon_redemptions")
    readonly_fields = ("date",)
