"""Moved from the repository's tests/test_history_startup_recovery.py (R30 M1): its backend test."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import HISTORY_SERVER  # noqa: E402  R30: moved-test plumbing


def _load_history_server():
    path = HISTORY_SERVER
    spec = importlib.util.spec_from_file_location("history_startup_server_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_backend_records_submission_before_long_session_runner(monkeypatch, tmp_path: Path) -> None:
    server = _load_history_server()
    run_hex = "5" * 32
    launch_sha = "6" * 64
    calls = []

    def fake_invoke(action, payload, *, via_runner=False, run_id=None):
        calls.append((action, via_runner, run_id))
        if action == "check":
            return {
                "launch_sha256": launch_sha,
                "authority": {"images": {}, "video": None, "speech": None},
            }
        if action == "submit":
            return {
                "run_id": "studio:" + run_hex,
                "status": "submission_pending",
                "production_approved": False,
            }
        if action == "fail-startup":
            return {"run_id": "studio:" + run_hex, "status": "failed"}
        raise AssertionError(action)

    class RejectedProcess:
        pid = 12345

        def wait(self):
            return 2

    class ImmediateThread:
        def __init__(self, *, target, args, **_kwargs):
            self.target = target
            self.args = args

        def start(self):
            self.target(*self.args)

    def fake_popen(*_args, **_kwargs):
        assert calls[:2] == [("check", False, None), ("submit", True, run_hex)]
        return RejectedProcess()

    monkeypatch.setattr(server, "invoke_history", fake_invoke)
    monkeypatch.setattr(server, "uuid4", lambda: SimpleNamespace(hex=run_hex))
    monkeypatch.setattr(server, "_environment", lambda **_kwargs: {})
    monkeypatch.setattr(server, "_argv", lambda *_args, **_kwargs: (["runner"], tmp_path))
    monkeypatch.setattr(server.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(server.threading, "Thread", ImmediateThread)

    result = server.launch_history({"operation": {}, "launch_sha256": launch_sha})

    assert result["run_id"] == "studio:" + run_hex
    assert result["status"] == "submitted"
    assert result["production_approved"] is False
    assert calls == [
        ("check", False, None),
        ("submit", True, run_hex),
        ("fail-startup", True, None),
    ]

