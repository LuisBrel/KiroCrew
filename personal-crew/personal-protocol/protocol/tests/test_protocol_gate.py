from __future__ import annotations

from pathlib import Path

from personal.protocol.runtime.protocol_gate import ProtocolGate


ROOT = Path(__file__).resolve().parents[1]


def test_protocol_channel_scope_allows_only_declared_protocol_membership() -> None:
    gate = ProtocolGate(ROOT)

    allowed = gate.check_channel("protocol", "PPL-01", "command", "post")
    assert allowed.allowed
    assert allowed.code == "CHANNEL_ALLOWED"

    wrong_community = gate.check_channel("stardust-agents", "PPL-01", "command", "post")
    assert not wrong_community.allowed
    assert wrong_community.code == "COMMUNITY_NOT_ALLOWED"


def test_unknown_identity_channel_and_display_name_are_denied() -> None:
    gate = ProtocolGate(ROOT)

    assert gate.check_channel("protocol", "Northstar", "command", "post").code == "AGENT_UNKNOWN"
    assert gate.check_channel("protocol", "PPL-01", "not-a-channel", "post").code == "CHANNEL_UNKNOWN"
    assert gate.check_channel("protocol", "PPL-01", "research", "post").code == "CHANNEL_NOT_ALLOWED_FOR_AGENT"


def test_cross_channel_and_mutating_operations_are_denied() -> None:
    gate = ProtocolGate(ROOT)

    for operation in ("cross_channel_read", "agent_to_agent", "create_channel", "delete_channel"):
        decision = gate.check_channel("protocol", "PPL-01", "command", operation)
        assert not decision.allowed
        assert decision.code == "OPERATION_NOT_ALLOWED"


def test_all_protocol_tools_are_disabled_before_candidate_lookup() -> None:
    gate = ProtocolGate(ROOT)

    decision = gate.admit_tool(
        "protocol",
        "RES-01",
        "research",
        "research",
        "none",
        "none",
    )
    assert not decision.allowed
    assert decision.code == "PROTOCOL_TOOLS_DISABLED"


def test_unknown_or_disabled_tool_cannot_broaden_authority() -> None:
    gate = ProtocolGate(ROOT)

    unknown = gate.admit_tool("protocol", "PPL-01", "command", "made_up", "evil", "run")
    assert not unknown.allowed
    assert unknown.code == "PROTOCOL_TOOLS_DISABLED"

    for profile in gate.profiles.values():
        assert profile.get("minimum_required", {}).get("exact_mcp_tools", []) == []
        assert all(candidate.get("state") == "disabled" for candidate in profile.get("future_candidates", []))


def test_reviewed_side_effect_candidate_stays_denied_by_explicit_latch() -> None:
    gate = ProtocolGate(ROOT)
    gate.manifest["activation"]["tools_enabled"] = True
    candidate = gate.profiles["MEM-01"]["future_candidates"][1]
    candidate["state"] = "enabled"

    decision = gate.admit_tool(
        "protocol",
        "MEM-01",
        "memory",
        "memory_write",
        "memory-tracker",
        "memory_record_learning",
    )

    assert decision.code == "SIDE_EFFECTS_DISABLED"
    assert not decision.allowed
