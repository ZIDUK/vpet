"""AC-CONTENT-DELIVERY-002: recoverable content install session."""
from pathlib import Path
import hashlib
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def store():
    from core.content_install import MemoryInstallStore
    return MemoryInstallStore()


def test_cut_at_every_install_phase(store):
    from core.content_install import ContentInstallSession, InstallError

    payload = b"VPETPACK-DEMO-" + bytes(range(64)) * 8  # 528 bytes
    digest = _sha(payload)
    session = ContentInstallSession()

    # Abort before begin is idle no-op success
    assert session.abort(store).state == "aborted" or session.state == "idle"

    session = ContentInstallSession()
    assert session.begin("demo.line", "1.0.0", len(payload), digest, store).state == "receiving"

    # Cut after begin: abort restores empty staging, previous active untouched
    store.active = ("old.line", "0.9.0")
    store.files["/packages/old.line/0.9.0/pack.bin"] = b"OLD"
    assert session.abort(store).state == "aborted"
    assert store.staging_bytes() == 0
    assert store.active == ("old.line", "0.9.0")
    assert store.files["/packages/old.line/0.9.0/pack.bin"] == b"OLD"

    # Receiving mid-way then abort
    session = ContentInstallSession()
    session.begin("demo.line", "1.0.0", len(payload), digest, store)
    mid = payload[:200]
    session.write_chunk(0, mid, _sha(mid), store)
    assert store.staging_bytes() == 200
    session.abort(store)
    assert store.staging_bytes() == 0
    assert store.active == ("old.line", "0.9.0")

    # Full receive then abort before commit keeps old active
    session = ContentInstallSession()
    session.begin("demo.line", "1.0.0", len(payload), digest, store)
    session.write_chunk(0, payload, digest, store)
    assert session.state == "ready"
    session.abort(store)
    assert store.active == ("old.line", "0.9.0")

    # Successful commit activates new package
    session = ContentInstallSession()
    session.begin("demo.line", "1.0.0", len(payload), digest, store)
    session.write_chunk(0, payload[:100], _sha(payload[:100]), store)
    session.write_chunk(100, payload[100:], _sha(payload[100:]), store)
    assert session.state == "ready"
    result = session.commit(store)
    assert result.state == "activated"
    assert store.active == ("demo.line", "1.0.0")
    assert store.files["/packages/demo.line/1.0.0/pack.bin"] == payload
    assert store.staging_bytes() == 0

    # Commit without ready fails; old/new active preserved
    session = ContentInstallSession()
    session.begin("other", "2.0.0", 4, _sha(b"abcd"), store)
    with pytest.raises(InstallError):
        session.commit(store)
    assert store.active == ("demo.line", "1.0.0")


def test_duplicate_block_and_commit(store):
    from core.content_install import ContentInstallSession, InstallError

    payload = b"ABCDEFGH" * 32
    digest = _sha(payload)
    session = ContentInstallSession()
    session.begin("dup.line", "1.0.0", len(payload), digest, store)
    first = payload[:64]
    session.write_chunk(0, first, _sha(first), store)
    # Exact duplicate is idempotent
    session.write_chunk(0, first, _sha(first), store)
    assert store.staging_bytes() == 64
    # Conflicting duplicate rejected
    with pytest.raises(InstallError):
        session.write_chunk(0, b"X" * 64, _sha(b"X" * 64), store)
    session.write_chunk(64, payload[64:], _sha(payload[64:]), store)
    session.commit(store)
    assert store.active == ("dup.line", "1.0.0")

    # Gap rejected
    session = ContentInstallSession()
    session.begin("gap.line", "1.0.0", 10, _sha(b"0123456789"), store)
    with pytest.raises(InstallError):
        session.write_chunk(2, b"23", _sha(b"23"), store)


def test_hub_install_replies_parse():
    from scripts.hub_link import parse_reply, format_install_begin, format_install_chunk_header

    begin = format_install_begin("demo.line", "1.0.0", 100, "a" * 64)
    assert begin.startswith("HUB INSTALL BEGIN ")
    assert "id=demo.line" in begin

    chunk = format_install_chunk_header(0, 32, "b" * 64)
    assert chunk.startswith("HUB INSTALL CHUNK ")

    assert parse_reply("HUB OK install=begin session=1") == {
        "ok": True, "kind": "install", "install": "begin", "session": 1,
    }
    assert parse_reply("HUB OK install=chunk offset=0") == {
        "ok": True, "kind": "install", "install": "chunk", "offset": 0,
    }
    assert parse_reply("HUB OK install=activated id=demo.line version=1.0.0") == {
        "ok": True, "kind": "install", "install": "activated",
        "id": "demo.line", "version": "1.0.0",
    }
    assert parse_reply("HUB OK install=aborted") == {
        "ok": True, "kind": "install", "install": "aborted",
    }
    # Backup remains closed
    assert parse_reply("HUB ERR code=UNSUPPORTED") == {"ok": False, "code": "UNSUPPORTED"}


def test_python_cpp_install_session_vectors(tmp_path):
    header = ROOT / "firmware/t-display/lib/vpet_core/src/vpet/ContentInstallSession.h"
    assert header.is_file()
    binary = tmp_path / "content_install_trace"
    built = subprocess.run([
        "c++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
        "-I", str(header.parents[1]),
        str(ROOT / "tests/content_install_trace.cpp"),
        "-o", str(binary),
    ], capture_output=True, text=True, timeout=60)
    assert built.returncode == 0, built.stderr
    result = subprocess.run([str(binary), "selftest"], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "selftest ok" in result.stdout
