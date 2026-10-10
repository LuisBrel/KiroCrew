from __future__ import annotations

from pathlib import Path

from personal.protocol.runtime.protocol_gate import Decision, ProtocolGate
from personal.protocol.runtime.protocol_audit import InMemoryAuditSink
from personal.protocol.runtime.protocol_ingress import (
    AuthenticatedIdentity,
    ProtocolIngress,
)


ROOT = Path(__file__).resolve().parents[1]


def _audited_ingress(gate: object) -> ProtocolIngress:
    return ProtocolIngress(gate, audit_sink=InMemoryAuditSink())  # type: ignore[arg-type]


def _envelope(**overrides: object) -> dict[str, object]:
    value: dict[str, object] = {
        "schema": "protocol-ingress.v1",
        "capability_id": "text_only",
        "server_id": "none",
        "tool": "none",
        "arguments": {"message": "hello"},
    }
    value.update(overrides)
    return value


def _identity(**overrides: object) -> AuthenticatedIdentity:
    value: dict[str, object] = {
        "source": "buzz-verified-identity",
        "verified": True,
        "community_id": "protocol",
        "agent_id": "PPL-01",
        "channel_id": "command",
    }
    value.update(overrides)
    return AuthenticatedIdentity(**value)  # type: ignore[arg-type]


class _CountingGate:
    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        self.calls = 0

    def admit_tool(self, *args: str) -> Decision:
        self.calls += 1
        return self.decision


def test_malformed_or_unverified_envelopes_never_reach_gate_or_handler() -> None:
    gate = _CountingGate(Decision(True, "TEST_ALLOWED", "protocol"))
    ingress = _audited_ingress(gate)
    calls: list[object] = []

    malformed = _envelope(extra="must be rejected")
    unverified = _envelope()

    for identity, envelope in ((None, malformed), (_identity(source="model-text"), unverified)):
        result = ingress.dispatch(identity, envelope, calls.append)
        assert not result.decision.allowed
        assert not result.forwarded

    assert gate.calls == 0
    assert calls == []


def test_wrong_community_or_display_name_is_denied_before_handler() -> None:
    ingress = _audited_ingress(ProtocolGate(ROOT))
    calls: list[object] = []

    wrong_community = ingress.dispatch(
        _identity(community_id="stardust-agents"),
        _envelope(),
        calls.append,
    )
    display_name = ingress.dispatch(
        _identity(agent_id="Northstar"),
        _envelope(),
        calls.append,
    )

    assert wrong_community.decision.code == "COMMUNITY_NOT_ALLOWED"
    assert display_name.decision.code == "AGENT_UNKNOWN"
    assert calls == []


def test_current_protocol_gate_keeps_tools_disabled_and_never_calls_handler() -> None:
    ingress = _audited_ingress(ProtocolGate(ROOT))
    calls: list[object] = []

    result = ingress.dispatch(
        _identity(agent_id="RES-01", channel_id="research"),
        _envelope(
            capability_id="research",
            server_id="none",
            tool="none",
        ),
        calls.append,
    )

    assert result.decision.code == "PROTOCOL_TOOLS_DISABLED"
    assert not result.forwarded
    assert calls == []


def test_admitted_request_is_forwarded_once_with_immutable_arguments() -> None:
    gate = _CountingGate(Decision(True, "TEST_ALLOWED", "protocol"))
    ingress = _audited_ingress(gate)
    calls: list[object] = []

    result = ingress.dispatch(_identity(), _envelope(), calls.append)

    assert result.decision.allowed
    assert result.forwarded
    assert gate.calls == 1
    assert len(calls) == 1
    assert calls[0].arguments["message"] == "hello"  # type: ignore[union-attr]


def test_downstream_error_is_one_attempt_with_no_retry_or_fallback() -> None:
    gate = _CountingGate(Decision(True, "TEST_ALLOWED", "protocol"))
    ingress = _audited_ingress(gate)
    calls = 0

    def fail_once(_request: object) -> None:
        nonlocal calls
        calls += 1
        raise RuntimeError("expected test failure")

    result = ingress.dispatch(_identity(), _envelope(), fail_once)

    assert result.decision.code == "DOWNSTREAM_ERROR"
    assert result.forwarded
    assert result.error == "RuntimeError"
    assert calls == 1


def test_denials_emit_metadata_only_audit_receipts() -> None:
    gate = _CountingGate(Decision(False, "TEST_DENIED", "protocol"))
    audit = InMemoryAuditSink()
    ingress = ProtocolIngress(gate, audit_sink=audit, require_audit=True)

    malformed = ingress.dispatch(_identity(), _envelope(secret="must-not-appear"), lambda _request: None)
    denied = ingress.dispatch(_identity(), _envelope(), lambda _request: None)

    assert malformed.decision.code == "ENVELOPE_FIELDS_INVALID"
    assert denied.decision.code == "TEST_DENIED"
    assert [receipt.code for receipt in audit.receipts] == [
        "ENVELOPE_FIELDS_INVALID",
        "TEST_DENIED",
    ]
    for receipt in audit.receipts:
        payload = receipt.as_dict()
        assert "secret" not in payload
        assert "arguments" not in payload
        assert "message" not in payload


def test_required_audit_sink_is_fail_closed_before_downstream() -> None:
    ingress = ProtocolIngress(
        _CountingGate(Decision(True, "TEST_ALLOWED", "protocol")),
        require_audit=True,
    )
    calls: list[object] = []

    result = ingress.dispatch(_identity(), _envelope(), calls.append)

    assert result.decision.code == "AUDIT_RECEIPT_FAILED"
    assert not result.forwarded
    assert calls == []
