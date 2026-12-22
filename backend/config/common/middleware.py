"""Request correlation id middleware (Requirement 10.3).

Echoes a well-formed incoming X-Request-ID header, otherwise generates a UUID4, and sets it on
every response, including error responses. Placed first in MIDDLEWARE so it wraps everything else.
"""

import re
import uuid

HEADER = "X-Request-ID"
_META_KEY = "HTTP_X_REQUEST_ID"

# Accept client ids up to 128 safe characters; anything else is replaced, so a header value
# can never carry control characters or be used to bloat logs.
_VALID_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def resolve_request_id(incoming):
    if incoming and _VALID_ID.match(incoming):
        return incoming
    return str(uuid.uuid4())


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = resolve_request_id(request.META.get(_META_KEY))
        response = self.get_response(request)
        response[HEADER] = request.request_id
        return response
