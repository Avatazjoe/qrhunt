"""apps/businesses/serializers.py"""
from rest_framework import serializers
from rest_framework_gis.serializers import GeoFeatureModelSerializer
from .models import Business


class BusinessSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    distance_m = serializers.FloatField(read_only=True, required=False)

    class Meta:
        model = Business
        fields = (
            "id", "name", "slug", "description", "category",
            "latitude", "longitude", "address", "neighborhood", "city",
            "phone", "website", "instagram_handle",
            "logo", "cover_image",
            "subscription_tier", "is_active", "is_verified",
            "opening_hours",
            "total_anchor_claims", "total_coupon_redemptions",
            "distance_m",
        )
        read_only_fields = ("id", "slug", "is_verified", "total_anchor_claims", "total_coupon_redemptions")


class BusinessCreateSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)

    class Meta:
        model = Business
        fields = (
            "name", "description", "category",
            "latitude", "longitude", "address", "neighborhood", "city", "postal_code",
            "phone", "email", "website", "instagram_handle",
            "logo", "cover_image", "opening_hours",
        )

    def create(self, validated_data):
        from django.contrib.gis.geos import Point
        from django.utils.text import slugify
        lat = validated_data.pop("latitude")
        lng = validated_data.pop("longitude")
        name = validated_data["name"]
        slug = slugify(name)
        counter = 1
        original = slug
        while Business.objects.filter(slug=slug).exists():
            slug = f"{original}-{counter}"
            counter += 1
        validated_data["location"] = Point(lng, lat, srid=4326)
        validated_data["slug"] = slug
        validated_data["owner"] = self.context["request"].user
        return Business.objects.create(**validated_data)


class NearbyBusinessSerializer(serializers.ModelSerializer):
    """Lightweight serializer for map pins."""
    latitude = serializers.FloatField(read_only=True)
    longitude = serializers.FloatField(read_only=True)
    distance_m = serializers.FloatField(read_only=True)

    class Meta:
        model = Business
        fields = ("id", "name", "category", "latitude", "longitude", "distance_m", "logo")
