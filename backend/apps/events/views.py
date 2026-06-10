from rest_framework import generics
from rest_framework.permissions import IsAdminUser
from .models import GameEvent
from .serializers import GameEventSerializer

class GameEventListView(generics.ListAPIView):
    serializer_class   = GameEventSerializer
    permission_classes = [IsAdminUser]
    filterset_fields   = ["event_type","campaign","user"]
    def get_queryset(self):
        return GameEvent.objects.order_by("-occurred_at")[:500]
