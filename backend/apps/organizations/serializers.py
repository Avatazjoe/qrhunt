from rest_framework import serializers
from .models import Organization, OrganizationMember

class OrganizationSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(source="members.count", read_only=True)
    class Meta:
        model  = Organization
        fields = ("id","name","slug","logo","website","description","plan",
                  "is_active","is_verified","primary_city","primary_country",
                  "max_campaigns","max_anchors","member_count","created_at")
        read_only_fields = ("id","slug","is_verified","created_at")

class OrganizationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Organization
        fields = ("name","website","description","primary_city","primary_country")
    def create(self, validated_data):
        org = Organization.objects.create(owner=self.context["request"].user, **validated_data)
        OrganizationMember.objects.create(
            organization=org, user=self.context["request"].user,
            role=OrganizationMember.RoleChoices.OWNER
        )
        return org

class OrganizationMemberSerializer(serializers.ModelSerializer):
    email    = serializers.EmailField(source="user.email", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    class Meta:
        model  = OrganizationMember
        fields = ("id","user","email","username","role","is_active","created_at")
        read_only_fields = ("id","created_at")
