"""
consumers/events.py
WebSocket consumer for broadcasting real-time anchor events
(new drop, limited-time reward activated) to all users in the geohash cell.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class EventsConsumer(AsyncWebsocketConsumer):
    """
    Listens to the global events group.
    Used by the backend (Celery tasks) to push new anchor activations.
    """

    async def connect(self):
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        # Join global events group
        await self.channel_layer.group_add("global_events", self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard("global_events", self.channel_name)

    async def receive(self, text_data):
        # Events consumer is read-only from the client side
        pass

    async def new_anchor(self, event):
        """Broadcast a new anchor activation to all connected clients."""
        await self.send(json.dumps({
            "type": "new_anchor",
            "anchor": event["anchor"],
        }))

    async def limited_drop(self, event):
        """Broadcast a limited-time drop alert."""
        await self.send(json.dumps({
            "type": "limited_drop",
            "message": event["message"],
            "anchor_id": event.get("anchor_id"),
        }))
