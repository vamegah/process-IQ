"""Property 5: idempotent creates (Requirement 4.6)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line

pytestmark = pytest.mark.django_db

LINES = "/api/v1/production/lines/"
STATIONS = "/api/v1/production/workstations/"
REF_CHOICES = ["real", "unknown_uuid", "malformed", "missing"]


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p12-7"}}
    cache.clear()
    yield
    cache.clear()


# Printable, non-whitespace characters only: header values are stripped and CR/LF are not allowed.
KEYS = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N", "P", "S"), max_codepoint=0xFFFF),
    min_size=1,
    max_size=255,
)

REPEAT_SPEC = st.fixed_dictionaries(
    {
        "ref": st.sampled_from(REF_CHOICES),
        "parent": st.sampled_from(REF_CHOICES),
        "name": st.one_of(st.none(), st.text(max_size=20)),
        "sequence": st.one_of(st.none(), st.integers(-2, 50), st.text(max_size=3)),
    }
)


def _ref(kind, real):
    if kind == "real":
        return str(real)
    if kind == "unknown_uuid":
        return str(uuid.uuid4())
    if kind == "malformed":
        return "not-a-uuid"
    return None


def _repeat_body(endpoint, spec, site, dept, line):
    body = {}
    if endpoint == LINES:
        for field, kind, real in (("site", spec["ref"], site.id), ("department", spec["parent"], dept.id)):
            value = _ref(kind, real)
            if value is not None:
                body[field] = value
    else:
        value = _ref(spec["ref"], line.id)
        if value is not None:
            body["production_line"] = value
        if spec["sequence"] is not None:
            body["sequence"] = spec["sequence"]
    if spec["name"] is not None:
        body["name"] = spec["name"]
    return body


def _valid_body(endpoint, site, dept, line, sequence):
    name = f"n-{uuid.uuid4().hex[:12]}"
    if endpoint == LINES:
        return {"site": str(site.id), "department": str(dept.id), "name": name}
    return {"production_line": str(line.id), "name": name, "sequence": sequence}


# Feature: 00-platform-foundation, Property 5: Idempotent creates
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    endpoint=st.sampled_from([LINES, STATIONS]),
    key=KEYS,
    repeats=st.lists(REPEAT_SPEC, min_size=1, max_size=5),
)
def test_same_key_creates_exactly_one_record(endpoint, key, repeats):
    model = ProductionLine if endpoint == LINES else Workstation
    event(f"endpoint={'lines' if endpoint == LINES else 'workstations'}")
    event(f"repeats={len(repeats)}")
    try:
        with transaction.atomic():
            org = make_organization(name=f"org-{uuid.uuid4().hex}")
            site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", organization=org, is_active=True)
            dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
            line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")
            user = make_user()
            other = make_user()
            make_user_site_role(user, site, "Manufacturing Engineer")
            make_user_site_role(other, site, "Manufacturing Engineer")

            client = APIClient()
            client.force_authenticate(user)
            records_before = model.objects.count()
            audit_before = AuditLog.objects.count()

            first = client.post(
                endpoint, _valid_body(endpoint, site, dept, line, 1), format="json", HTTP_IDEMPOTENCY_KEY=key
            )
            assert first.status_code == 201
            assert "Idempotent-Replayed" not in first

            for spec in repeats:
                body = _repeat_body(endpoint, spec, site, dept, line)
                resp = client.post(endpoint, body, format="json", HTTP_IDEMPOTENCY_KEY=key)
                assert resp.status_code == first.status_code, (body, resp.json())
                assert resp.json() == first.json()
                assert resp["Idempotent-Replayed"] == "true"

            assert model.objects.count() == records_before + 1
            assert AuditLog.objects.count() == audit_before + 1

            # Keys never cross users.
            other_client = APIClient()
            other_client.force_authenticate(other)
            resp = other_client.post(
                endpoint, _valid_body(endpoint, site, dept, line, 2), format="json", HTTP_IDEMPOTENCY_KEY=key
            )
            assert resp.status_code == 201
            assert "Idempotent-Replayed" not in resp
            assert resp.json()["id"] != first.json()["id"]
            assert model.objects.count() == records_before + 2
            raise _Rollback
    except _Rollback:
        pass
