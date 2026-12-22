"""Site scope helpers. Evaluated per call, never cached across requests."""

from apps.accounts.models import UserSiteRole


def _usable(user):
    return user is not None and getattr(user, "is_authenticated", False) and getattr(user, "is_active", False)


def _site_pk(site):
    return getattr(site, "pk", site)


def accessible_site_ids(user):
    """Ids of active Sites where the user holds at least one UserSiteRole (Requirement 3.6)."""
    if not _usable(user):
        return set()
    return set(
        UserSiteRole.objects.filter(user=user, site__is_active=True).values_list("site_id", flat=True)
    )


def roles_at_site(user, site):
    """Names of the roles the user holds at the given Site (instance or id)."""
    if not _usable(user):
        return set()
    return set(
        UserSiteRole.objects.filter(user=user, site_id=_site_pk(site), site__is_active=True).values_list(
            "role__name", flat=True
        )
    )


def has_role_at_site(user, site, role_names):
    return bool(roles_at_site(user, site) & set(role_names))
