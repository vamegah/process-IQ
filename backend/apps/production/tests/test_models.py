import uuid

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from apps.organizations.tests.factories import make_department, make_site
from apps.production.models import ProductionLine, Workstation
from apps.production.tests.factories import make_production_line, make_workstation

pytestmark = pytest.mark.django_db


def test_department_site_mismatch_fails_full_clean():
    site = make_site()
    other_dept = make_department()
    line = ProductionLine(site=site, department=other_dept, name="L")
    with pytest.raises(ValidationError) as exc:
        line.full_clean()
    assert "department" in exc.value.message_dict


def test_matching_department_passes_full_clean():
    site = make_site()
    dept = make_department(site=site)
    ProductionLine(site=site, department=dept, name="L").full_clean()


def test_line_name_unique_per_site_but_not_across_sites():
    line = make_production_line(name="Same")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_production_line(name="Same", site=line.site, department=line.department)
    make_production_line(name="Same")  # another site is fine


def test_workstation_sequence_unique_per_line_but_not_across_lines():
    ws = make_workstation(sequence=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        make_workstation(production_line=ws.production_line, sequence=1)
    make_workstation(sequence=1)  # another line is fine


def test_sequence_zero_rejected_by_database_and_full_clean():
    line = make_production_line()
    with pytest.raises(IntegrityError), transaction.atomic():
        Workstation.objects.create(production_line=line, name="W", sequence=0)
    with pytest.raises(ValidationError):
        Workstation(production_line=line, name="W", sequence=0).full_clean()


def test_protect_on_delete():
    ws = make_workstation()
    with pytest.raises(ProtectedError):
        ws.production_line.delete()
    line = ws.production_line
    with pytest.raises(ProtectedError):
        line.site.delete()
    with pytest.raises(ProtectedError):
        line.department.delete()


def test_uuid_ids_and_utc_timestamps():
    ws = make_workstation()
    for obj in (ws, ws.production_line):
        assert isinstance(obj.id, uuid.UUID)
        assert obj.created_at.utcoffset().total_seconds() == 0
        assert obj.updated_at.utcoffset().total_seconds() == 0


def test_workstation_site_is_lines_site():
    ws = make_workstation()
    assert ws.site == ws.production_line.site
