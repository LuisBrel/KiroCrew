"""R29 W1-R: signed, validated model-compare routes on the VPC backend.

Covers CONTRACT R29-v1.1 GET /studio/compare, POST /studio/compare/{plan,
start,use}: the 401 guard, top-level payload validation before any helper
call, direct vs runner dispatch, the structured error passthrough and the
compare-start batch spawn. Every helper and process is faked.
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
from studio_support import ROOT, SERVER  # noqa: E402  R30: moved-test plumbing
SECRET = "test-only-proxy-secret"
SESSION = "studio-20260908-6fbbad3812"
COMPARE = "c" * 32
PLAN_SHA = "e" * 64
BATCH = "b" * 32
DRAFT_A = "1" * 32
DRAFT_B = "2" * 32
REFERENCE = {"run_id": "studio:" + "9" * 32, "path": "nodes/art-02/out.png", "sha256": "d" * 64}
VIDEO_APPROVAL = {"path": "workspace/private/video-approvals/compare/veo.json", "sha256": "f" * 64}
RUNNER_PREFIX = [sys.executable, "tools/session_workspace.py", "run", "--session", SESSION, "--"]
HELPER = str(ROOT / "tools/studio_control.py")


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("vpc_backend_compare_routes", SERVER)
    assert spec and spec.loader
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
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    backend._REPLAY_CACHE.clear()


def _header(secret: str, method: str, target: str, body: bytes) -> str:
    timestamp = int(time.time())
    body_hash = hashlib.sha256(body).hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}".encode()
    digest = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return f"{timestamp}:{digest}"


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


def _forbid_helpers(backend, monkeypatch):
    calls = []

    def refuse(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("a helper or process was reached")

    monkeypatch.setattr(backend, "invoke_helper", refuse)
    monkeypatch.setattr(backend, "_preflight_launch", refuse)
    monkeypatch.setattr(backend.subprocess, "run", refuse)
    monkeypatch.setattr(backend.subprocess, "Popen", refuse)
    return calls


def _fake_run(backend, monkeypatch, response, *, returncode=0):
    runs = []

    def run(argv, **kwargs):
        runs.append((argv, kwargs))
        lines = [json.dumps(response)]
        if "tools/session_workspace.py" in argv:
            lines.append(json.dumps({"session_evidence": "workspace/checks/zz-r29-probe", "returncode": returncode}))
        return SimpleNamespace(returncode=returncode, stdout=("\n".join(lines) + "\n").encode(), stderr=b"")

    monkeypatch.setattr(backend.subprocess, "run", run)
    return runs


PLAN = {
    "job": "i2v",
    "prompt": "She lifts her head; the candle flickers.",
    "seed": 700301,
    "reference": REFERENCE,
    "model_ids": ["minimax-h3", "wan-2.2", "google/veo-3.1-fast"],
}
START = {"compare_id": COMPARE, "plan_sha256": PLAN_SHA}
USE = {"compare_id": COMPARE, "model_id": "wan-2.2"}

COMPARE_ROUTES = [
    ("GET", "/api/studio/compare", None),
    ("GET", "/api/studio/compare?compare=" + COMPARE, None),
    ("POST", "/api/studio/compare/plan", PLAN),
    ("POST", "/api/studio/compare/start", START),
    ("POST", "/api/studio/compare/use", USE),
]


@pytest.mark.parametrize("method,target,payload", COMPARE_ROUTES)
@pytest.mark.parametrize("signature", ["missing", "wrong-secret"])
def test_unsigned_compare_route_is_401_and_reaches_no_helper(
    backend, monkeypatch, method, target, payload, signature
):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(
        backend, method, target, payload, signed=signature != "missing", secret="another-secret"
    )
    assert (status, body) == (401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize(
    "method,target,payload,action,expected,via_runner",
    [
        ("GET", "/api/studio/compare", None, "compare-list", {}, False),
        ("GET", "/api/studio/compare?compare=" + COMPARE, None, "compare-read", {"compare_id": COMPARE}, False),
        ("POST", "/api/studio/compare/plan", PLAN, "compare-plan", PLAN, True),
        (
            "POST",
            "/api/studio/compare/plan",
            {**PLAN, "job": "t2i", "reference": None, "negative_prompt": "", "target": {"project": "ada-60s", "item": "f02"}, "seed": 0},
            "compare-plan",
            {**PLAN, "job": "t2i", "reference": None, "negative_prompt": "", "target": {"project": "ada-60s", "item": "f02"}, "seed": 0},
            True,
        ),
        ("POST", "/api/studio/compare/plan", {**PLAN, "seed": 2**31 - 1, "model_ids": ["m%d" % i for i in range(8)]}, "compare-plan", {**PLAN, "seed": 2**31 - 1, "model_ids": ["m%d" % i for i in range(8)]}, True),
        ("POST", "/api/studio/compare/use", USE, "compare-use", USE, True),
    ],
)
def test_valid_compare_request_reaches_its_helper_unchanged(
    backend, monkeypatch, method, target, payload, action, expected, via_runner
):
    calls = []

    def helper(name, value, *, via_runner=False):
        calls.append((name, value, via_runner))
        return {"ok": name}

    monkeypatch.setattr(backend, "invoke_helper", helper)
    assert _call(backend, method, target, payload) == (200, {"ok": action})
    assert calls == [(action, expected, via_runner)]


BAD_POSTS = [
    ("plan", {**PLAN, "job": "flf"}),
    ("plan", {**PLAN, "job": "tts"}),
    ("plan", {**PLAN, "prompt": "p" * 4001}),
    ("plan", {**PLAN, "prompt": None}),
    ("plan", {**PLAN, "negative_prompt": "n" * 4001}),
    ("plan", {**PLAN, "negative_prompt": 0}),
    ("plan", {**PLAN, "seed": -1}),
    ("plan", {**PLAN, "seed": 2**31}),
    ("plan", {**PLAN, "seed": True}),
    ("plan", {**PLAN, "seed": 7.0}),
    ("plan", {**PLAN, "model_ids": []}),
    ("plan", {**PLAN, "model_ids": ["m%d" % i for i in range(9)]}),
    ("plan", {**PLAN, "model_ids": [3]}),
    ("plan", {**PLAN, "model_ids": ["bad id"]}),
    ("plan", {**PLAN, "model_ids": ["../wan"]}),
    ("plan", {**PLAN, "model_ids": ["wan-2.2", "wan-2.2"]}),
    ("plan", {**PLAN, "model_ids": "wan-2.2"}),
    ("plan", {key: value for key, value in PLAN.items() if key != "reference"}),
    ("plan", {**PLAN, "reference": {**REFERENCE, "run_id": "cloud:abc"}}),
    ("plan", {**PLAN, "reference": {**REFERENCE, "path": "../nodes/out.png"}}),
    ("plan", {**PLAN, "reference": {**REFERENCE, "path": "/abs/out.png"}}),
    ("plan", {**PLAN, "reference": {**REFERENCE, "sha256": "D" * 64}}),
    ("plan", {**PLAN, "reference": {**REFERENCE, "url": "https://example.invalid/x.png"}}),
    ("plan", {**PLAN, "reference": "studio:x"}),
    ("plan", {**PLAN, "target": {"project": "Ada", "item": "f02"}}),
    ("plan", {**PLAN, "target": {"project": "ada-60s"}}),
    ("plan", {**PLAN, "target": {"project": "ada-60s", "item": "f02", "stage": "frames"}}),
    ("plan", {**PLAN, "target": None}),
    ("plan", {**PLAN, "approved": True}),
    ("start", {**START, "compare_id": "c" * 31}),
    ("start", {**START, "compare_id": "C" * 32}),
    ("start", {**START, "plan_sha256": "nope"}),
    ("start", {"compare_id": COMPARE}),
    ("start", {**START, "approvals": {"bad id": VIDEO_APPROVAL}}),
    ("start", {**START, "approvals": {"google/veo-3.1-fast": {"path": "workspace/private/video-approvals/../x.json", "sha256": "f" * 64}}}),
    ("start", {**START, "approvals": {"google/veo-3.1-fast": {"path": VIDEO_APPROVAL["path"]}}}),
    ("start", {**START, "approvals": {"m%d" % i: VIDEO_APPROVAL for i in range(101)}}),
    ("start", {**START, "approve_all": True}),
    ("use", {"compare_id": COMPARE}),
    ("use", {**USE, "model_id": ""}),
    ("use", {**USE, "compare_id": "x"}),
    ("use", {**USE, "project": "ada-60s"}),
]


@pytest.mark.parametrize("route,payload", BAD_POSTS)
def test_bad_compare_payload_is_400_before_any_helper(backend, monkeypatch, route, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", "/api/studio/compare/" + route, payload)
    assert status == 400
    assert set(body) == {"error", "detail"}
    assert body["error"] == "invalid_request"
    assert calls == []


@pytest.mark.parametrize(
    "query",
    [
        "?compare=" + COMPARE + "&compare=" + COMPARE,
        "?id=" + COMPARE,
        "?compare=xyz",
        "?compare=",
        "?compare=" + COMPARE + "&project=ada-60s",
    ],
)
def test_bad_compare_query_is_400_before_any_helper(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "GET", "/api/studio/compare" + query)
    assert status == 400
    assert body["error"] == "invalid_request"
    assert calls == []


def test_compare_reads_go_direct_and_writes_via_runner(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"compares": []})
    assert _call(backend, "GET", "/api/studio/compare") == (200, {"compares": []})
    argv, _ = runs.pop()
    assert argv[:3] == [sys.executable, HELPER, "compare-list"]

    runs = _fake_run(backend, monkeypatch, {"compare": {"compare_id": COMPARE}})
    assert _call(backend, "GET", "/api/studio/compare?compare=" + COMPARE)[0] == 200
    argv, _ = runs.pop()
    assert argv[:3] == [sys.executable, HELPER, "compare-read"]
    assert json.loads(argv[4]) == {"compare_id": COMPARE}

    runs = _fake_run(backend, monkeypatch, {"compare_id": COMPARE, "plan_sha256": PLAN_SHA, "entries": []})
    assert _call(backend, "POST", "/api/studio/compare/plan", PLAN)[0] == 200
    argv, _ = runs.pop()
    assert argv[:6] == RUNNER_PREFIX
    assert argv[6:9] == [sys.executable, HELPER, "compare-plan"]
    assert json.loads(argv[10]) == PLAN


@pytest.mark.parametrize(
    "helper_out,status,body",
    [
        ({"error": "unknown_compare", "detail": "no compare", "status": 404}, 404, {"error": "unknown_compare", "detail": "no compare"}),
        ({"error": "compare_store", "detail": "unreadable", "status": 500}, 409, {"error": "compare_store", "detail": "unreadable"}),
        ({"error": "plan_changed", "detail": "edited", "status": 409}, 409, {"error": "plan_changed", "detail": "edited"}),
        ({"error": "invalid_request", "detail": "already started", "status": 400}, 400, {"error": "invalid_request", "detail": "already started"}),
    ],
)
def test_compare_structured_errors_pass_through(backend, monkeypatch, helper_out, status, body):
    _fake_run(backend, monkeypatch, helper_out, returncode=1)
    assert _call(backend, "GET", "/api/studio/compare?compare=" + COMPARE) == (status, body)
    _fake_run(backend, monkeypatch, helper_out, returncode=1)
    assert _call(backend, "POST", "/api/studio/compare/start", START) == (status, body)


def _start_case(backend, monkeypatch, admissions):
    response = {
        "batch_id": BATCH,
        "drafts": [
            {"draft_id": DRAFT_A, "approvals": None},
            {"draft_id": DRAFT_B, "approvals": {"openrouter_video": VIDEO_APPROVAL}},
        ],
        "queued": ["wan-2.2", "google/veo-3.1-fast"],
    }
    runs = _fake_run(backend, monkeypatch, response)
    preflights = []

    def preflight(*args):
        preflights.append(args)
        outcome = admissions[args[1]]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    spawned = []
    monkeypatch.setattr(backend, "_preflight_launch", preflight)
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda argv, **kwargs: spawned.append((argv, kwargs)) or SimpleNamespace(pid=4243),
    )
    return runs, preflights, spawned


def test_compare_start_preflights_each_draft_and_spawns_one_batch_runner(backend, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-sentinel-not-a-key")
    payload = {**START, "approvals": {"google/veo-3.1-fast": VIDEO_APPROVAL}}
    runs, preflights, spawned = _start_case(
        backend,
        monkeypatch,
        {DRAFT_A: {"authorities": []}, DRAFT_B: {"authorities": [{"provider": "openrouter_video"}]}},
    )
    status, body = _call(backend, "POST", "/api/studio/compare/start", payload)
    assert (status, body) == (
        200,
        {"batch_id": BATCH, "status": "submitted", "queued": ["wan-2.2", "google/veo-3.1-fast"]},
    )
    helper_argv, _ = runs.pop()
    assert helper_argv[:6] == RUNNER_PREFIX
    assert helper_argv[6:9] == [sys.executable, HELPER, "compare-start"]
    assert json.loads(helper_argv[10]) == payload
    assert preflights == [(ROOT, DRAFT_A, {}), (ROOT, DRAFT_B, {}, {"openrouter_video": VIDEO_APPROVAL})]
    (argv, kwargs), = spawned
    assert argv == RUNNER_PREFIX + [
        sys.executable,
        HELPER,
        "batch-run",
        "--payload",
        '{"batch_id":"' + BATCH + '"}',
        "--runtime-config",
        "{}",
    ]
    assert kwargs["env"]["OPENROUTER_API_KEY"] == "offline-sentinel-not-a-key"
    assert kwargs["start_new_session"] is True


def test_compare_start_local_only_batch_carries_no_key(backend, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-sentinel-not-a-key")
    _runs, _preflights, spawned = _start_case(
        backend, monkeypatch, {DRAFT_A: {"authorities": []}, DRAFT_B: {"authorities": []}}
    )
    assert _call(backend, "POST", "/api/studio/compare/start", START)[0] == 200
    (_argv, kwargs), = spawned
    assert "OPENROUTER_API_KEY" not in kwargs["env"]


def test_compare_start_refused_preflight_spawns_nothing(backend, monkeypatch):
    _runs, preflights, spawned = _start_case(
        backend,
        monkeypatch,
        {DRAFT_A: backend.ApiError(409, "cloud approval is stale"), DRAFT_B: {"authorities": []}},
    )
    assert _call(backend, "POST", "/api/studio/compare/start", START) == (409, {"error": "cloud approval is stale"})
    assert [args[1] for args in preflights] == [DRAFT_A]
    assert spawned == []



# --- CONTRACT R29-v1.2: compare-plan saves drafts; entries carry draft_id ---------


def test_compare_plan_passes_entry_draft_ids_through_for_the_video_quote(backend, monkeypatch):
    response = {
        "compare_id": COMPARE,
        "plan_sha256": PLAN_SHA,
        "entries": [
            {"model_id": "wan-2.2", "runnable": True, "draft_id": DRAFT_A},
            {"model_id": "google/veo-3.1-fast", "runnable": True, "draft_id": DRAFT_B},
            {"model_id": "bytedance-seed/seedream-4.5", "runnable": False, "draft_id": None},
        ],
    }
    _fake_run(backend, monkeypatch, response)
    assert _call(backend, "POST", "/api/studio/compare/plan", PLAN) == (200, response)

    quoted = []
    monkeypatch.setattr(
        backend,
        "invoke_helper",
        lambda action, value, **kwargs: quoted.append((action, value, kwargs)) or {"quote": {"cost": "0.32"}},
    )
    assert _call(backend, "POST", "/api/studio/video-quote", {"draft_id": DRAFT_B}) == (200, {"quote": {"cost": "0.32"}})
    assert quoted == [("video-quote", {"draft_id": DRAFT_B}, {})]
