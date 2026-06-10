"""apps/businesses/views.py"""
from django.contrib.gis.geos import Point
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from apps.core.permissions import IsBusinessOwner
from apps.core.geospatial import make_point, get_nearby_queryset
from .models import Business
from .serializers import BusinessSerializer, BusinessCreateSerializer, NearbyBusinessSerializer


class BusinessViewSet(viewsets.ModelViewSet):
    queryset = Business.objects.filter(is_active=True).select_related("owner")
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return BusinessCreateSerializer
        return BusinessSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve", "nearby"):
            return [AllowAny()]
        if self.action in ("update", "partial_update", "destroy"):
            return [IsAuthenticated(), IsBusinessOwner()]
        return [IsAuthenticated()]

    @action(detail=False, methods=["get"], permission_classes=[AllowAny])
    def nearby(self, request):
        """
        GET /businesses/nearby/?lat=40.41&lng=-3.70&radius=500
        Returns businesses sorted by distance (closest first).
        """
        lat = request.query_params.get("lat")
        lng = request.query_params.get("lng")
        radius = int(request.query_params.get("radius", 500))
        radius = min(radius, 5000)  # cap at 5km

        if not lat or not lng:
            return Response(
                {"error": "lat and lng query parameters are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_point = make_point(float(lat), float(lng))
        qs = (
            Business.objects.filter(is_active=True)
            .filter(location__dwithin=(user_point, D(m=radius)))
            .annotate(distance_m=Distance("location", user_point))
            .order_by("distance_m")
        )
        serializer = NearbyBusinessSerializer(qs, many=True)
        return Response({"count": qs.count(), "results": serializer.data})

    @action(detail=False, methods=["get"], url_path="mine")
    def my_businesses(self, request):
        qs = Business.objects.filter(owner=request.user)
        serializer = BusinessSerializer(qs, many=True)
        return Response(serializer.data)
