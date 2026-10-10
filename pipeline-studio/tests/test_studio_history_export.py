"""Moved from the repository's tests/test_model_first_history_workflow.py (R30 M1): its backend test."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import SERVER  # noqa: E402  R30: moved-test plumbing


def _load_studio_server():
    path = SERVER
    spec = importlib.util.spec_from_file_location("history_export_server_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(sys.platform == "win32", reason="Windows fstat and lstat report different st_ctime_ns, so the export identity check fails closed (409) on this OS")
def test_final_video_export_rehashes_exact_receipt_bytes_and_rejects_mutation(tmp_path: Path) -> None:
    server = _load_studio_server()
    payload = (b"receipt-bound-history-video" * 50000)[:1_200_000]
    video = tmp_path / "final.mp4"
    video.write_bytes(payload)
    receipt_sha = hashlib.sha256(payload).hexdigest()
    first = server._read_verified_export_chunk(
        video, size=len(payload), offset=0, expected_sha256=receipt_sha
    )
    assert first == payload[: server.EXPORT_CHUNK_BYTES]
    second = server._read_verified_export_chunk(
        video, size=len(payload), offset=server.EXPORT_CHUNK_BYTES, expected_sha256=receipt_sha
    )
    assert first + second == payload

    video.write_bytes(payload[:-1] + b"X")
    with pytest.raises(server.ApiError, match="changed before export"):
        server._read_verified_export_chunk(
            video, size=len(payload), offset=0, expected_sha256=receipt_sha
        )

