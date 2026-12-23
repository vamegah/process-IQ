"""Property 3: the Administrator user list is scoped to the caller's administered sites (Requirement 2.3)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import Role, UserSiteRole
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_organization, make_site

pytestmark = pytest.mark.django_db

USERS = "/api/v1/users/"
ADMIN = "Administrator"


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p3-users"}}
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


@st.composite
def scenarios(draw):
    n_sites = draw(st.integers(1, 4))
    n_users = draw(st.integers(1, 5))
    active = draw(st.lists(st.booleans(), min_size=n_sites, max_size=n_sites))
    # assignments: user index -> set of (site index, role index); role 0..11 sorted by name
    assignments = draw(
        st.lists(
            st.sets(st.tuples(st.integers(0, n_sites - 1), st.integers(0, 11)), max_size=5),
            min_size=n_users,
            max_size=n_users,
        )
    )
    caller = draw(st.integers(0, n_users - 1))
    return active, assignments, caller


# Feature: 00-platform-foundation, Property 3: List results stay inside the caller's scope
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(scenario=scenarios())
def test_admin_user_list_is_scoped_to_administered_sites(scenario):
    active, assignments, caller_idx = scenario
    try:
        with transaction.atomic():
            roles = list(Role.objects.order_by("name"))
            assert len(roles) == 12
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            sites = [
                make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=flag) for flag in active
            ]
            users = [make_user(email=f"u-{uuid.uuid4().hex[:12]}@example.com") for _ in assignments]
            for user, pairs in zip(users, assignments):
                for site_idx, role_idx in pairs:
                    make_user_site_role(user, sites[site_idx], roles[role_idx].name)

            caller = users[caller_idx]
            admin_sites = set(
                UserSiteRole.objects.filter(user=caller, role__name=ADMIN, site__is_active=True).values_list(
                    "site_id", flat=True
                )
            )
            client = APIClient()
            client.force_authenticate(caller)

            if not admin_sites:
                response = client.get(USERS)
                assert response.status_code == 403
                assert response.json()["error"]["code"] == "permission_denied"
            else:
                expected = {
                    str(u.id)
                    for u in users
                    if UserSiteRole.objects.filter(user=u, site_id__in=admin_sites).exists()
                }
                rows = _fetch_all(client, USERS)
                ids = [row["id"] for row in rows]
                assert len(ids) == len(set(ids))
                assert set(ids) == expected
                emails = [row["email"] for row in rows]
                assert emails == sorted(emails)
            raise _Rollback
    except _Rollback:
        pass
