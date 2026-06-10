from django.contrib import admin
from .models import Route, RouteCheckpoint, RouteProgress

class RouteCheckpointInline(admin.TabularInline):
    model = RouteCheckpoint
    extra = 1
    ordering = ["order"]

@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ("title", "route_type", "neighborhood", "difficulty", "completion_xp", "is_active")
    list_filter = ("route_type", "neighborhood", "difficulty", "is_active")
    search_fields = ("title",)
    inlines = [RouteCheckpointInline]

@admin.register(RouteProgress)
class RouteProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "route", "is_complete", "completed_at")
    list_filter = ("is_complete",)
    search_fields = ("user__email", "route__title")
