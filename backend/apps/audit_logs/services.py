from .models import AuditLog


def _strip_passwords(value):
    if isinstance(value, dict):
        return {
            key: _strip_passwords(item)
            for key, item in value.items()
            if not (isinstance(key, str) and key.lower() == "password")
        }
    if isinstance(value, list):
        return [_strip_passwords(item) for item in value]
    return value


def record_event(actor, action, resource_type, resource_id, metadata=None):
    """Append one AuditLog row and return it.

    - `actor` may be None or an anonymous user; both are stored as None.
    - `resource_id` is stored as a string (None becomes "").
    - `metadata` must be a dict (TypeError otherwise). As a defensive measure for
      Requirement 7.2, every key named "password" (case-insensitive) is removed at
      every dict nesting level before storing.
    - The timestamp is always set by the server; callers cannot supply it.
    """
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise TypeError("metadata must be a dict.")
    if actor is not None and not getattr(actor, "is_authenticated", False):
        actor = None
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id="" if resource_id is None else str(resource_id),
        metadata=_strip_passwords(metadata),
    )
