import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.urls("config.common.tests.urls")


def _assert_error_shape(body, code):
    assert set(body) == {"error"}
    assert set(body["error"]) == {"code", "message", "details"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str) and body["error"]["message"]


def test_validation_error_has_field_details():
    response = APIClient().post("/validation/", {"name": "x" * 20}, format="json")
    assert response.status_code == 400
    _assert_error_shape(response.json(), "validation_error")
    assert "name" in response.json()["error"]["details"]


def test_missing_field_is_reported():
    response = APIClient().post("/validation/", {}, format="json")
    assert response.status_code == 400
    assert "name" in response.json()["error"]["details"]


def test_not_authenticated_keeps_status_and_shape():
    response = APIClient().get("/protected/")
    assert response.status_code == 401
    _assert_error_shape(response.json(), "not_authenticated")
    assert "WWW-Authenticate" in response.headers


def test_permission_denied():
    response = APIClient().get("/forbidden/")
    assert response.status_code == 403
    _assert_error_shape(response.json(), "permission_denied")


def test_django_http404_becomes_not_found():
    response = APIClient().get("/not-found/")
    assert response.status_code == 404
    _assert_error_shape(response.json(), "not_found")


def test_method_not_allowed():
    response = APIClient().delete("/ok/")
    assert response.status_code == 405
    _assert_error_shape(response.json(), "method_not_allowed")


def test_unhandled_error_is_500_without_internals():
    response = APIClient().get("/crash/")
    assert response.status_code == 500
    body = response.json()
    _assert_error_shape(body, "server_error")
    assert body["error"]["details"] == {}
    assert "secret internal detail" not in response.content.decode()
    assert "Traceback" not in response.content.decode()


def test_success_is_unchanged():
    response = APIClient().get("/ok/")
    assert response.status_code == 200
    assert response.json() == {"ok": True}
