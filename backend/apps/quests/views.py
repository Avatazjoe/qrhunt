from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Quest
from .serializers import QuestSerializer

class QuestViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Quest.objects.filter(is_active=True)
    serializer_class = QuestSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["quest_type", "faction_restriction"]
    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx
