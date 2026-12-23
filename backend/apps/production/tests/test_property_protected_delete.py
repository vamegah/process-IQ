"""Property 7: protected deletion reports its blockers (Requirement 5.5)."""

import uuid

import pytest
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st

from apps.accounts.tests.factories import make_user
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_department, make_site
from apps.production import services
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line, make_workstation
from django.db import transaction
from config.common.exceptions import exception_handler

pytestmark = pytest.mark.django_db


class _Rollback(Exception):
    pass


PBT_SETTINGS = dict(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)


# Feature: 00-platform-foundation, Property 7: Protected deletion reports its blockers
@settings(**PBT_SETTINGS)
@given(
    data=st.data(),
    station_counts=st.lists(st.integers(0, 5), min_size=1, max_size=3),
)
def test_protected_deletion_reports_exactly_the_blocking_workstations(data, station_counts):
    try:
        with transaction.atomic():
            actor = make_user()
            site = make_site(name=f"s-{uuid.uuid4().hex[:8]}", is_active=True)
            dept = make_department(site=site, name=f"d-{uuid.uuid4().hex[:8]}")
            lines = []
            stations = {}
            for count in station_counts:
                line = make_production_line(site=site, department=dept, name=f"l-{uuid.uuid4().hex[:8]}")
                lines.append(line)
                stations[line.pk] = [
                    make_workstation(production_line=line, name=f"w-{uuid.uuid4().hex[:8]}", sequence=seq)
                    for seq in range(1, count + 1)
                ]

            target = data.draw(st.sampled_from(lines))
            own = stations[target.pk]
            others = [line for line in lines if line.pk != target.pk]
            total_workstations = Workstation.objects.count()
            event(f"target_has_workstations={bool(own)}")

            if own:
                with pytest.raises(services.ProtectedRecordsError) as info:
                    services.delete_production_line(actor, target)
                exc = info.value
                assert exc.status_code == 409
                blocking = exc.detail["blocking_records"]
                assert sorted(b["id"] for b in blocking) == sorted(str(w.pk) for w in own)
                assert len(blocking) == len(own)
                names = {str(w.pk): w.name for w in own}
                for item in blocking:
                    assert item["resource_type"] == "workstations"
                    assert item["name"] == names[item["id"]]

                assert ProductionLine.objects.filter(pk=target.pk).exists()
                for line in others:
                    assert ProductionLine.objects.filter(pk=line.pk).exists()
                assert Workstation.objects.count() == total_workstations
                assert not AuditLog.objects.filter(action="production_line.deleted").exists()

                response = exception_handler(exc, {})
                assert response.status_code == 409
                error = response.data["error"]
                assert error["code"] == "protected"
                assert len(error["details"]["blocking_records"]) == len(own)
            else:
                target_pk = target.pk  # Django clears instance.pk on delete
                services.delete_production_line(actor, target)
                assert not ProductionLine.objects.filter(pk=target_pk).exists()
                for line in others:
                    assert ProductionLine.objects.filter(pk=line.pk).exists()
                rows = AuditLog.objects.filter(action="production_line.deleted")
                assert rows.count() == 1
                assert rows.get().resource_id == str(target_pk)
            raise _Rollback
    except _Rollback:
        pass
