from django.contrib import admin
from .models import Quest, QuestProgress

@admin.register(Quest)
class QuestAdmin(admin.ModelAdmin):
    list_display = ("title", "quest_type", "reward_xp", "is_active", "active_until")
    list_filter = ("quest_type", "is_active")
    search_fields = ("title",)

@admin.register(QuestProgress)
class QuestProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "quest", "current_count", "is_complete", "completed_at")
    list_filter = ("is_complete",)
