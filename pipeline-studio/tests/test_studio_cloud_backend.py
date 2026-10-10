"""Moved from the repository's tests/test_studio_cloud_authority.py (R30 M1): its backend tests."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_support import ROOT, SERVER  # noqa: E402  R30: moved-test plumbing


def _backend_module():
    server = SERVER
    spec = importlib.util.spec_from_file_location(
        "studio_cloud_backend_test", server
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _configure_backend(backend, monkeypatch):
    root = ROOT
    monkeypatch.setenv("PIPELINE_ROOT", str(root))
    monkeypatch.setenv("STUDIO_PYTHON", sys.executable)
    monkeypatch.setenv(
        "STUDIO_SESSION_ID", "studio-20260908-6fbbad3812"
    )
    return root


def test_backend_forwards_key_only_after_authority_and_never_in_payload(
    monkeypatch,
):
    backend = _backend_module()
    root = _configure_backend(backend, monkeypatch)
    sentinel = "offline-sentinel-openrouter-key"
    monkeypatch.setenv("OPENROUTER_API_KEY", sentinel)
    calls = []
    monkeypatch.setattr(
        backend,
        "_preflight_launch",
        lambda *args: {
            "authorities": (
                [{"provider": "openrouter_video", "approval_sha256": "a" * 64}]
                if len(args) == 4
                else []
            )
        },
    )
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda argv, **kwargs: calls.append((argv, kwargs))
        or SimpleNamespace(pid=123),
    )
    approvals = {
        "openrouter_video": {
            "path": "workspace/private/video-approvals/approved.json",
            "sha256": "a" * 64,
        }
    }
    backend.launch_run("a" * 32, approvals)
    argv, kwargs = calls.pop()
    assert kwargs["env"]["OPENROUTER_API_KEY"] == sentinel
    assert sentinel not in json.dumps(argv)
    assert sentinel not in argv[10]
    assert json.loads(argv[10])["approvals"] == approvals

    backend.launch_run("a" * 32)
    _argv, kwargs = calls.pop()
    assert "OPENROUTER_API_KEY" not in kwargs["env"]
    assert backend._helper_environment().get("OPENROUTER_API_KEY") is None
    assert root == Path(backend._configured_root())


def test_backend_missing_cloud_key_rejects_before_popen(monkeypatch):
    backend = _backend_module()
    _configure_backend(backend, monkeypatch)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(
        backend,
        "_preflight_launch",
        lambda *_args: {
            "authorities": [
                {"provider": "openrouter_video", "approval_sha256": "a" * 64}
            ]
        },
    )
    monkeypatch.setattr(
        backend.subprocess,
        "Popen",
        lambda *_args, **_kwargs: pytest.fail(
            "cloud launch spawned without a credential"
        ),
    )
    with pytest.raises(backend.ApiError, match="credential is unavailable"):
        backend.launch_run(
            "a" * 32,
            {
                "openrouter_video": {
                    "path": "workspace/private/video-approvals/approved.json",
                    "sha256": "a" * 64,
                }
            },
        )

