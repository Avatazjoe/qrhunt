from django.contrib import admin
from .models import Reward, RewardIssuance

@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display  = ("title","reward_type","organization","value","remaining_quantity","is_active","is_featured")
    list_filter   = ("reward_type","is_active","is_featured")
    search_fields = ("title","organization__name","campaign__title")
    readonly_fields = ("total_redeemed","created_at","updated_at")

@admin.register(RewardIssuance)
class RewardIssuanceAdmin(admin.ModelAdmin):
    list_display = ("reward","user","anchor","campaign","created_at")
    search_fields = ("user__email","reward__title")
    readonly_fields = ("created_at",)
