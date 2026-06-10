from django.contrib import admin
from .models import NotificationLog

@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("user", "notification_type", "title", "was_sent", "created_at")
    list_filter = ("notification_type", "was_sent")
    search_fields = ("user__email", "title")
    readonly_fields = ("created_at",)
