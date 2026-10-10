from __future__ import annotations

import json
from pathlib import Path

from personal.protocol.runtime.protocol_remote_provider_guard import (
    audit_remote_provider_surface,
)


def _write_fixture(tmp_path: Path, *, provider_script: str | None = None) -> tuple[Path, Path, Path, Path, Path, Path]:
    base = tmp_path / "buzz"
    (base / "agents").mkdir(parents=True)
    (base / "agents" / "managed-agents.json").write_text(
        json.dumps([{"name": "Atlas [RES-01]", "backend": {"type": "local"}}]),
        encoding="utf-8",
    )
    app_dir = tmp_path / "app"
    local_bin = tmp_path / "bin"
    app_dir.mkdir()
    local_bin.mkdir()
    if provider_script is not None:
        provider = local_bin / "buzz-backend-test"
        provider.write_text(provider_script, encoding="utf-8")
        provider.chmod(0o755)
    qemu = tmp_path / "qemu.json"
    qemu.write_text(
        json.dumps({
            "persistent_worker_target_present": False,
            "native_wire_worker_integration_proven": False,
        }),
        encoding="utf-8",
    )
    native_smoke = tmp_path / "native-smoke.json"
    native_smoke.write_text("{}", encoding="utf-8")
    capability = tmp_path / "capability.json"
    capability.write_text(
        json.dumps({"managed_buzz_provider_credential_lifecycle_proven": False}),
        encoding="utf-8",
    )
    return base, app_dir, local_bin, qemu, native_smoke, capability


def test_provider_protocol_discovery_does_not_prove_native_admission(tmp_path: Path) -> None:
    script = "#!/bin/sh\nread _\nprintf '%s\\n' '{\"ok\":true,\"name\":\"test\",\"protocol_version\":1,\"config_schema\":{}}'\n"
    base, app_dir, local_bin, qemu, native_smoke, capability = _write_fixture(tmp_path, provider_script=script)

    result = audit_remote_provider_surface(
        base,
        app_dir=app_dir,
        local_bin=local_bin,
        path_value="",
        probe_provider_id="test",
        qemu_receipt=qemu,
        native_smoke_receipt=native_smoke,
        capability_receipt=capability,
    )

    assert result["discovered_provider_ids"] == ["test"]
    assert result["provider_info_protocol_v1_proven"] is True
    assert result["remote_assignment_proven"] is False
    assert result["native_remote_provider_admissible"] is False
    assert result["raw_values_exposed"] is False


def test_missing_provider_and_worker_receipts_fail_closed(tmp_path: Path) -> None:
    base, app_dir, local_bin, qemu, native_smoke, capability = _write_fixture(tmp_path)

    result = audit_remote_provider_surface(
        base,
        app_dir=app_dir,
        local_bin=local_bin,
        path_value="",
        qemu_receipt=qemu,
        native_smoke_receipt=native_smoke,
        capability_receipt=capability,
    )

    assert result["discovered_provider_ids"] == []
    assert result["provider_info_protocol_v1_proven"] is False
    assert result["persistent_worker_target_proven"] is False
    assert result["provider_credential_lifecycle_proven"] is False
    assert result["native_remote_provider_admissible"] is False


def test_official_buzz_agent_smoke_receipt_proves_only_native_chain(tmp_path: Path) -> None:
    base, app_dir, local_bin, qemu, native_smoke, capability = _write_fixture(tmp_path)
    qemu.write_text(
        json.dumps({
            "persistent_worker_target_present": False,
        }),
        encoding="utf-8",
    )
    capability.write_text(
        json.dumps({
            "native_wire_worker_integration_proven": True,
            "managed_buzz_provider_credential_lifecycle_proven": False,
        }),
        encoding="utf-8",
    )
    receipt = Path(__file__).resolve().parents[1] / "native-buzz-agent-smoke-receipt.v1.json"
    native_smoke.write_text(receipt.read_text(encoding="utf-8"), encoding="utf-8")

    result = audit_remote_provider_surface(
        base,
        app_dir=app_dir,
        local_bin=local_bin,
        path_value="",
        qemu_receipt=qemu,
        native_smoke_receipt=native_smoke,
        capability_receipt=capability,
    )

    assert result["native_acp_relay_chain_proven"] is True
    assert result["native_wire_worker_integration_proven"] is True
    assert result["native_remote_provider_admissible"] is False
