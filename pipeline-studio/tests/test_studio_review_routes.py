"""Gates and the A/V review queue in Pipeline Studio (R31 Q, plan §4 row 18).

These five routes replace the repo FastAPI dashboard's ``/api/gate/*`` and
``/api/review-queue/*``. The engine owns the state (each session's review ledger and
``<output root>/review-queue``); these routes read it and decide through the engine's
``gate-*`` and ``review-queue-*`` helper actions, called directly. Every route is
signed and GATED: the ledger append needs ``fcntl``'s lock, so on a host without the
run-control features each answers 501 after the signature check. Every helper and
process is faked, except the last test, which runs the real engine's ``gate-list``
when ``$PIPELINE_STUDIO_REPO`` names an engine that has it.
"""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, ENGINE, ROOT, SERVER
from test_studio_app import (  # noqa: F401  (a fixture)
    UNAVAILABLE,
    fetch,
    serve,
    studio,
    with_posix,
    without_posix,
)

SECRET = "test-only-proxy-secret"
SESSION = "zz-armada-probe-session"
HELPER = str(ROOT / "tools/studio_control.py")
REQUEST = "a" * 32
ROUTES = {
    ("GET", "/studio/gates"),
    ("POST", "/studio/gates/decide"),
    ("GET", "/studio/review-queue"),
    ("POST", "/studio/review-queue/decide"),
    ("GET", "/studio/review-queue/media"),
}
GATE_DECISION = {"session_id": "zz-run-1", "request_id": REQUEST, "action": "modify",
                 "text": "tighten the hook"}
QUEUE_DECISION = {"entry_id": "zz-entry-v1", "decision": "request_retake", "reason": "fix shot 01",
                  "review_modes": {"normal_speed": True}, "visual_observations": {"faces_stable": False},
                  "audio_gates": {"pronunciation_passed": True}, "retake_scope": {"shot_ids": ["shot-01"]}}
GATES = {"gates": [{"waiting": True, "phase": "Storyboard Review", "session_id": "zz-run-1",
                    "request_id": REQUEST}], "errors": [], "truncated": False}


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("ps_backend_review_routes", SERVER)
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


def _handler(backend, method, target, payload=None, *, signed=True, secret=SECRET, raw=None):
    body = raw if raw is not None else b"" if method == "GET" else json.dumps(payload).encode("utf-8")
    handler = object.__new__(backend.Handler)
    handler.command = method
    handler.path = target
    handler.headers = {"Content-Length": str(len(body))}
    if signed:
        handler.headers[backend.PROXY_HEADER] = _header(secret, method, target, body)
    handler.rfile = io.BytesIO(body)
    return handler


def _call(backend, method, target, payload=None, **kwargs):
    handler = _handler(backend, method, target, payload, **kwargs)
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


def _target(route):
    return "/api" + route[1] + ("?entry_id=zz-entry-v1" if route[1] == "/studio/review-queue/media" else "")


@pytest.mark.parametrize("route", sorted(ROUTES))
def test_an_unsigned_call_is_401_and_reaches_no_helper(backend, monkeypatch, route):
    calls = _forbid(backend, monkeypatch)
    payload = GATE_DECISION if route[1] == "/studio/gates/decide" else QUEUE_DECISION
    assert _call(backend, route[0], _target(route), payload, secret="another-secret") == (
        401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize("target", ["/api/studio/gates", "/apps/pipeline-studio/api/studio/gates"])
def test_the_gate_list_calls_the_engine_helper_directly(backend, monkeypatch, target):
    runs = _fake_run(backend, monkeypatch, GATES)
    assert _call(backend, "GET", target) == (200, GATES)
    [(argv, kwargs)] = runs
    assert argv[:3] == [sys.executable, HELPER, "gate-list"]
    assert argv[3] == "--payload" and json.loads(argv[4]) == {}
    assert "tools/session_workspace.py" not in argv
    assert kwargs["cwd"] == ROOT and kwargs["timeout"] == backend.HELPER_TIMEOUT_S


def test_the_gate_list_takes_no_query(backend, monkeypatch):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "GET", "/api/studio/gates?session_id=x") == (
        400, {"error": "invalid_request", "detail": "gates takes no query"})
    assert calls == []


def test_a_gate_decision_reaches_gate_decide_with_the_exact_body(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"ok": True, "action": "modify"})
    assert _call(backend, "POST", "/api/studio/gates/decide", GATE_DECISION) == (
        200, {"ok": True, "action": "modify"})
    [(argv, _kwargs)] = runs
    assert argv[2] == "gate-decide" and json.loads(argv[4]) == GATE_DECISION
    assert "tools/session_workspace.py" not in argv


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ({k: v for k, v in GATE_DECISION.items() if k != "action"},
         "gate decision takes session_id, request_id and action, with optional text"),
        ({**GATE_DECISION, "approve_all": True},
         "gate decision takes session_id, request_id and action, with optional text"),
        ({**GATE_DECISION, "action": "approve"}, "action must be continue, modify or reject"),
        ({**GATE_DECISION, "session_id": "../x"}, "session_id is invalid"),
        ({**GATE_DECISION, "request_id": "A" * 32}, "request_id is invalid"),
        ({**GATE_DECISION, "text": 7}, "text must be a string of at most 2000 characters"),
        ({**GATE_DECISION, "text": "x" * 2001}, "text must be a string of at most 2000 characters"),
    ],
)
def test_a_malformed_gate_decision_is_400_before_any_helper(backend, monkeypatch, body, detail):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/gates/decide", body) == (
        400, {"error": "invalid_request", "detail": detail})
    assert calls == []


def test_a_refused_gate_decision_keeps_the_engine_status(backend, monkeypatch):
    _fake_run(backend, monkeypatch, {"error": "gate_refused", "detail": "stale or mismatched review request_id",
                                     "status": 409}, returncode=2)
    assert _call(backend, "POST", "/api/studio/gates/decide", GATE_DECISION) == (
        409, {"error": "gate_refused", "detail": "stale or mismatched review request_id"})


@pytest.mark.parametrize(
    ("query", "payload"),
    [("", {}), ("?entry_id=zz-entry-v1", {"entry_id": "zz-entry-v1"})],
)
def test_the_review_queue_read_lists_or_reads_one(backend, monkeypatch, query, payload):
    runs = _fake_run(backend, monkeypatch, {"entries": []})
    assert _call(backend, "GET", "/api/studio/review-queue" + query) == (200, {"entries": []})
    [(argv, _kwargs)] = runs
    assert argv[2] == "review-queue-list" and json.loads(argv[4]) == payload


@pytest.mark.parametrize("query", ["?entry_id=../x", "?entry_id=a&entry_id=b", "?id=zz-entry-v1", "?"])
def test_a_bad_review_queue_query_is_400(backend, monkeypatch, query):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "GET", "/api/studio/review-queue" + query) == (
        400, {"error": "invalid_request", "detail": "review queue takes no query or one valid entry_id"})
    assert calls == []


def test_a_review_queue_decision_reaches_the_engine_with_the_exact_body(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"ok": True})
    assert _call(backend, "POST", "/api/studio/review-queue/decide", QUEUE_DECISION) == (200, {"ok": True})
    [(argv, _kwargs)] = runs
    assert argv[2] == "review-queue-decide" and json.loads(argv[4]) == QUEUE_DECISION


@pytest.mark.parametrize(
    "body",
    [{k: v for k, v in QUEUE_DECISION.items() if k != "retake_scope"}, {**QUEUE_DECISION, "extra": 1},
     {**QUEUE_DECISION, "entry_id": "../x"}],
)
def test_a_malformed_review_queue_decision_is_400(backend, monkeypatch, body):
    calls = _forbid(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/review-queue/decide", body) == (
        400, {"error": "invalid_request", "detail": "review decision takes entry_id, decision, reason, "
              "review_modes, visual_observations, audio_gates and retake_scope"})
    assert calls == []


def _media_handler(backend, target):
    handler = _handler(backend, "GET", target)
    handler.wfile = io.BytesIO()
    status = []
    headers = []
    handler.send_response = lambda code: status.append(code)
    handler.send_header = lambda name, value: headers.append((name, value))
    handler.end_headers = lambda: None
    sent = []
    handler._send_json = lambda code, value: sent.append((code, value))
    return handler, status, headers, sent


def _fake_resolver(backend, monkeypatch, path, sha, size, ctype):
    calls = []

    def resolve(entry_id):
        calls.append(entry_id)
        return path, sha, size, ctype

    monkeypatch.setattr(backend, "resolve_review_media", resolve)
    return calls


def test_the_review_media_route_streams_the_exact_verified_bytes(backend, monkeypatch, tmp_path):
    media = tmp_path / "final.mp4"
    media.write_bytes(b"candidate-bytes")
    calls = _fake_resolver(backend, monkeypatch, media, hashlib.sha256(b"candidate-bytes").hexdigest(), 15, "video/mp4")
    handler, status, headers, sent = _media_handler(backend, "/api/studio/review-queue/media?entry_id=zz-entry-v1")

    handler.do_GET()

    assert (sent, status, calls) == ([], [200], ["zz-entry-v1"])
    assert handler.wfile.getvalue() == b"candidate-bytes"
    assert ("Content-Type", "video/mp4") in headers and ("Content-Length", "15") in headers
    assert ("Cache-Control", "no-store") in headers


def test_review_media_whose_bytes_changed_is_409_and_sends_nothing(backend, monkeypatch, tmp_path):
    media = tmp_path / "final.mp4"
    media.write_bytes(b"candidate-bytes")
    _fake_resolver(backend, monkeypatch, media, "0" * 64, 15, "video/mp4")
    handler, status, _headers, sent = _media_handler(backend, "/api/studio/review-queue/media?entry_id=zz-entry-v1")

    handler.do_GET()

    assert sent == [(409, {"error": "media output changed before streaming"})]
    assert (status, handler.wfile.getvalue()) == ([], b"")


def test_review_media_for_an_unverified_entry_is_404(backend, monkeypatch):
    def resolve(entry_id):
        raise ValueError("final media sha256 mismatch")

    monkeypatch.setattr(backend, "resolve_review_media", resolve)
    handler, status, _headers, sent = _media_handler(backend, "/api/studio/review-queue/media?entry_id=zz-entry-v1")

    handler.do_GET()

    assert (sent, status) == ([(404, {"error": "review candidate is unavailable or changed"})], [])


@pytest.mark.parametrize("query", ["", "?entry_id=../x", "?entry_id=a&path=b"])
def test_review_media_needs_exactly_one_valid_entry_id(backend, monkeypatch, query):
    monkeypatch.setattr(backend, "resolve_review_media", lambda entry_id: pytest.fail("resolver reached"))
    handler, status, _headers, sent = _media_handler(backend, "/api/studio/review-queue/media" + query)

    handler.do_GET()

    assert (sent, status) == ([(400, {"error": "review media requires one valid entry_id"})], [])


def test_review_actions_are_allowlisted_structured_helper_actions(backend):
    for action in ("gate-list", "gate-decide", "review-queue-list", "review-queue-decide"):
        assert action in backend.STRUCTURED_HELPER_ACTIONS
        argv, root = backend._helper_argv(action, {}, via_runner=False)
        assert argv[:3] == [sys.executable, HELPER, action] and root == ROOT


def test_every_review_route_is_gated_and_answers_501_without_posix(studio):  # noqa: F811
    without_posix(studio.monkeypatch)

    async def scenario(client, _history):
        out = {}
        for route in sorted(ROUTES):
            payload = None if route[0] == "GET" else GATE_DECISION if "gates" in route[1] else QUEUE_DECISION
            out[route] = (await fetch(client, route[0], _target(route), payload, signed=False),
                          await fetch(client, route[0], _target(route), payload))
        return out

    def setup(history):
        history.base.invoke_helper = lambda *a, **k: pytest.fail("helper reached")

    results = serve(studio, scenario, setup=setup)
    assert ROUTES <= studio.server.studio_bridge.GATED
    for route, (unsigned, signed) in results.items():
        assert unsigned == (401, {"error": "invalid proxy signature"}), route
        assert signed == (501, UNAVAILABLE), route


def test_the_review_routes_reach_the_engine_on_a_posix_host(studio):  # noqa: F811
    with_posix(studio.monkeypatch)
    calls = []

    def setup(history):
        history.base.invoke_helper = lambda action, payload, **kw: calls.append((action, payload, kw)) or {"ok": action}

    async def scenario(client, _history):
        return [await fetch(client, "GET", "/api/studio/gates"),
                await fetch(client, "POST", "/api/studio/gates/decide", GATE_DECISION),
                await fetch(client, "GET", "/api/studio/review-queue"),
                await fetch(client, "POST", "/api/studio/review-queue/decide", QUEUE_DECISION)]

    assert serve(studio, scenario, setup=setup) == [
        (200, {"ok": "gate-list"}), (200, {"ok": "gate-decide"}),
        (200, {"ok": "review-queue-list"}), (200, {"ok": "review-queue-decide"})]
    assert calls == [("gate-list", {}, {}), ("gate-decide", GATE_DECISION, {}),
                     ("review-queue-list", {}, {}), ("review-queue-decide", QUEUE_DECISION, {})]


def test_the_security_posture_lists_every_review_route():
    doc = (APP / "docs" / "SECURITY-POSTURE.md").read_text(encoding="utf-8")
    for line in (
        "| `POST /apps/pipeline-studio/api/studio/gates/decide` | signed, one-shot, gated | Continues, "
        "modifies or rejects one session's open gate by appending to its review ledger "
        "(the engine's `gate-decide`); Final Delivery Review needs a configured reviewer credential. |",
        "| `POST /apps/pipeline-studio/api/studio/review-queue/decide` | signed, one-shot, gated | Records a "
        "candidate-only A/V review decision (the engine's `review-queue-decide`); never production acceptance. |",
        "| `GET /apps/pipeline-studio/api/studio/gates` | signed, gated; no query: every session's latest gate, "
        "read from the review ledgers (`gate-list`) |",
        "| `GET /apps/pipeline-studio/api/studio/review-queue` | signed, gated; no query or one `entry_id`: the "
        "validated A/V candidates (`review-queue-list`), no filesystem paths |",
        "| `GET /apps/pipeline-studio/api/studio/review-queue/media` | signed, gated; one `entry_id`: the exact "
        "candidate bytes, re-hashed against the queue entry |",
    ):
        assert line in doc, line


@pytest.mark.skipif(ENGINE is None or not (ENGINE / "pipeline" / "gate_state.py").is_file()
                    or importlib.util.find_spec("fcntl") is None,
                    reason="needs $PIPELINE_STUDIO_REPO with the R31 gate state, on a host with fcntl "
                           "(the engine CLI imports it)")
def test_the_real_engine_answers_gate_list(tmp_path):
    environment = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "HOME", "USERPROFILE")
                   if key in os.environ}
    environment.update({"PYTHONDONTWRITEBYTECODE": "1", "CONTENT_OUTPUT_ROOT": str(tmp_path)})
    done = subprocess.run([sys.executable, "-B", str(ENGINE / "tools/studio_control.py"), "gate-list",
                           "--payload", "{}"], cwd=ENGINE, env=environment, capture_output=True,
                          text=True, timeout=120)
    assert (done.returncode, json.loads(done.stdout.strip().splitlines()[-1])) == (
        0, {"gates": [], "errors": [], "truncated": False})
