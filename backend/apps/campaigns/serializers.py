from rest_framework import serializers
from .models import Campaign, CampaignAnchor

class CampaignAnchorSerializer(serializers.ModelSerializer):
    anchor_title = serializers.CharField(source="anchor.title", read_only=True)
    anchor_type  = serializers.CharField(source="anchor.anchor_type", read_only=True)
    anchor_lat   = serializers.FloatField(source="anchor.latitude", read_only=True)
    anchor_lng   = serializers.FloatField(source="anchor.longitude", read_only=True)
    class Meta:
        model  = CampaignAnchor
        fields = ("id","anchor","anchor_title","anchor_type","anchor_lat","anchor_lng",
                  "order","xp_override","is_featured")

class CampaignSerializer(serializers.ModelSerializer):
    is_active       = serializers.BooleanField(read_only=True)
    anchor_count    = serializers.IntegerField(source="campaign_anchors.count", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model  = Campaign
        fields = ("id","organization","organization_name","title","description",
                  "campaign_type","status","starts_at","ends_at",
                  "city","country","max_total_claims","total_claims",
                  "impression_count","unique_users","conversion_rate",
                  "is_active","anchor_count","created_at")
        read_only_fields = ("id","total_claims","impression_count","unique_users",
                            "conversion_rate","created_at")

class CampaignCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Campaign
        fields = ("organization","title","description","campaign_type",
                  "starts_at","ends_at","city","country","max_total_claims")
