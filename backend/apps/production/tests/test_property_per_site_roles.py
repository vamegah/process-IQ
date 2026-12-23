"""Property 4: the role at the resource's site decides (Requirements 3.5, 4.1, 4.2, 5.1)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line

pytestmark = pytest.mark.django_db

LINES = "/api/v1/production/lines/"
STATIONS = "/api/v1/production/workstations/"
WRITE_ROLES = {"Manufacturing Engineer", "Administrator"}


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p12-6"}}
    cache.clear()
    yield
    cache.clear()


# Feature: 00-platform-foundation, Property 4: The role at the resource's site decides
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    data=st.data(),
    site_specs=st.lists(
        st.tuples(st.booleans(), st.sets(st.integers(0, 11), max_size=3)),
        min_size=2,
        max_size=4,
    ),
)
def test_role_at_target_site_decides_create(data, site_specs):
    try:
        with transaction.atomic():
            roles = list(Role.objects.order_by("name"))
            assert len(roles) == 12
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            user = make_user()
            sites = []
            for active, role_idx in site_specs:
                site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=active)
                dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
                line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")
                names = {roles[i].name for i in role_idx}
                for name in names:
                    make_user_site_role(user, site, name)
                sites.append((site, dept, line, names))

            site, dept, line, names = data.draw(st.sampled_from(sites))
            others_write = any(n & WRITE_ROLES for s, _, _, n in sites if s.id != site.id)
            expected = site.is_active and bool(names & WRITE_ROLES)
            event(f"expected_success={expected}")
            event(f"write_role_elsewhere={others_write}")

            client = APIClient()
            client.force_authenticate(user)
            lines_before = ProductionLine.objects.count()
            stations_before = Workstation.objects.count()

            line_body = {"site": str(site.id), "department": str(dept.id), "name": f"n-{uuid.uuid4().hex[:8]}"}
            station_body = {"production_line": str(line.id), "name": f"w-{uuid.uuid4().hex[:8]}", "sequence": 1}
            line_resp = client.post(LINES, line_body, format="json")
            station_resp = client.post(STATIONS, station_body, format="json")

            if expected:
                assert line_resp.status_code == 201
                assert station_resp.status_code == 201
                assert ProductionLine.objects.count() == lines_before + 1
                assert Workstation.objects.count() == stations_before + 1
            else:
                for resp in (line_resp, station_resp):
                    assert resp.status_code == 403
                    assert resp.json()["error"]["code"] == "permission_denied"
                assert ProductionLine.objects.count() == lines_before
                assert Workstation.objects.count() == stations_before
            raise _Rollback
    except _Rollback:
        pass
