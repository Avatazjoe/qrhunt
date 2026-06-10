from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import StoryFragment
from .serializers import StoryFragmentSerializer

class StoryFragmentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StoryFragment.objects.filter(is_published=True)
    serializer_class = StoryFragmentSerializer
    permission_classes = [AllowAny]
    filterset_fields = ["faction", "neighborhood"]
