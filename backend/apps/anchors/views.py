"""
apps/anchors/views.py
Core gameplay API. The claim endpoint uses select_for_update()
to prevent race conditions under concurrent load.
"""
import logging
from django.db import transaction
from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.core.exceptions import (
    GeofenceValidationError, RewardExhaustedError,
    AlreadyClaimedError, AnchorNotActiveError,
)
from apps.core.geospatial import make_point, get_nearby_queryset, is_within_radius
from apps.users.models import UserProfile
from apps.events.tasks import emit_game_event
from .models import Anchor, AnchorClaim
from .serializers import (
    AnchorSerializer, AnchorCreateSerializer,
    ClaimAnchorSerializer, AnchorClaimSerializer,
    NearbyAnchorSerializer,
)

logger = logging.getLogger(__name__)

HUNT_SETTINGS = settings.QREVENTS_HUNT


class AnchorViewSet(viewsets.ModelViewSet):
    queryset = Anchor.objects.filter(is_active=True).select_related("business", "story_fragment")

    def get_serializer_class(self):
        if self.action == "create":
            return AnchorCreateSerializer
        if self.action == "nearby":
            return NearbyAnchorSerializer
        return AnchorSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def nearby(self, request):
        """
        GET /anchors/nearby/?lat=40.41&lng=-3.70&radius=200
        Returns active anchors within radius, sorted by distance.
        Used by both the map view and the AR engine to spawn entities.
        """
        lat = request.query_params.get("lat")
        lng = request.query_params.get("lng")
        radius = int(request.query_params.get("radius", HUNT_SETTINGS["NEARBY_RADIUS_METERS"]))
        radius = min(radius, 2000)  # safety cap at 2km

        if not lat or not lng:
            return Response(
                {"error": "lat and lng are required query parameters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_point = make_point(float(lat), float(lng))

        qs = (
            Anchor.objects
            .filter(is_active=True)
            .filter(location__dwithin=(user_point, D(m=radius)))
            .annotate(distance_m=Distance("location", user_point))
            .order_by("distance_m")
            .select_related("business")
            [:HUNT_SETTINGS["MAX_NEARBY_ANCHORS"]]
        )

        # Filter out time-expired anchors in Python (avoids extra DB round-trip)
        active_anchors = [a for a in qs if a.is_currently_active]

        serializer = NearbyAnchorSerializer(active_anchors, many=True)
        return Response({
            "count": len(active_anchors),
            "radius_m": radius,
            "results": serializer.data,
        })

    @action(
        detail=True,
        methods=["post"],
        url_path="claim",
        throttle_classes=[ScopedRateThrottle],
        throttle_scope="reward_claim",
    )
    def claim(self, request, pk=None):
        """
        POST /anchors/{id}/claim/
        { "latitude": 40.41, "longitude": -3.70 }

        Critical path — uses select_for_update() to prevent race conditions
        when multiple users simultaneously claim the last remaining reward.
        """
        serializer = ClaimAnchorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_lat = serializer.validated_data["latitude"]
        user_lng = serializer.validated_data["longitude"]
        device_id = serializer.validated_data.get("device_id", "")

        with transaction.atomic():
            # Lock the row for the duration of the transaction
            try:
                anchor = Anchor.objects.select_for_update().get(pk=pk, is_active=True)
            except Anchor.DoesNotExist:
                raise AnchorNotActiveError()

            # 1) Check anchor is still active
            if not anchor.is_currently_active:
                raise AnchorNotActiveError()

            # 2) Check geofence — user must be within claim radius
            claim_radius = anchor.radius + 10  # +10m server-side tolerance
            if not is_within_radius(user_lat, user_lng, anchor.latitude, anchor.longitude, claim_radius):
                raise GeofenceValidationError(
                    detail=f"You must be within {anchor.radius}m of the anchor to claim it."
                )

            # 3) Prevent double claim
            if AnchorClaim.objects.filter(anchor=anchor, user=request.user).exists():
                raise AlreadyClaimedError()

            # 4) Check inventory
            if anchor.max_claims is not None:
                if anchor.remaining_claims is None or anchor.remaining_claims <= 0:
                    raise RewardExhaustedError()
                anchor.remaining_claims -= 1

            anchor.total_claims += 1
            anchor.save(update_fields=["remaining_claims", "total_claims"])

            # 5) Record the claim
            distance_m = is_within_radius.__module__  # dummy; compute real distance
            from apps.core.geospatial import calculate_distance_m
            actual_distance = calculate_distance_m(
                user_lat, user_lng, anchor.latitude, anchor.longitude
            )

            claim = AnchorClaim.objects.create(
                anchor=anchor,
                user=request.user,
                status=AnchorClaim.ClaimStatus.CONFIRMED,
                claim_lat=user_lat,
                claim_lng=user_lng,
                distance_at_claim_m=actual_distance,
                xp_awarded=anchor.xp_reward,
                device_id=device_id,
            )

            # 6) Award XP
            profile, _ = UserProfile.objects.get_or_create(user=request.user)
            profile.xp += anchor.xp_reward
            profile.anchors_discovered += 1
            profile.save(update_fields=["xp", "anchors_discovered"])

        # 7) Fire async side-effects (outside transaction to avoid blocking)
        emit_game_event.delay(
            event_type="anchor_claimed",
            user_id=str(request.user.id),
            campaign_id=str(anchor.campaign_id) if anchor.campaign_id else None,
            organization_id=str(anchor.business.organization_id)
                if anchor.business_id and anchor.business.organization_id else None,
            payload={
                "anchor_id":   str(anchor.id),
                "anchor_type": anchor.anchor_type,
                "rarity":      anchor.rarity,
                "xp":          anchor.xp_reward,
                "business_id": str(anchor.business_id) if anchor.business_id else None,
                "campaign_id": str(anchor.campaign_id) if anchor.campaign_id else None,
            },
            lat=user_lat,
            lng=user_lng,
        )

        # 8) Trigger loyalty logic if this is a stamp anchor
        if anchor.anchor_type == Anchor.AnchorType.LOYALTY_STAMP and anchor.business_id:
            from apps.loyalty.tasks import process_stamp_claim
            process_stamp_claim.delay(
                user_id=str(request.user.id),
                business_id=str(anchor.business_id),
                anchor_id=str(anchor.id),
            )

        logger.info(
            "Anchor claimed: user=%s anchor=%s xp=%d distance=%.1fm",
            request.user.email, anchor.title, anchor.xp_reward, actual_distance,
        )

        return Response(
            {
                "message": "Reward claimed!",
                "claim_id": str(claim.id),
                "xp_awarded": anchor.xp_reward,
                "new_total_xp": profile.xp,
                "anchor_type": anchor.anchor_type,
                "distance_m": round(actual_distance, 1),
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"], url_path="my-claims")
    def my_claims(self, request):
        claims = (
            AnchorClaim.objects
            .filter(user=request.user)
            .select_related("anchor")
            .order_by("-created_at")
        )
        serializer = AnchorClaimSerializer(claims, many=True)
        return Response({"count": claims.count(), "results": serializer.data})
