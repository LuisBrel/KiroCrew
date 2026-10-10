"""Fail-closed audit of Buzz's remote-backend surface.

This guard separates three facts that are easy to conflate:

* Buzz can discover and speak to a remote-provider executable;
* a Protocol record is actually assigned to a remote provider; and
* that provider has a real, persistent, isolated worker target.

The guard is read-only. It never deploys a provider, hydrates an identity, or
starts a VM/agent. It returns 78 until every native prerequisite is evidenced.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any, Mapping, Sequence


PROVIDER_NAME = re.compile(r"^buzz-backend-([a-z0-9][a-z0-9_-]*)$")
_REPO_ROOT = Path(__file__).resolve().parents[3]
_PROTOCOL_ROOT = _REPO_ROOT / "personal-protocol" / "protocol"
if not _PROTOCOL_ROOT.is_dir():
    _PROTOCOL_ROOT = _REPO_ROOT / "personal" / "protocol"
DEFAULT_APP_DIR = Path("/Applications/Buzz.app/Contents/MacOS")
DEFAULT_LOCAL_BIN = Path.home() / ".local" / "bin"
DEFAULT_STORE = Path.home() / "Library" / "Application Support" / "xyz.block.buzz.app"
DEFAULT_QEMU_RECEIPT = Path(
    _PROTOCOL_ROOT / "qemu-snapshot-fixture-receipt.v1.json"
)
DEFAULT_NATIVE_SMOKE_RECEIPT = Path(
    _PROTOCOL_ROOT / "native-buzz-agent-smoke-receipt.v1.json"
)
DEFAULT_CAPABILITY_RECEIPT = Path(
    _PROTOCOL_ROOT / "provider-capability-audit.v1.json"
)
DEFAULT_PROVIDER_V2_CONTRACT_RECEIPT = Path(
    _PROTOCOL_ROOT / "native-buzz-provider-v2-contract-receipt.v1.json"
)


def _rows(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, list):
        return [row for row in value if isinstance(row, Mapping)]
    if isinstance(value, Mapping):
        rows = value.get("agents", value.get("records", []))
        if isinstance(rows, list):
            return [row for row in rows if isinstance(row, Mapping)]
    raise ValueError("managed agent store must contain a list of records")


def discover_provider_candidates(
    app_dir: Path = DEFAULT_APP_DIR,
    local_bin: Path = DEFAULT_LOCAL_BIN,
    path_value: str | None = None,
) -> dict[str, list[str]]:
    """Discover provider filenames without executing arbitrary candidates."""

    directories = [app_dir, local_bin]
    effective_path = os.environ.get("PATH", "") if path_value is None else path_value
    directories.extend(Path(entry) for entry in effective_path.split(os.pathsep) if entry)
    found: dict[str, list[str]] = {}
    seen: set[Path] = set()
    for directory in directories:
        try:
            entries = sorted(directory.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry in seen:
                continue
            try:
                executable_file = entry.is_file() and os.access(entry, os.X_OK)
            except OSError:
                continue
            if not executable_file:
                continue
            seen.add(entry)
            match = PROVIDER_NAME.fullmatch(entry.name)
            if match:
                found.setdefault(match.group(1), []).append(str(entry))
    return found


def _provider_info(path: Path) -> dict[str, Any]:
    request = {"op": "info", "request_id": "protocol-remote-provider-audit"}
    try:
        completed = subprocess.run(
            [str(path)],
            input=json.dumps(request) + "\n",
            text=True,
            capture_output=True,
            timeout=10,
            check=False,
        )
        if completed.returncode != 0:
            return {"ok": False, "reason": "provider_info_nonzero_exit"}
        response = json.loads(completed.stdout)
    except (OSError, subprocess.SubprocessError, UnicodeError, json.JSONDecodeError):
        return {"ok": False, "reason": "provider_info_unavailable"}
    if not isinstance(response, Mapping):
        return {"ok": False, "reason": "provider_info_not_object"}
    return {
        "ok": response.get("ok") is True,
        "protocol_version": response.get("protocol_version"),
        "name_present": isinstance(response.get("name"), str),
        "config_schema_present": isinstance(response.get("config_schema"), Mapping),
    }


def _read_json(path: Path) -> Mapping[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, Mapping) else None


def _managed_assignment_receipt_proven(
    store_base: Path, row: Mapping[str, Any]
) -> bool:
    """Require a durable v2 receipt bound to this exact managed row.

    A provider capability response and a populated ``backend_agent_id`` are
    only claims. Native admission requires the sidecar Buzz wrote after it
    validated the deploy response, plus explicit provider-managed relay and
    worker identity evidence. Synthetic smoke receipts intentionally do not
    contain this proof.
    """

    pubkey = row.get("pubkey")
    backend = row.get("backend")
    if not isinstance(pubkey, str) or not isinstance(backend, Mapping):
        return False
    provider_id = backend.get("id")
    backend_agent_id = row.get("backend_agent_id")
    if not isinstance(provider_id, str) or not isinstance(backend_agent_id, str):
        return False
    receipt = _read_json(
        store_base / "managed-agent-provider-receipts" / f"{pubkey}.json"
    )
    if receipt is None:
        return False
    if any(
        (
            receipt.get("schema") != "buzz-managed-provider-assignment.v1",
            receipt.get("pubkey") != pubkey,
            receipt.get("provider_id") != provider_id,
            receipt.get("backend_agent_id") != backend_agent_id,
            receipt.get("protocol_version") != 2,
        )
    ):
        return False
    inner = receipt.get("receipt")
    if not isinstance(inner, Mapping):
        return False
    if any(
        (
            inner.get("schema") != "buzz-provider-receipt.v2",
            inner.get("agent_id") != backend_agent_id,
            inner.get("deployment_id") != receipt.get("deployment_id"),
            inner.get("provider_binary_sha256") != receipt.get("provider_binary_sha256"),
        )
    ):
        return False
    isolation = inner.get("isolation")
    credentials = inner.get("credentials")
    attestation = inner.get("attestation")
    dispatch = inner.get("dispatch")
    if not all(
        isinstance(value, Mapping)
        for value in (isolation, credentials, attestation, dispatch)
    ):
        return False
    return all(
        (
            isolation.get("global_computer_use") is False,
            isolation.get("global_node_repl") is False,
            isolation.get("effective_tools") == [],
            isolation.get("mcp_servers") == [],
            credentials.get("storage_encrypted") is True,
            credentials.get("rotation_proven") is True,
            credentials.get("revocation_proven") is True,
            credentials.get("recovery_proven") is True,
            attestation.get("schema") == "buzz-host-attestation.v1",
            attestation.get("issuer") == "buzz-host-observer",
            attestation.get("provenance") == "os-observed",
            attestation.get("scope") == "managed-provider-child",
            isinstance(attestation.get("evidence_id"), str),
            bool(attestation.get("evidence_id")),
            attestation.get("fresh") is True,
            attestation.get("provider_self_attested") is False,
            dispatch.get("relay_delivery_verified") is True,
            dispatch.get("worker_identity_verified") is True,
            dispatch.get("provider_managed") is True,
            dispatch.get("identity_bound_to_agent") is True,
        )
    )


def _native_acp_relay_chain_proven(path: Path) -> bool:
    """Require an exact, credentialless native ACP relay smoke receipt.

    The QEMU lifecycle receipt is intentionally not enough: a snapshot can be
    healthy while the worker/relay path was never exercised.  This receipt is
    still only a harness smoke proof; it does not imply managed Buzz
    assignment, provider custody, or effective per-agent isolation.
    """

    value = _read_json(path)
    if value is None:
        return False
    fixture = value.get("fixture")
    worker = value.get("worker")
    chain = value.get("native_acp_relay_chain")
    scope = value.get("scope")
    if not all(isinstance(item, Mapping) for item in (fixture, worker, chain, scope)):
        return False
    schema = value.get("schema")
    is_official_child = schema == "protocol.native-buzz-agent-smoke-receipt.v1"
    is_fixture_child = schema == "protocol.native-buzz-acp-smoke-receipt.v1"
    required_true = (
        schema in {
            "protocol.native-buzz-agent-smoke-receipt.v1",
            "protocol.native-buzz-acp-smoke-receipt.v1",
        },
        value.get("community") == "protocol",
        fixture.get("vm_name") == "protocol-qemu-base",
        fixture.get("vm_type") == "qemu",
        fixture.get("arch") == "aarch64",
        fixture.get("snapshot_tag") == "protocol-clean",
        fixture.get("snapshot_restored_after_test") is True,
        fixture.get("fixture_stopped_after_test") is True,
        fixture.get("storage_audit_proven") is True,
        fixture.get("duplicate_snapshots") is False,
        fixture.get("detached_disks") is False,
        worker.get("official_buzz_acp_source") is True,
        worker.get("guest_binary_elf_aarch64") is True,
        worker.get("credentialless_generated_identity") is True,
        (
            worker.get("agent_child_is_official_buzz_agent") is True
            if is_official_child
            else worker.get("agent_child_is_test_fixture") is True
        ),
        (worker.get("real_provider_credentials_used") is False if is_official_child else True),
        (chain.get("llm_call_completed") is True if is_official_child else True),
        worker.get("host_mounts") is False,
        worker.get("direct_external_network") is False,
        worker.get("loopback_reverse_tunnel_only") is True,
        worker.get("mcp_servers") == [],
        worker.get("memory_enabled") is False,
        worker.get("permission_mode") == "plan",
        worker.get("side_effects") == 0,
        chain.get("websocket_connected") is True,
        chain.get("nip42_auth_accepted") is True,
        chain.get("http_query_channel_discovery") is True,
        chain.get("channel_subscription") is True,
        chain.get("signed_kind9_event_delivered") is True,
        chain.get("acp_session_created") is True,
        chain.get("acp_prompt_completed") is True,
        scope.get("buzz_managed_agent_started") is False,
        scope.get("protocol_agent_started") is False,
        scope.get("persistent_provider_assignment_proven") is False,
        scope.get("provider_credential_lifecycle_proven") is False,
        scope.get("effective_buzz_isolation_proven") is False,
        scope.get("raw_credentials_recorded") is False,
        (
            scope.get("raw_prompt_persisted") is False
            if is_official_child
            else scope.get("raw_event_content_persisted") is False
        ),
        value.get("activation_allowed") is False,
    )
    return all(required_true)


def audit_remote_provider_surface(
    store_base: Path = DEFAULT_STORE,
    *,
    app_dir: Path = DEFAULT_APP_DIR,
    local_bin: Path = DEFAULT_LOCAL_BIN,
    path_value: str | None = None,
    probe_provider_id: str = "kubernetes",
    qemu_receipt: Path = DEFAULT_QEMU_RECEIPT,
    native_smoke_receipt: Path = DEFAULT_NATIVE_SMOKE_RECEIPT,
    capability_receipt: Path = DEFAULT_CAPABILITY_RECEIPT,
    provider_v2_contract_receipt: Path = DEFAULT_PROVIDER_V2_CONTRACT_RECEIPT,
) -> dict[str, Any]:
    store_path = store_base / "agents" / "managed-agents.json"
    try:
        rows = _rows(json.loads(store_path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        rows = []
    protocol_rows = [
        row for row in rows
        if isinstance(row.get("name"), str) and "[" in row.get("name", "")
    ]
    remote_rows = [
        row for row in protocol_rows
        if isinstance(row.get("backend"), Mapping)
        and row["backend"].get("type") != "local"
    ]
    candidates = discover_provider_candidates(app_dir, local_bin, path_value)
    # Discovery is filename-only. Execute only the explicitly selected
    # provider, and only its first-discovered candidate, with no secret
    # payload. Unknown providers remain unexecuted.
    info = {}
    selected = candidates.get(probe_provider_id, [])
    if selected:
        info[probe_provider_id] = _provider_info(Path(selected[0]))
    info_v1_proven = any(
        result.get("ok") is True and result.get("protocol_version") == 1
        for result in info.values()
    )
    info_v2_proven = any(
        result.get("ok") is True and result.get("protocol_version") == 2
        for result in info.values()
    )
    assignments_proven = bool(remote_rows) and all(
        isinstance(row.get("backend"), Mapping)
        and row["backend"].get("type") == "provider"
        and isinstance(row["backend"].get("id"), str)
        and bool(row["backend"].get("id"))
        and isinstance(row.get("backend_agent_id"), str)
        and bool(row.get("backend_agent_id"))
        and _managed_assignment_receipt_proven(store_base, row)
        for row in remote_rows
    )
    qemu = _read_json(qemu_receipt) or {}
    capability = _read_json(capability_receipt) or {}
    provider_v2 = _read_json(provider_v2_contract_receipt) or {}
    persistent_target = qemu.get("persistent_worker_target_present") is True
    native_smoke = _native_acp_relay_chain_proven(native_smoke_receipt)
    worker_integration = (
        capability.get("native_wire_worker_integration_proven") is True
        and native_smoke
    )
    credential_lifecycle = capability.get("managed_buzz_provider_credential_lifecycle_proven") is True
    managed_worker_integration = assignments_proven and bool(remote_rows)
    result = {
        "store_exists": store_path.is_file(),
        "protocol_rows": len(protocol_rows),
        "remote_assignment_rows": len(remote_rows),
        "discovered_provider_ids": sorted(candidates),
        "provider_info_protocol_v1_proven": info_v1_proven,
        "provider_info_protocol_v2_proven": info_v2_proven,
        "provider_v2_info_probe_proven": (
            provider_v2.get("info_probe", {}).get("performed") is True
            and provider_v2.get("info_probe", {}).get("protocol_version") == 2
        ),
        "provider_v2_contract_receipt": str(provider_v2_contract_receipt),
        "remote_assignment_proven": assignments_proven,
        "persistent_worker_target_proven": persistent_target,
        "native_wire_worker_integration_proven": worker_integration,
        "managed_buzz_worker_integration_proven": managed_worker_integration,
        "native_acp_relay_chain_proven": native_smoke,
        "provider_credential_lifecycle_proven": credential_lifecycle,
        "native_remote_provider_admissible": all(
            (
                info_v2_proven,
                assignments_proven,
                persistent_target,
                managed_worker_integration,
                credential_lifecycle,
            )
        ),
        "raw_values_exposed": False,
    }
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail-closed Buzz remote-provider audit")
    parser.add_argument("--store-base", type=Path, default=DEFAULT_STORE)
    parser.add_argument("--app-dir", type=Path, default=DEFAULT_APP_DIR)
    parser.add_argument("--local-bin", type=Path, default=DEFAULT_LOCAL_BIN)
    parser.add_argument("--probe-provider-id", default="kubernetes")
    parser.add_argument("--qemu-receipt", type=Path, default=DEFAULT_QEMU_RECEIPT)
    parser.add_argument(
        "--native-smoke-receipt", type=Path, default=DEFAULT_NATIVE_SMOKE_RECEIPT
    )
    parser.add_argument("--capability-receipt", type=Path, default=DEFAULT_CAPABILITY_RECEIPT)
    args = parser.parse_args(argv)
    result = audit_remote_provider_surface(
        args.store_base,
        app_dir=args.app_dir,
        local_bin=args.local_bin,
        probe_provider_id=args.probe_provider_id,
        qemu_receipt=args.qemu_receipt,
        native_smoke_receipt=args.native_smoke_receipt,
        capability_receipt=args.capability_receipt,
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["native_remote_provider_admissible"] else 78


if __name__ == "__main__":
    raise SystemExit(main())
