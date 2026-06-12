from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from django.views.static import serve
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
import os

urlpatterns = [
    path("admin/", admin.site.urls),

    # API v1
    path("api/v1/users/", include("apps.users.urls")),
    path("api/v1/anchors/", include("apps.anchors.urls")),
    path("api/v1/routes/", include("apps.routes.urls")),
    path("api/v1/loyalty/", include("apps.loyalty.urls")),
    path("api/v1/quests/", include("apps.quests.urls")),
    path("api/v1/stories/", include("apps.stories.urls")),
    path("api/v1/events/", include("apps.events.urls")),
    path("api/v1/rewards/", include("apps.rewards.urls")),
    path("api/v1/businesses/", include("apps.businesses.urls")),
    path("api/v1/campaigns/", include("apps.campaigns.urls")),
    path("api/v1/organizations/", include("apps.organizations.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/assets/", include("apps.assets.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),

    # WebAR
    path("ar/", TemplateView.as_view(template_name="ar/index.html"), name="ar"),

    # Legacy Map
    path("map/", TemplateView.as_view(template_name="map/index.html"), name="map"),
]

if settings.DEBUG:
    REPO_ROOT = settings.BASE_DIR.parent
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

    urlpatterns += [
        re_path(r'^css/(?P<path>.*)$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native/css')}),
        re_path(r'^src/(?P<path>.*)$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native/src')}),
        re_path(r'^assets/(?P<path>.*)$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native/assets')}),
        re_path(r'^sw\.js$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native'), 'path': 'sw.js'}),
        re_path(r'^manifest\.webmanifest$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native'), 'path': 'manifest.webmanifest'}),
        re_path(r'^offline\.html$', serve, {'document_root': os.path.join(REPO_ROOT, 'web-native'), 'path': 'offline.html'}),
    ]

# PWA SPA Fallback (Catch-all)
# This explicitly EXCLUDES paths that should be handled by the server (API, WS, Admin)
urlpatterns += [
    re_path(r"^(?!api/|ws/|admin/|static/|media/|ar/|map/).*$", TemplateView.as_view(template_name="index.html"), name="pwa-home"),
]
