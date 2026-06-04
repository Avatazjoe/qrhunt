"""apps/notifications/models.py"""
from django.db import models
from django.conf import settings
from apps.core.models import BaseModel


class NotificationLog(BaseModel):
    """Audit log for every push notification sent."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        null=True, blank=True, related_name="notification_logs"
    )
    title = models.CharField(max_length=200)
    body = models.TextField()
    notification_type = models.CharField(max_length=50)
    data = models.JSONField(default=dict)
    onesignal_id = models.CharField(max_length=200, blank=True)
    was_sent = models.BooleanField(default=False)
    error = models.TextField(blank=True)

    class Meta:
        db_table = "notification_logs"
        indexes = [models.Index(fields=["user", "notification_type"])]

    def __str__(self):
        return f"[{self.notification_type}] {self.title} → {self.user}"
