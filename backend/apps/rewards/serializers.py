from rest_framework import serializers
from .models import Reward, RewardIssuance

class RewardSerializer(serializers.ModelSerializer):
    is_available = serializers.BooleanField(read_only=True)
    class Meta:
        model  = Reward
        fields = ("id","organization","campaign","title","description","reward_type",
                  "terms","value","currency","total_quantity","remaining_quantity",
                  "total_redeemed","valid_from","valid_until","redemption_method",
                  "coupon_ttl_days","is_active","is_featured","is_available","created_at")
        read_only_fields = ("id","total_redeemed","created_at")

class RewardIssuanceSerializer(serializers.ModelSerializer):
    reward_title = serializers.CharField(source="reward.title", read_only=True)
    class Meta:
        model  = RewardIssuance
        fields = ("id","reward","reward_title","user","coupon","anchor","campaign","created_at")
        read_only_fields = ("id","created_at")
