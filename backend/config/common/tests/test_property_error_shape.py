import json
import re
import uuid

from django.test import Client, override_settings
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

_VALID_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_TEST_URLCONF = "config.common.tests.urls"
_ROOT_URLCONF = "config.urls"

_KNOWN_ROUTES = ["ok/", "validation/", "protected/", "forbidden/", "not-found/", "crash/", "plain-crash/"]
_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
_BODY_METHODS = {"POST", "PUT", "PATCH"}

_SEGMENT = st.text(alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.~", min_size=1, max_size=20)

# Known routes are served by the test URLconf; unmatched paths by the project root URLconf,
# which wires handler404.
_requests = st.one_of(
    st.tuples(st.just(_TEST_URLCONF), st.sampled_from(_KNOWN_ROUTES).map(lambda r: "/" + r)),
    st.tuples(
        st.just(_ROOT_URLCONF),
        st.lists(_SEGMENT, min_size=1, max_size=4).map(lambda s: "/api/v1/x-" + "/".join(s) + "/"),
    ),
)

_WELL_FORMED_ID = st.from_regex(_VALID_ID, fullmatch=True)
_MALFORMED_ID = st.one_of(
    st.text(alphabet=[chr(c) for c in range(0x20, 0x7F)], max_size=200).filter(lambda s: not _VALID_ID.match(s)),
    st.text(alphabet="ab", min_size=129, max_size=200),
)
_REQUEST_ID = st.one_of(st.none(), _WELL_FORMED_ID, _MALFORMED_ID)

_BODIES = st.dictionaries(
    st.text(alphabet="abcdefghij", min_size=1, max_size=5),
    st.one_of(st.integers(), st.text(max_size=15), st.booleans(), st.none()),
    max_size=4,
)


# Feature: 00-platform-foundation, Property 11: Error responses share one shape and carry a request id
@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(target=_requests, method=st.sampled_from(_METHODS), body=_BODIES, incoming=_REQUEST_ID)
def test_error_responses_share_one_shape_and_carry_request_id(target, method, body, incoming):
    urlconf, path = target
    extra = {} if incoming is None else {"HTTP_X_REQUEST_ID": incoming}

    with override_settings(DEBUG=False, ROOT_URLCONF=urlconf):
        client = Client(raise_request_exception=False)
        if method in _BODY_METHODS:
            response = client.generic(method, path, data=json.dumps(body), content_type="application/json", **extra)
        else:
            response = client.generic(method, path, **extra)

    request_id = response.headers.get("X-Request-ID")
    assert request_id
    if incoming is not None and _VALID_ID.match(incoming):
        assert request_id == incoming
    else:
        assert uuid.UUID(request_id).version == 4
        assert str(uuid.UUID(request_id)) == request_id

    if response.status_code >= 400:
        assert response["Content-Type"].startswith("application/json")
        payload = response.json()
        assert set(payload) == {"error"}
        error = payload["error"]
        assert set(error) == {"code", "message", "details"}
        assert isinstance(error["code"], str) and error["code"]
        assert isinstance(error["message"], str) and error["message"]
        assert isinstance(error["details"], (dict, list))

        if path == "/validation/" and method == "POST" and response.status_code == 400:
            assert isinstance(error["details"], dict) and error["details"]
