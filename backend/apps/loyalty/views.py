"""apps/loyalty/views.py"""
import logging
from django.db import transaction
from django.utils import timezone
from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.core.exceptions import GeofenceValidationError
from apps.core.geospatial import is_within_radius
from .models import StampCard, Coupon, CashbackWallet, Membership
from .serializers import (
    StampCardSerializer, CouponSerializer, RedeemCouponSerializer,
    CashbackWalletSerializer, MembershipSerializer,
)

logger = logging.getLogger(__name__)


class WalletView(generics.RetrieveAPIView):
    """
    GET /loyalty/wallet/
    Returns the full user wallet: stamps, coupons, cashback, memberships.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        stamps = StampCard.objects.filter(user=user, is_active=True).select_related("business")
        coupons = Coupon.objects.filter(user=user, is_redeemed=False, expires_at__gt=timezone.now()).select_related("business")
        cashback = CashbackWallet.objects.filter(user=user, pending_balance__gt=0).select_related("business")
        memberships = Membership.objects.filter(user=user, is_active=True).select_related("business")

        return Response({
            "stamps": StampCardSerializer(stamps, many=True).data,
            "coupons": CouponSerializer(coupons, many=True).data,
            "cashback": CashbackWalletSerializer(cashback, many=True).data,
            "memberships": MembershipSerializer(memberships, many=True).data,
        })


class StampCardViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StampCardSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return StampCard.objects.filter(user=self.request.user).select_related("business")


class CouponViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CouponSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Coupon.objects.filter(user=self.request.user).select_related("business")

    @action(
        detail=False,
        methods=["post"],
        url_path="redeem",
        throttle_classes=[ScopedRateThrottle],
        throttle_scope="coupon_redeem",
    )
    def redeem(self, request):
        """
        POST /loyalty/coupons/redeem/
        { "code": "X8K2M1P3", "latitude": 40.41, "longitude": -3.70 }

        Validates the coupon, checks geofence, marks as redeemed atomically.
        """
        serializer = RedeemCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data["code"]
        user_lat = serializer.validated_data["latitude"]
        user_lng = serializer.validated_data["longitude"]

        with transaction.atomic():
            try:
                coupon = Coupon.objects.select_for_update().get(
                    code=code,
                    user=request.user,
                    is_redeemed=False,
                )
            except Coupon.DoesNotExist:
                return Response(
                    {"error": "Coupon not found or already used."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if not coupon.is_valid:
                return Response(
                    {"error": "This coupon has expired."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Geofence: user must be within 50m of the business
            biz = coupon.business
            if not is_within_radius(user_lat, user_lng, biz.latitude, biz.longitude, 50):
                raise GeofenceValidationError(detail="You must be inside the venue to redeem this coupon.")

            coupon.is_redeemed = True
            coupon.redeemed_at = timezone.now()
            coupon.save(update_fields=["is_redeemed", "redeemed_at"])

            # Update business analytics
            biz.total_coupon_redemptions += 1
            biz.save(update_fields=["total_coupon_redemptions"])

        logger.info("Coupon redeemed: code=%s user=%s", code, request.user.email)
        return Response(
            {"message": "Coupon redeemed!", "coupon": CouponSerializer(coupon).data},
            status=status.HTTP_200_OK,
        )


class CashbackViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CashbackWalletSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CashbackWallet.objects.filter(user=self.request.user).select_related("business")


class MembershipViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Membership.objects.filter(user=self.request.user).select_related("business")
