import json

import pytest
from django.test import Client

from config.common.tests.urls import plain_crash  # noqa: F401  (ensures test urlconf is importable)


def _assert_shape(response, status, code):
    assert response.status_code == status
    assert response["Content-Type"].startswith("application/json")
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    assert response.headers["X-Request-ID"]
    return body


def test_unmatched_path_error_shape(settings):
    settings.DEBUG = False
    response = Client().get("/api/v1/does-not-exist/")
    body = _assert_shape(response, 404, "not_found")
    assert "does-not-exist" not in str(body)


def test_disallowed_host_error_shape(settings):
    settings.DEBUG = False
    settings.ALLOWED_HOSTS = ["localhost"]
    response = Client().get("/api/v1/", HTTP_HOST="evil.example.com")
    _assert_shape(response, 400, "bad_request")


@pytest.mark.urls("config.common.tests.urls")
def test_unhandled_error_outside_drf_hides_internals(settings):
    settings.DEBUG = False
    response = Client(raise_request_exception=False).get("/plain-crash/")
    body = _assert_shape(response, 500, "server_error")
    assert "secret" not in str(body)
    assert "Traceback" not in str(body)


def test_permission_denied_handler_shape(rf):
    from config.common.error_views import permission_denied

    response = permission_denied(rf.get("/x/"), Exception("private"))
    assert response.status_code == 403
    assert json.loads(response.content)["error"]["code"] == "permission_denied"
    assert "private" not in response.content.decode()
