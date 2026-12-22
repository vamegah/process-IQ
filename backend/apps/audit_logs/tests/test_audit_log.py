import pytest
from django.contrib.admin.sites import site as admin_site
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.test import RequestFactory
from django.utils import timezone

from apps.accounts.tests.factories import make_user, random_password
from apps.audit_logs.models import AuditLog, AuditLogImmutableError
from apps.audit_logs.services import record_event

pytestmark = pytest.mark.django_db


def test_audit_log_immutable():
    row = record_event(None, "login", "user", "1", {"k": "v"})
    before = list(AuditLog.objects.values())

    row.action = "changed"
    with pytest.raises(AuditLogImmutableError):
        row.save()
    with pytest.raises(AuditLogImmutableError):
        row.delete()
    with pytest.raises(AuditLogImmutableError):
        AuditLog.objects.update(action="x")
    with pytest.raises(AuditLogImmutableError):
        AuditLog.objects.filter(pk=row.pk).delete()
    with pytest.raises(AuditLogImmutableError):
        AuditLog.objects.bulk_update([row], ["action"])

    assert list(AuditLog.objects.values()) == before


def test_forged_instance_cannot_overwrite():
    row = record_event(None, "login", "user", "1")
    forged = AuditLog(id=row.id, action="forged", resource_type="user", resource_id="1")
    with pytest.raises(IntegrityError), transaction.atomic():
        forged.save()
    row.refresh_from_db()
    assert row.action == "login"
    assert AuditLog.objects.count() == 1


def test_record_event_stores_fields_with_utc_timestamp():
    actor = make_user()
    start = timezone.now()
    row = record_event(actor, "create", "production_line", 42, {"a": 1})
    row.refresh_from_db()
    assert row.actor == actor
    assert (row.action, row.resource_type, row.resource_id) == ("create", "production_line", "42")
    assert row.metadata == {"a": 1}
    assert row.timestamp.utcoffset().total_seconds() == 0
    assert 0 <= (row.timestamp - start).total_seconds() < 60


def test_none_resource_id_and_anonymous_actor():
    row = record_event(AnonymousUser(), "login_failed", "user", None)
    assert row.actor is None
    assert row.resource_id == ""


def test_password_keys_stripped_nested():
    secret = random_password()
    row = record_event(None, "x", "y", "1", {"Password": secret, "n": {"PASSWORD": secret, "ok": 1}, "l": [{"password": secret}]})
    row.refresh_from_db()
    assert row.metadata == {"n": {"ok": 1}, "l": [{}]}
    assert secret not in str(row.metadata)


def test_non_dict_metadata_raises():
    with pytest.raises(TypeError):
        record_event(None, "x", "y", "1", ["not", "a", "dict"])


def test_admin_is_read_only():
    admin_obj = admin_site._registry[AuditLog]
    admin_user = make_user(is_staff=True, is_superuser=True)
    request = RequestFactory().get("/admin/")
    request.user = admin_user
    row = record_event(None, "x", "y", "1")
    assert admin_obj.has_add_permission(request) is False
    assert admin_obj.has_change_permission(request, row) is False
    assert admin_obj.has_delete_permission(request, row) is False
