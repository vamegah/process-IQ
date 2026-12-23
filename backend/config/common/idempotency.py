"""Idempotent create POSTs (Requirement 4.6).

A DRF create view opts in by adding `IdempotentCreateMixin` before its create base class.
When the request carries an `Idempotency-Key` header, the first successful (2xx) response is
stored per user and key for 24 hours, and repeats replay it without calling `create()` again,
even when the body differs. Requests without the header are processed normally.
"""

import hashlib
import json

from django.core.cache import cache
from rest_framework import status
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from .exceptions import error_body

IDEMPOTENCY_HEADER = "Idempotency-Key"
IDEMPOTENCY_TTL_SECONDS = 24 * 60 * 60
IDEMPOTENCY_LOCK_SECONDS = 30
MAX_KEY_LENGTH = 255
REPLAY_HEADER = "Idempotent-Replayed"


def _key_error(raw_key):
    """Return an error message when the key is invalid, else None."""
    if not 1 <= len(raw_key) <= MAX_KEY_LENGTH:
        return f"Must be between 1 and {MAX_KEY_LENGTH} characters."
    if not raw_key.isprintable():
        return "Must contain only printable characters."
    return None


def _cache_key(user_id, raw_key, suffix=""):
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
    return f"idempotency:{user_id}:{digest}{suffix}"


def _json_safe(data):
    return json.loads(JSONRenderer().render(data)) if data is not None else None


def _replay(stored):
    response = Response(stored["data"], status=stored["status"])
    response[REPLAY_HEADER] = "true"
    return response


def stored_response(request):
    """Return the stored ``{"status", "data"}`` for this user and Idempotency-Key, else None.

    Applies the mixin's rules: the user must be authenticated and the header present and valid.
    An invalid key returns None here; the mixin still answers it with a 400 later. Views use this
    to authorize a replay against the original resource instead of the repeat's body.
    """
    raw_key = request.headers.get(IDEMPOTENCY_HEADER)
    user = request.user
    if raw_key is None or not getattr(user, "is_authenticated", False) or _key_error(raw_key):
        return None
    user_id = getattr(user, "pk", None) or getattr(user, "id", None)
    return cache.get(_cache_key(user_id, raw_key))


class IdempotentCreateMixin:
    """Wraps `create()`; place before the class that defines `create()` in the bases."""

    def create(self, request, *args, **kwargs):
        raw_key = request.headers.get(IDEMPOTENCY_HEADER)
        user = request.user
        if raw_key is None or not getattr(user, "is_authenticated", False):
            return super().create(request, *args, **kwargs)

        message = _key_error(raw_key)
        if message:
            return Response(
                error_body("validation_error", "Invalid input.", {IDEMPOTENCY_HEADER: [message]}),
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_id = getattr(user, "pk", None) or getattr(user, "id", None)
        result_key = _cache_key(user_id, raw_key)
        lock_key = _cache_key(user_id, raw_key, ":lock")

        stored = cache.get(result_key)
        if stored is not None:
            return _replay(stored)

        if not cache.add(lock_key, 1, IDEMPOTENCY_LOCK_SECONDS):
            return Response(
                error_body("idempotency_in_progress", "A request with this Idempotency-Key is still being processed."),
                status=status.HTTP_409_CONFLICT,
            )
        try:
            # Another request may have finished between the first lookup and taking the lock.
            stored = cache.get(result_key)
            if stored is not None:
                return _replay(stored)

            response = super().create(request, *args, **kwargs)
            if 200 <= response.status_code < 300:
                cache.set(
                    result_key,
                    {"status": response.status_code, "data": _json_safe(response.data)},
                    IDEMPOTENCY_TTL_SECONDS,
                )
            return response
        finally:
            cache.delete(lock_key)
