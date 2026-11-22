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
        ("solstice", "qwen3.8-27b-solstice-oq6e"),
        ("solstice-27b-oQ6e", "qwen3.8-27b-solstice-oq6e"),
        ("qwen3.8-27b-solstice-oq6e", "qwen3.8-27b-solstice-oq6e"),
        ("solstice-q6", "qwen3.8-27b-solstice-oq6e"),
        ("occamy", "occamy-1.0-oq6e-mtp"),
        ("occamy-q6", "occamy-1.0-oq6e-mtp"),
        ("inkling", "inkling-2-mini-oq4e-mtp"),
        ("inkling-2-mini", "inkling-2-mini-oq4e-mtp"),
        ("tiel", "tiel-coder-35b-a3b-oq6e-mtp"),
        ("tiel-coder", "tiel-coder-35b-a3b-oq6e-mtp"),
        ("qwen38", "qwen3.8-flash-next-v31-mtp"),
        ("flash-next", "qwen3.8-flash-next-v31-mtp"),
        ("glm-ocr", "glm-ocr-mlx-8bit"),
        ("glm-ocr-mlx", "glm-ocr-mlx-8bit"),
        ("glm-ocr-mlx-8bit", "glm-ocr-mlx-8bit"),
        ("ocr", "glm-ocr-mlx-8bit"),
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


def test_omlx_launcher_serves_shared_omlx_models() -> None:
    launcher = (APP_ROOT / "runtime" / "qwen" / "launchers" / "omlx-server.sh").read_text(
        encoding="utf-8"
    )
    assert "models/omlx" in launcher
    assert "--port 8095" in launcher


def test_retired_routes_are_not_advertised() -> None:
    ids = {model["id"] for model in manager.ADVERTISED_MODELS}
    for retired in (
        "qwen3.8-flash-next",
        "nemotron-3.5-lightning-30b-a3b-mtp",
        "nemotron-3.5-lightning-30b-a3b",
        "qwen3.6-35b-a3b-oq4e-mtp",
        "thinklite-27b-mlx-mtp",
        "qwen3.8-27b-solstice-oq4e",
        "lfm2.5-2.6b",
        "flint-oq6e",
    ):
        assert retired not in ids


def test_advertised_solstice_uses_the_shared_omlx_oq6e_route() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["qwen3.8-27b-solstice-oq6e"]
    assert model["context"] == 250_000
    assert model["owner"] == "occamy-1.0-oq6e-mtp"
    assert model["weight"] == "shared-oMLX"
    assert "qwen3.8-27b-solstice-oq8e" not in advertised


def test_advertised_occamy_uses_the_q6_mtp_checkpoint() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["occamy-1.0-oq6e-mtp"]
    assert model["context"] == 262_144
    assert model["owner"] == "occamy-1.0-oq6e-mtp"
    assert model["weight"] == "shared-oMLX"


def test_advertised_inkling_uses_the_shared_omlx_oq4e_mtp_checkpoint() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["inkling-2-mini-oq4e-mtp"]
    assert model["context"] == 262_144
    assert model["owner"] == "occamy-1.0-oq6e-mtp"
    assert model["weight"] == "shared-oMLX"


def test_advertised_tiel_coder_uses_the_shared_omlx_oq6e_mtp_checkpoint() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["tiel-coder-35b-a3b-oq6e-mtp"]
    assert model["context"] == 262_144
    assert model["owner"] == "occamy-1.0-oq6e-mtp"
    assert model["weight"] == "shared-oMLX"


def test_advertised_qwen38_v31_uses_the_managed_llama_cpp_mtp_route() -> None:
    advertised = {model["id"]: model for model in manager.ADVERTISED_MODELS}
    model = advertised["qwen3.8-flash-next-v31-mtp"]
    assert model["context"] == 131_072
    assert model["owner"] == "qwen3.8-flash-next-v31-mtp"
    assert model["weight"] == "exclusive-llama.cpp"


def test_qwen38_launcher_pins_internal_runtime_mtp_and_vision() -> None:
    launcher = (
        APP_ROOT / "runtime" / "qwen" / "launchers" / "qwen38-v31-mtp-server.sh"
    ).read_text(encoding="utf-8")
    assert "$HOME/Models/runtimes/qwen38-v31-unsloth-llama.cpp/bin/llama-server" in launcher
    assert "--model-draft" in launcher
    assert "--mmproj" in launcher
    assert "--spec-type draft-mtp" in launcher
    assert "--spec-draft-n-max \"$MTP_N_MAX\"" in launcher
    assert "MTP_N_MAX:-1" in launcher
    assert "--ctx-size \"$CONTEXT\"" in launcher
    assert "CONTEXT:-131072" in launcher
    assert "--parallel \"$PARALLEL\"" in launcher
    assert "PARALLEL:-1" in launcher
    assert "--alias qwen3.8-flash-next-v31-mtp" in launcher


def test_stack_doctor_requires_reasoning_to_remain_enabled() -> None:
    doctor = (APP_ROOT / "runtime" / "qwen" / "stack-doctor.sh").read_text(
        encoding="utf-8"
    )
    assert "if models.get(k, {}).get('enable_thinking') is not True" in doctor
    assert "pinned enable_thinking=false" not in doctor
    assert "enable_thinking not pinned on for:" in doctor


def test_stack_doctor_derives_catalog_and_checks_all_model_owners() -> None:
    doctor = (APP_ROOT / "runtime" / "qwen" / "stack-doctor.sh").read_text(
        encoding="utf-8"
    )
    assert '"$SUP/v1/models"' in doctor
    assert "omlx.pid:8095" in doctor
    assert "qwen38-v31-mtp.pid:8096" in doctor
    assert "8095|Flint/Solstice/Occamy/Inkling/Tiel-Coder (oMLX)" in doctor
    assert "8096|Qwen3.8 Flash Next V3.1 MTP" in doctor
    assert "pgrep -f \"llama-server|omlx-server|mtplx\"" not in doctor


def test_action_timeout_covers_the_supervisor_stop_window() -> None:
    assert manager.ACTION_TIMEOUT >= 360


def test_heavy_model_load_window_covers_a_cold_87gb_mapping() -> None:
    assert manager.MAX_WAIT_SECONDS == 900
    supervisor = (APP_ROOT / "runtime" / "qwen" / "qwen_supervisor.py").read_text(
        encoding="utf-8"
    )
    assert '_env_num("QWEN_START_MAX_SECONDS", 900)' in supervisor


def test_retired_ternary_route_is_absent_from_the_operator_cli() -> None:
    cli = (APP_ROOT / "runtime" / "qwen" / "qwenctl").read_text(encoding="utf-8")
    assert "bonsai" not in cli.lower()
    assert "ternary" not in cli.lower()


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
        body={"model": "qwen3.8-27b-solstice-oq6e"},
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
    assert checks["route catalog"]["detail"] == "6 advertised routes"
