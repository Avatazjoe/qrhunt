"""
consumers/location.py
WebSocket consumer that receives user GPS position updates in real-time.
Stores last position in Redis and triggers nearby anchor checks.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.core.cache import cache

logger = logging.getLogger(__name__)


class LocationConsumer(AsyncWebsocketConsumer):
    """
    Client sends:  { "lat": 40.41, "lng": -3.70, "accuracy": 5 }
    Server sends:  { "nearby_count": 3, "anchors": [...] }

    The consumer joins a geohash-based channel group so that nearby
    broadcast messages are delivered efficiently.
    """

    async def connect(self):
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        self.geohash_group = None
        await self.accept()
        logger.debug("LocationConsumer connected: user=%s", self.user.id)

    async def disconnect(self, close_code):
        if self.geohash_group:
            await self.channel_layer.group_discard(self.geohash_group, self.channel_name)

    async def receive(self, text_data):
        try:
            payload = json.loads(text_data)
            lat = float(payload["lat"])
            lng = float(payload["lng"])
        except (KeyError, ValueError, json.JSONDecodeError):
            await self.send(json.dumps({"error": "Invalid payload. Expected {lat, lng}."}))
            return

        # Update geohash group membership
        from apps.core.geospatial import encode_geohash
        new_geohash = encode_geohash(lat, lng, precision=6)
        new_group = f"anchors_{new_geohash}"

        if self.geohash_group != new_group:
            if self.geohash_group:
                await self.channel_layer.group_discard(self.geohash_group, self.channel_name)
            await self.channel_layer.group_add(new_group, self.channel_name)
            self.geohash_group = new_group

        # Cache user position (TTL=5min — not persisted permanently)
        cache.set(f"user_location:{self.user.id}", {"lat": lat, "lng": lng}, timeout=300)

        # Query nearby anchors
        anchors = await self._get_nearby_anchors(lat, lng)

        await self.send(json.dumps({
            "type": "nearby_update",
            "nearby_count": len(anchors),
            "anchors": anchors,
        }))

    async def anchor_broadcast(self, event):
        """Receive broadcast from EventsConsumer and forward to client."""
        await self.send(json.dumps(event["data"]))

    @database_sync_to_async
    def _get_nearby_anchors(self, lat: float, lng: float) -> list:
        from apps.anchors.models import Anchor
        from apps.core.geospatial import get_nearby_queryset
        from django.conf import settings

        radius = settings.QREVENTS_HUNT["NEARBY_RADIUS_METERS"]
        qs = get_nearby_queryset(
            Anchor.objects.filter(is_active=True),
            lat, lng, radius
        )[:20]

        return [
            {
                "id": str(a.id),
                "type": a.anchor_type,
                "title": a.title,
                "lat": a.latitude,
                "lng": a.longitude,
                "radius": a.radius,
                "rarity": a.rarity,
                "xp": a.xp_reward,
                "asset_url": a.asset_url,
            }
            for a in qs
            if a.is_currently_active
        ]
