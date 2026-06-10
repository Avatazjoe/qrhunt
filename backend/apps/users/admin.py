"""apps/users/admin.py"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, UserBadge


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0
    readonly_fields = ("xp", "anchors_discovered", "routes_completed", "referral_code")


class UserBadgeInline(admin.TabularInline):
    model = UserBadge
    extra = 0
    readonly_fields = ("earned_at",)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "username", "faction", "is_verified", "is_active", "date_joined")
    list_filter = ("faction", "is_verified", "is_active", "is_staff")
    search_fields = ("email", "username")
    ordering = ("-date_joined",)
    inlines = [UserProfileInline, UserBadgeInline]

    fieldsets = BaseUserAdmin.fieldsets + (
        ("qrevents Hunt", {"fields": ("faction", "is_verified", "onesignal_player_id", "accepts_marketing")}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "xp", "anchors_discovered", "routes_completed", "current_streak_days")
    search_fields = ("user__email",)
    readonly_fields = ("referral_code", "created_at", "updated_at")


@admin.register(UserBadge)
class UserBadgeAdmin(admin.ModelAdmin):
    list_display = ("user", "badge_name", "badge_emoji", "earned_at")
    list_filter = ("badge_key",)
    search_fields = ("user__email", "badge_name")
