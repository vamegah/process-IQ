import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from config.common import idempotency
from config.common.tests import urls as test_urls

pytestmark = pytest.mark.urls("config.common.tests.urls")

URL = "/idempotent-create/"


class FakeUser:
    is_authenticated = True

    def __init__(self, pk):
        self.pk = pk
        self.id = pk


@pytest.fixture(autouse=True)
def local_cache(settings):
    settings.CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "idem"}}
    cache.clear()
    test_urls.IDEMPOTENT_RECORDS.clear()
    yield
    cache.clear()


def client_for(user_id=1):
    client = APIClient()
    client.force_authenticate(user=FakeUser(user_id))
    return client


def post(client, body, key=None):
    kwargs = {"HTTP_IDEMPOTENCY_KEY": key} if key is not None else {}
    return client.post(URL, body, format="json", **kwargs)


def test_replay_returns_identical_status_and_body():
    client = client_for()
    first = post(client, {"name": "a"}, "k1")
    second = post(client, {"name": "a"}, "k1")
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
    assert second["Idempotent-Replayed"] == "true"
    assert "Idempotent-Replayed" not in first
    assert len(test_urls.IDEMPOTENT_RECORDS) == 1


def test_replay_with_different_body_does_not_create():
    client = client_for()
    first = post(client, {"name": "a"}, "k1")
    second = post(client, {"name": "different"}, "k1")
    assert second.json() == first.json()
    assert test_urls.IDEMPOTENT_RECORDS == ["a"]


def test_same_key_different_users_create_separately():
    post(client_for(1), {"name": "a"}, "k1")
    second = post(client_for(2), {"name": "b"}, "k1")
    assert second.status_code == 201
    assert "Idempotent-Replayed" not in second
    assert test_urls.IDEMPOTENT_RECORDS == ["a", "b"]


def test_different_keys_create_separately():
    client = client_for()
    post(client, {"name": "a"}, "k1")
    post(client, {"name": "b"}, "k2")
    assert test_urls.IDEMPOTENT_RECORDS == ["a", "b"]


def test_no_header_processes_normally_each_time():
    client = client_for()
    post(client, {"name": "a"})
    post(client, {"name": "a"})
    assert test_urls.IDEMPOTENT_RECORDS == ["a", "a"]


def test_error_responses_are_not_cached():
    client = client_for()
    failed = post(client, {"fail": True}, "k1")
    assert failed.status_code == 400
    retry = post(client, {"name": "fixed"}, "k1")
    assert retry.status_code == 201
    assert test_urls.IDEMPOTENT_RECORDS == ["fixed"]


@pytest.mark.parametrize("key", ["", "x" * 256, "bad\nkey"])
def test_malformed_key_returns_400(key):
    response = post(client_for(), {"name": "a"}, key)
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "Idempotency-Key" in error["details"]
    assert test_urls.IDEMPOTENT_RECORDS == []


def test_in_progress_lock_returns_409():
    lock_key = idempotency._cache_key(1, "k1", ":lock")
    cache.add(lock_key, 1, 30)
    response = post(client_for(1), {"name": "a"}, "k1")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "idempotency_in_progress"
    assert test_urls.IDEMPOTENT_RECORDS == []


def _request_for(user, key):
    class Req:
        headers = {} if key is None else {"Idempotency-Key": key}

    req = Req()
    req.user = user
    return req


def test_stored_response_absent_header_is_none():
    post(client_for(1), {"name": "a"}, "k1")
    assert idempotency.stored_response(_request_for(FakeUser(1), None)) is None


def test_stored_response_other_user_is_none():
    post(client_for(1), {"name": "a"}, "k1")
    assert idempotency.stored_response(_request_for(FakeUser(2), "k1")) is None


def test_stored_response_returns_stored_dict():
    first = post(client_for(1), {"name": "a"}, "k1")
    stored = idempotency.stored_response(_request_for(FakeUser(1), "k1"))
    assert stored == {"status": 201, "data": first.json()}


@pytest.mark.parametrize("key", ["", "x" * 256, "bad\nkey"])
def test_stored_response_invalid_key_is_none(key):
    assert idempotency.stored_response(_request_for(FakeUser(1), key)) is None


def test_lock_released_after_request():
    post(client_for(1), {"fail": True}, "k1")
    assert cache.get(idempotency._cache_key(1, "k1", ":lock")) is None
