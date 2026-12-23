"""Property 2: cross-site access is forbidden, not empty (Requirements 3.2, 3.3)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line

pytestmark = pytest.mark.django_db

LINES = "/api/v1/production/lines/"
STATIONS = "/api/v1/production/workstations/"


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p12-4"}}
    cache.clear()
    yield
    cache.clear()


def _assert_forbidden(response):
    assert response.status_code == 403
    body = response.json()
    assert "results" not in body
    assert set(body) == {"error"}
    assert body["error"]["code"] == "permission_denied"
    assert body["error"]["message"]
    assert "details" in body["error"]


# Feature: 00-platform-foundation, Property 2: Cross-site access is forbidden, not empty
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    data=st.data(),
    site_specs=st.lists(st.tuples(st.booleans(), st.sets(st.integers(0, 11), max_size=3)), min_size=2, max_size=4),
    use_key=st.booleans(),
)
def test_inaccessible_site_requests_are_forbidden(data, site_specs, use_key):
    try:
        with transaction.atomic():
            roles = list(Role.objects.order_by("name"))
            assert len(roles) == 12
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            user = make_user()
            sites = []
            inaccessible = []
            for active, role_idx in site_specs:
                site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=active)
                dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
                line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")
                for idx in role_idx:
                    make_user_site_role(user, site, roles[idx].name)
                sites.append((site, dept, line))
                if not (active and role_idx):
                    inaccessible.append((site, dept, line))
            assume(inaccessible)
            site, dept, line = data.draw(st.sampled_from(inaccessible))

            before = (ProductionLine.objects.count(), Workstation.objects.count(), AuditLog.objects.count())
            client = APIClient()
            client.force_authenticate(user)

            def headers():
                return {"HTTP_IDEMPOTENCY_KEY": uuid.uuid4().hex} if use_key else {}

            _assert_forbidden(client.get(LINES, {"site_id": str(site.id)}))
            _assert_forbidden(client.get(STATIONS, {"site_id": str(site.id)}))
            line_body = {"site": str(site.id), "department": str(dept.id), "name": f"n-{uuid.uuid4().hex[:8]}"}
            station_body = {"production_line": str(line.id), "name": "S", "sequence": 1}
            key = headers()
            _assert_forbidden(client.post(LINES, line_body, format="json", **key))
            _assert_forbidden(client.post(LINES, line_body, format="json", **key))  # replay never bypasses
            key = headers()
            _assert_forbidden(client.post(STATIONS, station_body, format="json", **key))
            _assert_forbidden(client.post(STATIONS, station_body, format="json", **key))

            after = (ProductionLine.objects.count(), Workstation.objects.count(), AuditLog.objects.count())
            assert after == before
            raise _Rollback
    except _Rollback:
        pass
