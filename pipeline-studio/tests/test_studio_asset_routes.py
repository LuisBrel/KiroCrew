"""GET /api/studio/assets (R30 A): the Assets view's one read route.

It lists configs/assets through the engine's read-only ``asset-list`` helper action,
called directly (never through the session runner). It is signed like every studio
route, takes no query, and is not gated: reading works where run controls are off.
Every helper and process is faked; nothing reads a real checkout.
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, ROOT, SERVER
from test_studio_app import (  # noqa: F401  (a fixture)
    fetch,
    serve,
    studio,
    without_posix,
)

SECRET = "test-only-proxy-secret"
SESSION = "zz-armada-probe-session"
HELPER = str(ROOT / "tools/studio_control.py")
ANSWER = {
    "assets": [{"id": "ada", "kind": "character", "name": "Ada", "agents_may_reuse": True, "files": 1,
                "guidelines": "", "consent": {"required": True, "status": "recorded", "basis": "fictional"},
                "licence": {"required": True, "status": "recorded", "id": "own-work"},
                "used_in": {"recipes": ["recipe:ada-closeup"], "runs": []}}],
    "invalid": [],
    "counts": {"assets": 1, "invalid": 0, "by_kind": {"character": 1, "voice": 0, "location": 0, "prop": 0,
                                                      "style": 0, "music": 0, "other": 0}},
    "production_approved": False,
}


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("ps_backend_asset_routes", SERVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(autouse=True)
def _environment(backend, monkeypatch, tmp_path):
    monkeypatch.setattr(backend, "CONFIG_PATH", tmp_path / "absent-studio-config.json")
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", SECRET)
    monkeypatch.setenv("PIPELINE_ROOT", str(ROOT))
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv("STUDIO_SESSION_ID", SESSION)
    backend._REPLAY_CACHE.clear()


def _header(secret, method, target, body):
    timestamp = int(time.time())
    message = f"{timestamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}".encode()
    return f"{timestamp}:{hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()}"


def _call(backend, method, target, payload=None, *, signed=True, secret=SECRET):
    body = b"" if method == "GET" else json.dumps(payload).encode("utf-8")
    handler = object.__new__(backend.Handler)
    handler.command = method
    handler.path = target
    handler.headers = {"Content-Length": str(len(body))}
    if signed:
        handler.headers[backend.PROXY_HEADER] = _header(secret, method, target, body)
    handler.rfile = io.BytesIO(body)
    sent = []
    handler._send_json = lambda status, value: sent.append((status, value))
    getattr(handler, "do_" + method)()
    assert len(sent) == 1
    return sent[0]


def _forbid(backend, monkeypatch):
    calls = []

    def refuse(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("a helper or process was reached")

    monkeypatch.setattr(backend, "invoke_helper", refuse)
    monkeypatch.setattr(backend.subprocess, "run", refuse)
    monkeypatch.setattr(backend.subprocess, "Popen", refuse)
    return calls


def _fake_run(backend, monkeypatch, response, *, returncode=0):
    runs = []

    def run(argv, **kwargs):
        runs.append((argv, kwargs))
        return SimpleNamespace(returncode=returncode, stdout=(json.dumps(response) + "\n").encode(), stderr=b"")

    monkeypatch.setattr(backend.subprocess, "run", run)
    return runs


@pytest.mark.parametrize("signature", ["missing", "wrong-secret"])
def test_an_unsigned_assets_read_is_401_and_reaches_no_helper(backend, monkeypatch, signature):
    calls = _forbid(backend, monkeypatch)
    answer = _call(backend, "GET", "/api/studio/assets", signed=signature != "missing", secret="another-secret")
    assert answer == (401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize("target", ["/api/studio/assets", "/apps/pipeline-studio/api/studio/assets"])
def test_the_assets_read_calls_the_asset_list_helper_directly(backend, monkeypatch, target):
    runs = _fake_run(backend, monkeypatch, ANSWER)
    assert _call(backend, "GET", target) == (200, ANSWER)
    [(argv, kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "asset-list"]
    assert argv[3] == "--payload" and json.loads(argv[4]) == {}
    assert "tools/session_workspace.py" not in argv
    assert kwargs["cwd"] == ROOT
    assert kwargs["timeout"] == backend.HELPER_TIMEOUT_S


@pytest.mark.parametrize("query", ["?kind=voice", "?", "?id=ada&id=eve"])
def test_the_assets_read_takes_no_query(backend, monkeypatch, query):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "GET", "/api/studio/assets" + query) == (
        400, {"error": "invalid_request", "detail": "assets takes no query"})
    assert calls == []


def test_a_refusing_asset_list_helper_answers_in_the_structured_shape(backend, monkeypatch):
    _fake_run(backend, monkeypatch, {"error": "invalid_request", "detail": "asset-list takes an empty payload",
                                     "status": 400}, returncode=2)
    assert _call(backend, "GET", "/api/studio/assets") == (
        400, {"error": "invalid_request", "detail": "asset-list takes an empty payload"})


def test_assets_has_no_write_route(backend, monkeypatch):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/assets", {}) == (404, {"error": "unknown studio endpoint"})
    assert calls == []


def test_asset_list_is_an_allowlisted_structured_helper_action(backend):
    assert "asset-list" in backend.STRUCTURED_HELPER_ACTIONS
    argv, root = backend._helper_argv("asset-list", {}, via_runner=False)
    assert argv[:3] == [sys.executable, HELPER, "asset-list"] and root == ROOT


def test_assets_is_a_read_route_that_works_without_posix_features(studio, monkeypatch):  # noqa: F811
    without_posix(monkeypatch)
    calls = []

    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: calls.append((action, payload, kw)) or ANSWER

    async def scenario(client, _history):
        return (await fetch(client, "GET", "/api/studio/assets"),
                await fetch(client, "GET", "/api/studio/assets", signed=False))

    signed, unsigned = serve(studio, scenario, setup=setup)
    assert signed == (200, ANSWER)
    assert unsigned == (401, {"error": "invalid proxy signature"})
    assert calls == [("asset-list", {}, {})]
    assert ("GET", "/studio/assets") not in studio.server.studio_bridge.GATED


def test_the_security_posture_lists_the_assets_read():
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    assert ("| `GET /apps/pipeline-studio/api/studio/assets` | signed; read only, no query: lists "
            "`configs/assets` through the engine's `asset-list` helper |") in doc
