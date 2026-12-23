"""Malware scanner interface and the clamd (ClamAV) client (ADR-015, Requirements 2.4, 2.6).

A scanner error is never a clean result: every socket or protocol problem raises
``ScannerUnavailable`` so the pipeline can retry and then fail the run.
"""
from __future__ import annotations

import io
import socket
import struct
from dataclasses import dataclass
from typing import BinaryIO, Protocol, Union

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string

CHUNK_SIZE = 64 * 1024
# clamd "z" command prefix: command is NUL-terminated and replies are NUL-terminated.
INSTREAM_COMMAND = b"zINSTREAM\0"
_END_OF_STREAM = struct.pack(">I", 0)

ScanInput = Union[bytes, bytearray, memoryview, BinaryIO]


class ScannerUnavailable(Exception):
    """The scanner could not produce a trustworthy verdict."""


@dataclass(frozen=True)
class ScanResult:
    clean: bool
    signature: str | None = None


class Scanner(Protocol):
    def scan(self, stream: ScanInput) -> ScanResult: ...


def iter_chunks(stream: ScanInput, chunk_size: int = CHUNK_SIZE):
    """Yield bytes chunks from bytes or a binary file-like object without loading it whole."""
    if isinstance(stream, (bytes, bytearray, memoryview)):
        stream = io.BytesIO(stream)
    while True:
        chunk = stream.read(chunk_size)
        if not chunk:
            return
        yield bytes(chunk)


def parse_reply(reply: bytes) -> ScanResult:
    text = reply.rstrip(b"\0\r\n ").decode("utf-8", errors="replace")
    if text.endswith("ERROR"):
        raise ScannerUnavailable(f"clamd error: {text}")
    if text == "stream: OK":
        return ScanResult(clean=True, signature=None)
    if text.startswith("stream: ") and text.endswith(" FOUND"):
        signature = text[len("stream: ") : -len(" FOUND")].strip()
        if signature:
            return ScanResult(clean=False, signature=signature)
    raise ScannerUnavailable("unparseable clamd reply")


class ClamdScanner:
    def __init__(self, host: str | None = None, port: int | None = None, timeout: float | None = None):
        self.host = host if host is not None else settings.CLAMD_HOST
        self.port = port if port is not None else settings.CLAMD_PORT
        self.timeout = timeout if timeout is not None else settings.CLAMD_TIMEOUT_SECONDS

    def scan(self, stream: ScanInput) -> ScanResult:
        try:
            with socket.create_connection((self.host, self.port), self.timeout) as sock:
                sock.settimeout(self.timeout)
                sock.sendall(INSTREAM_COMMAND)
                for chunk in iter_chunks(stream):
                    sock.sendall(struct.pack(">I", len(chunk)) + chunk)
                sock.sendall(_END_OF_STREAM)
                reply = self._read_reply(sock)
        except (OSError, ValueError) as exc:  # includes timeouts, refused, reset, broken pipe
            raise ScannerUnavailable(f"clamd connection failed: {type(exc).__name__}") from exc
        return parse_reply(reply)

    @staticmethod
    def _read_reply(sock: socket.socket) -> bytes:
        buf = b""
        while len(buf) < 4096:
            data = sock.recv(1024)
            if not data:
                break
            buf += data
            if b"\0" in buf or b"\n" in buf:
                return buf.split(b"\0", 1)[0].split(b"\n", 1)[0]
        raise ScannerUnavailable("clamd closed the connection before a complete reply")


def get_scanner() -> Scanner:
    path = getattr(settings, "IMPORT_SCANNER_CLASS", None)
    try:
        cls = import_string(path)
    except (ImportError, TypeError, AttributeError) as exc:
        raise ImproperlyConfigured(f"IMPORT_SCANNER_CLASS is not importable: {path!r}") from exc
    return cls()
