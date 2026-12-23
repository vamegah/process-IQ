from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import filter_to_accessible_sites

from .models import Site
from .serializers import SiteSerializer


class SiteListView(generics.ListAPIView):
    """The caller's Accessible_Sites only (Requirement 3.1)."""

    permission_classes = [IsAuthenticated]
    serializer_class = SiteSerializer
    ordering_fields = ["name"]
    ordering = ["name"]

    def get_queryset(self):
        qs = Site.objects.select_related("organization")
        return filter_to_accessible_sites(qs, self.request.user, site_field="id").order_by("name", "id")

    @extend_schema(responses={200: SiteSerializer(many=True)})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
