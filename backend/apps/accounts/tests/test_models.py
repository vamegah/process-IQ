import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from apps.accounts.models import Role, User
from apps.accounts.roles import ROLE_NAMES

from .factories import make_user, random_password

EXPECTED = {
    "Technician", "Manufacturing Engineer", "Quality Engineer", "Production Supervisor",
    "Operations Manager", "Capacity Planner", "Supply Chain / Materials Planner",
    "Maintenance Planner", "Data Owner", "Administrator",
    "Auditor / Compliance Reviewer", "IT / Security",
}


@pytest.mark.django_db
def test_roles_are_twelve():
    names = set(Role.objects.values_list("name", flat=True))
    assert Role.objects.count() == 12
    assert names == EXPECTED
    assert set(ROLE_NAMES) == EXPECTED


@pytest.mark.django_db
def test_create_user_normalizes_email_and_hashes_password():
    raw = random_password()
    user = make_user(email="Someone@EXAMPLE.com", password=raw)
    assert user.email == "Someone@example.com"
    assert user.password != raw
    assert user.check_password(raw)


@pytest.mark.django_db
def test_create_user_requires_email():
    with pytest.raises(ValueError):
        User.objects.create_user("", random_password(), full_name="X")


@pytest.mark.django_db
def test_email_is_unique():
    make_user(email="dup@example.com")
    with pytest.raises(IntegrityError), transaction.atomic():
        make_user(email="dup@example.com")


@pytest.mark.django_db
def test_user_has_uuid_and_utc_timestamps():
    user = make_user()
    assert isinstance(user.id, uuid.UUID)
    assert user.created_at.utcoffset() == timedelta(0)
    assert user.updated_at.utcoffset() == timedelta(0)
    assert user.is_active is True and user.is_staff is False
