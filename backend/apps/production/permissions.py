"""Organization-scoped permission for Products and Product_Families (design.md, R-12).

A view declares ``required_roles`` like ``HasSiteRole`` and, for unsafe methods, defines
``get_organization_for_create(request)`` returning the Organization id named by the body (or, on an
idempotent replay, by the stored response). The Organization is never trusted: it must be one of the
Organizations of the caller's Accessible_Sites, and the caller must hold a required role at an active
Site of it. Safe methods are allowed, and the view's queryset is restricted with
``filter_to_accessible_organizations``.
"""

import uuid

from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.models import UserSiteRole
from apps.accounts.scoping import accessible_site_ids
from apps.organizations.models import Site


def accessible_organization_ids(user):
    """Ids of the Organizations of the user's Accessible_Sites."""
    return set(Site.objects.filter(pk__in=accessible_site_ids(user)).values_list("organization_id", flat=True))


def filter_to_accessible_organizations(queryset, user, organization_field="organization"):
    return queryset.filter(**{f"{organization_field}__in": accessible_organization_ids(user)})


def roles_in_organization(user, organization_id):
    """Role names the user holds at active Sites of the Organization."""
    return set(
        UserSiteRole.objects.filter(
            user=user, site__is_active=True, site__organization_id=organization_id
        ).values_list("role__name", flat=True)
    )


def _to_uuid(value):
    value = getattr(value, "pk", value)
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None


class HasOrganizationRole(BasePermission):
    message = "You do not have access to this organization or lack the required role."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if request.method in SAFE_METHODS:
            return True

        mapping = getattr(view, "required_roles", None) or {}
        required = set(mapping.get(request.method.upper()) or mapping.get("*") or ())
        hook = getattr(view, "get_organization_for_create", None)
        resolved = hook(request) if hook is not None else None
        organization_id = _to_uuid(resolved) if resolved is not None else None
        if organization_id is None:
            return False  # fail closed
        if organization_id not in accessible_organization_ids(user):
            return False
        return not required or bool(roles_in_organization(user, organization_id) & required)
