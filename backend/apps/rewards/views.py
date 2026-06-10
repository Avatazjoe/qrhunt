from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Reward
from .serializers import RewardSerializer

class RewardViewSet(viewsets.ModelViewSet):
    serializer_class   = RewardSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields   = ["reward_type","is_active","campaign","organization"]

    def get_queryset(self):
        user    = self.request.user
        org_ids = user.org_memberships.filter(is_active=True).values_list("organization_id", flat=True)
        return Reward.objects.filter(organization_id__in=org_ids)
