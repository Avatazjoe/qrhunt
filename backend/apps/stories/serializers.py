from rest_framework import serializers
from .models import StoryFragment

class StoryFragmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoryFragment
        fields = ("id", "title", "content", "audio_url", "image_url",
                  "faction", "order_in_arc", "neighborhood", "is_published", "created_at")
