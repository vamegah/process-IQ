import uuid

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import HasSiteRole, filter_to_accessible_sites
from config.common.idempotency import IDEMPOTENCY_HEADER, IdempotentCreateMixin, stored_response

from .models import ProductionLine, Workstation
from .serializers import ProductionLineSerializer, WorkstationSerializer

WRITE_ROLES = ["Manufacturing Engineer", "Administrator"]

IDEMPOTENCY_PARAMETER = OpenApiParameter(
    name=IDEMPOTENCY_HEADER,
    type=str,
    location=OpenApiParameter.HEADER,
    required=False,
    description="Repeats with the same key from the same user replay the first response for 24 hours.",
)
SITE_ID_PARAMETER = OpenApiParameter(
    name="site_id", type=str, location=OpenApiParameter.QUERY, required=False, description="Restrict to one site."
)


def _required_uuid(request, field):
    """Parse a required parent id from the body; a missing or malformed value is a 400, not a 403."""
    raw = request.data.get(field) if hasattr(request.data, "get") else None
    if raw in (None, ""):
        raise ValidationError({field: ["This field is required."]})
    try:
        return uuid.UUID(str(raw))
    except (ValueError, TypeError, AttributeError):
        raise ValidationError({field: ["Must be a valid UUID."]})


class _SiteScopedListCreateView(IdempotentCreateMixin, generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated, HasSiteRole]
    required_roles = {"POST": WRITE_ROLES}
    site_field = "site"

    def get_queryset(self):
        qs = filter_to_accessible_sites(self.queryset, self.request.user, site_field=self.site_field)
        site_id = self.request.query_params.get("site_id")
        if site_id is not None:  # HasSiteRole already returned 403 for an inaccessible or malformed id
            qs = qs.filter(**{self.site_field: site_id})
        return qs


class ProductionLineListCreateView(_SiteScopedListCreateView):
    """List lines at the caller's Accessible_Sites; create a line (Manufacturing Engineer or Administrator)."""

    serializer_class = ProductionLineSerializer
    queryset = ProductionLine.objects.select_related("site", "department")
    filterset_fields = ["status", "department"]
    ordering_fields = ["name", "status", "created_at"]
    ordering = ["name", "id"]

    def get_site_for_create(self, request):
        """Site named in the body (POST only), checked by HasSiteRole.

        On a repeat whose Idempotency-Key has a stored response, the body is not parsed and the
        site of the original response is returned, so HasSiteRole checks the current user's access
        and role at the original site and create() can replay.
        Otherwise a missing or malformed `site` raises a 400 here, because HasSiteRole would
        deny the request (403) when no site can be resolved. An unknown site id is returned
        as is and is denied with 403, the same as an inaccessible site.
        """
        if request.method != "POST":
            return None
        stored = stored_response(request)
        if stored is not None:
            return stored["data"]["site_id"]
        return _required_uuid(request, "site")

    @extend_schema(parameters=[SITE_ID_PARAMETER], responses={200: ProductionLineSerializer(many=True)})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        parameters=[IDEMPOTENCY_PARAMETER],
        request=ProductionLineSerializer,
        responses={201: ProductionLineSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class WorkstationListCreateView(_SiteScopedListCreateView):
    """List workstations at the caller's Accessible_Sites, ordered by sequence; create a workstation."""

    serializer_class = WorkstationSerializer
    queryset = Workstation.objects.select_related("production_line", "production_line__site")
    site_field = "production_line__site"
    filterset_fields = ["status", "production_line"]
    ordering_fields = ["name", "sequence", "created_at"]
    ordering = ["production_line_id", "sequence"]

    def get_site_for_create(self, request):
        """Site of the production line named in the body (POST only), checked by HasSiteRole.

        On a repeat whose Idempotency-Key has a stored response, the body is not parsed and the
        `site_id` of the original response is returned, so HasSiteRole checks the current user's
        access and role at the original site and create() can replay.
        Otherwise a missing, malformed or unknown `production_line` raises a 400 with that field key
        (Requirement 5.2) instead of the 403 HasSiteRole gives when no site can be resolved.
        """
        if request.method != "POST":
            return None
        stored = stored_response(request)
        if stored is not None:
            return stored["data"]["site_id"]
        line_id = _required_uuid(request, "production_line")
        site_id = ProductionLine.objects.filter(pk=line_id).values_list("site_id", flat=True).first()
        if site_id is None:
            raise ValidationError({"production_line": ["Production line does not exist."]})
        return site_id

    @extend_schema(parameters=[SITE_ID_PARAMETER], responses={200: WorkstationSerializer(many=True)})
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        parameters=[IDEMPOTENCY_PARAMETER],
        request=WorkstationSerializer,
        responses={201: WorkstationSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
