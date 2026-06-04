from django.urls import path
from .views import NotificationLogListView
app_name = "notifications"
urlpatterns = [path("", NotificationLogListView.as_view(), name="list")]
