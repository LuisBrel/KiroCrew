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
        ("qwen3.8-27b-solstice-oq6e", "qwen3.8-27b-solstice-oq6e"),
        ("solstice-q6", "qwen3.8-27b-solstice-oq6e"),
        ("qwen36", "qwen3.6-35b-a3b-oq4e-mtp"),
        ("qwen3.6-35b-a3b", "qwen3.6-35b-a3b-oq4e-mtp"),
        ("occamy", "occamy-1.0-oq6e-mtp"),
        ("occamy-q6", "occamy-1.0-oq6e-mtp"),
        ("thinklite", "thinklite-27b-mlx-mtp"),
        ("thinklite-mtp", "thinklite-27b-mlx-mtp"),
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
    assert "QWEN_IDLE_TTL_OMLX_SECONDS" in env
    assert "QWEN_IDLE_TTL_FLASH_SECONDS" not in env
    assert not any("KEY" in key or "TOKEN" in key or "SECRET" in key for key in env)


def test_launch_agent_uses_the_local_models_service_label() -> None:
    assert manager.LAUNCH_AGENT.name == "com.luisbrel.kirocrew-local-models.plist"


def test_install_service_keeps_no_retired_flash_configuration() -> None:
    installer = (APP_ROOT / "setup" / "install-service.sh").read_text(encoding="utf-8")
    assert "QWEN_IDLE_TTL_FLASH_SECONDS" not in installer
    assert "qwen3.8-flash-next" not in installer


def test_bonsai_uses_the_vendor_recommended_turbo_profile() -> None:
    launcher = (APP_ROOT / "runtime" / "qwen" / "launchers" / "bonsai-server.sh").read_text(
        encoding="utf-8"
    )
    assert "--profile turbo" in launcher
    assert "--profile sustained" not in launcher


def test_bolt_reapplies_the_lilicorr_compatibility_patch() -> None:
    launcher = (APP_ROOT / "runtime" / "qwen" / "launchers" / "bolt-server.sh").read_text(
        encoding="utf-8"
    )
    assert "lilicorr-drafter-patch.py" in launcher
    assert "--apply" in launcher


def test_advertised_lightning_id_matches_kirocrew_provider() -> None:
    ids = {model["id"] for model in manager.ADVERTISED_MODELS}
    assert "nemotron-3.5-lightning-30b-a3b-mtp" in ids
    assert "nemotron-3.5-lightning-30b-a3b" not in ids


def test_unavailable_flash_route_is_not_advertised() -> None:
    ids = {model["id"] for model in manager.ADVERTISED_MODELS}
    assert "qwen3.8-flash-next" not in ids


def test_advertised_solstice_quantizations_are_distinct_routes() -> None:
    ids = {model["id"] for model in manager.ADVERTISED_MODELS}
    assert "qwen3.8-27b-solstice-oq4e" in ids
    assert "qwen3.8-27b-solstice-oq6e" in ids
    assert "qwen3.8-27b-solstice-oq8e" not in ids


def test_advertised_qwen36_uses_the_exact_mtp_checkpoint() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["qwen3.6-35b-a3b-oq4e-mtp"]
    assert model["context"] == 262_144
    assert model["owner"] == "nemotron-3.5-bolt-74b-a9b"
    assert model["weight"] == "shared-oMLX"


def test_advertised_occamy_uses_the_q6_mtp_checkpoint() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["occamy-1.0-oq6e-mtp"]
    assert model["context"] == 262_144
    assert model["owner"] == "nemotron-3.5-bolt-74b-a9b"
    assert model["weight"] == "shared-oMLX"


def test_advertised_thinklite_uses_the_dedicated_mlx_mtp_route() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["thinklite-27b-mlx-mtp"]
    assert model["context"] == 65_536
    assert model["owner"] == "thinklite-27b-mlx-mtp"
    assert model["weight"] == "dedicated-MLX"


def test_thinklite_launcher_pins_the_native_mlx_mtp_configuration() -> None:
    launcher = (
        APP_ROOT / "runtime" / "qwen" / "launchers" / "thinklite-mlx-server.sh"
    ).read_text(encoding="utf-8")
    assert "--draft-kind mtp" in launcher
    assert "--draft-block-size 3" in launcher
    assert "--max-kv-size 65536" in launcher
    assert "--max-num-seqs 1" in launcher
    assert "APC_ENABLED=1" in launcher
    assert "APC_DISK_MAX_GB" in launcher


def test_stack_doctor_requires_reasoning_to_remain_enabled() -> None:
    doctor = (APP_ROOT / "runtime" / "qwen" / "stack-doctor.sh").read_text(
        encoding="utf-8"
    )
    assert "if models.get(k, {}).get('enable_thinking') is not True" in doctor
    assert "pinned enable_thinking=false" not in doctor
    assert "enable_thinking not pinned on for:" in doctor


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


def test_idle_ttl_targets_the_owner_config_endpoint() -> None:
    with (
        patch.object(manager, "ensure_supervisor"),
        patch.object(manager, "_request_json", return_value={"ok": True}) as request,
    ):
        assert manager.set_idle_ttl("solstice-q6", 300) == {"ok": True}

    request.assert_called_once_with(
        "/config/idle-ttl",
        method="POST",
        body={"owner": "qwen3.8-27b-solstice-oq6e", "seconds": 300.0},
        timeout=manager.STATUS_TIMEOUT,
    )


def test_doctor_checks_every_advertised_route_in_the_live_catalog() -> None:
    status = {
        "ok": True,
        "models": {"owner": {}},
        "routes": {model["id"]: {"state": "unloaded"} for model in manager.ADVERTISED_MODELS},
        "capacity": {
            "max_resident_routes": 2,
            "resident_route_count": 0,
            "remaining_route_slots": 2,
            "queued_admissions": 0,
        },
    }
    catalog = {
        "data": [{"id": model["id"]} for model in manager.ADVERTISED_MODELS]
    }
    with (
        patch.object(manager, "is_healthy", return_value=True),
        patch.object(manager, "_request_json", side_effect=[status, catalog]),
    ):
        result = manager.doctor()

    checks = {item["name"]: item for item in result["checks"]}
    assert checks["route catalog"]["ok"] is True
    assert checks["route inventory"]["ok"] is True
    assert checks["capacity ledger"]["ok"] is True
    assert checks["route catalog"]["detail"] == "8 advertised routes"
