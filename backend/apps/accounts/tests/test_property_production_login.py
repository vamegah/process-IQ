"""Property 13: Production rejects every local login (Requirement 1.8)."""

import uuid

import pytest
from django.core.cache import cache
from django.db import transaction
from django.test import override_settings
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.accounts.tests.factories import make_user, random_password
from apps.audit_logs.models import AuditLog

pytestmark = pytest.mark.django_db

LOGIN = "/api/v1/auth/login/"
EXPECTED_BODY = (
    b'{"error":{"code":"invalid_credentials","message":"Invalid email or password.","details":{}}}'
)

# Settings refuse to load with production + local IdP enabled, so the only valid Production
# configuration is PROCESSIQ_LOCAL_IDP_ENABLED=False. The login view checks that flag per request.
PRODUCTION = {"PROCESSIQ_ENVIRONMENT": "production", "PROCESSIQ_LOCAL_IDP_ENABLED": False}
LOCAL = {"PROCESSIQ_ENVIRONMENT": "local", "PROCESSIQ_LOCAL_IDP_ENABLED": True}

_PASSWORDS = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"),
    min_size=1,
    max_size=64,
).filter(lambda p: p.strip() != "")
_DOMAINS = st.emails().map(lambda e: e.rsplit("@", 1)[1]).filter(lambda d: len(d) <= 60)
_CASES = st.sampled_from(["active_valid", "inactive_valid", "wrong_password", "unknown_email"])


class _Rollback(Exception):
    pass


@pytest.fixture(autouse=True)
def _isolate_throttle(settings, monkeypatch):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "prop13"}}
    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"login": "100000/min"})
    yield
    cache.clear()


def _login(client, email, password):
    return client.post(LOGIN, {"email": email, "password": password}, format="json")


# Feature: 00-platform-foundation, Property 13: Production rejects every local login
@settings(
    max_examples=100,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(case=_CASES, password=_PASSWORDS, other_password=_PASSWORDS, domain=_DOMAINS, upper=st.booleans())
def test_production_rejects_every_local_login(case, password, other_password, domain, upper):
    client = APIClient()
    try:
        with transaction.atomic():
            tag = uuid.uuid4().hex
            email = f"user{tag}@{domain}"
            user = None
            submitted_password = password

            if case == "active_valid":
                user = make_user(email=email, password=password)
            elif case == "inactive_valid":
                user = make_user(email=email, password=password, is_active=False)
            elif case == "wrong_password":
                assume(other_password != password)
                user = make_user(email=email, password=password)
                submitted_password = other_password

            last_login_before = user.last_login if user else None
            tokens_before = OutstandingToken.objects.count()
            audit_before = set(AuditLog.objects.values_list("id", flat=True))

            with override_settings(**PRODUCTION):
                response = _login(client, email.upper() if upper else email, submitted_password)

            assert response.status_code == 401
            assert response.content == EXPECTED_BODY
            assert b"access" not in response.content and b"refresh" not in response.content
            assert OutstandingToken.objects.count() == tokens_before

            if user is not None:
                user.refresh_from_db()
                assert user.last_login == last_login_before

            rows = list(AuditLog.objects.exclude(id__in=audit_before))
            assert len(rows) == 1
            assert rows[0].action == "auth.login_failed"
            assert rows[0].metadata["reason"] == "local_idp_disabled"
            assert not any(r.action == "auth.login_succeeded" for r in rows)
            raise _Rollback
    except _Rollback:
        pass


def test_same_valid_credentials_succeed_outside_production():
    """Control: without the Production override the same credentials log in, so the property is not vacuous."""
    password = random_password()
    user = make_user(password=password)
    with override_settings(**LOCAL):
        response = _login(APIClient(), user.email, password)
    assert response.status_code == 200
    body = response.json()
    assert body["access"] and body["refresh"]
