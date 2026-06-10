from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Campaign, CampaignAnchor
from .serializers import CampaignSerializer, CampaignCreateSerializer, CampaignAnchorSerializer

class CampaignViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends    = [DjangoFilterBackend]
    filterset_fields   = ["status","campaign_type","city","organization"]

    def get_queryset(self):
        user    = self.request.user
        org_ids = user.org_memberships.filter(is_active=True).values_list("organization_id", flat=True)
        return Campaign.objects.filter(organization_id__in=org_ids).select_related("organization")

    def get_serializer_class(self):
        return CampaignCreateSerializer if self.action == "create" else CampaignSerializer

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def active(self, request):
        """Public endpoint: GET /campaigns/active/?city=Madrid"""
        city = request.query_params.get("city", "Madrid")
        qs   = Campaign.objects.filter(status=Campaign.StatusChoices.ACTIVE, city=city)
        return Response(CampaignSerializer(qs, many=True).data)

    @action(detail=True, methods=["get","post"], url_path="anchors")
    def manage_anchors(self, request, pk=None):
        campaign = self.get_object()
        if request.method == "GET":
            links = campaign.campaign_anchors.select_related("anchor")
            return Response(CampaignAnchorSerializer(links, many=True).data)
        # POST: add anchor to campaign
        s = CampaignAnchorSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        s.save(campaign=campaign)
        return Response(s.data, status=status.HTTP_201_CREATED)
