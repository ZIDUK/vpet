"""AC-CONTENT-DELIVERY-001 / AC-CONTENT-DELIVERY-004: host package validation."""
import hashlib
import hmac
import io
import json
import zipfile

import pytest

from core.content import builtin_definition


PILOT_KEY_ID = "pilot-test-1"
PILOT_SECRET = b"vpet-pilot-test-secret-not-for-production"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sign(canonical: bytes) -> str:
    return hmac.new(PILOT_SECRET, canonical, hashlib.sha256).hexdigest()


def _minimal_content():
    return dict(builtin_definition().document)


def _build_pack(files: dict, *, mutate_manifest=None, sign=True, include_manifest=True):
    """files maps archive path -> bytes. Builds package.json over the set."""
    content = files.get("content.json")
    if content is None:
        content = json.dumps(_minimal_content()).encode()
        files = {"content.json": content, **files}
    document = json.loads(files["content.json"].decode())
    entries = []
    expanded = 0
    for path in sorted(files):
        payload = files[path]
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
    if mutate_manifest:
        mutate_manifest(manifest)
    if sign:
        # Signature covers canonical JSON without the signature field.
        body = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        manifest["signature"] = {
            "alg": "test-hmac-sha256",
            "key_id": PILOT_KEY_ID,
            "value": _sign(body),
        }
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as zf:
        if include_manifest:
            zf.writestr("package.json", json.dumps(manifest))
        for path, payload in files.items():
            zf.writestr(path, payload)
    return archive.getvalue(), manifest


def test_package_rejections_before_writes():
    from scripts.package_validation import PackageValidationError, validate_vpetpack

    good, _ = _build_pack({})
    report = validate_vpetpack(good, fs_total=12_451_840, fs_used=1_000_000)
    assert report["ok"] is True
    assert report["id"] == _minimal_content()["id"]
    assert report["writes"] is False  # host validation never mutates the board

    # Path traversal
    bad, _ = _build_pack({"assets/../../evil.vpa": b"x"})
    with pytest.raises(PackageValidationError, match="path"):
        validate_vpetpack(bad, fs_total=12_451_840, fs_used=0)

    # Wrong hash
    def break_hash(manifest):
        manifest["files"][0]["sha256"] = "0" * 64

    bad, _ = _build_pack({}, mutate_manifest=break_hash)
    with pytest.raises(PackageValidationError, match="hash|sha256"):
        validate_vpetpack(bad, fs_total=12_451_840, fs_used=0)

    # Bad profile / schema via content.json
    doc = _minimal_content()
    doc["profile"] = "wrong"
    bad, _ = _build_pack({"content.json": json.dumps(doc).encode()})
    with pytest.raises(PackageValidationError):
        validate_vpetpack(bad, fs_total=12_451_840, fs_used=0)

    # Unknown signature key
    def bad_key(manifest):
        body = {k: v for k, v in manifest.items() if k != "signature"}
        # resign happens after mutate in helper — override after build
        pass

    raw, manifest = _build_pack({})
    # Rebuild with wrong key id inside signed blob
    def wrong_key(m):
        m["signature"] = {
            "alg": "test-hmac-sha256",
            "key_id": "unknown",
            "value": "ab" * 32,
        }

    # Helper signs after mutate — craft manually
    files = {"content.json": json.dumps(_minimal_content()).encode()}
    entries = [{"path": "content.json", "sha256": _sha256(files["content.json"]),
                "size": len(files["content.json"])}]
    manifest = {
        "schema": 1, "kind": "vpetpack", "id": "demo-line", "version": "1.0.0",
        "profile": "tdisplay-240x135", "content": "content.json",
        "files": entries, "expanded_bytes": entries[0]["size"],
        "signature": {"alg": "test-hmac-sha256", "key_id": "unknown", "value": "00" * 32},
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("package.json", json.dumps(manifest))
        zf.writestr("content.json", files["content.json"])
    with pytest.raises(PackageValidationError, match="key|signature|firma"):
        validate_vpetpack(buf.getvalue(), fs_total=12_451_840, fs_used=0)

    # Missing package.json
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("content.json", files["content.json"])
    with pytest.raises(PackageValidationError):
        validate_vpetpack(buf.getvalue(), fs_total=12_451_840, fs_used=0)


def test_budget_includes_old_version_staging_and_reserve():
    from scripts.package_validation import PackageValidationError, validate_vpetpack, budget_for_install

    pack, manifest = _build_pack({"assets/demo.vpa": b"1234567890" * 100})
    expanded = manifest["expanded_bytes"]
    fs_total = 12_451_840
    # Need: expanded (new) + expanded (staging) + reserve
    reserve = max(fs_total // 10, 64 * 1024)
    required = expanded * 2 + reserve  # new copy + staging + reserve

    ok = budget_for_install(
        fs_total=fs_total, fs_used=fs_total - required - 1,
        expanded_bytes=expanded, previous_version_bytes=0,
    )
    assert ok["ok"] is True
    assert ok["required_bytes"] == required

    tight = budget_for_install(
        fs_total=fs_total, fs_used=fs_total - required + 1,
        expanded_bytes=expanded, previous_version_bytes=0,
    )
    assert tight["ok"] is False

    # Replacing an existing version still needs staging space (old kept until activate)
    with_old = budget_for_install(
        fs_total=fs_total, fs_used=1_000_000,
        expanded_bytes=expanded, previous_version_bytes=expanded,
    )
    assert with_old["required_bytes"] == expanded * 2 + reserve

    report = validate_vpetpack(
        pack, fs_total=fs_total, fs_used=fs_total - 100,
    )
    assert report["ok"] is False
    assert report["budget"]["ok"] is False
