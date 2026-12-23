"""Property 3: list results stay inside the caller's scope (Requirements 4.4, 5.4)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production.tests.factories import make_production_line, make_workstation

pytestmark = pytest.mark.django_db

LINES = "/api/v1/production/lines/"
STATIONS = "/api/v1/production/workstations/"


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p3-prod"}}
    cache.clear()
    yield
    cache.clear()


def _fetch_all(client, url):
    rows = []
    page = 1
    while True:
        response = client.get(url, {"page": page})
        assert response.status_code == 200
        body = response.json()
        rows.extend(body["results"])
        if not body.get("next"):
            return rows
        page += 1


site_spec = st.tuples(
    st.booleans(),  # is_active
    st.sets(st.integers(0, 11), max_size=3),  # role indexes held by the user
    st.lists(st.permutations([1, 2, 3, 4]).flatmap(lambda p: st.integers(0, 4).map(lambda n: p[:n])), max_size=3),
)


# Feature: 00-platform-foundation, Property 3: List results stay inside the caller's scope
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(specs=st.lists(site_spec, min_size=1, max_size=4))
def test_list_results_stay_inside_callers_scope(specs):
    try:
        with transaction.atomic():
            roles = list(Role.objects.order_by("name"))
            assert len(roles) == 12
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            user = make_user()
            expected_lines = set()
            expected_stations = set()
            for active, role_idx, line_specs in specs:
                site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=active)
                dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
                for idx in role_idx:
                    make_user_site_role(user, site, roles[idx].name)
                accessible = active and bool(role_idx)
                for sequences in line_specs:
                    line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")
                    if accessible:
                        expected_lines.add(str(line.id))
                    for seq in sequences:  # insertion order is the generated (random) order
                        ws = make_workstation(production_line=line, sequence=seq, name=f"w-{uuid.uuid4().hex[:8]}")
                        if accessible:
                            expected_stations.add(str(ws.id))

            client = APIClient()
            client.force_authenticate(user)

            lines = _fetch_all(client, LINES)
            line_ids = [row["id"] for row in lines]
            assert len(line_ids) == len(set(line_ids))
            assert set(line_ids) == expected_lines

            stations = _fetch_all(client, STATIONS)
            station_ids = [row["id"] for row in stations]
            assert len(station_ids) == len(set(station_ids))
            assert set(station_ids) == expected_stations

            by_line = {}
            for row in stations:
                by_line.setdefault(row["production_line_id"], []).append(row["sequence"])
            for sequences in by_line.values():
                assert sequences == sorted(sequences)
            raise _Rollback
    except _Rollback:
        pass
