import uuid
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from apps.organizations.models import Department, Organization, Site
from apps.organizations.tests.factories import make_department, make_organization, make_site

pytestmark = pytest.mark.django_db


def test_invalid_timezone_rejected():
    site = Site(organization=make_organization(), name="Bad", timezone="Mars/Olympus")
    with pytest.raises(ValidationError) as exc:
        site.full_clean()
    assert "timezone" in exc.value.message_dict


def test_valid_timezone_accepted():
    site = Site(organization=make_organization(), name="Good", timezone="America/Chicago")
    site.full_clean()


def test_site_name_unique_per_organization():
    org = make_organization()
    make_site(organization=org, name="Plant A")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_site(organization=org, name="Plant A")
    make_site(organization=make_organization(), name="Plant A")


def test_department_name_unique_per_site():
    site = make_site()
    make_department(site=site, name="Welding")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_department(site=site, name="Welding")
    make_department(site=make_site(), name="Welding")


def test_protect_on_delete():
    site = make_site()
    department = make_department(site=site)
    with pytest.raises(ProtectedError):
        department.site.delete()
    with pytest.raises(ProtectedError):
        site.organization.delete()


def test_multiple_organizations():
    orgs = [make_organization() for _ in range(2)]
    for org in orgs:
        for i in range(2):
            site = make_site(organization=org, name=f"Site {i}")
            make_department(site=site, name="Assembly")
            make_department(site=site, name="Test")
    assert Organization.objects.count() == 2
    for org in orgs:
        assert Site.objects.filter(organization=org).count() == 2
        assert Department.objects.filter(site__organization=org).count() == 4


def test_uuid_and_utc_timestamps():
    department = make_department()
    for obj in (department, department.site, department.site.organization):
        assert isinstance(obj.id, uuid.UUID)
        assert obj.created_at.utcoffset() == timedelta(0)
        assert obj.updated_at.utcoffset() == timedelta(0)
