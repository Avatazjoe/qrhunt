"""
qrevents Hunt — ASGI Configuration
Handles HTTP via Django + WebSocket via Django Channels.
"""
import os
import django
from django.core.asgi import get_asgi_application

# Set default settings, but allow override from environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
django.setup()

# Import channels components after django.setup()
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator
from django.urls import path

# Import consumers
from consumers.location import LocationConsumer
from consumers.events import EventsConsumer

websocket_urlpatterns = [
    path("ws/location/", LocationConsumer.as_asgi()),
    path("ws/events/", EventsConsumer.as_asgi()),
]

application = ProtocolTypeRouter(
    {
        # Handle traditional HTTP requests
        "http": get_asgi_application(),

        # Handle WebSocket connections
        "websocket": AllowedHostsOriginValidator(
            AuthMiddlewareStack(
                URLRouter(websocket_urlpatterns)
            )
        ),
    }
)
