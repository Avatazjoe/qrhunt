from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RewardViewSet
app_name = "rewards"
router   = DefaultRouter()
router.register("", RewardViewSet, basename="reward")
urlpatterns = [path("", include(router.urls))]
