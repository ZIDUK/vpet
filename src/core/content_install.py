"""Recoverable content-install session (SPEC-CONTENT-DELIVERY-002).

Pure session + injectable store. Does not open USB, Serial, or LittleFS itself.
"""
from __future__ import annotations

import hashlib
import re
from collections import namedtuple

InstallResult = namedtuple("InstallResult", "state")

_ID_RE = re.compile(r"^[a-z][a-z0-9._-]{0,39}$")
_VER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


class InstallError(ValueError):
    pass


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class MemoryInstallStore:
    """In-memory stand-in for LittleFS staging/packages layout."""

    STAGING = "/staging/pack.bin"

    def __init__(self):
        self.files = {}
        self.active = None  # (id, version) or None

    def clear_staging(self):
        self.files.pop(self.STAGING, None)

    def staging_bytes(self):
        return len(self.files.get(self.STAGING, b""))

    def write_staging(self, offset, data):
        end = offset + len(data)
        buf = bytearray(self.files.get(self.STAGING, b""))
        if len(buf) < end:
            buf.extend(b"\0" * (end - len(buf)))
        buf[offset:offset + len(data)] = data
        self.files[self.STAGING] = bytes(buf)

    def read_staging(self):
        return self.files.get(self.STAGING, b"")

    def activate(self, package_id, version, expected_sha256):
        data = self.read_staging()
        if _sha256(data) != expected_sha256:
            raise InstallError("Staging hash mismatch")
        path = f"/packages/{package_id}/{version}/pack.bin"
        self.files[path] = data
        self.clear_staging()
        self.active = (package_id, version)
        self.files["/packages/active.json"] = (
            f'{{"id":"{package_id}","version":"{version}"}}'
        ).encode()


class ContentInstallSession:
    def __init__(self):
        self.state = "idle"
        self.package_id = None
        self.version = None
        self.total_bytes = 0
        self.expected_sha256 = None
        self.received = 0
        self._chunk_map = {}  # offset -> (size, sha)

    def begin(self, package_id, version, total_bytes, sha256, store):
        if not isinstance(package_id, str) or not _ID_RE.match(package_id):
            raise InstallError("Invalid package id")
        if not isinstance(version, str) or not _VER_RE.match(version):
            raise InstallError("Invalid package version")
        if type(total_bytes) is not int or total_bytes <= 0 or total_bytes > 8 * 1024 * 1024:
            raise InstallError("Invalid package size")
        if not isinstance(sha256, str) or len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256):
            raise InstallError("Invalid package digest")
        if self.state not in ("idle", "aborted", "activated"):
            raise InstallError("Install session busy")
        store.clear_staging()
        self.package_id = package_id
        self.version = version
        self.total_bytes = total_bytes
        self.expected_sha256 = sha256
        self.received = 0
        self._chunk_map = {}
        self.state = "receiving"
        return InstallResult(self.state)

    def write_chunk(self, offset, data, chunk_sha256, store):
        if self.state != "receiving":
            raise InstallError("Not receiving")
        if type(offset) is not int or offset < 0 or not isinstance(data, (bytes, bytearray)):
            raise InstallError("Invalid chunk")
        data = bytes(data)
        if not data or offset + len(data) > self.total_bytes:
            raise InstallError("Chunk out of range")
        if not isinstance(chunk_sha256, str) or _sha256(data) != chunk_sha256:
            raise InstallError("Chunk hash mismatch")
        previous = self._chunk_map.get(offset)
        if previous is not None:
            if previous == (len(data), chunk_sha256):
                return InstallResult(self.state)
            raise InstallError("Conflicting chunk")
        if offset > self.received:
            raise InstallError("Chunk gap")
        if offset < self.received and offset not in self._chunk_map:
            raise InstallError("Chunk overlap")
        store.write_staging(offset, data)
        self._chunk_map[offset] = (len(data), chunk_sha256)
        self.received = max(self.received, offset + len(data))
        # Contiguous received length from 0
        cursor = 0
        while cursor in self._chunk_map:
            size, _ = self._chunk_map[cursor]
            cursor += size
        self.received = cursor
        if self.received == self.total_bytes:
            if _sha256(store.read_staging()[: self.total_bytes]) != self.expected_sha256:
                raise InstallError("Package hash mismatch")
            # Trim staging to exact size
            store.files[store.STAGING] = store.read_staging()[: self.total_bytes]
            self.state = "ready"
        return InstallResult(self.state)

    def commit(self, store):
        if self.state != "ready":
            raise InstallError("Install not ready")
        store.activate(self.package_id, self.version, self.expected_sha256)
        self.state = "activated"
        self._chunk_map = {}
        return InstallResult(self.state)

    def abort(self, store):
        store.clear_staging()
        self.state = "aborted"
        self.received = 0
        self._chunk_map = {}
        return InstallResult(self.state)
