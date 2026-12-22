"""Property 10: login failures reveal nothing (Requirements 1.2, 1.3, 7.2)."""

import json
import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.tests.factories import make_user, random_password
from apps.audit_logs.models import AuditLog

pytestmark = pytest.mark.django_db

LOGIN = "/api/v1/auth/login/"
EXPECTED_BODY = {"error": {"code": "invalid_credentials", "message": "Invalid email or password.", "details": {}}}

# DRF's CharField rejects NUL and blank values; the serializer does not trim passwords.
_PASSWORDS = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=64,
)
_DOMAINS = st.emails().map(lambda e: e.rsplit("@", 1)[1]).filter(lambda d: len(d) <= 60)


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def _isolate_throttle(settings, monkeypatch):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "prop10"}}
    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"login": "100000/min"})
    yield
    cache.clear()


def _login(client, email, password):
    return client.post(LOGIN, {"email": email, "password": password}, format="json")


# Feature: 00-platform-foundation, Property 10: Login failures reveal nothing
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(password=_PASSWORDS, domain=_DOMAINS, upper=st.booleans())
def test_login_failures_reveal_nothing(password, domain, upper):
    client = APIClient()
    try:
        with transaction.atomic():
            tag = uuid.uuid4().hex
            real_password = random_password()
            assume(password != real_password)

            wrong_pw_email = f"wrong{tag}@{domain}"
            inactive_email = f"inactive{tag}@{domain}"
            unknown_email = f"unknown{tag}@{domain}"
            make_user(email=wrong_pw_email, password=real_password)
            make_user(email=inactive_email, password=password, is_active=False)

            before = set(AuditLog.objects.values_list("id", flat=True))

            def submitted(email):
                return email.upper() if upper else email

            responses = [
                _login(client, submitted(unknown_email), password),
                _login(client, submitted(wrong_pw_email), password),
                _login(client, submitted(inactive_email), password),
            ]

            for response in responses:
                assert response.status_code == 401
                assert response.json() == EXPECTED_BODY
                assert b"access" not in response.content and b"refresh" not in response.content
            assert len({r.content for r in responses}) == 1

            rows = list(AuditLog.objects.exclude(id__in=before))
            assert len(rows) == 3
            assert all(r.action == "auth.login_failed" for r in rows)
            assert {r.metadata["reason"] for r in rows} == {"unknown_email", "wrong_password", "inactive_account"}

            # Short passwords can legitimately appear inside emails or reason names, so only
            # passwords of 4+ characters that are not part of the legitimately stored values are checked.
            if len(password) >= 4:
                legit = " ".join(
                    [unknown_email, wrong_pw_email, inactive_email, "auth.login_failed", "user"]
                    + ["unknown_email", "wrong_password", "inactive_account", "email", "reason"]
                ).lower()
                assume(password.lower() not in legit)
                for row in rows:
                    assert password not in json.dumps(row.metadata)
                    assert password not in row.action
                    assert password not in row.resource_type
                    assert password not in row.resource_id
            raise _Rollback
    except _Rollback:
        pass
