"""apps/businesses/urls.py"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BusinessViewSet

app_name = "businesses"
router = DefaultRouter()
router.register("", BusinessViewSet, basename="business")
urlpatterns = [path("", include(router.urls))]
