from django.urls import path
from .views import DailyMetricsView
app_name = "analytics"
urlpatterns = [path("metrics/", DailyMetricsView.as_view(), name="metrics")]
