from rest_framework import serializers
from .models import Asset

class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Asset
        fields = ("id","name","asset_type","file_url","thumbnail_url",
                  "file_size_bytes","mime_type","polygon_count","scale_default",
                  "is_public","usage_count","created_at")
        read_only_fields = ("id","usage_count","created_at")
