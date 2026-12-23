"""Test doubles for the scanner (used by settings_test.py)."""
from __future__ import annotations

import base64

from apps.production.ingestion.scanner import ScanInput, ScanResult, ScannerUnavailable, iter_chunks

# The standard EICAR antivirus test string, stored base64-encoded so that this file does
# not contain the literal signature (desktop antivirus and secret scanners flag it).
EICAR = base64.b64decode(
    "WDVPIVAlQEFQWzRcUFpYNTQoUF4pN0NDKTd9JEVJQ0FSLVNUQU5EQVJELUFOVElWSVJVUy1URVNULUZJTEUhJEgrSCo="
)
FAKE_SIGNATURE = "Eicar-Test-Signature"


class FakeScanner:
    """Flags content containing the EICAR string. Set ``unavailable`` to simulate an outage."""

    unavailable = False  # class-level switch so get_scanner() instances honor it

    def __init__(self, unavailable: bool | None = None):
        if unavailable is not None:
            self.unavailable = unavailable

    def scan(self, stream: ScanInput) -> ScanResult:
        if self.unavailable:
            raise ScannerUnavailable("fake scanner unavailable")
        tail = b""
        for chunk in iter_chunks(stream):
            window = tail + chunk
            if EICAR in window:
                return ScanResult(clean=False, signature=FAKE_SIGNATURE)
            tail = window[-(len(EICAR) - 1) :]
        return ScanResult(clean=True, signature=None)
