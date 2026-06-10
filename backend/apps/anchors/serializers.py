"""apps/anchors/serializers.py"""
from rest_framework import serializers
from .models import Anchor, AnchorClaim


class AnchorSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    is_currently_active = serializers.BooleanField(read_only=True)
    distance_m = serializers.FloatField(read_only=True, required=False)
    already_claimed = serializers.SerializerMethodField()

    campaign_title = serializers.CharField(source="campaign.title", read_only=True, default=None)
    asset_file_url = serializers.URLField(source="asset.file_url", read_only=True, default=None)

    class Meta:
        model = Anchor
        fields = (
            "id", "anchor_type", "subtype", "title", "description",
            "latitude", "longitude", "radius", "rarity",
            "xp_reward", "active_from", "active_until",
            "is_active", "is_currently_active",
            "max_claims", "remaining_claims", "total_claims",
            "asset_url", "asset_scale", "thumbnail_url",
            "asset", "asset_file_url",
            "business", "story_fragment",
            "campaign", "campaign_title",
            "city", "country", "capabilities",
            "distance_m", "already_claimed",
        )
        read_only_fields = ("id", "total_claims", "geohash", "campaign_title", "asset_file_url")

    def get_already_claimed(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return AnchorClaim.objects.filter(anchor=obj, user=request.user).exists()


class AnchorCreateSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)

    class Meta:
        model = Anchor
        fields = (
            "anchor_type", "subtype", "title", "description",
            "latitude", "longitude", "radius", "rarity",
            "xp_reward", "active_from", "active_until",
            "max_claims", "asset_url", "asset_scale",
            "asset", "business", "story_fragment",
            "campaign", "city", "country", "capabilities",
        )

    def create(self, validated_data):
        from django.contrib.gis.geos import Point
        lat = validated_data.pop("latitude")
        lng = validated_data.pop("longitude")
        validated_data["location"] = Point(lng, lat, srid=4326)
        return Anchor.objects.create(**validated_data)


class ClaimAnchorSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)
    device_id = serializers.CharField(max_length=200, required=False, default="")


class AnchorClaimSerializer(serializers.ModelSerializer):
    anchor_title = serializers.CharField(source="anchor.title", read_only=True)
    anchor_type = serializers.CharField(source="anchor.anchor_type", read_only=True)

    class Meta:
        model = AnchorClaim
        fields = (
            "id", "anchor", "anchor_title", "anchor_type",
            "status", "xp_awarded", "claim_lat", "claim_lng",
            "distance_at_claim_m", "created_at",
        )


class NearbyAnchorSerializer(serializers.ModelSerializer):
    """Lightweight serializer for map/AR rendering — minimal payload."""
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    distance_m = serializers.FloatField(read_only=True, required=False)

    class Meta:
        model = Anchor
        fields = (
            "id", "anchor_type", "title", "latitude", "longitude",
            "radius", "rarity", "xp_reward",
            "asset_url", "asset_scale", "thumbnail_url",
            "city", "country", "capabilities",
            "campaign",
            "distance_m",
        )
