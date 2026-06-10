from django.urls import path
from .views import GameEventListView
app_name = "events"
urlpatterns = [path("", GameEventListView.as_view(), name="list")]
