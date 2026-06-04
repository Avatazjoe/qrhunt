from rest_framework import generics
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from .models import DailyMetrics

class DailyMetricsView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    def get(self, request, *args, **kwargs):
        metrics = DailyMetrics.objects.order_by("-date")[:30]
        data = [{"date": str(m.date), "dau": m.dau, "anchor_claims": m.anchor_claims,
                 "new_users": m.new_users, "coupon_redemptions": m.coupon_redemptions} for m in metrics]
        return Response(data)
