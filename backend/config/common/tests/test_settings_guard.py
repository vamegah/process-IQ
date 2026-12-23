"""Environment guard, startup failure and login throttle configuration (Requirements 1.9, 10.6, 10.8)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

BACKEND_DIR = Path(__file__).resolve().parents[3]

_BASE_ENV = {
    "DJANGO_SECRET_KEY": "subprocess-test-key-not-a-secret",
    "DB_NAME": "processiq_test",
    "DB_USER": "processiq",
    "DB_PASSWORD": "test-only-placeholder",
}


# Task 1.2 requires these in staging/production. Placeholders only, not credentials.
_S3_NAMES = (
    "S3_ENDPOINT_URL",
    "S3_ACCESS_KEY_ID",
    "S3_SECRET_ACCESS_KEY",
    "S3_BUCKET_NAME",
    "S3_QUARANTINE_BUCKET_NAME",
    "S3_REGION_NAME",
)
_S3_PLACEHOLDERS = {name: "test-placeholder" for name in _S3_NAMES}


def load_settings(**overrides):
    """Import config.settings in a fresh interpreter with a controlled environment.

    settings.py loads the repo-root .env with override=False, so a variable that is present in
    the subprocess environment (even as an empty string) wins over .env. S3 variables are always
    set explicitly here so a developer's local .env cannot mask or change the result.
    """
    env = {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "PATH"}}
    env.update(_BASE_ENV)
    env.update(_S3_PLACEHOLDERS)
    env.update(overrides)
    code = (
        "import config.settings as s; "
        "print(s.PROCESSIQ_ENVIRONMENT, s.PROCESSIQ_LOCAL_IDP_ENABLED)"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env, capture_output=True, text=True)


def test_production_env_refuses_local_idp():
    result = load_settings(PROCESSIQ_ENVIRONMENT="production", PROCESSIQ_LOCAL_IDP_ENABLED="true")
    assert result.returncode != 0
    assert "PROCESSIQ_ENVIRONMENT" in result.stderr
    assert "PROCESSIQ_LOCAL_IDP_ENABLED" in result.stderr


def test_production_defaults_local_idp_off():
    result = load_settings(PROCESSIQ_ENVIRONMENT="production", PROCESSIQ_LOCAL_IDP_ENABLED="")
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["production", "False"]


@pytest.mark.parametrize("environment", ["production", "staging"])
def test_missing_s3_variables_fail_startup_naming_them(environment):
    result = load_settings(
        PROCESSIQ_ENVIRONMENT=environment,
        PROCESSIQ_LOCAL_IDP_ENABLED="",
        **{name: "" for name in _S3_NAMES},
    )
    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr
    for name in _S3_NAMES:
        assert name in result.stderr


def test_local_environment_does_not_require_s3_variables():
    result = load_settings(PROCESSIQ_ENVIRONMENT="local", **{name: "" for name in _S3_NAMES})
    assert result.returncode == 0, result.stderr


def test_invalid_environment_is_rejected():
    result = load_settings(PROCESSIQ_ENVIRONMENT="prod")
    assert result.returncode != 0
    assert "PROCESSIQ_ENVIRONMENT" in result.stderr


def test_local_default_enables_local_idp():
    result = load_settings(PROCESSIQ_ENVIRONMENT="", PROCESSIQ_LOCAL_IDP_ENABLED="")
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["local", "True"]


def test_environment_value_is_case_insensitive():
    result = load_settings(PROCESSIQ_ENVIRONMENT="Staging", PROCESSIQ_LOCAL_IDP_ENABLED="")
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["staging", "True"]


def test_missing_secret_key_fails_startup():
    result = load_settings(DJANGO_SECRET_KEY="")
    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in result.stderr


@pytest.mark.urls("config.common.tests.urls")
def test_login_scope_throttle_returns_429_with_retry_after(settings, monkeypatch):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "throttle"}}
    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"login": "2/min"})

    client = APIClient()
    assert client.post("/throttled/", {}, format="json").status_code == 200
    assert client.post("/throttled/", {}, format="json").status_code == 200
    response = client.post("/throttled/", {}, format="json")

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "throttled"
    assert "Retry-After" in response.headers
    cache.clear()


def test_default_login_throttle_rate_is_configured(settings):
    from django.conf import settings as s

    assert "login" in s.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]
