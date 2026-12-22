"""Login, refresh and logout (Requirements 1.1-1.8, 7.1, 7.2, 10.8)."""

import pytest
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

from apps.accounts.tests.factories import make_user, random_password
from apps.audit_logs.models import AuditLog

pytestmark = pytest.mark.django_db

LOGIN = "/api/v1/auth/login/"
REFRESH = "/api/v1/auth/refresh/"
LOGOUT = "/api/v1/auth/logout/"


@pytest.fixture(autouse=True)
def _isolate_throttle(settings, monkeypatch):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "auth-tests"}}
    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"login": "1000/min"})
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def credentials():
    password = random_password()
    user = make_user(password=password)
    return user, password


def _login(client, email, password):
    return client.post(LOGIN, {"email": email, "password": password}, format="json")


def test_auth_login_success(client, credentials):
    user, password = credentials
    response = _login(client, user.email, password)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access", "refresh"}
    user.refresh_from_db()
    assert user.last_login is not None
    row = AuditLog.objects.get(action="auth.login_succeeded")
    assert row.actor_id == user.id
    assert row.resource_id == str(user.id)


def test_email_lookup_is_case_insensitive(client, credentials):
    user, password = credentials
    assert _login(client, f"  {user.email.upper()} ", password).status_code == 200


def test_auth_login_failure(client, credentials):
    user, password = credentials
    wrong = random_password()
    response = _login(client, user.email, wrong)
    assert response.status_code == 401
    assert response.json() == {
        "error": {"code": "invalid_credentials", "message": "Invalid email or password.", "details": {}}
    }
    row = AuditLog.objects.get(action="auth.login_failed")
    assert row.actor_id is None
    assert row.metadata == {"email": user.email, "reason": "wrong_password"}
    assert wrong not in str(row.metadata) and wrong not in row.resource_id and wrong not in row.action


def test_auth_inactive_user(client):
    password = random_password()
    user = make_user(password=password, is_active=False)
    response = _login(client, user.email, password)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
    assert AuditLog.objects.get(action="auth.login_failed").metadata["reason"] == "inactive_account"


def test_failure_bodies_are_byte_identical(client, credentials):
    user, password = credentials
    inactive_password = random_password()
    inactive = make_user(password=inactive_password, is_active=False)
    bodies = {
        _login(client, "nobody@example.com", random_password()).content,
        _login(client, user.email, random_password()).content,
        _login(client, inactive.email, inactive_password).content,
    }
    with override_settings(PROCESSIQ_LOCAL_IDP_ENABLED=False):
        disabled = _login(client, user.email, password)
        assert disabled.status_code == 401
        bodies.add(disabled.content)
    assert len(bodies) == 1
    reasons = sorted(r.metadata["reason"] for r in AuditLog.objects.filter(action="auth.login_failed"))
    assert reasons == ["inactive_account", "local_idp_disabled", "unknown_email", "wrong_password"]


def test_login_missing_fields_is_400(client):
    response = client.post(LOGIN, {"email": "a@example.com"}, format="json")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert "password" in response.json()["error"]["details"]


def test_refresh_and_logout(client, credentials):
    user, password = credentials
    tokens = _login(client, user.email, password).json()

    refreshed = client.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
    assert refreshed.status_code == 200
    assert "access" in refreshed.json()

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    out = client.post(LOGOUT, {"refresh": tokens["refresh"]}, format="json")
    assert out.status_code == 204
    assert AuditLog.objects.filter(action="auth.logout", actor=user).count() == 1

    client.credentials()
    after = client.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
    assert after.status_code == 401
    assert after.json()["error"]["code"] == "invalid_refresh_token"


def test_refresh_with_garbage_is_401(client):
    response = client.post(REFRESH, {"refresh": "not-a-token"}, format="json")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_refresh_token"


def test_refresh_missing_field_is_400(client):
    assert client.post(REFRESH, {}, format="json").status_code == 400


def test_logout_with_another_users_refresh_token_is_401(client, credentials):
    user, password = credentials
    other_password = random_password()
    other = make_user(password=other_password)
    mine = _login(client, user.email, password).json()
    theirs = _login(client, other.email, other_password).json()

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {mine['access']}")
    response = client.post(LOGOUT, {"refresh": theirs["refresh"]}, format="json")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_refresh_token"
    assert BlacklistedToken.objects.count() == 0


def test_unauthenticated_401(client):
    response = client.post(LOGOUT, {"refresh": "x"}, format="json")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


def test_login_throttled(client, credentials, monkeypatch):
    user, password = credentials
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"login": "2/min"})
    assert _login(client, user.email, password).status_code == 200
    assert _login(client, user.email, password).status_code == 200
    response = _login(client, user.email, password)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "throttled"
    assert "Retry-After" in response.headers
