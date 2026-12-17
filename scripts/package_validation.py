"""Validate installable vpetpack archives on the host. Never writes to a board."""
from __future__ import annotations

import hashlib
import hmac
import json
import zipfile
from io import BytesIO

from core.content import PetDefinition

PILOT_KEY_ID = "pilot-test-1"
PILOT_SECRET = b"vpet-pilot-test-secret-not-for-production"
MIN_RESERVE_BYTES = 64 * 1024


class PackageValidationError(ValueError):
    pass


def _canonical_path(path: str) -> str:
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        raise PackageValidationError("Invalid content path")
    parts = path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise PackageValidationError("Invalid content path")
    if any(not (c.isascii() and (c.isalnum() or c in "._-")) for part in parts for c in part):
        raise PackageValidationError("Invalid content path characters")
    return path


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def budget_for_install(*, fs_total, fs_used, expanded_bytes, previous_version_bytes=0):
    """Return whether an install fits: new + staging + reserve (old kept until activate)."""
    if any(type(v) is not int or v < 0 for v in (fs_total, fs_used, expanded_bytes, previous_version_bytes)):
        raise PackageValidationError("Invalid budget inputs")
    if fs_used > fs_total:
        raise PackageValidationError("Incoherent filesystem capacity")
    reserve = max(fs_total // 10, MIN_RESERVE_BYTES)
    # Staging holds a full copy; activated tree is additional until old is removed.
    required = expanded_bytes * 2 + reserve
    free = fs_total - fs_used
    # previous_version_bytes is informational: still need staging even when replacing.
    _ = previous_version_bytes
    return {
        "ok": free >= required,
        "required_bytes": required,
        "free_bytes": free,
        "reserve_bytes": reserve,
        "expanded_bytes": expanded_bytes,
        "staging_bytes": expanded_bytes,
    }


def _verify_signature(manifest: dict) -> None:
    signature = manifest.get("signature")
    if not isinstance(signature, dict):
        raise PackageValidationError("Missing package signature")
    if signature.get("alg") != "test-hmac-sha256":
        raise PackageValidationError("Unsupported signature algorithm")
    if signature.get("key_id") != PILOT_KEY_ID:
        raise PackageValidationError("Unknown signature key")
    value = signature.get("value")
    if not isinstance(value, str) or len(value) != 64:
        raise PackageValidationError("Invalid signature value")
    unsigned = {key: manifest[key] for key in manifest if key != "signature"}
    body = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode()
    expected = hmac.new(PILOT_SECRET, body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, value):
        raise PackageValidationError("Invalid package signature")


def build_signed_vpetpack(files: dict) -> bytes:
    """Build a pilot-signed vpetpack ZIP from path->bytes (must include content.json)."""
    if "content.json" not in files:
        raise PackageValidationError("content.json required")
    document = json.loads(files["content.json"].decode("utf-8"))
    PetDefinition(document)
    entries = []
    expanded = 0
    for path in sorted(files):
        _canonical_path(path)
        payload = files[path]
        if not isinstance(payload, (bytes, bytearray)):
            raise PackageValidationError("File payload must be bytes")
        entries.append({"path": path, "sha256": _sha256(payload), "size": len(payload)})
        expanded += len(payload)
    manifest = {
        "schema": 1,
        "kind": "vpetpack",
        "id": document["id"],
        "version": document["version"],
        "profile": "tdisplay-240x135",
        "content": "content.json",
        "files": entries,
        "expanded_bytes": expanded,
    }
    body = json.dumps({k: manifest[k] for k in manifest}, sort_keys=True, separators=(",", ":")).encode()
    manifest["signature"] = {
        "alg": "test-hmac-sha256",
        "key_id": PILOT_KEY_ID,
        "value": hmac.new(PILOT_SECRET, body, hashlib.sha256).hexdigest(),
    }
    archive = BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("package.json", json.dumps(manifest))
        for path, payload in files.items():
            zf.writestr(path, payload)
    return archive.getvalue()


def validate_vpetpack(archive_bytes, *, fs_total, fs_used, previous_version_bytes=0):
    """Validate a vpetpack ZIP. Returns a report; never mutates device storage."""
    if not isinstance(archive_bytes, (bytes, bytearray)):
        raise PackageValidationError("Package must be bytes")
    try:
        zf = zipfile.ZipFile(BytesIO(archive_bytes), "r")
    except zipfile.BadZipFile as error:
        raise PackageValidationError("Invalid zip archive") from error
    with zf:
        names = zf.namelist()
        if any(name.endswith("/") for name in names):
            # Allow empty dirs only if we ignore them; reject directory entries for simplicity.
            names = [name for name in names if not name.endswith("/")]
        if "package.json" not in names:
            raise PackageValidationError("Missing package.json")
        try:
            manifest = json.loads(zf.read("package.json").decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise PackageValidationError("Invalid package.json") from error
        if not isinstance(manifest, dict):
            raise PackageValidationError("Invalid package.json")
        if (manifest.get("schema") != 1 or manifest.get("kind") != "vpetpack"
                or manifest.get("profile") != "tdisplay-240x135"):
            raise PackageValidationError("Unsupported package schema/kind/profile")
        for key in ("id", "version", "content"):
            _canonical_path(manifest.get(key, "bad/../x") if key != "content" else manifest.get(key, ""))
        _verify_signature(manifest)
        files = manifest.get("files")
        if not isinstance(files, list) or not files:
            raise PackageValidationError("Package file list required")
        expanded = manifest.get("expanded_bytes")
        if type(expanded) is not int or expanded < 0:
            raise PackageValidationError("Invalid expanded_bytes")
        seen = set()
        total = 0
        payloads = {}
        for entry in files:
            if not isinstance(entry, dict):
                raise PackageValidationError("Invalid file entry")
            path = _canonical_path(entry.get("path", ""))
            if path in seen:
                raise PackageValidationError("Duplicate package path")
            seen.add(path)
            if path not in names:
                raise PackageValidationError("Missing package file: " + path)
            size = entry.get("size")
            digest = entry.get("sha256")
            if type(size) is not int or size < 0 or not isinstance(digest, str) or len(digest) != 64:
                raise PackageValidationError("Invalid file size/hash")
            payload = zf.read(path)
            if len(payload) != size or _sha256(payload) != digest:
                raise PackageValidationError("Package file hash/size mismatch")
            payloads[path] = payload
            total += size
        if total != expanded:
            raise PackageValidationError("expanded_bytes does not match file sizes")
        # No undeclared payload files (package.json is meta).
        extra = set(names) - seen - {"package.json"}
        if extra:
            raise PackageValidationError("Undeclared package files")
        content_name = manifest["content"]
        if content_name not in payloads:
            raise PackageValidationError("content.json missing from file list")
        try:
            document = json.loads(payloads[content_name].decode("utf-8"))
            PetDefinition(document)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise PackageValidationError("Invalid content definition") from error
        if document.get("id") != manifest["id"] or document.get("version") != manifest["version"]:
            raise PackageValidationError("content id/version mismatch")
        if document.get("profile") != manifest["profile"]:
            raise PackageValidationError("content profile mismatch")

    budget = budget_for_install(
        fs_total=fs_total, fs_used=fs_used,
        expanded_bytes=expanded, previous_version_bytes=previous_version_bytes,
    )
    return {
        "ok": budget["ok"],
        "writes": False,
        "id": manifest["id"],
        "version": manifest["version"],
        "expanded_bytes": expanded,
        "budget": budget,
        "files": sorted(seen),
    }
