"""Property 1: site list equals accessible sites (Requirement 3.1; deactivated sites excluded, 3.6)."""

import uuid

import pytest
from django.db import transaction
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import Role
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_organization, make_site

pytestmark = pytest.mark.django_db

URL = "/api/v1/sites/"


class _Rollback(Exception):
    pass


def _all_pages(client):
    ids, names, url = [], [], URL
    while url:
        body = client.get(url).json()
        ids.extend(row["id"] for row in body["results"])
        names.extend(row["name"] for row in body["results"])
        url = body["next"]
    return ids, names


# Feature: 00-platform-foundation, Property 1: Site list equals accessible sites
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    data=st.data(),
    org_count=st.integers(1, 2),
    site_specs=st.lists(
        st.tuples(st.sampled_from("abc"), st.integers(0, 1), st.booleans()), min_size=1, max_size=6
    ),
    user_count=st.integers(1, 3),
)
def test_site_list_equals_accessible_sites(data, org_count, site_specs, user_count):
    try:
        with transaction.atomic():
            roles = list(Role.objects.order_by("name"))
            assert len(roles) == 12
            orgs = [make_organization(name=f"org-{uuid.uuid4().hex}") for _ in range(org_count)]
            sites = [
                make_site(
                    name=f"{prefix}-{uuid.uuid4().hex[:8]}",
                    organization=orgs[org_idx % org_count],
                    is_active=active,
                )
                for prefix, org_idx, active in site_specs
            ]
            users = [make_user() for _ in range(user_count)]

            for user in users:
                expected = set()
                for site in sites:
                    picked = data.draw(st.sets(st.integers(0, 11), max_size=3))
                    for idx in picked:
                        make_user_site_role(user, site, roles[idx].name)
                    if picked and site.is_active:
                        expected.add(str(site.id))

                client = APIClient()
                client.force_authenticate(user)
                ids, names = _all_pages(client)

                assert set(ids) == expected
                assert len(ids) == len(set(ids))
                by_id = {str(s.id): s.name for s in sites}
                keys = [(by_id[i], i) for i in ids]
                assert keys == sorted(keys)
                assert names == [by_id[i] for i in ids]
            raise _Rollback
    except _Rollback:
        pass
