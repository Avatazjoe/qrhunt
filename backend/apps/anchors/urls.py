"""apps/anchors/urls.py"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AnchorViewSet

app_name = "anchors"
router = DefaultRouter()
router.register("", AnchorViewSet, basename="anchor")
urlpatterns = [path("", include(router.urls))]
