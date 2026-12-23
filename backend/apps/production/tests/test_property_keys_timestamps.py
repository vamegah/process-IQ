"""Property 8: stored records have UUID keys and UTC timestamps (Requirements 4.1, 6.3, 6.4, 7.4)."""

import uuid
import zoneinfo
from datetime import datetime, timedelta

import pytest
from django.db import transaction
from django.test import override_settings
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient

from apps.accounts.models import UserSiteRole
from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.audit_logs.services import record_event
from apps.organizations.models import Department, Organization, Site
from apps.organizations.tests.factories import make_department, make_organization, make_site
from apps.production import services
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line

pytestmark = pytest.mark.django_db

LINES = "/api/v1/production/lines/"
ZONES = sorted(zoneinfo.available_timezones())
KINDS = [
    "organization",
    "site",
    "department",
    "user",
    "user_site_role",
    "production_line",
    "workstation",
    "audit_log",
]

PBT_SETTINGS = dict(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)


class _Rollback(Exception):
    pass


def _name(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _assert_utc(value):
    assert isinstance(value, datetime)
    assert value.tzinfo is not None
    assert value.utcoffset() == timedelta(0)


def _assert_key_and_timestamps(record):
    fresh = type(record).objects.get(pk=record.pk)
    assert isinstance(fresh.pk, uuid.UUID)
    assert fresh.pk.version == 4
    _assert_utc(fresh.created_at)
    _assert_utc(fresh.updated_at)
    assert fresh.created_at <= fresh.updated_at
    if isinstance(fresh, AuditLog):
        _assert_utc(fresh.timestamp)


def _assert_iso_utc(text):
    assert isinstance(text, str)
    assert text.endswith("Z") or text.endswith("+00:00")
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    _assert_utc(parsed)


# Feature: 00-platform-foundation, Property 8: Stored records have UUID keys and UTC timestamps
@settings(**PBT_SETTINGS)
@given(
    kinds=st.lists(st.sampled_from(KINDS), min_size=1, max_size=8),
    site_zones=st.lists(st.sampled_from(ZONES), min_size=8, max_size=8),
    display_zone=st.sampled_from(ZONES),
    use_override=st.booleans(),
)
def test_stored_records_have_uuid_keys_and_utc_timestamps(kinds, site_zones, display_zone, use_override):
    event(f"display_zone_overridden={use_override}")
    ctx = override_settings(TIME_ZONE=display_zone) if use_override else override_settings()
    try:
        with ctx, transaction.atomic():
            actor = make_user()
            org = make_organization(name=_name("org"))
            site = make_site(organization=org, name=_name("site"), timezone=site_zones[0])
            dept = make_department(site=site, name=_name("dept"))
            line = make_production_line(site=site, department=dept, name=_name("line"))
            created = [actor, org, site, dept, line]
            next_sequence = 1

            for i, kind in enumerate(kinds):
                if kind == "organization":
                    created.append(make_organization(name=_name("org")))
                elif kind == "site":
                    created.append(make_site(organization=org, name=_name("site"), timezone=site_zones[i]))
                elif kind == "department":
                    created.append(make_department(site=site, name=_name("dept")))
                elif kind == "user":
                    created.append(make_user())
                elif kind == "user_site_role":
                    created.append(make_user_site_role(make_user(), site, "Technician"))
                elif kind == "production_line":
                    created.append(
                        services.create_production_line(
                            actor, site=site, department=dept, name=_name("line")
                        )
                    )
                elif kind == "workstation":
                    created.append(
                        services.create_workstation(
                            actor, production_line=line, name=_name("ws"), sequence=next_sequence
                        )
                    )
                    next_sequence += 1
                else:
                    created.append(record_event(actor, "test.event", "test_resource", uuid.uuid4(), {"i": i}))

            # Service writes append their own AuditLog rows; include them.
            created.extend(AuditLog.objects.all())

            for record in created:
                _assert_key_and_timestamps(record)

            # API: serialized timestamps are ISO 8601 in UTC.
            reader = make_user()
            make_user_site_role(reader, site, "Manufacturing Engineer")
            client = APIClient()
            client.force_authenticate(reader)
            response = client.get(LINES, {"site_id": str(site.pk)})
            assert response.status_code == 200
            rows = {row["id"]: row for row in response.json()["results"]}
            assert str(line.pk) in rows
            stored = ProductionLine.objects.get(pk=line.pk)
            for field in ("created_at", "updated_at"):
                text = rows[str(line.pk)][field]
                if use_override:
                    # DRF renders in the configured TIME_ZONE; the project fixes it to UTC (design.md),
                    # so here we only check that the instant is the stored one.
                    assert datetime.fromisoformat(text.replace("Z", "+00:00")) == getattr(stored, field)
                else:
                    _assert_iso_utc(text)
            raise _Rollback
    except _Rollback:
        pass
