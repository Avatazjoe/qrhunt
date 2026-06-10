from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import NotificationLog

class NotificationLogListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return NotificationLog.objects.filter(user=self.request.user).order_by("-created_at")[:50]
    def list(self, request, *args, **kwargs):
        from rest_framework import serializers
        class S(serializers.ModelSerializer):
            class Meta:
                model = NotificationLog
                fields = ("id","title","body","notification_type","was_sent","created_at")
        return Response(S(self.get_queryset(), many=True).data)
