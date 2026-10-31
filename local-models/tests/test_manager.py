from __future__ import annotations

import io
import sys
import urllib.error
from pathlib import Path
from unittest.mock import patch

import pytest

APP_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_ROOT / "backend"))

import manager  # noqa: E402


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("lightning", "nemotron-3.5-lightning-30b-a3b"),
        ("nemotron-3.5-lightning-30b-a3b-mtp", "nemotron-3.5-lightning-30b-a3b-mtp"),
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
    assert env["QWEN_IDLE_TTL_FLASH_SECONDS"] == "3600"
    assert not any("KEY" in key or "TOKEN" in key or "SECRET" in key for key in env)


def test_launch_agent_uses_the_local_models_service_label() -> None:
    assert manager.LAUNCH_AGENT.name == "com.luisbrel.kirocrew-local-models.plist"


def test_install_service_keeps_the_flash_ttl_configurable() -> None:
    installer = (APP_ROOT / "setup" / "install-service.sh").read_text(encoding="utf-8")
    assert 'FLASH_TTL="${QWEN_IDLE_TTL_FLASH_SECONDS:-3600}"' in installer
    assert "QWEN_IDLE_TTL_FLASH_SECONDS=$FLASH_TTL" in installer


def test_bonsai_uses_the_vendor_recommended_turbo_profile() -> None:
    launcher = (APP_ROOT / "runtime" / "qwen" / "launchers" / "bonsai-server.sh").read_text(
        encoding="utf-8"
    )
    assert "--profile turbo" in launcher
    assert "--profile sustained" not in launcher


def test_advertised_lightning_id_matches_kirocrew_provider() -> None:
    ids = {model["id"] for model in manager.ADVERTISED_MODELS}
    assert "nemotron-3.5-lightning-30b-a3b-mtp" in ids
    assert "nemotron-3.5-lightning-30b-a3b" not in ids


def test_action_timeout_covers_the_supervisor_stop_window() -> None:
    assert manager.ACTION_TIMEOUT >= 360


def test_supervisor_failure_preserves_actionable_detail() -> None:
    error = urllib.error.HTTPError(
        manager.supervisor_url("/ensure"),
        409,
        "Conflict",
        {},
        io.BytesIO(
            b'{"ok":false,"error":"policy","detail":"active model route is busy"}'
        ),
    )
    with patch.object(manager.urllib.request, "urlopen", side_effect=error):
        with pytest.raises(
            manager.SupervisorError,
            match="policy: active model route is busy",
        ):
            manager._request_json("/ensure", method="POST", body={"model": "solstice"})


def test_unload_targets_the_route_endpoint() -> None:
    with (
        patch.object(manager, "ensure_supervisor"),
        patch.object(manager, "_request_json", return_value={"ok": True}) as request,
    ):
        assert manager.unload_model("solstice") == {"ok": True}

    request.assert_called_once_with(
        "/unload",
        method="POST",
        body={"model": "qwen3.8-27b-solstice-oq4e"},
        timeout=manager.ACTION_TIMEOUT,
    )
