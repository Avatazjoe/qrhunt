from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import StoryFragmentViewSet

app_name = "stories"
router = DefaultRouter()
router.register("", StoryFragmentViewSet, basename="story")
urlpatterns = [path("", include(router.urls))]
