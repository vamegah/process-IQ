"""Task 1.3: ClamdScanner against an in-process clamd-speaking server, FakeScanner, storage helpers."""
import io
import socketserver
import struct
import threading
import uuid

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings
from hypothesis import given, settings as hsettings, strategies as st

from apps.production.ingestion import storage
from apps.production.ingestion.scanner import (
    INSTREAM_COMMAND,
    ClamdScanner,
    ScannerUnavailable,
    ScanResult,
    get_scanner,
)
from apps.production.ingestion.testing import EICAR, FakeScanner


class _Handler(socketserver.BaseRequestHandler):
    def _recv(self, n):
        buf = b""
        while len(buf) < n:
            part = self.request.recv(n - len(buf))
            if not part:
                raise EOFError
            buf += part
        return buf

    def handle(self):
        srv = self.server
        try:
            cmd = self._recv(len(INSTREAM_COMMAND))
            srv.command = cmd
            payload, sizes = b"", []
            while True:
                (n,) = struct.unpack(">I", self._recv(4))
                if n == 0:
                    srv.terminated = True
                    break
                sizes.append(n)
                payload += self._recv(n)
            srv.payload, srv.sizes = payload, sizes
            if srv.reply is not None:
                self.request.sendall(srv.reply)
            elif srv.hang:
                srv.release.wait(5)
        except EOFError:
            pass


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, reply=None, hang=False):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.reply, self.hang = reply, hang
        self.command, self.payload, self.sizes, self.terminated = None, None, [], False
        self.release = threading.Event()
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    @property
    def port(self):
        return self.server_address[1]

    def close(self):
        self.release.set()
        self.shutdown()
        self.server_close()


@pytest.fixture
def clamd():
    servers = []

    def make(reply=None, hang=False):
        s = _Server(reply, hang)
        servers.append(s)
        return s

    yield make
    for s in servers:
        s.close()


def _scan(server, data, timeout=2):
    return ClamdScanner("127.0.0.1", server.port, timeout).scan(data)


def test_clean(clamd):
    s = clamd(b"stream: OK\0")
    assert _scan(s, b"hello") == ScanResult(clean=True, signature=None)
    assert s.command == b"zINSTREAM\0" and s.terminated and s.payload == b"hello"


def test_found_signature(clamd):
    r = _scan(clamd(b"stream: Win.Test.Foo-1 FOUND\0"), b"x")
    assert r == ScanResult(clean=False, signature="Win.Test.Foo-1")


@pytest.mark.parametrize(
    "reply", [b"INSTREAM size limit exceeded. ERROR\0", b"stream: boom ERROR\0", b"garbage\0", b"stream: FOUND\0", b""]
)
def test_error_and_garbage_replies_are_unavailable(clamd, reply):
    with pytest.raises(ScannerUnavailable):
        _scan(clamd(reply), b"x")


def test_timeout(clamd):
    with pytest.raises(ScannerUnavailable):
        _scan(clamd(hang=True), b"x", timeout=0.3)


def test_connection_refused():
    s = _Server()
    port = s.port
    s.close()
    with pytest.raises(ScannerUnavailable):
        ClamdScanner("127.0.0.1", port, 1).scan(b"x")


def test_framing_multiple_chunks_and_filelike(clamd):
    data = b"a" * (64 * 1024 * 2 + 5)
    s = clamd(b"stream: OK\0")
    assert _scan(s, io.BytesIO(data)).clean
    assert s.sizes == [65536, 65536, 5] and s.terminated and s.payload == data


def test_empty_stream_sends_only_terminator(clamd):
    s = clamd(b"stream: OK\0")
    assert _scan(s, b"").clean
    assert s.sizes == [] and s.terminated


@hsettings(max_examples=100, deadline=None)
@given(st.binary(max_size=300_000))
def test_framed_bytes_reassemble_to_payload(data):
    s = _Server(b"stream: OK\0")
    try:
        assert ClamdScanner("127.0.0.1", s.port, 5).scan(data).clean
        assert s.payload == data and s.terminated and all(0 < n <= 65536 for n in s.sizes)
    finally:
        s.close()


# --- FakeScanner and get_scanner ---


def test_eicar_constant_is_standard():
    assert len(EICAR) == 68 and EICAR.startswith(b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$")


def test_fake_scanner_flags_eicar_across_chunks():
    assert FakeScanner().scan(b"abc").clean
    assert FakeScanner().scan(b"p" * 65530 + EICAR).signature == "Eicar-Test-Signature"
    assert not FakeScanner().scan(io.BytesIO(b"p" * (64 * 1024 - 10) + EICAR + b"z")).clean


def test_fake_scanner_unavailable():
    with pytest.raises(ScannerUnavailable):
        FakeScanner(unavailable=True).scan(b"x")


def test_get_scanner_uses_setting():
    assert isinstance(get_scanner(), FakeScanner)
    with override_settings(IMPORT_SCANNER_CLASS="apps.production.ingestion.scanner.ClamdScanner"):
        assert isinstance(get_scanner(), ClamdScanner)
    with override_settings(IMPORT_SCANNER_CLASS="no.such.Thing"):
        with pytest.raises(ImproperlyConfigured):
            get_scanner()


# --- storage ---

SITE, RUN = uuid.uuid4(), uuid.uuid4()


def test_store_open_round_trip_and_key_format():
    data = b"col\n1\n"
    key, sha, size = storage.store_upload(SITE, RUN, io.BytesIO(data))
    import hashlib

    assert sha == hashlib.sha256(data).hexdigest() and size == len(data)
    assert key == f"imports/{SITE}/{RUN}/{sha}"
    with storage.open_upload(key) as f:
        assert f.read() == data


def test_store_collision_raises():
    storage.store_upload(SITE, RUN, io.BytesIO(b"same"))
    with pytest.raises(storage.StorageKeyConflict):
        storage.store_upload(SITE, RUN, io.BytesIO(b"same"))


@pytest.mark.parametrize("site,run", [("../x", RUN), (SITE, "a/b"), (SITE, ""), (None, RUN)])
def test_invalid_ids_rejected(site, run):
    with pytest.raises(ValueError):
        storage.store_upload(site, run, io.BytesIO(b"x"))


def test_quarantine_moves_object():
    from django.core.files.storage import storages

    key, _, _ = storage.store_upload(SITE, uuid.uuid4(), io.BytesIO(b"bad"))
    storage.quarantine_upload(key)
    assert not storages["import_files"].exists(key)
    with storages["import_quarantine"].open(key, "rb") as f:
        assert f.read() == b"bad"


def test_quarantine_failure_keeps_original(monkeypatch):
    from django.core.files.storage import storages

    key, _, _ = storage.store_upload(SITE, uuid.uuid4(), io.BytesIO(b"bad2"))

    def boom(*a, **k):
        raise OSError("down")

    monkeypatch.setattr(storages["import_quarantine"], "save", boom)
    with pytest.raises(OSError):
        storage.quarantine_upload(key)
    assert storages["import_files"].exists(key)
