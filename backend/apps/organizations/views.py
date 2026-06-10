from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Organization, OrganizationMember
from .serializers import OrganizationSerializer, OrganizationCreateSerializer, OrganizationMemberSerializer

class OrganizationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return Organization.objects.filter(members__user=self.request.user, members__is_active=True)
    def get_serializer_class(self):
        return OrganizationCreateSerializer if self.action == "create" else OrganizationSerializer

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        org  = self.get_object()
        data = OrganizationMemberSerializer(org.members.select_related("user"), many=True).data
        return Response(data)
