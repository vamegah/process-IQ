import pytest
from rest_framework import exceptions

from apps.accounts.tests.factories import make_user
from apps.audit_logs import services as audit_services
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_department, make_site
from apps.production import services
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line, make_workstation
from config.common.exceptions import exception_handler

pytestmark = pytest.mark.django_db


def test_workstation_protect_on_delete():
    actor = make_user()
    line = make_production_line()
    ws1 = make_workstation(production_line=line, sequence=1)
    ws2 = make_workstation(production_line=line, sequence=2)
    with pytest.raises(services.ProtectedRecordsError) as info:
        services.delete_production_line(actor, line)
    exc = info.value
    assert exc.status_code == 409
    blocking = exc.detail["blocking_records"]
    assert {(b["id"], b["name"]) for b in blocking} == {(str(ws1.pk), ws1.name), (str(ws2.pk), ws2.name)}
    assert len(blocking) == 2
    assert ProductionLine.objects.filter(pk=line.pk).exists()
    assert not AuditLog.objects.filter(action="production_line.deleted").exists()

    response = exception_handler(exc, {})
    assert response.status_code == 409
    error = response.data["error"]
    assert error["code"] == "protected"
    assert error["message"] == "This record cannot be deleted because other records depend on it."
    assert len(error["details"]["blocking_records"]) == 2


def test_create_line_and_workstation_write_one_audit_row_each():
    actor = make_user()
    site = make_site()
    dept = make_department(site=site)
    line = services.create_production_line(actor, site=site, department=dept, name="L1")
    rows = AuditLog.objects.filter(resource_type="production_line", resource_id=str(line.pk))
    assert rows.count() == 1
    row = rows.get()
    assert row.actor == actor and row.action == "production_line.created"
    assert row.metadata["department"] == str(dept.pk)

    ws = services.create_workstation(actor, production_line=line, name="W1", sequence=1)
    row = AuditLog.objects.get(resource_type="workstation", resource_id=str(ws.pk))
    assert row.actor == actor and row.action == "workstation.created"
    assert AuditLog.objects.count() == 2


def test_department_site_mismatch_is_validation_error():
    actor = make_user()
    with pytest.raises(exceptions.ValidationError) as info:
        services.create_production_line(
            actor, site=make_site(), department=make_department(), name="Bad"
        )
    assert "department" in info.value.detail
    assert not ProductionLine.objects.exists()
    assert not AuditLog.objects.exists()


def test_duplicate_sequence_is_validation_error():
    actor = make_user()
    line = make_production_line()
    services.create_workstation(actor, production_line=line, name="A", sequence=1)
    count = AuditLog.objects.count()
    with pytest.raises(exceptions.ValidationError):
        services.create_workstation(actor, production_line=line, name="B", sequence=1)
    assert Workstation.objects.filter(production_line=line).count() == 1
    assert AuditLog.objects.count() == count


def test_update_writes_audit_with_changed_fields_and_noop_does_not():
    actor = make_user()
    line = make_production_line(name="Old")
    services.update_production_line(actor, line, name="New")
    row = AuditLog.objects.get(action="production_line.updated")
    assert row.metadata == {"changed": {"name": ["Old", "New"]}}
    assert row.actor == actor

    services.update_production_line(actor, line, name="New")
    assert AuditLog.objects.filter(action="production_line.updated").count() == 1

    ws = make_workstation(production_line=line, sequence=1)
    services.update_workstation(actor, ws, sequence=5)
    row = AuditLog.objects.get(action="workstation.updated")
    assert row.metadata == {"changed": {"sequence": [1, 5]}}


def test_site_and_production_line_changes_are_rejected():
    actor = make_user()
    line = make_production_line()
    with pytest.raises(exceptions.ValidationError) as info:
        services.update_production_line(actor, line, site=make_site())
    assert "site" in info.value.detail
    ws = make_workstation(production_line=line)
    with pytest.raises(exceptions.ValidationError) as info:
        services.update_workstation(actor, ws, production_line=make_production_line())
    assert "production_line" in info.value.detail
    assert not AuditLog.objects.exists()


def test_delete_workstation_without_dependents_is_audited():
    actor = make_user()
    ws = make_workstation(name="Gone")
    pk = str(ws.pk)
    services.delete_workstation(actor, ws)
    assert not Workstation.objects.filter(pk=pk).exists()
    row = AuditLog.objects.get(action="workstation.deleted")
    assert row.resource_id == pk and row.actor == actor and row.metadata == {"name": "Gone"}


def test_create_is_rolled_back_when_audit_fails(monkeypatch):
    actor = make_user()
    site = make_site()
    dept = make_department(site=site)

    def boom(*args, **kwargs):
        raise RuntimeError("audit down")

    monkeypatch.setattr(services, "record_event", boom)
    with pytest.raises(RuntimeError):
        services.create_production_line(actor, site=site, department=dept, name="X")
    assert not ProductionLine.objects.exists()
    assert audit_services.AuditLog.objects.count() == 0
