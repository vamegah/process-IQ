"""Property 6: hierarchy invariants hold (Requirements 4.3, 5.2, 5.3)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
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
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p12-8"}}
    cache.clear()
    yield
    cache.clear()


PBT_SETTINGS = dict(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)


# Feature: 00-platform-foundation, Property 6: Hierarchy invariants hold
@settings(**PBT_SETTINGS)
@given(
    data=st.data(),
    dept_counts=st.lists(st.integers(1, 2), min_size=2, max_size=3),
)
def test_line_accepted_only_when_department_belongs_to_site(data, dept_counts):
    try:
        with transaction.atomic():
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            user = make_user()
            sites = []
            departments = []
            for count in dept_counts:
                site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=True)
                make_user_site_role(user, site, "Manufacturing Engineer")
                sites.append(site)
                for _ in range(count):
                    departments.append(make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}"))

            site = data.draw(st.sampled_from(sites))
            dept = data.draw(st.sampled_from(departments))
            expected = dept.site_id == site.id
            event(f"department_matches_site={expected}")

            client = APIClient()
            client.force_authenticate(user)
            before = ProductionLine.objects.count()
            body = {"site": str(site.id), "department": str(dept.id), "name": f"n-{uuid.uuid4().hex[:8]}"}
            resp = client.post(LINES, body, format="json")

            if expected:
                assert resp.status_code == 201
                assert ProductionLine.objects.count() == before + 1
            else:
                assert resp.status_code == 400
                error = resp.json()["error"]
                assert error["code"] == "validation_error"
                assert "department" in error["details"]
                assert ProductionLine.objects.count() == before
            raise _Rollback
    except _Rollback:
        pass


_sequence = st.one_of(st.integers(0, 6), st.none(), st.sampled_from(["abc", "x.5", ""]))


# Feature: 00-platform-foundation, Property 6: Hierarchy invariants hold
@settings(**PBT_SETTINGS)
@given(sequences=st.lists(_sequence, min_size=1, max_size=10))
def test_workstation_sequence_unique_per_line_and_required(sequences):
    try:
        with transaction.atomic():
            site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", is_active=True)
            user = make_user()
            make_user_site_role(user, site, "Manufacturing Engineer")
            dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
            line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")

            client = APIClient()
            client.force_authenticate(user)
            accepted = set()
            for seq in sequences:
                body = {"production_line": str(line.id), "name": f"w-{uuid.uuid4().hex[:8]}"}
                if seq is not None:
                    body["sequence"] = seq
                valid = isinstance(seq, int) and seq >= 1
                duplicate = valid and seq in accepted
                event(f"outcome={'accepted' if valid and not duplicate else 'duplicate' if duplicate else 'invalid'}")
                resp = client.post(STATIONS, body, format="json")

                if valid and not duplicate:
                    assert resp.status_code == 201, resp.content
                    accepted.add(seq)
                else:
                    assert resp.status_code == 400, resp.content
                    error = resp.json()["error"]
                    assert error["code"] == "validation_error"
                    if not valid:
                        assert "sequence" in error["details"]

            stored = list(Workstation.objects.filter(production_line=line).values_list("sequence", flat=True))
            assert len(stored) == len(set(stored))
            assert set(stored) == accepted
            raise _Rollback
    except _Rollback:
        pass
