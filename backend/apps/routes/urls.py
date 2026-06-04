from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RouteViewSet

app_name = "routes"
router = DefaultRouter()
router.register("", RouteViewSet, basename="route")
urlpatterns = [path("", include(router.urls))]
