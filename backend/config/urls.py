"""qrevents Hunt — URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

API_V1 = "api/v1/"

urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # Auth (JWT)
    path(f"{API_V1}auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path(f"{API_V1}auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path(f"{API_V1}auth/token/verify/", TokenVerifyView.as_view(), name="token_verify"),

    # App APIs
    path(f"{API_V1}users/", include("apps.users.urls", namespace="users")),
    path(f"{API_V1}businesses/", include("apps.businesses.urls", namespace="businesses")),
    path(f"{API_V1}anchors/", include("apps.anchors.urls", namespace="anchors")),
    path(f"{API_V1}rewards/", include("apps.rewards.urls", namespace="rewards")),
    path(f"{API_V1}loyalty/", include("apps.loyalty.urls", namespace="loyalty")),
    path(f"{API_V1}routes/", include("apps.routes.urls", namespace="routes")),
    path(f"{API_V1}stories/", include("apps.stories.urls", namespace="stories")),
    path(f"{API_V1}quests/", include("apps.quests.urls", namespace="quests")),
    path(f"{API_V1}notifications/", include("apps.notifications.urls", namespace="notifications")),
    path(f"{API_V1}analytics/",  include("apps.analytics.urls",      namespace="analytics")),
    # New architectural layer
    path(f"{API_V1}organizations/", include("apps.organizations.urls", namespace="organizations")),
    path(f"{API_V1}assets/",        include("apps.assets.urls",        namespace="assets")),
    path(f"{API_V1}campaigns/",     include("apps.campaigns.urls",     namespace="campaigns")),
    path(f"{API_V1}rewards/",       include("apps.rewards.urls",       namespace="rewards")),
    path(f"{API_V1}events/",        include("apps.events.urls",        namespace="events")),
]

# Development extras
if settings.DEBUG:
    import debug_toolbar
    from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

    urlpatterns += [
        path("__debug__/", include(debug_toolbar.urls)),
        path(f"{API_V1}schema/", SpectacularAPIView.as_view(), name="schema"),
        path(f"{API_V1}schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
        path(f"{API_V1}schema/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
