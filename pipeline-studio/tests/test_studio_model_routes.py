"""Moved from the repository's tests/test_studio_model_picker_ui.py (R30 M1): its backend tests only."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import ROOT, SERVER  # noqa: E402  R30: moved-test plumbing


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("method, route, action, payload, status", [
    ("GET", "/studio/model-options", "model-options", {}, 200),
    ("POST", "/studio/model-settings", "model-settings", {"model_id": "minimax-h3", "job": "i2v"}, 200),
    ("POST", "/studio/model-settings", "model-settings",
     {"model_id": "minimax-h3", "job": "i2v", "from_model": "wan-2.2", "overrides": {}, "cloud_parameters": None}, 200),
    ("POST", "/studio/model-settings", "model-settings", {"model_id": "minimax-h3"}, 400),
    ("POST", "/studio/model-settings", "model-settings", {"model_id": "minimax-h3", "job": "i2v", "approve": True}, 400),
])
@pytest.mark.parametrize("authorized", [True, False])
def test_model_routes_are_signed_read_only_helpers(monkeypatch, method, route, action, payload, status, authorized):
    backend = _load("video_pipeline_control_backend_b2", SERVER)
    monkeypatch.setenv("PIPELINE_ROOT", str(ROOT))
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv("STUDIO_SESSION_ID", "studio-20260908-6fbbad3812")
    calls = []
    monkeypatch.setattr(backend, "invoke_helper", lambda a, p, **kw: calls.append((a, p, kw)) or {"ok": True})
    monkeypatch.setattr(backend, "launch_run", lambda *_: pytest.fail("a model route launched a run"))
    handler = object.__new__(backend.Handler)
    handler._read_body = lambda: json.dumps(payload).encode()
    handler._authorized = lambda _body: authorized
    handler._route = lambda: route
    sent = []
    handler._send_json = lambda code, value: sent.append((code, value))
    handler._send_error = lambda error: sent.append((error.status, str(error)))
    getattr(handler, "do_" + method)()
    expected = status if authorized else 401
    assert sent[0][0] == expected
    assert calls == ([(action, payload, {})] if expected == 200 else [])
    argv, _root = backend._helper_argv(action, payload, via_runner=False) if expected == 200 else (None, None)
    assert argv is None or (action in argv and not any("session_workspace" in arg for arg in argv))

