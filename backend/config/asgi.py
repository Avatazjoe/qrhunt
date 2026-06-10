"""
qrevents Hunt — ASGI Configuration
Handles HTTP via Django + WebSocket via Django Channels.
"""
import os
import django
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.production")
django.setup()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.security.websocket import AllowedHostsOriginValidator  # noqa: E402
from django.urls import path  # noqa: E402
from consumers.location import LocationConsumer  # noqa: E402
from consumers.events import EventsConsumer  # noqa: E402

websocket_urlpatterns = [
    path("ws/location/", LocationConsumer.as_asgi()),
    path("ws/events/", EventsConsumer.as_asgi()),
]

application = ProtocolTypeRouter(
    {
        "http": get_asgi_application(),
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter(websocket_urlpatterns)
            )
        ),
    }
)
