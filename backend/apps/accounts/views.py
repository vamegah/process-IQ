import uuid

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Role, User
from .permissions import IsAdministratorAtAnySite, administrator_site_ids
from .serializers import MeSerializer, RoleSerializer, UserListSerializer


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: MeSerializer})
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class RoleListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = RoleSerializer
    queryset = Role.objects.order_by("name")

    @extend_schema(responses={200: RoleSerializer(many=True)})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class UserListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated, IsAdministratorAtAnySite]
    serializer_class = UserListSerializer
    ordering_fields = ["email", "full_name"]
    ordering = ["email"]

    def get_queryset(self):
        admin_sites = administrator_site_ids(self.request.user)
        raw = self.request.query_params.get("site_id")
        if raw is not None:
            try:
                site_id = uuid.UUID(raw)
            except ValueError:
                raise ValidationError({"site_id": ["Must be a valid UUID."]})
            if site_id not in admin_sites:
                raise PermissionDenied()
            admin_sites = {site_id}
        qs = User.objects.filter(site_roles__site_id__in=admin_sites).distinct().order_by("email")
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            value = is_active.strip().lower()
            if value not in {"true", "false"}:
                raise ValidationError({"is_active": ["Must be true or false."]})
            qs = qs.filter(is_active=value == "true")
        return qs

    @extend_schema(
        parameters=[
            OpenApiParameter("site_id", str, description="Restrict to one Site where the caller is Administrator."),
            OpenApiParameter("is_active", bool),
        ],
        responses={200: UserListSerializer(many=True)},
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
