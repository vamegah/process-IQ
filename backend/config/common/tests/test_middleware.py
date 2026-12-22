import uuid

import pytest
from rest_framework.test import APIClient

from config.common.middleware import resolve_request_id

pytestmark = pytest.mark.urls("config.common.tests.urls")


def test_generates_uuid_when_header_missing():
    response = APIClient().get("/ok/")
    uuid.UUID(response.headers["X-Request-ID"])


def test_echoes_valid_incoming_id():
    response = APIClient().get("/ok/", HTTP_X_REQUEST_ID="abc-123.def:9")
    assert response.headers["X-Request-ID"] == "abc-123.def:9"


@pytest.mark.parametrize("bad", ["", "has space", "x" * 129, "semi;colon", "new\nline"])
def test_replaces_malformed_incoming_id(bad):
    rid = resolve_request_id(bad)
    assert rid != bad
    uuid.UUID(rid)


@pytest.mark.parametrize("path", ["/validation/", "/protected/", "/forbidden/", "/crash/", "/missing-route/"])
def test_error_responses_carry_request_id(path):
    client = APIClient()
    response = client.post(path, {}, format="json") if path == "/validation/" else client.get(path)
    assert response.status_code >= 400
    assert response.headers["X-Request-ID"]


def test_each_request_gets_a_new_id():
    client = APIClient()
    first = client.get("/ok/").headers["X-Request-ID"]
    second = client.get("/ok/").headers["X-Request-ID"]
    assert first != second
