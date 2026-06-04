"""apps/loyalty/serializers.py"""
from rest_framework import serializers
from .models import StampCard, Coupon, CashbackWallet, Membership


class StampCardSerializer(serializers.ModelSerializer):
    progress_pct = serializers.FloatField(read_only=True)
    is_double_stamp_active = serializers.BooleanField(read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)
    business_logo = serializers.ImageField(source="business.logo", read_only=True)

    class Meta:
        model = StampCard
        fields = (
            "id", "business", "business_name", "business_logo",
            "stamps_required", "current_stamps", "completion_reward_description",
            "times_completed", "is_active",
            "double_stamp_days", "double_stamp_start_hour", "double_stamp_end_hour",
            "progress_pct", "is_double_stamp_active",
            "created_at", "updated_at",
        )
        read_only_fields = ("id", "current_stamps", "times_completed", "created_at", "updated_at")


class CouponSerializer(serializers.ModelSerializer):
    is_valid = serializers.BooleanField(read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)

    class Meta:
        model = Coupon
        fields = (
            "id", "code", "title", "description", "discount_type", "discount_value",
            "business", "business_name",
            "expires_at", "is_redeemed", "redeemed_at", "is_valid",
            "created_at",
        )
        read_only_fields = ("id", "code", "is_redeemed", "redeemed_at", "created_at")


class RedeemCouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=32)
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)


class CashbackWalletSerializer(serializers.ModelSerializer):
    business_name = serializers.CharField(source="business.name", read_only=True)

    class Meta:
        model = CashbackWallet
        fields = ("id", "business", "business_name", "pending_balance", "total_earned", "total_redeemed")
        read_only_fields = ("id", "pending_balance", "total_earned", "total_redeemed")


class MembershipSerializer(serializers.ModelSerializer):
    is_currently_valid = serializers.BooleanField(read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)

    class Meta:
        model = Membership
        fields = (
            "id", "business", "business_name",
            "tier_name", "price_monthly", "benefits",
            "is_active", "started_at", "expires_at", "auto_renew",
            "is_currently_valid",
        )
        read_only_fields = ("id", "started_at")
