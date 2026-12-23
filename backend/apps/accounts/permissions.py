"""Site-scoped role permission (Requirements 3.2 to 3.5, 3.6).

A view declares ``required_roles`` as a dict of upper-case HTTP method -> iterable of role names.
A method absent from the dict falls back to the ``"*"`` key, and if that is absent too, the method
needs no specific role but the site must still be accessible.

The site is always resolved on the server:
  * object level: ``view.get_permission_site(obj)``, else ``view.site_lookup`` (dotted attribute path,
    e.g. ``"production_line.site"``), else ``obj.site`` / ``obj.site_id``;
  * request level: ``site_id`` from the query string, and ``view.get_site_for_create(request)`` when the
    view defines it (the hook derives the site from a parent object named in the body).

A resolved site that is not an Accessible_Site denies the request (403) before any queryset runs, so a
forbidden site never yields an empty list. When no site can be resolved at request level on a safe
method (a list without ``site_id``), the request is allowed and the view's ``get_queryset()`` must
filter with ``filter_to_accessible_sites``. An unsafe method that requires roles and has no resolvable
site is denied (fail closed).
"""

import uuid

from rest_framework.exceptions import ValidationError
from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.accounts.scoping import accessible_site_ids, roles_at_site


def _to_uuid(value):
    """Return a UUID for a Site instance, UUID or UUID string; None when not convertible."""
    value = getattr(value, "pk", value)
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None


def _dotted(obj, path):
    for part in path.split("."):
        obj = getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def filter_to_accessible_sites(queryset, user, site_field="site"):
    """Restrict a queryset to the user's Accessible_Sites. ``site_field`` may span relations ("a__site")."""
    return queryset.filter(**{f"{site_field}__in": accessible_site_ids(user)})


ADMINISTRATOR = "Administrator"


def administrator_site_ids(user):
    """Ids of active Sites where the user holds the Administrator role (ADR-009)."""
    from apps.accounts.models import UserSiteRole

    if not (user and user.is_authenticated and user.is_active):
        return set()
    return set(
        UserSiteRole.objects.filter(user=user, role__name=ADMINISTRATOR, site__is_active=True).values_list(
            "site_id", flat=True
        )
    )


class IsAdministratorAtAnySite(BasePermission):
    message = "Administrator role at at least one site is required."

    def has_permission(self, request, view):
        return bool(administrator_site_ids(request.user))


class HasSiteRole(BasePermission):
    message = "You do not have access to this site or lack the required role."

    @staticmethod
    def _required_roles(request, view):
        mapping = getattr(view, "required_roles", None) or {}
        roles = mapping.get(request.method.upper())
        if roles is None:
            roles = mapping.get("*")
        return set(roles or ())

    def _allowed_at_site(self, request, view, site_id):
        if site_id is None or site_id not in accessible_site_ids(request.user):
            return False
        required = self._required_roles(request, view)
        return not required or bool(roles_at_site(request.user, site_id) & required)

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False

        site_ids = []
        raw = request.query_params.get("site_id")
        if raw is not None:
            parsed = _to_uuid(raw)
            if parsed is None:
                raise ValidationError({"site_id": ["Must be a valid UUID."]})
            site_ids.append(parsed)

        hook = getattr(view, "get_site_for_create", None)
        if hook is not None:
            resolved = hook(request)
            if resolved is not None:
                parsed = _to_uuid(resolved)
                if parsed is None:
                    return False
                site_ids.append(parsed)

        if not site_ids:
            if request.method in SAFE_METHODS:
                return True
            return not self._required_roles(request, view)

        return all(self._allowed_at_site(request, view, site_id) for site_id in site_ids)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False

        hook = getattr(view, "get_permission_site", None)
        if hook is not None:
            site = hook(obj)
        elif getattr(view, "site_lookup", None):
            site = _dotted(obj, view.site_lookup)
        else:
            site = getattr(obj, "site_id", None) or getattr(obj, "site", None)

        return self._allowed_at_site(request, view, _to_uuid(site) if site is not None else None)
