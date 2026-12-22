"""Django error handlers returning a Controlled_Error_Response (Requirements 10.2, 10.3).

Used for requests that never reach a DRF view: unmatched paths, disallowed hosts and
unhandled errors raised outside DRF. Bodies are generic: no exception text, path or stack trace.
The request-id middleware adds X-Request-ID to these responses.
"""

from django.http import JsonResponse

from config.common.exceptions import error_body


def _json(status, code, message):
    return JsonResponse(error_body(code, message), status=status)


def bad_request(request, exception=None):
    return _json(400, "bad_request", "Bad request.")


def permission_denied(request, exception=None):
    return _json(403, "permission_denied", "You do not have permission to perform this action.")


def page_not_found(request, exception=None):
    return _json(404, "not_found", "Not found.")


def server_error(request):
    return _json(500, "server_error", "Internal server error.")
