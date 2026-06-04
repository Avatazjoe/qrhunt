"""apps/users/serializers.py"""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import UserProfile, UserBadge

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ("email", "username", "password", "password_confirm", "date_of_birth", "preferred_language")
        extra_kwargs = {
            "email": {"required": True},
            "username": {"required": True},
        }

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data["email"],
            username=validated_data["username"],
            password=validated_data["password"],
            date_of_birth=validated_data.get("date_of_birth"),
            preferred_language=validated_data.get("preferred_language", "es"),
        )
        return user


class UserBadgeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserBadge
        fields = ("id", "badge_key", "badge_name", "badge_emoji", "earned_at")


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = (
            "xp",
            "total_distance_walked_m",
            "anchors_discovered",
            "routes_completed",
            "quests_completed",
            "referral_count",
            "referral_code",
            "current_streak_days",
            "longest_streak_days",
        )
        read_only_fields = (
            "xp", "total_distance_walked_m", "anchors_discovered",
            "routes_completed", "quests_completed", "referral_count",
            "referral_code", "current_streak_days", "longest_streak_days",
        )


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    badges = UserBadgeSerializer(many=True, read_only=True)
    level = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id", "email", "username", "faction", "avatar",
            "date_of_birth", "preferred_language", "accepts_marketing",
            "is_verified", "level", "profile", "badges",
        )
        read_only_fields = ("id", "email", "is_verified", "level")


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("username", "faction", "avatar", "preferred_language", "accepts_marketing", "date_of_birth")


class UpdateOneSignalPlayerIdSerializer(serializers.Serializer):
    player_id = serializers.CharField(max_length=256)


class UpdateLocationSerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Add extra claims to JWT payload."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["username"] = user.username
        token["faction"] = user.faction
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data
