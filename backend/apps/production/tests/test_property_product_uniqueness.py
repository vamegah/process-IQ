"""Property 1 of spec 01-manufacturing-data: Product codes are unique per Organization.

Validates: Requirements 1.1, 1.2

Codes and revisions are compared case-sensitively (the model constraint is on the raw
(organization, code, revision) triple), so the generators use one case only.
"""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.organizations.tests.factories import make_organization, make_site
from apps.production.models import Product
from apps.production.tests.factories import make_product_family

pytestmark = pytest.mark.django_db

PRODUCTS = "/api/v1/production/products/"
CODES = ["P1", "P2", "P3"]
REVISIONS = ["A", "B"]


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p1-3-3"}}
    cache.clear()
    yield
    cache.clear()


REQUEST = st.fixed_dictionaries(
    {
        "org": st.integers(0, 2),
        "code": st.sampled_from(CODES),
        "revision": st.sampled_from(REVISIONS),
        "name": st.text(alphabet="abcXYZ 0123", min_size=1, max_size=12).filter(lambda s: s == s.strip()),
        "family": st.one_of(st.none(), st.integers(0, 1)),
    }
)


def _snapshot(org_id):
    return sorted(
        (p.code, p.revision, p.name, p.family_id, p.id)
        for p in Product.objects.filter(organization_id=org_id)
    )


# Feature: 01-manufacturing-data, Property 1: Product codes are unique per Organization
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(org_count=st.integers(1, 3), requests=st.lists(REQUEST, min_size=1, max_size=15))
def test_product_code_revision_unique_per_organization(org_count, requests):
    try:
        with transaction.atomic():
            orgs, families, clients = [], [], []
            for _ in range(org_count):
                org = make_organization(name=f"org-{uuid.uuid4().hex}")
                site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=True)
                user = make_user()
                make_user_site_role(user, site, "Manufacturing Engineer")
                client = APIClient()
                client.force_authenticate(user)
                orgs.append(org)
                clients.append(client)
                families.append([make_product_family(organization=org) for _ in range(2)])

            accepted = set()
            for req in requests:
                i = req["org"] % org_count
                org = orgs[i]
                key = (org.id, req["code"], req["revision"])
                body = {
                    "organization": str(org.id),
                    "code": req["code"],
                    "name": req["name"],
                    "revision": req["revision"],
                }
                family = None if req["family"] is None else families[i][req["family"]]
                if family is not None:
                    body["family"] = str(family.id)

                expect_accept = key not in accepted
                event(f"accepted={expect_accept}")
                before = {o.id: _snapshot(o.id) for o in orgs}
                resp = clients[i].post(PRODUCTS, body, format="json", HTTP_IDEMPOTENCY_KEY=uuid.uuid4().hex)

                if expect_accept:
                    assert resp.status_code == 201, (body, resp.content)
                    accepted.add(key)
                    data = resp.json()
                    assert (data["code"], data["name"], data["revision"]) == (
                        req["code"],
                        req["name"],
                        req["revision"],
                    )
                    assert data["family_id"] == (str(family.id) if family else None)
                    assert data["organization_id"] == str(org.id)
                    stored = Product.objects.get(id=data["id"])
                    assert (stored.code, stored.name, stored.revision, stored.family_id) == (
                        req["code"],
                        req["name"],
                        req["revision"],
                        family.id if family else None,
                    )
                    assert Product.objects.filter(organization=org).count() == len(
                        [k for k in accepted if k[0] == org.id]
                    )
                else:
                    assert resp.status_code == 400, (body, resp.content)
                    error = resp.json()["error"]
                    assert {"code", "message", "details"} <= set(error)
                    after = {o.id: _snapshot(o.id) for o in orgs}
                    assert after == before

            # Read back through the API: every accepted pair appears exactly once per Organization.
            for i, org in enumerate(orgs):
                listed = clients[i].get(PRODUCTS, {"organization": str(org.id), "page_size": 100}).json()
                rows = listed["results"] if isinstance(listed, dict) and "results" in listed else listed
                pairs = sorted((r["code"], r["revision"]) for r in rows)
                assert pairs == sorted((k[1], k[2]) for k in accepted if k[0] == org.id)
            raise _Rollback
    except _Rollback:
        pass
