from __future__ import annotations

from pathlib import Path

from personal.protocol.runtime.buzz_adapter import BuzzProtocolAdapter, BuzzToolRequest
from personal.protocol.runtime.protocol_gate import Decision, ProtocolGate
from personal.protocol.runtime.protocol_audit import InMemoryAuditSink
from personal.protocol.runtime.protocol_ingress import AuthenticatedIdentity, ProtocolIngress


ROOT = Path(__file__).resolve().parents[1]


def _audited_ingress(gate: object) -> ProtocolIngress:
    return ProtocolIngress(gate, audit_sink=InMemoryAuditSink())  # type: ignore[arg-type]


def _identity() -> AuthenticatedIdentity:
    return AuthenticatedIdentity(
        source="buzz-verified-identity",
        verified=True,
        community_id="protocol",
        agent_id="PPL-01",
        channel_id="command",
    )


def _request() -> BuzzToolRequest:
    return BuzzToolRequest(
        capability_id="text_only",
        server_id="none",
        tool="none",
        arguments={"message": "hello"},
    )


class _AllowGate:
    def admit_tool(self, *args: str) -> Decision:
        return Decision(True, "TEST_ALLOWED", "protocol")


def test_adapter_is_disabled_by_default_and_never_forwards() -> None:
    adapter = BuzzProtocolAdapter(_audited_ingress(_AllowGate()))
    calls: list[object] = []

    result = adapter.dispatch(_identity(), _request(), calls.append)

    assert result.decision.code == "PROTOCOL_ADAPTER_DISABLED"
    assert not result.forwarded
    assert calls == []


def test_enabled_adapter_still_obeys_real_protocol_tools_disabled_gate() -> None:
    adapter = BuzzProtocolAdapter(_audited_ingress(ProtocolGate(ROOT)), enabled=True)
    calls: list[object] = []

    result = adapter.dispatch(_identity(), _request(), calls.append)

    assert result.decision.code == "PROTOCOL_TOOLS_DISABLED"
    assert not result.forwarded
    assert calls == []


def test_enabled_adapter_forwards_only_after_ingress_admission() -> None:
    adapter = BuzzProtocolAdapter(_audited_ingress(_AllowGate()), enabled=True)
    calls: list[object] = []

    result = adapter.dispatch(_identity(), _request(), calls.append)

    assert result.decision.allowed
    assert result.forwarded
    assert len(calls) == 1
