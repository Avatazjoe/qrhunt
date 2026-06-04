"""apps/rewards/urls.py"""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

app_name = "rewards"

router = DefaultRouter()
# Register viewsets here as reward models are introduced.
# e.g. router.register("gift-cards", GiftCardViewSet, basename="gift-card")

urlpatterns = [
    path("", include(router.urls)),
]
