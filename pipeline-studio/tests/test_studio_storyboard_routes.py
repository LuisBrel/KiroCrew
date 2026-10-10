"""R29 W1-R: signed, validated storyboard routes on the VPC backend.

Covers the CONTRACT R29-v1.1 storyboard surface, the structured helper error
passthrough for the twelve new helper actions, the batch spawn shared by
generate / retake / compare-start, and the new ``still`` retake kind. Every
helper is faked: no real studio helper, runner or process is started.
"""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, ROOT, SERVER  # noqa: E402  R30: moved-test plumbing
SECRET = "test-only-proxy-secret"
SESSION = "studio-20260908-6fbbad3812"
SHA = "a" * 64
PLAN_SHA = "e" * 64
DRAFT_A = "1" * 32
DRAFT_B = "2" * 32
BATCH = "b" * 32
IMAGE_APPROVAL = {"path": "workspace/private/image-approvals/zz-r29-probe/f01.json", "sha256": SHA}
VIDEO_APPROVAL = {"path": "workspace/private/video-approvals/s01a.json", "sha256": "c" * 64}
NEW_ACTIONS = (
    "storyboard-list",
    "storyboard-read",
    "storyboard-create",
    "storyboard-edit",
    "storyboard-plan",
    "storyboard-generate",
    "storyboard-retake",
    "compare-list",
    "compare-read",
    "compare-plan",
    "compare-start",
    "compare-use",
)


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("vpc_backend_storyboard_routes", SERVER)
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


def _call(backend, method, target, payload=None, *, signed=True, secret=SECRET, raw=None):
    if method == "GET":
        body = b""
    else:
        body = raw if raw is not None else json.dumps(payload).encode("utf-8")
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


def _record_helper(backend, monkeypatch, result=None):
    calls = []

    def helper(action, payload, *, via_runner=False):
        calls.append((action, payload, via_runner))
        return {"ok": action} if result is None else result

    monkeypatch.setattr(backend, "invoke_helper", helper)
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


RUNNER_PREFIX = [sys.executable, "tools/session_workspace.py", "run", "--session", SESSION, "--"]
HELPER = str(ROOT / "tools/studio_control.py")

CREATE = {"project": "ada-60s", "title": "Ada Lovelace", "source": {"kind": "empty"}}
EDIT = {"project": "ada-60s", "base_revision": 3, "ops": [{"op": "set_scene", "scene": "s01", "title": "Desk"}]}
PLAN = {"project": "ada-60s", "stage": "frames", "scope": ["f01", "s01a.motion"]}
GENERATE = {"project": "ada-60s", "base_revision": 4, "plan_sha256": PLAN_SHA}
RETAKE = {"project": "ada-60s", "base_revision": 4, "item": "f02"}

STORYBOARD_ROUTES = [
    ("GET", "/api/studio/storyboard", None),
    ("GET", "/api/studio/storyboard?project=ada-60s", None),
    ("POST", "/api/studio/storyboard/create", CREATE),
    ("POST", "/api/studio/storyboard/edit", EDIT),
    ("POST", "/api/studio/storyboard/plan", PLAN),
    ("POST", "/api/studio/storyboard/generate", GENERATE),
    ("POST", "/api/studio/storyboard/retake", RETAKE),
]


@pytest.mark.parametrize("method,target,payload", STORYBOARD_ROUTES)
@pytest.mark.parametrize("signature", ["missing", "wrong-secret"])
def test_unsigned_storyboard_route_is_401_and_reaches_no_helper(
    backend, monkeypatch, method, target, payload, signature
):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(
        backend,
        method,
        target,
        payload,
        signed=signature != "missing",
        secret="another-secret",
    )
    assert (status, body) == (401, {"error": "invalid proxy signature"})
    assert calls == []


@pytest.mark.parametrize(
    "method,target,payload,action,expected,via_runner",
    [
        ("GET", "/api/studio/storyboard", None, "storyboard-list", {}, False),
        ("GET", "/apps/pipeline-studio/api/studio/storyboard?project=ada-60s", None, "storyboard-read", {"project": "ada-60s"}, False),
        ("POST", "/api/studio/storyboard/create", CREATE, "storyboard-create", CREATE, True),
        (
            "POST",
            "/api/studio/storyboard/create",
            {"project": "ada-60s", "title": "", "source": {"kind": "recipe", "recipe_id": "recipe:biography-ada-lovelace-h3-v1"}},
            "storyboard-create",
            {"project": "ada-60s", "title": "", "source": {"kind": "recipe", "recipe_id": "recipe:biography-ada-lovelace-h3-v1"}},
            True,
        ),
        (
            "POST",
            "/api/studio/storyboard/create",
            {"project": "a", "title": "T", "source": {"kind": "decomposition", "path": "workspace/decompositions/ada.json"}},
            "storyboard-create",
            {"project": "a", "title": "T", "source": {"kind": "decomposition", "path": "workspace/decompositions/ada.json"}},
            True,
        ),
        (
            "POST",
            "/api/studio/storyboard/create",
            {"project": "a", "title": "T", "source": {"kind": "decompose", "beats": "x" * 20000}},
            "storyboard-create",
            {"project": "a", "title": "T", "source": {"kind": "decompose", "beats": "x" * 20000}},
            True,
        ),
        ("POST", "/api/studio/storyboard/edit", EDIT, "storyboard-edit", EDIT, True),
        ("POST", "/api/studio/storyboard/plan", PLAN, "storyboard-plan", PLAN, False),
        ("POST", "/api/studio/storyboard/plan", {**PLAN, "scope": []}, "storyboard-plan", {**PLAN, "scope": []}, False),
    ],
)
def test_valid_storyboard_request_reaches_its_helper_unchanged(
    backend, monkeypatch, method, target, payload, action, expected, via_runner
):
    calls = _record_helper(backend, monkeypatch)
    status, body = _call(backend, method, target, payload)
    assert (status, body) == (200, {"ok": action})
    assert calls == [(action, expected, via_runner)]


def _deep(count):
    return [{"op": "add_note", "item": "f01", "text": str(index)} for index in range(count)]


BAD_POSTS = [
    ("create", {"project": "ada-60s", "source": {"kind": "empty"}}),
    ("create", {**CREATE, "extra": True}),
    ("create", {**CREATE, "project": "Ada"}),
    ("create", {**CREATE, "project": "-ada"}),
    ("create", {**CREATE, "project": "a" * 65}),
    ("create", {**CREATE, "project": 7}),
    ("create", {**CREATE, "title": "t" * 201}),
    ("create", {**CREATE, "title": None}),
    ("create", {**CREATE, "source": {"kind": "url", "url": "https://example.invalid"}}),
    ("create", {**CREATE, "source": "empty"}),
    ("create", {**CREATE, "source": {"kind": "empty", "beats": "x"}}),
    ("create", {**CREATE, "source": {"kind": "recipe"}}),
    ("create", {**CREATE, "source": {"kind": "recipe", "recipe_id": "../secrets"}}),
    ("create", {**CREATE, "source": {"kind": "recipe", "recipe_id": "a/b"}}),
    ("create", {**CREATE, "source": {"kind": "decomposition", "path": "/etc/passwd"}}),
    ("create", {**CREATE, "source": {"kind": "decomposition", "path": "workspace/../x.json"}}),
    ("create", {**CREATE, "source": {"kind": "decomposition", "path": "workspace\\x.json"}}),
    ("create", {**CREATE, "source": {"kind": "decomposition", "path": "w/" + "x" * 600}}),
    ("create", {**CREATE, "source": {"kind": "decompose", "beats": "x" * 20001}}),
    ("create", {**CREATE, "source": {"kind": "decompose", "beats": 5}}),
    ("edit", {**EDIT, "base_revision": -1}),
    ("edit", {**EDIT, "base_revision": True}),
    ("edit", {**EDIT, "base_revision": "3"}),
    ("edit", {**EDIT, "base_revision": 1.5}),
    ("edit", {**EDIT, "ops": []}),
    ("edit", {**EDIT, "ops": _deep(201)}),
    ("edit", {**EDIT, "ops": ["set_scene"]}),
    ("edit", {**EDIT, "ops": [{"op": 3}]}),
    ("edit", {**EDIT, "ops": [{"op": ""}]}),
    ("edit", {**EDIT, "ops": [{"kind": "set_scene"}]}),
    ("edit", {**EDIT, "ops": {"op": "set_scene"}}),
    ("edit", {"project": "ada-60s", "ops": EDIT["ops"]}),
    ("plan", {**PLAN, "stage": "story"}),
    ("plan", {**PLAN, "stage": None}),
    ("plan", {**PLAN, "scope": ["f%d" % index for index in range(501)]}),
    ("plan", {**PLAN, "scope": [3]}),
    ("plan", {**PLAN, "scope": ["../f01"]}),
    ("plan", {**PLAN, "scope": "f01"}),
    ("plan", {"project": "ada-60s", "stage": "frames"}),
    ("plan", {**PLAN, "model_ids": ["wan-2.2"]}),
    ("generate", {**GENERATE, "plan_sha256": "E" * 64}),
    ("generate", {**GENERATE, "plan_sha256": "e" * 63}),
    ("generate", {**GENERATE, "base_revision": None}),
    ("generate", {**GENERATE, "approvals": []}),
    ("generate", {**GENERATE, "approvals": {"f01": {"path": "workspace/private/other/f01.json", "sha256": SHA}}}),
    ("generate", {**GENERATE, "approvals": {"f01": {"path": "workspace/private/image-approvals/../f01.json", "sha256": SHA}}}),
    ("generate", {**GENERATE, "approvals": {"f01": {"path": "workspace/private/image-approvals/f01.txt", "sha256": SHA}}}),
    ("generate", {**GENERATE, "approvals": {"f01": {**IMAGE_APPROVAL, "sha256": "x" * 64}}}),
    ("generate", {**GENERATE, "approvals": {"f01": {**IMAGE_APPROVAL, "approved": True}}}),
    ("generate", {**GENERATE, "approvals": {"f01": {"path": IMAGE_APPROVAL["path"]}}}),
    ("generate", {**GENERATE, "approvals": {"../f01": IMAGE_APPROVAL}}),
    ("generate", {**GENERATE, "approvals": {"f%d" % index: IMAGE_APPROVAL for index in range(101)}}),
    ("generate", {**GENERATE, "cloud_authority": True}),
    ("retake", {"project": "ada-60s", "base_revision": 4}),
    ("retake", {**RETAKE, "item": "f 02"}),
    ("retake", {**RETAKE, "item": ""}),
    ("retake", {**RETAKE, "kind": "still"}),
]


@pytest.mark.parametrize("route,payload", BAD_POSTS)
def test_bad_storyboard_payload_is_400_before_any_helper(backend, monkeypatch, route, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", "/api/studio/storyboard/" + route, payload)
    assert status == 400
    assert set(body) == {"error", "detail"}
    assert body["error"] == "invalid_request"
    assert isinstance(body["detail"], str) and body["detail"]
    assert calls == []


def test_duplicate_key_body_is_400_before_any_helper(backend, monkeypatch):
    calls = _forbid_helpers(backend, monkeypatch)
    raw = b'{"project":"ada-60s","project":"other","base_revision":1,"item":"f01"}'
    status, _body = _call(backend, "POST", "/api/studio/storyboard/retake", raw=raw)
    assert status == 400
    assert calls == []


@pytest.mark.parametrize(
    "query",
    [
        "?project=ada-60s&project=other",
        "?name=ada-60s",
        "?project=ada-60s&compare=" + "c" * 32,
        "?project=Ada",
        "?project=",
        "?project",
        "?project=a%2F..",
    ],
)
def test_bad_storyboard_query_is_400_before_any_helper(backend, monkeypatch, query):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "GET", "/api/studio/storyboard" + query)
    assert status == 400
    assert body["error"] == "invalid_request"
    assert calls == []


def test_storyboard_reads_call_the_helper_directly_and_edit_goes_via_runner(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"projects": []})
    assert _call(backend, "GET", "/api/studio/storyboard") == (200, {"projects": []})
    argv, kwargs = runs.pop()
    assert argv[:3] == [sys.executable, HELPER, "storyboard-list"]
    assert json.loads(argv[4]) == {}
    assert kwargs["cwd"] == ROOT

    runs = _fake_run(backend, monkeypatch, {"storyboard": {"revision": 3}})
    assert _call(backend, "GET", "/api/studio/storyboard?project=ada-60s") == (200, {"storyboard": {"revision": 3}})
    argv, _ = runs.pop()
    assert argv[:3] == [sys.executable, HELPER, "storyboard-read"]
    assert json.loads(argv[4]) == {"project": "ada-60s"}

    runs = _fake_run(backend, monkeypatch, {"storyboard": {"revision": 4}})
    assert _call(backend, "POST", "/api/studio/storyboard/edit", EDIT) == (200, {"storyboard": {"revision": 4}})
    argv, _ = runs.pop()
    assert argv[:6] == RUNNER_PREFIX
    assert argv[6:9] == [sys.executable, HELPER, "storyboard-edit"]
    assert json.loads(argv[10]) == EDIT

    runs = _fake_run(backend, monkeypatch, {"plan_sha256": PLAN_SHA})
    assert _call(backend, "POST", "/api/studio/storyboard/plan", PLAN)[0] == 200
    argv, _ = runs.pop()
    assert argv[:3] == [sys.executable, HELPER, "storyboard-plan"]


def test_every_new_helper_action_is_allowlisted_and_others_still_refused(backend):
    for action in NEW_ACTIONS:
        argv, root = backend._helper_argv(action, {}, via_runner=False)
        assert argv[2] == action and root == ROOT
    for action in ("batch-run", "storyboard-delete", "run"):
        with pytest.raises(backend.ApiError, match="unsupported studio helper action"):
            backend._helper_argv(action, {}, via_runner=False)


@pytest.mark.parametrize(
    "helper_out,status,body",
    [
        ({"error": "invalid_op", "detail": "unknown op frobnicate", "status": 400}, 400, {"error": "invalid_op", "detail": "unknown op frobnicate"}),
        (
            {"error": "revision_mismatch", "revision": 7, "status": 409, "trace": "C:/private/path"},
            409,
            {"error": "revision_mismatch", "revision": 7},
        ),
        ({"error": "gate_unmet", "missing": ["f01", "s01a.motion"], "status": 409}, 409, {"error": "gate_unmet", "missing": ["f01", "s01a.motion"]}),
        ({"error": "unknown_project", "detail": "no storyboard ada-60s", "status": 404}, 404, {"error": "unknown_project", "detail": "no storyboard ada-60s"}),
        ({"error": "storyboard_store", "detail": "unreadable", "status": 500}, 409, {"error": "storyboard_store", "detail": "unreadable"}),
        ({"error": "plan_changed", "detail": "plan moved"}, 409, {"error": "plan_changed", "detail": "plan moved"}),
        ({"error": "odd", "status": "404", "revision": "7", "missing": "f01", "detail": 3}, 409, {"error": "odd"}),
    ],
)
@pytest.mark.parametrize(
    "method,target,payload",
    [
        ("POST", "/api/studio/storyboard/edit", EDIT),
        ("GET", "/api/studio/storyboard?project=ada-60s", None),
    ],
)
def test_structured_helper_error_passes_through_with_only_allowed_keys(
    backend, monkeypatch, helper_out, status, body, method, target, payload
):
    _fake_run(backend, monkeypatch, helper_out, returncode=1)
    assert _call(backend, method, target, payload) == (status, body)


@pytest.mark.parametrize("target,payload", [("/api/studio/save", {"workflow_id": "brief:x", "edits": []}), ("/api/studio/validate", {"workflow_id": "brief:x", "edits": []})])
def test_existing_actions_keep_todays_error_mapping(backend, monkeypatch, target, payload):
    _fake_run(
        backend,
        monkeypatch,
        {"error": "revision_mismatch", "status": 400, "revision": 3, "detail": "x"},
        returncode=1,
    )
    assert _call(backend, "POST", target, payload) == (409, {"error": "revision_mismatch"})


def _batch_case(backend, monkeypatch, response, admissions):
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
        lambda argv, **kwargs: spawned.append((argv, kwargs)) or SimpleNamespace(pid=4242),
    )
    return runs, preflights, spawned


def _batch_response(queued=("t50", "t51")):
    return {
        "batch_id": BATCH,
        "drafts": [
            {"draft_id": DRAFT_A, "approvals": None},
            {"draft_id": DRAFT_B, "approvals": {"openrouter_video": VIDEO_APPROVAL}},
        ],
        "queued": list(queued),
    }


BATCH_ARGV = RUNNER_PREFIX + [
    sys.executable,
    HELPER,
    "batch-run",
    "--payload",
    json.dumps({"batch_id": BATCH}, separators=(",", ":")),
    "--runtime-config",
    "{}",
]


@pytest.mark.parametrize(
    "route,payload,action",
    [
        ("generate", {**GENERATE, "approvals": {"s01a.motion": VIDEO_APPROVAL}}, "storyboard-generate"),
        ("retake", RETAKE, "storyboard-retake"),
    ],
)
def test_generate_and_retake_preflight_every_draft_then_spawn_one_batch_runner(
    backend, monkeypatch, route, payload, action
):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-sentinel-not-a-key")
    runs, preflights, spawned = _batch_case(
        backend,
        monkeypatch,
        _batch_response(),
        {DRAFT_A: {"authorities": []}, DRAFT_B: {"authorities": [{"provider": "openrouter_video", "approval_sha256": "c" * 64}]}},
    )
    status, body = _call(backend, "POST", "/api/studio/storyboard/" + route, payload)
    assert (status, body) == (200, {"batch_id": BATCH, "status": "submitted", "queued": ["t50", "t51"]})
    helper_argv, _ = runs.pop()
    assert helper_argv[:6] == RUNNER_PREFIX
    assert helper_argv[6:9] == [sys.executable, HELPER, action]
    assert json.loads(helper_argv[10]) == payload
    assert preflights == [(ROOT, DRAFT_A, {}), (ROOT, DRAFT_B, {}, {"openrouter_video": VIDEO_APPROVAL})]
    assert len(spawned) == 1
    argv, kwargs = spawned[0]
    assert argv == BATCH_ARGV
    assert kwargs["cwd"] == ROOT
    assert kwargs["env"]["OPENROUTER_API_KEY"] == "offline-sentinel-not-a-key"
    assert kwargs["env"]["STUDIO_SESSION_ID"] == SESSION
    assert "KIROCREW_PROXY_SECRET" not in kwargs["env"]
    assert "offline-sentinel-not-a-key" not in json.dumps(argv)
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["stdout"] is subprocess.DEVNULL
    assert kwargs["stderr"] is subprocess.DEVNULL
    assert kwargs["start_new_session"] is True


def test_batch_without_any_admitted_authority_never_carries_the_key(backend, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-sentinel-not-a-key")
    _runs, preflights, spawned = _batch_case(
        backend,
        monkeypatch,
        _batch_response(),
        {DRAFT_A: {"authorities": []}, DRAFT_B: None},
    )
    assert _call(backend, "POST", "/api/studio/storyboard/generate", GENERATE)[0] == 200
    assert len(preflights) == 2
    (_argv, kwargs), = spawned
    assert "OPENROUTER_API_KEY" not in kwargs["env"]


def test_refused_preflight_spawns_nothing_and_returns_its_error(backend, monkeypatch):
    _runs, preflights, spawned = _batch_case(
        backend,
        monkeypatch,
        _batch_response(),
        {DRAFT_A: {"authorities": []}, DRAFT_B: backend.ApiError(409, "ComfyUI is not reachable")},
    )
    status, body = _call(backend, "POST", "/api/studio/storyboard/generate", GENERATE)
    assert (status, body) == (409, {"error": "ComfyUI is not reachable"})
    assert [args[1] for args in preflights] == [DRAFT_A, DRAFT_B]
    assert spawned == []


def test_admitted_cloud_authority_without_credential_spawns_nothing(backend, monkeypatch):
    _runs, _preflights, spawned = _batch_case(
        backend,
        monkeypatch,
        _batch_response(),
        {DRAFT_A: {"authorities": []}, DRAFT_B: {"authorities": [{"provider": "openrouter_video"}]}},
    )
    status, body = _call(backend, "POST", "/api/studio/storyboard/generate", GENERATE)
    assert status == 503
    assert "credential is unavailable" in body["error"]
    assert spawned == []


def _mutated(change):
    response = _batch_response()
    change(response)
    return response


@pytest.mark.parametrize(
    "response",
    [
        _mutated(lambda value: value.update(cloud_authority=True)),
        _mutated(lambda value: value["drafts"][0].update(cloud_authority=True)),
        _mutated(lambda value: value.update(batch_id="not-a-batch")),
        _mutated(lambda value: value.update(drafts=[])),
        _mutated(lambda value: value["drafts"][1].update(draft_id=DRAFT_A)),
        _mutated(lambda value: value["drafts"][0].update(draft_id="../draft")),
        _mutated(lambda value: value["drafts"][0].pop("approvals")),
        _mutated(lambda value: value["drafts"][1].update(approvals={"openrouter_audio": VIDEO_APPROVAL})),
        _mutated(lambda value: value["drafts"][1].update(approvals={"openrouter_video": IMAGE_APPROVAL})),
        _mutated(lambda value: value["drafts"][1].update(approvals={"openrouter_video": {**VIDEO_APPROVAL, "sha256": "bad"}})),
        _mutated(lambda value: value.update(queued="t50")),
        _mutated(lambda value: value.update(queued=[7])),
        _mutated(lambda value: value.pop("queued")),
    ],
)
def test_malformed_batch_from_helper_is_502_with_no_preflight_or_spawn(backend, monkeypatch, response):
    _runs, preflights, spawned = _batch_case(backend, monkeypatch, response, {})
    status, _body = _call(backend, "POST", "/api/studio/storyboard/generate", GENERATE)
    assert status == 502
    assert preflights == []
    assert spawned == []


def test_structured_generate_refusal_spawns_nothing(backend, monkeypatch):
    _fake_run(backend, monkeypatch, {"error": "gate_unmet", "missing": ["f02"], "status": 409}, returncode=1)
    monkeypatch.setattr(backend, "_preflight_launch", lambda *_a: pytest.fail("preflight after refusal"))
    monkeypatch.setattr(backend.subprocess, "Popen", lambda *_a, **_k: pytest.fail("spawn after refusal"))
    assert _call(backend, "POST", "/api/studio/storyboard/generate", GENERATE) == (409, {"error": "gate_unmet", "missing": ["f02"]})


def _retake_check(kind):
    request = {"source_run_id": "studio:" + "9" * 32, "draft_id": "d" * 32, "selected_node_id": "art-02"}
    checked = {
        **request,
        "eligible": True,
        "retake_kind": kind,
        "reason": "supported",
        "source_header_sha256": "1" * 64,
        "source_result_sha256": "2" * 64,
        "draft_workflow_sha256": "3" * 64,
        "draft_record_sha256": "4" * 64,
        "retake_sha256": "5" * 64,
        "changed_nodes": ["art-02"],
        "regenerate_nodes": ["art-02"],
        "imported_nodes": [],
    }
    return request, checked


@pytest.mark.parametrize("kind,label", [("still", "Still image"), ("visual", "Shot retake")])
def test_still_retake_kind_is_accepted_with_its_label(backend, monkeypatch, kind, label):
    request, checked = _retake_check(kind)
    monkeypatch.setattr(backend, "invoke_helper", lambda action, payload: checked)
    spawned = []
    monkeypatch.setattr(backend.subprocess, "Popen", lambda argv, **kwargs: spawned.append(argv))
    result = backend.launch_retake(request)
    assert result["run"]["label"] == label
    assert result["run"]["retake_origin"]["retake_kind"] == kind
    assert len(spawned) == 1 and spawned[0][8] == "retake"


@pytest.mark.parametrize("kind", ["frame", "Still", "flf", None])
def test_unknown_retake_kind_is_still_refused(backend, monkeypatch, kind):
    request, checked = _retake_check(kind)
    monkeypatch.setattr(backend, "invoke_helper", lambda action, payload: checked)
    monkeypatch.setattr(backend.subprocess, "Popen", lambda *_a, **_k: pytest.fail("spawned"))
    with pytest.raises(backend.ApiError, match="supported kind"):
        backend.launch_retake(request)



# --- CONTRACT R29-v1.2 additions -------------------------------------------------

U1_EDIT_OPS = [
    {"op": "set_scene", "scene": "s01", "fields": {"title": "At the desk"}},
    {"op": "set_scene", "scene": "s01", "fields": {"duration_s": 4.458}},
    {"op": "add_scene", "after": "s01", "act": "act-1", "fields": {"title": "New scene"}},
    {"op": "add_scene", "after": None, "act": "act-1", "fields": {"title": "New scene"}},
    {"op": "split_shot", "shot": "s01a"},
    {"op": "set_link_mode", "link": "l-s01a-s02a", "mode": "continuous"},
    {"op": "approve_shot", "shot": "s01a", "approved": True},
    {"op": "pick_take", "item": "f02", "take": "t12"},
    {"op": "lock_item", "item": "s01a.motion", "locked": True},
    {"op": "lock_item", "item": "l-s01a-s02a.in_between", "locked": False},
    {"op": "lock_stage", "stage": "story"},
    {"op": "unlock_stage", "stage": "delivery"},
    {"op": "set_model", "slot": "in_between", "model": "minimax-h3"},
    {
        "op": "add_note",
        "target": {"scene": "s02", "shot": "s02a", "stage": "frames", "item": "f02", "take": "t12"},
        "text": "Keep the candle at the desk edge, not in her hand.",
        "region": [0.62, 0.18, 0.2, 0.5],
    },
    {
        "op": "add_note",
        "target": {"scene": "s01", "shot": "s01a", "stage": "motion", "item": "s01a.motion", "take": "t40"},
        "text": "Slower head turn.",
        "time_s": 2.5,
    },
    {
        "op": "add_note",
        "target": {"scene": "s01", "shot": None, "stage": "story", "item": "s01", "take": None},
        "text": "Tighter narration.",
    },
    {"op": "resolve_note", "note": "n07"},
]

# Everything U1's Storyboard tab sends (r29/U1/done.md "UI contract notes").
U1_PAYLOADS = [
    ("create", {"project": "ada-60s", "title": "Ada Lovelace", "source": {"kind": "empty"}}),
    ("create", {"project": "ada-60s", "title": "Ada", "source": {"kind": "recipe", "recipe_id": "biography-ada-lovelace-h3-v1"}}),
    ("create", {"project": "ada-60s", "title": "Ada", "source": {"kind": "decompose", "beats": "Ada at the desk.\nThe engine notes."}}),
    *[("edit", {"project": "ada-60s", "base_revision": 5, "ops": [op]}) for op in U1_EDIT_OPS],
    ("plan", {"project": "ada-60s", "stage": "frames", "scope": []}),
    ("plan", {"project": "ada-60s", "stage": "motion", "scope": ["s01a.motion"]}),
    ("plan", {"project": "ada-60s", "stage": "in_between", "scope": ["l-s01a-s02a.in_between"]}),
    ("plan", {"project": "ada-60s", "stage": "motion", "scope": ["s01a.motion", "s02a.motion", "s03b.motion"]}),
    ("plan", {"project": "ada-60s", "stage": "voice_scratch", "scope": []}),
    ("plan", {"project": "ada-60s", "stage": "voice_final", "scope": []}),
    ("plan", {"project": "ada-60s", "stage": "music", "scope": []}),
    ("plan", {"project": "ada-60s", "stage": "frames", "scope": ["f02"]}),
    ("generate", {"project": "ada-60s", "base_revision": 6, "plan_sha256": PLAN_SHA}),
    ("generate", {"project": "ada-60s", "base_revision": 6, "plan_sha256": PLAN_SHA, "approvals": {"s01a.motion": VIDEO_APPROVAL}}),
    ("retake", {"project": "ada-60s", "base_revision": 6, "item": "f02"}),
    ("retake", {"project": "ada-60s", "base_revision": 6, "item": "f02", "approvals": {"f02": IMAGE_APPROVAL}}),
    ("retake", {"project": "ada-60s", "base_revision": 6, "item": "s01a.motion", "approvals": {"s01a.motion": VIDEO_APPROVAL}}),
]


@pytest.mark.parametrize("route,payload", U1_PAYLOADS)
def test_every_payload_the_storyboard_tab_sends_is_accepted_unchanged(backend, monkeypatch, route, payload):
    calls = []

    def helper(action, value, *, via_runner=False):
        calls.append((action, value, via_runner))
        return {"storyboard": {}}

    def batch(action, value):
        calls.append((action, value, "batch"))
        return {"batch_id": BATCH, "status": "submitted", "queued": []}

    monkeypatch.setattr(backend, "invoke_helper", helper)
    monkeypatch.setattr(backend, "launch_batch", batch)
    status, _body = _call(backend, "POST", "/api/studio/storyboard/" + route, payload)
    assert status == 200
    assert calls == [("storyboard-" + route, payload, {"create": True, "edit": True, "plan": False}.get(route, "batch"))]


@pytest.mark.parametrize(
    "approvals",
    [
        [],
        {"f02": {"path": "workspace/private/other/f02.json", "sha256": SHA}},
        {"f02": {**IMAGE_APPROVAL, "sha256": "bad"}},
        {"f02": {**IMAGE_APPROVAL, "approved": True}},
        {"../f02": IMAGE_APPROVAL},
        {"f%d" % index: IMAGE_APPROVAL for index in range(101)},
    ],
)
def test_bad_retake_approvals_are_400_before_any_helper(backend, monkeypatch, approvals):
    calls = _forbid_helpers(backend, monkeypatch)
    status, body = _call(backend, "POST", "/api/studio/storyboard/retake", {**RETAKE, "approvals": approvals})
    assert status == 400 and body["error"] == "invalid_request"
    assert calls == []


def test_retake_approvals_reach_the_batch_helper(backend, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "offline-sentinel-not-a-key")
    payload = {**RETAKE, "approvals": {"f02": IMAGE_APPROVAL}}
    runs, preflights, spawned = _batch_case(
        backend,
        monkeypatch,
        {"batch_id": BATCH, "drafts": [{"draft_id": DRAFT_A, "approvals": {"openrouter_image": IMAGE_APPROVAL}}], "queued": ["t60"]},
        {DRAFT_A: {"authorities": [{"provider": "openrouter_image"}]}},
    )
    assert _call(backend, "POST", "/api/studio/storyboard/retake", payload) == (
        200,
        {"batch_id": BATCH, "status": "submitted", "queued": ["t60"]},
    )
    helper_argv, _ = runs.pop()
    assert helper_argv[8] == "storyboard-retake"
    assert json.loads(helper_argv[10]) == payload
    assert preflights == [(ROOT, DRAFT_A, {}, {"openrouter_image": IMAGE_APPROVAL})]
    (_argv, kwargs), = spawned
    assert kwargs["env"]["OPENROUTER_API_KEY"] == "offline-sentinel-not-a-key"


MODEL_SETTINGS_REFUSAL = (
    "model settings take model_id and job, with optional from_model, spec_id, overrides and cloud_parameters"
)


@pytest.mark.parametrize(
    "payload",
    [
        {"model_id": "wan-2.2", "job": "i2v", "spec_id": "wan-2.2:i2v"},
        {
            "model_id": "wan-2.2",
            "job": "i2v",
            "from_model": "minimax-h3",
            "spec_id": "wan-2.2:i2v",
            "overrides": {},
            "cloud_parameters": {},
        },
        {"model_id": "minimax-h3", "job": "flf"},
    ],
)
def test_model_settings_accepts_an_optional_string_spec_id(backend, monkeypatch, payload):
    calls = _record_helper(backend, monkeypatch, {"settings": {}, "changes": []})
    assert _call(backend, "POST", "/api/studio/model-settings", payload) == (200, {"settings": {}, "changes": []})
    assert calls == [("model-settings", payload, False)]


@pytest.mark.parametrize(
    "payload",
    [
        {"model_id": "wan-2.2"},
        {"model_id": "wan-2.2", "job": "i2v", "spec": "wan-2.2:i2v"},
        {"model_id": "wan-2.2", "job": "i2v", "spec_id": 3},
        {"model_id": "wan-2.2", "job": "i2v", "spec_id": None},
    ],
)
def test_model_settings_refusal_names_spec_id(backend, monkeypatch, payload):
    calls = _forbid_helpers(backend, monkeypatch)
    assert _call(backend, "POST", "/api/studio/model-settings", payload) == (400, {"error": MODEL_SETTINGS_REFUSAL})
    assert calls == []


# R29 F: W2-S hand-offs 1 and 2 (decomposer 502 passthrough, decompose helper timeout).

DECOMPOSE = {
    "project": "ada-60s",
    "title": "Ada Lovelace",
    "source": {"kind": "decompose", "beats": "[HOOK] Ada Lovelace wrote the first program in 1843."},
}
DECOMPOSER_FAILED = {
    "error": "decomposer_failed",
    "detail": "the scene decomposer failed: LM Studio did not answer",
    "status": 502,
}


def test_decomposer_failure_reaches_the_ui_as_502(backend, monkeypatch):
    _fake_run(backend, monkeypatch, DECOMPOSER_FAILED, returncode=1)
    assert _call(backend, "POST", "/api/studio/storyboard/create", DECOMPOSE) == (
        502,
        {"error": "decomposer_failed", "detail": "the scene decomposer failed: LM Studio did not answer"},
    )


@pytest.mark.parametrize(
    "helper_out,body",
    [
        ({"error": "storyboard_store", "detail": "unreadable", "status": 502}, {"error": "storyboard_store", "detail": "unreadable"}),
        ({"error": "decomposer_failed", "detail": "x", "status": 500}, {"error": "decomposer_failed", "detail": "x"}),
        ({"error": "decomposer_failed", "detail": "x", "status": 503}, {"error": "decomposer_failed", "detail": "x"}),
        ({"error": "decomposer_failed", "detail": "x", "status": "502"}, {"error": "decomposer_failed", "detail": "x"}),
        ({"error": "decomposer_failed", "detail": "x"}, {"error": "decomposer_failed", "detail": "x"}),
    ],
)
def test_only_decomposer_failed_keeps_502_and_every_other_status_maps_as_today(
    backend, monkeypatch, helper_out, body
):
    _fake_run(backend, monkeypatch, helper_out, returncode=1)
    assert _call(backend, "POST", "/api/studio/storyboard/create", DECOMPOSE) == (409, body)


def test_decompose_create_gets_a_300_second_helper_timeout(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"storyboard": {"project": "ada-60s", "revision": 0}})
    assert _call(backend, "POST", "/api/studio/storyboard/create", DECOMPOSE) == (
        200,
        {"storyboard": {"project": "ada-60s", "revision": 0}},
    )
    [(argv, kwargs)] = runs
    assert argv[:6] == RUNNER_PREFIX
    assert argv[6:9] == [sys.executable, HELPER, "storyboard-create"]
    assert json.loads(argv[10]) == DECOMPOSE
    assert kwargs["timeout"] == 300


@pytest.mark.parametrize(
    "method,target,payload,action",
    [
        ("POST", "/api/studio/storyboard/create", CREATE, "storyboard-create"),
        (
            "POST",
            "/api/studio/storyboard/create",
            {"project": "ada-60s", "title": "", "source": {"kind": "recipe", "recipe_id": "recipe:biography-ada-lovelace-h3-v1"}},
            "storyboard-create",
        ),
        (
            "POST",
            "/api/studio/storyboard/create",
            {"project": "ada-60s", "title": "", "source": {"kind": "decomposition", "path": "workspace/decompositions/ada.json"}},
            "storyboard-create",
        ),
        ("POST", "/api/studio/storyboard/edit", EDIT, "storyboard-edit"),
        ("POST", "/api/studio/storyboard/plan", PLAN, "storyboard-plan"),
        ("GET", "/api/studio/storyboard?project=ada-60s", None, "storyboard-read"),
        ("GET", "/api/studio/storyboard", None, "storyboard-list"),
    ],
)
def test_every_other_helper_call_keeps_the_60_second_timeout(backend, monkeypatch, method, target, payload, action):
    runs = _fake_run(backend, monkeypatch, {"storyboard": {"project": "ada-60s", "revision": 0}})
    assert _call(backend, method, target, payload)[0] == 200
    [(argv, kwargs)] = runs
    assert action in argv
    assert kwargs["timeout"] == 60


def test_the_long_timeout_is_bound_to_storyboard_create_not_to_the_payload(backend, monkeypatch):
    runs = _fake_run(backend, monkeypatch, {"settings": {}, "changes": []})
    backend.invoke_helper("model-options", {"source": {"kind": "decompose", "beats": "x"}})
    [(argv, kwargs)] = runs
    assert argv[2] == "model-options"
    assert kwargs["timeout"] == 60


def test_readme_documents_every_storyboard_and_compare_route(backend):
    readme = (APP / "README.md").read_text(encoding="utf-8")
    for route in backend.STUDIO_POST_ROUTES:
        assert f"`POST {route}`" in readme, route
    for route in backend.STUDIO_GET_ROUTES:
        assert f"`GET {route}`" in readme, route
    for action in backend.STRUCTURED_HELPER_ACTIONS:
        assert f"`{action}`" in readme, action
    assert "`502 {error:\"decomposer_failed\"" in readme
    assert f"{backend.DECOMPOSE_HELPER_TIMEOUT_S} s" in readme
