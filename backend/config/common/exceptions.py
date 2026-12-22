"""DRF exception handler that returns a Controlled_Error_Response for every error.

Shape: {"error": {"code": str, "message": str, "details": dict | list}}
(Requirements 10.2, 10.5; design.md "Error Handling").
"""

import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("processiq.api")

# DRF exception class -> error.code. Checked in order, so subclasses come before parents.
_CODES = (
    (exceptions.ValidationError, "validation_error"),
    (exceptions.NotAuthenticated, "not_authenticated"),
    (exceptions.AuthenticationFailed, "not_authenticated"),
    (exceptions.PermissionDenied, "permission_denied"),
    (exceptions.NotFound, "not_found"),
    (exceptions.MethodNotAllowed, "method_not_allowed"),
    (exceptions.NotAcceptable, "not_acceptable"),
    (exceptions.UnsupportedMediaType, "unsupported_media_type"),
    (exceptions.Throttled, "throttled"),
    (exceptions.ParseError, "parse_error"),
)

_MESSAGES = {
    "validation_error": "Invalid input.",
    "server_error": "Internal server error.",
}


def error_body(code, message, details=None):
    """Build a Controlled_Error_Response body."""
    return {"error": {"code": code, "message": message, "details": details if details is not None else {}}}


def _code_for(exc):
    for exc_class, code in _CODES:
        if isinstance(exc, exc_class):
            return code
    return getattr(exc, "default_code", "error")


def exception_handler(exc, context):
    # Convert Django's Http404 and PermissionDenied to DRF exceptions first, as DRF does internally,
    # so the error code below is chosen from the converted class.
    if isinstance(exc, Http404):
        exc = exceptions.NotFound(*exc.args)
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied(*exc.args)

    response = drf_exception_handler(exc, context)

    if response is None:
        # Unhandled error: log it with the request id, never put the traceback or exception text in the body.
        request = context.get("request")
        logger.exception(
            "Unhandled API error",
            extra={"request_id": getattr(request, "request_id", None)},
        )
        return Response(
            error_body("server_error", _MESSAGES["server_error"]),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    code = _code_for(exc)
    if code == "validation_error":
        message = _MESSAGES["validation_error"]
        details = response.data if isinstance(response.data, (dict, list)) else {"non_field_errors": [response.data]}
    else:
        detail = getattr(exc, "detail", None)
        message = str(detail) if detail is not None and not isinstance(detail, (dict, list)) else str(exc)
        details = detail if isinstance(detail, (dict, list)) else {}

    # Keep DRF's headers (WWW-Authenticate, Retry-After, Allow); replace only the body.
    response.data = error_body(code, message, details)
    return response
