from __future__ import annotations

import sys
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_ROOT / "backend"))

import manager  # noqa: E402


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("lightning", "nemotron-3.5-lightning-30b-a3b"),
        ("qwen3.8-27b-solstice-oq8e", "qwen3.8-27b-solstice-oq4e"),
        ("qwen3.8-flash-next", "qwen3.8-flash-next"),
    ],
)
def test_canonical_model_preserves_compatibility_aliases(value: str, expected: str) -> None:
    assert manager.canonical_model(value) == expected


def test_canonical_model_rejects_unknown_values() -> None:
    with pytest.raises(manager.SupervisorError, match="unknown local model"):
        manager.canonical_model("../../arbitrary-command")


def test_all_is_only_accepted_for_stop() -> None:
    assert manager.canonical_model("all", allow_all=True) == "all"
    with pytest.raises(manager.SupervisorError):
        manager.canonical_model("all")


def test_supervisor_environment_is_credential_free() -> None:
    env = manager._supervisor_env()
    assert env["QWEN_WORKSPACE"] == str(manager.RUNTIME_DIR)
    assert not any("KEY" in key or "TOKEN" in key or "SECRET" in key for key in env)


def test_launch_agent_uses_the_local_models_service_label() -> None:
    assert manager.LAUNCH_AGENT.name == "com.luisbrel.kirocrew-local-models.plist"
