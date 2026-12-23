"""Object storage helpers for uploaded import files (Requirements 2.4, 2.5).

Keys are ``imports/<site_id>/<run_id>/<sha256>`` in the ``import_files`` storage.
"""
from __future__ import annotations

import hashlib
import uuid
from typing import BinaryIO

from django.core.files import File
from django.core.files.storage import storages

FILES = "import_files"
QUARANTINE = "import_quarantine"
_CHUNK = 64 * 1024


class StorageKeyConflict(Exception):
    """The storage backend did not save the object under the exact requested key."""


def _uuid(value) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError("site_id and run_id must be UUIDs") from exc


def upload_key(site_id, run_id, sha256: str) -> str:
    if len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256):
        raise ValueError("sha256 must be 64 lowercase hex characters")
    return f"imports/{_uuid(site_id)}/{_uuid(run_id)}/{sha256}"


def _save_exact(storage, key: str, fileobj) -> None:
    if storage.exists(key):
        raise StorageKeyConflict("object already exists")
    saved = storage.save(key, File(fileobj))
    if saved != key:
        storage.delete(saved)
        raise StorageKeyConflict("storage saved the object under a different key")


def store_upload(site_id, run_id, fileobj: BinaryIO) -> tuple[str, str, int]:
    """Hash the stream, store it, and return ``(key, sha256, size)``. ``fileobj`` must be seekable."""
    _uuid(site_id), _uuid(run_id)
    fileobj.seek(0)
    digest, size = hashlib.sha256(), 0
    while chunk := fileobj.read(_CHUNK):
        digest.update(chunk)
        size += len(chunk)
    sha256 = digest.hexdigest()
    key = upload_key(site_id, run_id, sha256)
    fileobj.seek(0)
    _save_exact(storages[FILES], key, fileobj)
    return key, sha256, size


def open_upload(key: str):
    return storages[FILES].open(key, "rb")


def quarantine_upload(key: str) -> None:
    """Copy to the quarantine storage under the same key, verify, then delete the original."""
    source, target = storages[FILES], storages[QUARANTINE]
    expected = source.size(key)
    if target.exists(key):  # a retry after a partial failure
        target.delete(key)
    with source.open(key, "rb") as handle:
        _save_exact(target, key, handle)
    if target.size(key) != expected:
        target.delete(key)
        raise StorageKeyConflict("quarantine copy size mismatch")
    source.delete(key)
