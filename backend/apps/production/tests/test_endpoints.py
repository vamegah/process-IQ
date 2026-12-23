import uuid

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.tests.factories import make_user, make_user_site_role
from apps.audit_logs.models import AuditLog
from apps.organizations.tests.factories import make_department, make_site
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line, make_workstation

LINES = "/api/v1/production/lines/"
STATIONS = "/api/v1/production/workstations/"


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "p12-3"}}
    cache.clear()
    yield
    cache.clear()


def client_for(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def engineer_at(site, role="Manufacturing Engineer"):
    user = make_user()
    make_user_site_role(user, site, role)
    return user


def line_payload(site, department, **extra):
    return {"site": str(site.id), "department": str(department.id), "name": "Line A", **extra}


@pytest.mark.django_db
def test_production_line_create():
    site = make_site()
    dept = make_department(site=site)
    user = engineer_at(site)
    response = client_for(user).post(LINES, line_payload(site, dept), format="json")
    assert response.status_code == 201
    body = response.json()
    assert body["site_id"] == str(site.id)
    assert body["department_id"] == str(dept.id)
    assert body["status"] == "active"
    assert uuid.UUID(body["id"])
    assert body["created_at"].endswith(("Z", "+00:00"))
    assert ProductionLine.objects.count() == 1
    assert AuditLog.objects.filter(action="production_line.created", actor=user).count() == 1


@pytest.mark.django_db
def test_administrator_can_create_line():
    site = make_site()
    dept = make_department(site=site)
    response = client_for(engineer_at(site, "Administrator")).post(LINES, line_payload(site, dept), format="json")
    assert response.status_code == 201


@pytest.mark.django_db
def test_technician_cannot_create_line():
    site = make_site()
    dept = make_department(site=site)
    response = client_for(engineer_at(site, "Technician")).post(LINES, line_payload(site, dept), format="json")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"
    assert ProductionLine.objects.count() == 0


@pytest.mark.django_db
def test_role_at_resource_site_decides():
    site_a, site_b = make_site(), make_site()
    dept_b = make_department(site=site_b)
    user = engineer_at(site_a)  # engineer only at site A
    make_user_site_role(user, site_b, "Technician")
    response = client_for(user).post(LINES, line_payload(site_b, dept_b), format="json")
    assert response.status_code == 403


@pytest.mark.django_db
def test_site_scoping_403():
    mine, other = make_site(), make_site()
    other_dept = make_department(site=other)
    other_line = make_production_line(site=other, department=other_dept)
    client = client_for(engineer_at(mine))
    assert client.get(LINES, {"site_id": str(other.id)}).status_code == 403
    assert client.get(STATIONS, {"site_id": str(other.id)}).status_code == 403
    assert client.post(LINES, line_payload(other, other_dept), format="json").status_code == 403
    station = {"production_line": str(other_line.id), "name": "S", "sequence": 1}
    assert client.post(STATIONS, station, format="json").status_code == 403
    assert ProductionLine.objects.filter(site=other).count() == 1
    assert Workstation.objects.count() == 0


@pytest.mark.django_db
def test_unknown_site_in_body_is_403():
    site = make_site()
    dept = make_department(site=site)
    payload = line_payload(site, dept)
    payload["site"] = str(uuid.uuid4())
    assert client_for(engineer_at(site)).post(LINES, payload, format="json").status_code == 403


@pytest.mark.django_db
def test_missing_or_malformed_site_is_400():
    site = make_site()
    client = client_for(engineer_at(site))
    r = client.post(LINES, {"name": "x"}, format="json")
    assert r.status_code == 400 and "site" in r.json()["error"]["details"]
    r = client.post(LINES, {"site": "not-a-uuid", "name": "x"}, format="json")
    assert r.status_code == 400 and "site" in r.json()["error"]["details"]


@pytest.mark.django_db
def test_deactivated_site_post_is_403():
    site = make_site()
    dept = make_department(site=site)
    user = engineer_at(site)
    site.is_active = False
    site.save()
    assert client_for(user).post(LINES, line_payload(site, dept), format="json").status_code == 403


@pytest.mark.django_db
def test_department_site_mismatch():
    site, other = make_site(), make_site()
    foreign_dept = make_department(site=other)
    response = client_for(engineer_at(site)).post(LINES, line_payload(site, foreign_dept), format="json")
    assert response.status_code == 400
    assert "department" in response.json()["error"]["details"]
    assert ProductionLine.objects.count() == 0


@pytest.mark.django_db
def test_list_lines_scoped_and_site_id_filter():
    mine, other = make_site(), make_site()
    make_production_line(site=mine, name="Mine")
    make_production_line(site=other, name="Theirs")
    user = engineer_at(mine, "Technician")
    client = client_for(user)
    body = client.get(LINES).json()
    assert [r["name"] for r in body["results"]] == ["Mine"]
    assert body["count"] == 1
    assert client.get(LINES, {"site_id": str(mine.id)}).json()["count"] == 1
    r = client.get(LINES, {"site_id": "bad"})
    assert r.status_code == 400


@pytest.mark.django_db
def test_list_lines_filter_and_ordering():
    site = make_site()
    make_production_line(site=site, name="B", status="inactive")
    make_production_line(site=site, name="A")
    client = client_for(engineer_at(site, "Technician"))
    assert [r["name"] for r in client.get(LINES, {"ordering": "-name"}).json()["results"]] == ["B", "A"]
    assert [r["name"] for r in client.get(LINES, {"status": "inactive"}).json()["results"]] == ["B"]


@pytest.mark.django_db
def test_workstation_create_and_list_ordered_by_sequence():
    site = make_site()
    line = make_production_line(site=site)
    client = client_for(engineer_at(site))
    for seq in (3, 1, 2):
        r = client.post(STATIONS, {"production_line": str(line.id), "name": f"S{seq}", "sequence": seq}, format="json")
        assert r.status_code == 201
        assert r.json()["site_id"] == str(site.id)
    body = client.get(STATIONS).json()
    assert [w["sequence"] for w in body["results"]] == [1, 2, 3]
    assert AuditLog.objects.filter(action="workstation.created").count() == 3


@pytest.mark.django_db
def test_workstation_sequence_required():
    site = make_site()
    line = make_production_line(site=site)
    response = client_for(engineer_at(site)).post(
        STATIONS, {"production_line": str(line.id), "name": "S"}, format="json"
    )
    assert response.status_code == 400
    assert "sequence" in response.json()["error"]["details"]


@pytest.mark.django_db
def test_workstation_unknown_or_missing_line_is_400():
    site = make_site()
    client = client_for(engineer_at(site))
    r = client.post(STATIONS, {"production_line": str(uuid.uuid4()), "name": "S", "sequence": 1}, format="json")
    assert r.status_code == 400 and "production_line" in r.json()["error"]["details"]
    r = client.post(STATIONS, {"name": "S", "sequence": 1}, format="json")
    assert r.status_code == 400 and "production_line" in r.json()["error"]["details"]


@pytest.mark.django_db
def test_workstation_duplicate_sequence_is_400():
    site = make_site()
    line = make_production_line(site=site)
    make_workstation(production_line=line, sequence=1)
    response = client_for(engineer_at(site)).post(
        STATIONS, {"production_line": str(line.id), "name": "S", "sequence": 1}, format="json"
    )
    assert response.status_code == 400
    assert Workstation.objects.count() == 1


@pytest.mark.django_db
def test_technician_cannot_create_workstation():
    site = make_site()
    line = make_production_line(site=site)
    response = client_for(engineer_at(site, "Technician")).post(
        STATIONS, {"production_line": str(line.id), "name": "S", "sequence": 1}, format="json"
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_idempotent_repeat_with_different_body_creates_one_record():
    site = make_site()
    dept = make_department(site=site)
    client = client_for(engineer_at(site))
    headers = {"HTTP_IDEMPOTENCY_KEY": "key-1"}
    first = client.post(LINES, line_payload(site, dept, name="First"), format="json", **headers)
    second = client.post(LINES, line_payload(site, dept, name="Second"), format="json", **headers)
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()
    assert ProductionLine.objects.count() == 1


@pytest.mark.django_db
def test_idempotent_repeat_naming_inaccessible_site_replays_original():
    site, other = make_site(), make_site()
    dept = make_department(site=site)
    other_dept = make_department(site=other)
    client = client_for(engineer_at(site))
    headers = {"HTTP_IDEMPOTENCY_KEY": "key-2"}
    first = client.post(LINES, line_payload(site, dept), format="json", **headers)
    second = client.post(LINES, line_payload(other, other_dept, name="Other"), format="json", **headers)
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()
    assert ProductionLine.objects.count() == 1


@pytest.mark.django_db
def test_idempotent_repeat_with_missing_parent_replays_original():
    site = make_site()
    line = make_production_line(site=site)
    client = client_for(engineer_at(site))
    headers = {"HTTP_IDEMPOTENCY_KEY": "key-3"}
    first = client.post(STATIONS, {"production_line": str(line.id), "name": "S", "sequence": 1}, format="json", **headers)
    second = client.post(STATIONS, {"name": "S"}, format="json", **headers)
    assert first.status_code == second.status_code == 201
    assert second.json() == first.json()
    assert Workstation.objects.count() == 1


@pytest.mark.django_db
def test_idempotent_repeat_after_role_removed_is_403():
    site = make_site()
    dept = make_department(site=site)
    user = engineer_at(site)
    client = client_for(user)
    headers = {"HTTP_IDEMPOTENCY_KEY": "key-4"}
    assert client.post(LINES, line_payload(site, dept), format="json", **headers).status_code == 201
    user.site_roles.all().delete()
    second = client.post(LINES, line_payload(site, dept), format="json", **headers)
    assert second.status_code == 403
    assert ProductionLine.objects.count() == 1


@pytest.mark.django_db
def test_unauthenticated_is_401():
    assert APIClient().get(LINES).status_code == 401
    assert APIClient().post(STATIONS, {}, format="json").status_code == 401
