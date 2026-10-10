"""The App Kit backend is a signed adapter over pipeline-owned studio contracts."""

from __future__ import annotations

import hashlib
import hmac
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import APP, CAN_SYMLINK, ENGINE, POSIX_PROCESS_GROUPS, ROOT, SERVER  # noqa: E402  R30: moved-test plumbing


@pytest.fixture(scope="module")
def backend():
    spec = importlib.util.spec_from_file_location("video_pipeline_control_backend", SERVER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _header(secret: str, timestamp: int, method: str, target: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body).hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}".encode()
    digest = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return f"{timestamp}:{digest}"


def _configure(monkeypatch):
    monkeypatch.setenv("PIPELINE_ROOT", str(ROOT))
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv("STUDIO_SESSION_ID", "studio-20260908-6fbbad3812")


def test_proxy_signature_binds_exact_target_method_body_and_freshness(backend):
    secret = "test-only-secret"
    now = 2_000_000_000
    body = b'{"workflow_id":"brief:example","edits":[]}'
    target = "/api/studio/validate?view=full"
    header = _header(secret, now, "POST", target, body)
    assert backend.verify_proxy_signature(
        header, method="POST", target=target, body=body, secret=secret, now=now
    )
    assert not backend.verify_proxy_signature(
        header, method="POST", target=target + "x", body=body, secret=secret, now=now
    )
    assert not backend.verify_proxy_signature(
        header, method="GET", target=target, body=body, secret=secret, now=now
    )
    assert not backend.verify_proxy_signature(
        header, method="POST", target=target, body=body + b" ", secret=secret, now=now
    )
    assert not backend.verify_proxy_signature(
        header, method="POST", target=target, body=body, secret=secret, now=now + 61
    )
    assert not backend.verify_proxy_signature(
        "invalid", method="POST", target=target, body=body, secret=secret, now=now
    )


def test_request_json_is_object_only_finite_and_duplicate_free(backend):
    handler = object.__new__(backend.Handler)
    assert handler._json_object(b'{"edits":[]}') == {"edits": []}
    for body in (b'[]', b'{"x":1,"x":2}', b'{"x":NaN}'):
        with pytest.raises(backend.ApiError, match="JSON"):
            handler._json_object(body)


def test_authenticated_routes_fail_closed_without_gateway_secret(backend, monkeypatch):
    handler = object.__new__(backend.Handler)
    handler.headers = {}
    handler.command = "GET"
    handler.path = "/api/studio/snapshot"
    monkeypatch.delenv("KIROCREW_PROXY_SECRET", raising=False)
    with pytest.raises(backend.ApiError, match="not configured"):
        handler._authorized(b"")


def test_helper_argv_is_absolute_json_safe_and_save_uses_owned_runner(backend, monkeypatch):
    _configure(monkeypatch)
    payload = {"workflow_id": "brief:example", "edits": [{"node_id": "voice", "prompt": "$(x)"}]}
    direct, cwd = backend._helper_argv("validate", payload, via_runner=False)
    assert cwd == ROOT
    assert direct[:2] == [sys.executable, str(ROOT / "tools/studio_control.py")]
    assert direct[2:4] == ["validate", "--payload"]
    assert json.loads(direct[4]) == payload
    assert direct[5] == "--runtime-config"
    assert json.loads(direct[6]) == {}

    guarded, _ = backend._helper_argv("save", payload, via_runner=True)
    assert guarded[:6] == [
        sys.executable,
        "tools/session_workspace.py",
        "run",
        "--session",
        "studio-20260908-6fbbad3812",
        "--",
    ]
    assert guarded[6:8] == [sys.executable, str(ROOT / "tools/studio_control.py")]
    assert "$(" in guarded[10]
    assert guarded[11] == "--runtime-config"
    assert json.loads(guarded[12]) == {}


def test_helper_response_and_session_receipt_are_both_required(backend, monkeypatch):
    _configure(monkeypatch)
    response = {"draft_id": "a" * 32}
    runner = {"session_evidence": str(ROOT / "workspace/checks/example"), "returncode": 0}

    def completed(*_args, **_kwargs):
        return SimpleNamespace(
            returncode=0,
            stdout=(json.dumps(response) + "\n" + json.dumps(runner) + "\n").encode(),
            stderr=b"",
        )

    monkeypatch.setattr(backend.subprocess, "run", completed)
    assert backend.invoke_helper("save", {"workflow_id": "brief:x", "edits": []}, via_runner=True) == response

    def missing_receipt(*_args, **_kwargs):
        return SimpleNamespace(returncode=0, stdout=json.dumps(response).encode(), stderr=b"")

    monkeypatch.setattr(backend.subprocess, "run", missing_receipt)
    with pytest.raises(backend.ApiError, match="runner receipt"):
        backend.invoke_helper("save", {"workflow_id": "brief:x", "edits": []}, via_runner=True)


def test_start_generates_server_owned_id_and_launches_exact_runner_argv(backend, monkeypatch):
    _configure(monkeypatch)
    calls = []

    class FixedUuid:
        hex = "b" * 32

    monkeypatch.setattr(backend, "uuid4", lambda: FixedUuid())
    preflight = []
    monkeypatch.setattr(
        backend,
        "_preflight_launch",
        lambda root, draft_id, runtime: preflight.append((root, draft_id, runtime)),
    )

    def popen(argv, **kwargs):
        calls.append((argv, kwargs))
        return SimpleNamespace(pid=123)

    monkeypatch.setattr(backend.subprocess, "Popen", popen)
    result = backend.launch_run("a" * 32)
    assert result == {"run_id": "studio:" + "b" * 32, "status": "submitted"}
    assert preflight == [(ROOT, "a" * 32, {})]
    argv, kwargs = calls[0]
    assert argv[:6] == [
        sys.executable,
        "tools/session_workspace.py",
        "run",
        "--session",
        "studio-20260908-6fbbad3812",
        "--",
    ]
    assert argv[6:10] == [
        sys.executable,
        str(ROOT / "tools/studio_control.py"),
        "run",
        "--payload",
    ]
    assert json.loads(argv[10]) == {"draft_id": "a" * 32, "run_id": "b" * 32}
    assert argv[11] == "--runtime-config"
    assert json.loads(argv[12]) == {}
    assert kwargs["env"]["STUDIO_SESSION_ID"] == "studio-20260908-6fbbad3812"
    assert "KIROCREW_PROXY_SECRET" not in kwargs["env"]
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["stdout"] is subprocess.DEVNULL
    assert kwargs["stderr"] is subprocess.DEVNULL
    assert kwargs["start_new_session"] is True


@pytest.mark.parametrize(
    "target",
    [
        "/api/studio/media",
        "/api/studio/media?run_id=studio%3Aa&path=x.mp4",
        "/api/studio/media?run_id=studio%3Aa&path=x.mp4&sha256=" + "a" * 64 + "&path=y",
        "/api/studio/media?run_id=studio%3Aa&path=&sha256=" + "a" * 64,
        "/api/studio/media?run_id=studio%3Aa&path=x.mp4&sha256=bad",
    ],
)
def test_media_query_requires_one_complete_hash_bound_identity(backend, target):
    with pytest.raises(backend.ApiError):
        backend._query_one(target)


def test_sdk_media_data_returns_only_reverified_bounded_bytes(
    backend, tmp_path, monkeypatch
):
    media = tmp_path / "clip.mp4"
    payload = b"verified preview bytes"
    media.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda _target, **_kwargs: (media, "video/mp4", len(payload)),
    )
    monkeypatch.setattr(
        backend,
        "_query_one",
        lambda _target: {"run_id": "studio:x", "path": "clip.mp4", "sha256": expected},
    )
    sent = []
    handler = object.__new__(backend.Handler)
    handler.path = "/api/studio/media-data?bound"
    handler._send_json = lambda status, body: sent.append((status, body))
    handler._send_media_data()
    assert sent[0][0] == 200
    response = sent[0][1]
    assert response["mime_type"] == "video/mp4"
    assert response["bytes"] == len(payload)
    assert response["sha256"] == expected
    assert response["data_url"].startswith("data:video/mp4;base64,")

    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda _target, **_kwargs: (media, "video/mp4", backend.MAX_PREVIEW_BYTES + 1),
    )
    with pytest.raises(backend.ApiError, match="8 MiB"):
        handler._send_media_data()


def test_route_surface_has_no_legacy_binding_or_network_endpoints(backend):
    handler = object.__new__(backend.Handler)
    for source, expected in (
        ("/apps/pipeline-studio/api/studio/snapshot", "/studio/snapshot"),
        ("/api/studio/validate", "/studio/validate"),
        ("/health", "/health"),
    ):
        handler.path = source
        assert handler._route() == expected
    source = SERVER.read_text(encoding="utf-8")
    assert '"/bindings"' not in source
    assert '"/models/cloud"' not in source
    assert "urllib.request" not in source


def test_app_owned_config_fallback_supplies_snapshot_session_without_global_mutation(
    backend, tmp_path, monkeypatch
):
    config = tmp_path / "studio-config.json"
    config.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "pipeline_root": str(ROOT),
                "python": sys.executable,
                "session_id": "studio-from-config",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(backend, "CONFIG_PATH", config)
    for field in ("PIPELINE_ROOT", "STUDIO_PYTHON", "STUDIO_SESSION_ID"):
        monkeypatch.delenv(field, raising=False)
    monkeypatch.setenv("KIROCREW_PROXY_SECRET", "must-not-reach-helper")
    calls = []

    def completed(argv, **kwargs):
        calls.append((argv, kwargs))
        return SimpleNamespace(
            returncode=0,
            stdout=b'{"execution":{"enabled":true}}\n',
            stderr=b"",
        )

    monkeypatch.setattr(backend.subprocess, "run", completed)
    result = backend.invoke_helper("snapshot", {})
    assert result == {"execution": {"enabled": True}}
    argv, kwargs = calls[0]
    assert argv[:2] == [sys.executable, str(ROOT / "tools/studio_control.py")]
    assert kwargs["env"]["STUDIO_SESSION_ID"] == "studio-from-config"
    assert kwargs["env"]["PYTHONDONTWRITEBYTECODE"] == "1"
    assert backend.sys.dont_write_bytecode is True
    assert "KIROCREW_PROXY_SECRET" not in kwargs["env"]
    assert "STUDIO_SESSION_ID" not in os.environ

    monkeypatch.setenv("STUDIO_SESSION_ID", "studio-development-override")
    assert backend._configured_session() == "studio-development-override"


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (
            {
                "schema_version": 1,
                "pipeline_root": "relative/project",
                "python": sys.executable,
                "session_id": "",
            },
            "absolute",
        ),
        (
            {
                "schema_version": 1,
                "pipeline_root": str(ROOT),
                "python": sys.executable,
                "session_id": "bad session",
            },
            "session_id",
        ),
        (
            {
                "schema_version": 1,
                "pipeline_root": str(ROOT),
                "python": sys.executable,
                "session_id": "",
                "unknown": True,
            },
            "unknown or missing",
        ),
    ],
)
def test_app_owned_config_is_strict(backend, tmp_path, monkeypatch, payload, message):
    config = tmp_path / "studio-config.json"
    config.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(backend, "CONFIG_PATH", config)
    for field in ("PIPELINE_ROOT", "STUDIO_PYTHON", "STUDIO_SESSION_ID"):
        monkeypatch.delenv(field, raising=False)
    with pytest.raises(backend.ApiError, match=message):
        backend._studio_config()


@pytest.mark.skipif(not CAN_SYMLINK, reason="symlink creation needs a privilege this host lacks")
def test_app_owned_config_rejects_linked_file(backend, tmp_path, monkeypatch):
    target = tmp_path / "target.json"
    target.write_text("{}", encoding="utf-8")
    linked = tmp_path / "studio-config.json"
    linked.symlink_to(target)
    monkeypatch.setattr(backend, "CONFIG_PATH", linked)
    with pytest.raises(backend.ApiError, match="unlinked regular file"):
        backend._studio_config()


@pytest.mark.skipif(os.name == "nt", reason="the example holds POSIX absolute paths")
def test_config_example_has_only_nonsecret_portable_fields():
    path = APP / "studio-config.example.json"
    example = json.loads(path.read_text(encoding="utf-8"))
    assert set(example) == {
        "schema_version",
        "pipeline_root",
        "python",
        "session_id",
        "runtimes",
    }
    assert example["schema_version"] == 2
    assert set(example["runtimes"]) == {"blender", "comfyui"}
    assert example["runtimes"]["comfyui"]["host"] == "127.0.0.1"
    assert Path(example["pipeline_root"]).is_absolute()
    assert Path(example["python"]).is_absolute()
    assert all("secret" not in key.lower() for key in example)


def test_post_signatures_are_one_shot_inside_freshness_window(backend):
    backend._REPLAY_CACHE.clear()
    header = "example-signed-request"
    assert backend.consume_proxy_signature(header, now=1000)
    assert not backend.consume_proxy_signature(header, now=1001)
    assert backend.consume_proxy_signature(header, now=1061)


def test_streaming_sends_the_exact_verified_buffer(backend, tmp_path, monkeypatch):
    media = tmp_path / "clip.mp4"
    payload = b"one verified streaming pass"
    media.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(
        backend,
        "resolve_media_request",
        lambda _target, **_kwargs: (media, "video/mp4", len(payload)),
    )
    monkeypatch.setattr(
        backend,
        "_query_one",
        lambda _target: {"run_id": "studio:x", "path": "clip.mp4", "sha256": expected},
    )
    monkeypatch.setattr(
        backend.os,
        "fdopen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("verified media must not be reopened for a second pass")
        ),
    )
    handler = object.__new__(backend.Handler)
    handler.path = "/api/studio/media?bound"
    handler.wfile = io.BytesIO()
    handler.send_response = lambda _status: None
    handler.send_header = lambda _key, _value: None
    handler.end_headers = lambda: None
    handler._send_media()
    assert handler.wfile.getvalue() == payload


@pytest.mark.skipif(ENGINE is None, reason="needs the video-pipeline engine: set PIPELINE_STUDIO_REPO")
def test_launch_preflight_rejects_missing_draft_before_process_spawn(
    backend, tmp_path, monkeypatch
):
    monkeypatch.syspath_prepend(str(ENGINE))  # R30 plumbing: the engine is not in this package
    monkeypatch.setenv("STUDIO_DATA_ROOT", str(tmp_path / "studio-data"))  # as the repo conftest
    called = False

    def popen(*_args, **_kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(backend.subprocess, "Popen", popen)
    with pytest.raises(backend.ApiError, match="unavailable or invalid"):
        backend._preflight_launch(tmp_path, "a" * 32, {})
    assert called is False


def test_schema2_runtime_config_is_threaded_to_helper_argv(
    backend, tmp_path, monkeypatch
):
    input_root = tmp_path / "input"
    blender = tmp_path / "Blender"
    input_root.mkdir()
    blender.write_text("binary", encoding="utf-8")
    config = tmp_path / "studio-config.json"
    runtimes = {
        "comfyui": {
            "host": "127.0.0.1",
            "port": 8000,
            "input_root": str(input_root),
        },
        "blender": {"executable": str(blender)},
    }
    config.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "pipeline_root": str(ROOT),
                "python": sys.executable,
                "session_id": "studio-runtime-test",
                "runtimes": runtimes,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(backend, "CONFIG_PATH", config)
    for field in ("PIPELINE_ROOT", "STUDIO_PYTHON", "STUDIO_SESSION_ID"):
        monkeypatch.delenv(field, raising=False)
    argv, cwd = backend._helper_argv("snapshot", {}, via_runner=False)
    assert cwd == ROOT
    assert argv[-2] == "--runtime-config"
    assert json.loads(argv[-1]) == runtimes


@pytest.mark.parametrize(
    "runtimes",
    [
        {"comfyui": {"host": "localhost", "port": 8000, "input_root": "/tmp/input"}},
        {"comfyui": {"host": "127.0.0.1", "port": False, "input_root": "/tmp/input"}},
        {"comfyui": {"host": "127.0.0.1", "port": 8000, "input_root": "relative"}},
        {"blender": {"executable": "relative"}},
        {"cloud": {}},
    ],
)
def test_schema2_runtime_config_rejects_unsafe_shape(
    backend, tmp_path, monkeypatch, runtimes
):
    config = tmp_path / "studio-config.json"
    config.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "pipeline_root": str(ROOT),
                "python": sys.executable,
                "session_id": "",
                "runtimes": runtimes,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(backend, "CONFIG_PATH", config)
    with pytest.raises(backend.ApiError):
        backend._studio_config()


def test_recovery_launch_preflights_exact_hash_and_uses_owned_runner(
    backend, monkeypatch
):
    _configure(monkeypatch)
    request = {
        "source_run_id": "run:failed-example",
        "failed_node_id": "final-edit",
        "failure_sha256": "a" * 64,
    }
    monkeypatch.setattr(
        backend,
        "invoke_helper",
        lambda action, payload: {
            **payload,
            "eligible": True,
            "reason": "supported",
        }
        if action == "recover-check"
        else (_ for _ in ()).throw(AssertionError(action)),
    )

    class FixedUuid:
        hex = "c" * 32

    monkeypatch.setattr(backend, "uuid4", lambda: FixedUuid())
    calls = []
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda argv, **kwargs: calls.append((argv, kwargs)),
    )
    result = backend.launch_recovery(request)
    assert result["run_id"] == "studio:" + "c" * 32
    assert result["run"]["recovery_origin"]["source_run_id"] == "run:failed-example"
    argv, kwargs = calls[0]
    assert argv[6:10] == [
        sys.executable,
        str(ROOT / "tools/studio_control.py"),
        "recover",
        "--payload",
    ]
    assert json.loads(argv[10]) == {**request, "run_id": "c" * 32}
    assert kwargs["start_new_session"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"source_run_id": "../bad", "failed_node_id": "edit", "failure_sha256": "a" * 64},
        {"source_run_id": "cloud:bad", "failed_node_id": "edit", "failure_sha256": "a" * 64},
        {"source_run_id": "run:okay", "failed_node_id": "../edit", "failure_sha256": "a" * 64},
        {"source_run_id": "run:okay", "failed_node_id": "edit", "failure_sha256": "bad"},
    ],
)
def test_recovery_endpoint_rejects_malformed_identity_before_helper(
    backend, monkeypatch, payload
):
    monkeypatch.setattr(
        backend,
        "invoke_helper",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("helper called")),
    )
    with pytest.raises(backend.ApiError):
        backend.launch_recovery(payload)




@pytest.mark.parametrize(
    "response",
    [
        {
            "eligible": False,
            "reason": "not eligible",
            "source_run_id": "run:failed",
            "failed_node_id": "edit",
            "failure_sha256": "a" * 64,
        },
        {
            "eligible": True,
            "reason": "supported",
            "source_run_id": "run:failed",
            "failed_node_id": "edit",
            "failure_sha256": "b" * 64,
        },
    ],
)
def test_recovery_preflight_rejection_allocates_no_run_or_process(
    backend, monkeypatch, response
):
    request = {
        "source_run_id": "run:failed",
        "failed_node_id": "edit",
        "failure_sha256": "a" * 64,
    }
    monkeypatch.setattr(backend, "invoke_helper", lambda *_args, **_kwargs: response)
    monkeypatch.setattr(
        backend,
        "uuid4",
        lambda: (_ for _ in ()).throw(AssertionError("run ID allocated")),
    )
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("process spawned")
        ),
    )
    with pytest.raises(backend.ApiError, match="not eligible|recovery request"):
        backend.launch_recovery(request)



@pytest.mark.parametrize("kind", ["voice", "visual", "editor", "retained_visual"])
def test_retake_launch_binds_preflight_and_uses_owned_runner(
    backend, monkeypatch, kind
):
    _configure(monkeypatch)
    request = {
        "source_run_id": "run:completed-example",
        "draft_id": "d" * 32,
        "selected_node_id": {"voice": "voice", "visual": "shot", "editor": "edit", "retained_visual": "shot"}[kind],
    }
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
        "changed_nodes": [request["selected_node_id"]],
        "regenerate_nodes": [request["selected_node_id"], "edit"],
        "imported_nodes": ["motion"],
    }
    monkeypatch.setattr(
        backend,
        "invoke_helper",
        lambda action, payload: checked
        if action == "retake-check" and payload == request
        else (_ for _ in ()).throw(AssertionError((action, payload))),
    )

    class FixedUuid:
        hex = "e" * 32

    monkeypatch.setattr(backend, "uuid4", lambda: FixedUuid())
    calls = []
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda argv, **kwargs: calls.append((argv, kwargs)),
    )
    result = backend.launch_retake(request)
    assert result["run_id"] == "studio:" + "e" * 32
    assert result["run"]["retake_origin"]["source_run_id"] == request["source_run_id"]
    assert result["run"]["retake_origin"]["imported_nodes"] == ["motion"]
    assert result["run"]["retake_origin"]["retake_kind"] == kind
    assert result["run"]["label"] == {"visual": "Shot retake", "voice": "Voice retake", "editor": "Edit rebuild", "retained_visual": "Local shot replacement"}[kind]
    argv, kwargs = calls[0]
    assert argv[6:10] == [
        sys.executable,
        str(ROOT / "tools/studio_control.py"),
        "retake",
        "--payload",
    ]
    worker = json.loads(argv[10])
    assert worker["run_id"] == "e" * 32
    assert worker["draft_record_sha256"] == "4" * 64
    assert worker["retake_sha256"] == "5" * 64
    assert kwargs["start_new_session"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {
            "source_run_id": "../bad",
            "draft_id": "d" * 32,
            "selected_node_id": "voice",
        },
        {
            "source_run_id": "run:source",
            "draft_id": "bad",
            "selected_node_id": "voice",
        },
        {
            "source_run_id": "run:source",
            "draft_id": "d" * 32,
            "selected_node_id": "../voice",
        },
    ],
)
def test_voice_retake_endpoint_rejects_malformed_request_before_helper(
    backend, monkeypatch, payload
):
    monkeypatch.setattr(
        backend,
        "invoke_helper",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("helper called")
        ),
    )
    with pytest.raises(backend.ApiError):
        backend.launch_retake(payload)


@pytest.mark.parametrize("change", ["ineligible", "echo", "pin", "scope", "kind", "missing_kind"])
def test_voice_retake_preflight_rejection_allocates_no_run_or_process(
    backend, monkeypatch, change
):
    request = {
        "source_run_id": "run:completed",
        "draft_id": "d" * 32,
        "selected_node_id": "voice",
    }
    response = {
        **request,
        "eligible": True,
        "retake_kind": "voice",
        "reason": "supported",
        "source_header_sha256": "1" * 64,
        "source_result_sha256": "2" * 64,
        "draft_workflow_sha256": "3" * 64,
        "draft_record_sha256": "4" * 64,
        "retake_sha256": "5" * 64,
        "changed_nodes": ["voice"],
        "regenerate_nodes": ["voice", "edit"],
        "imported_nodes": ["motion"],
    }
    if change == "ineligible":
        response["eligible"] = False
        response["reason"] = "hosted speech is not admitted"
    elif change == "echo":
        response["draft_id"] = "f" * 32
    elif change == "pin":
        response["source_result_sha256"] = "bad"
    elif change == "kind":
        response["retake_kind"] = "hosted"
    elif change == "missing_kind":
        del response["retake_kind"]
    else:
        response["changed_nodes"] = ["voice", "motion"]
    monkeypatch.setattr(backend, "invoke_helper", lambda *_args, **_kwargs: response)
    monkeypatch.setattr(
        backend,
        "uuid4",
        lambda: (_ for _ in ()).throw(AssertionError("run ID allocated")),
    )
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("process spawned")
        ),
    )
    with pytest.raises(backend.ApiError):
        backend.launch_retake(request)


@pytest.mark.parametrize("payload, authorized, status", [
    ({"draft_id": "a" * 32}, True, 200),
    ({"draft_id": "a" * 32, "approved": True}, True, 400),
    ({"draft_id": "../escape"}, True, 400),
    ({"draft_id": "a" * 32}, False, 401),
])
def test_hosted_quote_route_is_signed_read_only(backend, monkeypatch, payload, authorized, status):
    calls = []
    result = {"proposal": {"approved": False}, "execution_enabled": False}
    monkeypatch.setattr(backend, "invoke_helper", lambda action, value: calls.append((action, value)) or result)
    monkeypatch.setattr(backend, "launch_run", lambda *_a: pytest.fail("quote cannot launch"))
    handler = object.__new__(backend.Handler)
    handler._read_body = lambda: json.dumps(payload).encode()
    handler._authorized = lambda _body: authorized
    handler._route = lambda: "/studio/video-quote"
    sent = []
    handler._send_json = lambda code, value: sent.append((code, value))
    handler._send_error = lambda error: sent.append((error.status, str(error)))
    handler.do_POST()
    assert sent[0][0] == status
    assert calls == ([("video-quote", payload)] if status == 200 else [])


def test_quote_helper_has_no_credentials_or_runner(backend, monkeypatch):
    _configure(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only-not-a-real-key")
    argv, _root = backend._helper_argv("video-quote", {"draft_id": "a" * 32}, via_runner=False)
    assert "video-quote" in argv
    assert not any("session_workspace" in arg for arg in argv)
    assert "OPENROUTER_API_KEY" not in backend._helper_environment()


@pytest.mark.parametrize("method,route,action", [("GET","/studio/local-videos","media-list"),("POST","/studio/local-video","media-bind")])
@pytest.mark.parametrize("authorized", [True, False])
def test_local_media_routes_require_signature_and_never_launch(backend, monkeypatch, method, route, action, authorized):
    calls = []
    monkeypatch.setattr(backend,"invoke_helper",lambda a,p: calls.append((a,p)) or {})
    monkeypatch.setattr(backend,"launch_run",lambda *_: pytest.fail("picker launched"))
    handler=object.__new__(backend.Handler)
    payload={"source_path":"workspace/assets/card.mp4"} if method=="POST" else {}
    handler._read_body=lambda: json.dumps(payload).encode()
    handler._authorized=lambda _body: authorized
    handler._route=lambda: route
    sent=[]
    handler._send_json=lambda code,value: sent.append((code,value))
    handler._send_error=lambda error: sent.append((error.status,str(error)))
    getattr(handler,"do_"+method)()
    assert sent[0][0] == (200 if authorized else 401)
    assert calls == ([(action,payload)] if authorized else [])


@pytest.mark.parametrize("method,action", [("GET", "ai-models"), ("POST", "ai-propose")])
@pytest.mark.parametrize("authorized", [True, False])
def test_assistant_routes_are_signed_and_never_dispatch(backend, monkeypatch, method, action, authorized):
    calls = []
    monkeypatch.setattr(backend, "invoke_helper", lambda a, p, **kw: calls.append((a, p, kw)) or {"execution_attempted": False})
    monkeypatch.setattr(backend, "launch_run", lambda *_: pytest.fail("assistant dispatched a run"))
    monkeypatch.setattr(backend, "launch_retake", lambda *_: pytest.fail("assistant dispatched a retake"))
    handler = object.__new__(backend.Handler)
    payload = {"workflow_id": "recipe:ivo-station-arrival-v1", "model_id": "exact-instance", "instruction": "Hold the pose"} if method == "POST" else {}
    handler._read_body = lambda: json.dumps(payload).encode()
    handler._authorized = lambda _body: authorized
    handler._route = lambda: "/studio/" + action
    sent = []
    handler._send_json = lambda code, value: sent.append((code, value))
    handler._send_error = lambda error: sent.append((error.status, str(error)))
    getattr(handler, "do_" + method)()
    assert sent[0][0] == (200 if authorized else 401)
    assert calls == ([(action, payload, {"via_runner": True} if method == "POST" else {})] if authorized else [])


def test_assistant_helper_inference_uses_owned_runner_without_inherited_keys(backend, monkeypatch):
    _configure(monkeypatch)
    monkeypatch.setenv("LM_STUDIO_API_KEY", "test-only-not-real")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-not-real")
    argv, _ = backend._helper_argv("ai-propose", {}, via_runner=True)
    assert "tools/session_workspace.py" in argv and "ai-propose" in argv
    assert "LM_STUDIO_API_KEY" not in backend._helper_environment()
    assert "OPENAI_API_KEY" not in backend._helper_environment()


@pytest.mark.skipif(not POSIX_PROCESS_GROUPS, reason="requires POSIX process groups")
def test_assistant_timeout_reaps_owned_process_group(backend, monkeypatch):
    calls = []
    class Process:
        pid = 23456
        returncode = -9
        def communicate(self, *, timeout):
            calls.append(("communicate", timeout))
            if timeout == 60:
                raise subprocess.TimeoutExpired("assistant", timeout)
            return b"", b""
    def spawn(*args, **kwargs):
        assert kwargs["start_new_session"] is True
        assert kwargs["stdin"] == subprocess.DEVNULL
        return Process()
    monkeypatch.setattr(backend.subprocess, "Popen", spawn)
    monkeypatch.setattr(backend.os, "killpg", lambda pid, sig: calls.append(("killpg", pid, sig)))
    with pytest.raises(backend.ApiError, match="server completion is unknown"):
        backend._run_assistant_helper(["assistant"], ROOT, {})
    assert calls == [("communicate", 60), ("killpg", 23456, backend.signal.SIGKILL), ("communicate", 5)]


