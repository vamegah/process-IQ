"""URL introspection: closed endpoint inventory, permissions, audit log and /api/v1/ prefix.

Requirements 3.4, 7.6, 10.1, 10.4.
"""

from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView

from apps.accounts.permissions import HasSiteRole, IsAdministratorAtAnySite
from apps.audit_logs.models import AuditLog
from apps.production.permissions import HasOrganizationRole

EXPECTED_ENDPOINTS = {
    "/api/v1/auth/login/": {"post"},
    "/api/v1/auth/refresh/": {"post"},
    "/api/v1/auth/logout/": {"post"},
    "/api/v1/users/me/": {"get"},
    "/api/v1/users/": {"get"},
    "/api/v1/roles/": {"get"},
    "/api/v1/sites/": {"get"},
    "/api/v1/production/lines/": {"get", "post"},
    "/api/v1/production/workstations/": {"get", "post"},
    "/api/v1/production/products/": {"get", "post"},
    "/api/v1/production/product-families/": {"get", "post"},
    "/api/v1/production/orders/": {"get", "post"},
}

# Explicit AllowAny exceptions (login and refresh; the schema route is checked separately).
ALLOW_ANY_PATHS = {"/api/v1/auth/login/", "/api/v1/auth/refresh/"}
SITE_OWNED_PATHS = {
    "/api/v1/production/lines/",
    "/api/v1/production/workstations/",
    "/api/v1/production/orders/",
}
ORGANIZATION_OWNED_PATHS = {"/api/v1/production/products/", "/api/v1/production/product-families/"}
UNSAFE = {"post", "put", "patch", "delete"}


def _walk(patterns, prefix=""):
    for p in patterns:
        route = prefix + str(p.pattern)
        if isinstance(p, URLResolver):
            yield from _walk(p.url_patterns, route)
        elif isinstance(p, URLPattern):
            yield "/" + route, p


def _api_views():
    """(path, view class) for every DRF APIView route."""
    result = []
    for path, pattern in _walk(get_resolver().url_patterns):
        cls = getattr(pattern.callback, "cls", None)
        if cls is not None and issubclass(cls, APIView):
            result.append((path, cls))
    return result


def _implemented_methods(cls):
    return {m for m in cls.http_method_names if m != "options" and hasattr(cls, m)}


def test_schema_lists_endpoints(client):
    response = client.get("/api/schema/?format=json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    actual = {
        path: {m for m in ops if m in {"get", "post", "put", "patch", "delete"}}
        for path, ops in paths.items()
        if path.startswith("/api/v1/")
    }
    assert actual == EXPECTED_ENDPOINTS
    assert set(paths) - set(actual) <= {"/api/schema/"}


def test_every_view_has_permissions():
    views = {path: cls for path, cls in _api_views() if path.startswith("/api/v1/")}
    assert set(views) == set(EXPECTED_ENDPOINTS)
    for path, cls in views.items():
        perms = list(cls.permission_classes)
        assert perms, path
        if path in ALLOW_ANY_PATHS:
            assert AllowAny in perms, path
            continue
        assert AllowAny not in perms, path
        assert IsAuthenticated in perms, path
        if path in SITE_OWNED_PATHS:
            assert HasSiteRole in perms, path
        if path in ORGANIZATION_OWNED_PATHS:
            assert HasOrganizationRole in perms, path
        if path == "/api/v1/users/":
            assert IsAdministratorAtAnySite in perms, path


def test_no_audit_log_write_routes():
    for path, cls in _api_views():
        assert "audit" not in path.lower(), path
        queryset = getattr(cls, "queryset", None)
        model = getattr(queryset, "model", None)
        serializer_class = getattr(cls, "serializer_class", None)
        serializer_model = getattr(getattr(serializer_class, "Meta", None), "model", None)
        if AuditLog in (model, serializer_model):
            assert not (_implemented_methods(cls) & UNSAFE), path


def test_api_routes_under_v1():
    for path, cls in _api_views():
        if path == "/api/schema/":
            continue
        assert path.startswith("/api/v1/"), path
