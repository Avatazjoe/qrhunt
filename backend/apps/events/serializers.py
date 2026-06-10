from rest_framework import serializers
from .models import GameEvent

class GameEventSerializer(serializers.ModelSerializer):
    class Meta:
        model  = GameEvent
        fields = ("id","event_type","user","organization","campaign","session_id",
                  "payload","occurred_at","platform","created_at")
        read_only_fields = fields   # immutable — no writes via API
