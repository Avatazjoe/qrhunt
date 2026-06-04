"""apps/loyalty/admin.py"""
from django.contrib import admin
from .models import StampCard, StampEvent, Coupon, CashbackWallet, CashbackTransaction, Membership


class StampEventInline(admin.TabularInline):
    model = StampEvent
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(StampCard)
class StampCardAdmin(admin.ModelAdmin):
    list_display = ("user", "business", "current_stamps", "stamps_required", "times_completed", "is_active")
    list_filter = ("is_active", "business")
    search_fields = ("user__email", "business__name")
    inlines = [StampEventInline]


class CashbackTransactionInline(admin.TabularInline):
    model = CashbackTransaction
    extra = 0
    readonly_fields = ("created_at",)


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "user", "business", "discount_type", "is_redeemed", "expires_at")
    list_filter = ("is_redeemed", "discount_type")
    search_fields = ("code", "user__email", "business__name")
    readonly_fields = ("code", "created_at")


@admin.register(CashbackWallet)
class CashbackWalletAdmin(admin.ModelAdmin):
    list_display = ("user", "business", "pending_balance", "total_earned", "total_redeemed")
    inlines = [CashbackTransactionInline]


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "business", "tier_name", "price_monthly", "is_active", "expires_at")
    list_filter = ("is_active", "auto_renew")
