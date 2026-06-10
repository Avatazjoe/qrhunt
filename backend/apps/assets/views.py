from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from .models import Asset
from .serializers import AssetSerializer

class AssetViewSet(viewsets.ModelViewSet):
    serializer_class   = AssetSerializer
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend]
    filterset_fields   = ["asset_type", "is_public", "organization"]

    def get_queryset(self):
        user = self.request.user
        org_ids = user.org_memberships.filter(is_active=True).values_list("organization_id", flat=True)
        from django.db.models import Q
        return Asset.objects.filter(Q(is_public=True) | Q(organization_id__in=org_ids))

    def perform_create(self, serializer):
        org_id = self.request.data.get("organization")
        serializer.save(organization_id=org_id)
