"""Receipt-bound, JSON-safe large video export tests for the App Kit backend."""

from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
from pathlib import Path

import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import SERVER  # noqa: E402  R30: moved-test plumbing


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("video_pipeline_export_backend", SERVER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _target(sha256: str, offset: int | str = 0) -> str:
    return (
        "/apps/pipeline-studio/api/studio/export-chunk"
        f"?run_id=studio%3Arun&path=nodes%2Fedit%2Fmedia%2Fmaster.mp4"
        f"&sha256={sha256}&offset={offset}"
    )


def _handler(backend, target: str):
    handler = object.__new__(backend.Handler)
    handler.path = target
    sent = []
    handler._send_json = lambda status, value: sent.append((status, value))
    return handler, sent


@pytest.mark.skipif(sys.platform == "win32", reason="Windows fstat and lstat report different st_ctime_ns, so the export identity check fails closed (409) on this OS")
def test_large_video_exports_fixed_chunks_with_public_integrity_metadata(
    backend, tmp_path, monkeypatch
):
    media = tmp_path / "large-master.mp4"
    block = bytes(range(256)) * 4096
    with media.open("wb") as stream:
        for _ in range(8):
            stream.write(block)
        stream.write(b"verified-final-fragment")
    assert media.stat().st_size > backend.MAX_PREVIEW_BYTES
    full_sha256 = hashlib.sha256(media.read_bytes()).hexdigest()
    resolver_calls = []

    def resolve(target, **_kwargs):
        resolver_calls.append(target)
        assert "offset=" not in target
        return media, "video/mp4", media.stat().st_size

    monkeypatch.setattr(backend, "resolve_media_request", resolve)

    first = backend.build_export_chunk_response(_target(full_sha256, 0))
    final_offset = backend.MAX_PREVIEW_BYTES
    final = backend.build_export_chunk_response(_target(full_sha256, final_offset))
    first_raw = base64.b64decode(first["data_base64"], validate=True)
    final_raw = base64.b64decode(final["data_base64"], validate=True)
    assert len(first_raw) == backend.EXPORT_CHUNK_BYTES
    assert len(final_raw) == len(b"verified-final-fragment")
    assert first["chunk_sha256"] == hashlib.sha256(first_raw).hexdigest()
    assert final["chunk_sha256"] == hashlib.sha256(final_raw).hexdigest()
    assert final == {
        "schema_version": 1,
        "run_id": "studio:run",
        "path": "nodes/edit/media/master.mp4",
        "sha256": full_sha256,
        "bytes": media.stat().st_size,
        "mime_type": "video/mp4",
        "offset": final_offset,
        "next_offset": media.stat().st_size,
        "complete": True,
        "chunk_sha256": hashlib.sha256(final_raw).hexdigest(),
        "data_base64": base64.b64encode(final_raw).decode("ascii"),
    }
    assert len(backend.canonical_json(first).encode()) < backend.MAX_PREVIEW_BYTES
    assert len(resolver_calls) == 2


@pytest.mark.parametrize(
    "query, message",
    [
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64, "requires one"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=0&extra=1", "requires one"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=0&offset=0", "requires one"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=00", "canonical"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=-1", "canonical"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=" + "9" * 5000, "bound"),
        ("run_id=x&path=x.mp4&sha256=" + "a" * 64 + "&offset=1", "aligned"),
    ],
)
def test_export_query_is_exact_canonical_and_chunk_aligned(backend, query, message):
    with pytest.raises(backend.ApiError, match=message):
        backend._export_chunk_query("/api/studio/export-chunk?" + query)


def test_export_rejects_nonvideo_and_offsets_outside_verified_file(backend, monkeypatch):
    sha256 = "a" * 64
    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda *_args, **_kwargs: (Path("audio.wav"), "audio/wav", 2 * 1024 * 1024),
    )
    with pytest.raises(backend.ApiError, match="video outputs") as audio_error:
        backend.resolve_export_chunk_request(_target(sha256))
    assert audio_error.value.status == 415

    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda *_args, **_kwargs: (Path("video.mp4"), "video/mp4", 1024 * 1024),
    )
    with pytest.raises(backend.ApiError, match="outside") as range_error:
        backend.resolve_export_chunk_request(_target(sha256, 1024 * 1024))
    assert range_error.value.status == 416


def test_export_rejects_same_size_replacement_after_receipt_resolution(
    backend, tmp_path, monkeypatch
):
    media = tmp_path / "resolved.mp4"
    original = b"a" * (backend.EXPORT_CHUNK_BYTES + 17)
    media.write_bytes(original)
    original_sha256 = hashlib.sha256(original).hexdigest()
    replacement = tmp_path / "replacement.mp4"
    replacement.write_bytes(b"b" * len(original))

    def resolved_then_replaced(_target):
        replacement.replace(media)
        return (
            media,
            "video/mp4",
            len(original),
            {
                "run_id": "studio:run",
                "path": "nodes/edit/media/master.mp4",
                "sha256": original_sha256,
                "offset": "0",
            },
            0,
        )

    monkeypatch.setattr(backend, "resolve_export_chunk_request", resolved_then_replaced)
    with pytest.raises(backend.ApiError, match="changed") as error:
        backend.build_export_chunk_response(_target(original_sha256))
    assert error.value.status == 409


def test_export_rejects_file_changed_during_chunk_read(backend, tmp_path, monkeypatch):
    media = tmp_path / "changed.mp4"
    original = b"a" * (backend.EXPORT_CHUNK_BYTES + 17)
    media.write_bytes(original)
    original_sha256 = hashlib.sha256(original).hexdigest()
    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda *_args, **_kwargs: (media, "video/mp4", len(original)),
    )
    real_read = backend.os.read
    changed = False

    def read_then_change(descriptor, count):
        nonlocal changed
        value = real_read(descriptor, count)
        if not changed:
            changed = True
            with media.open("r+b") as stream:
                stream.seek(len(original) - 1)
                stream.write(b"b")
                stream.flush()
        return value

    monkeypatch.setattr(backend.os, "read", read_then_change)
    handler, sent = _handler(backend, _target(original_sha256))
    with pytest.raises(backend.ApiError, match="changed") as error:
        handler._send_export_chunk()
    assert error.value.status == 409
    assert sent == []


def test_export_route_requires_signature_bound_to_exact_query(backend, monkeypatch):
    secret = "test-only-export-secret"
    now = 2_000_000_000
    target = _target("a" * 64, 0)
    body_hash = hashlib.sha256(b"").hexdigest()
    message = f"{now}:GET:{target}:{body_hash}".encode()
    signature = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    header = f"{now}:{signature}"
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", secret)
    monkeypatch.setattr(backend.time, "time", lambda: now)

    called = []
    handler = object.__new__(backend.Handler)
    handler.command = "GET"
    handler.path = target
    handler.headers = {backend.PROXY_HEADER: header}
    handler._send_export_chunk = lambda: called.append(target)
    sent = []
    handler._send_json = lambda status, value: sent.append((status, value))
    handler._send_error = lambda error: sent.append((error.status, error.message))
    handler.do_GET()
    assert called == [target]
    assert sent == []

    called.clear()
    handler.path = target.replace("offset=0", f"offset={backend.EXPORT_CHUNK_BYTES}")
    handler.do_GET()
    assert called == []
    assert sent == [(401, "invalid proxy signature")]
