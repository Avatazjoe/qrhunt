from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import QuestViewSet
app_name = "quests"
router = DefaultRouter()
router.register("", QuestViewSet, basename="quest")
urlpatterns = [path("", include(router.urls))]
