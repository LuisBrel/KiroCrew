"""Protocol-only ingress contract for a future Buzz adapter.

This module is intentionally opt-in and disconnected from Buzz, any harness,
and every MCP server.  A real Buzz integration must construct the envelope
from a verified transport identity; model text, display names, and ordinary
message fields are never accepted as identity proof.

The adapter is deny-first:

* malformed envelopes or missing/unverified transport identity never reach the
  gate or downstream code;
* the Protocol gate must admit the exact community, agent, channel,
  capability, server, and tool;
* a denied request never calls the downstream handler;
* an admitted request is forwarded once, with no retry or fallback.

The current Protocol manifest disables all tools, so the real gate will deny
every tool request until a separately reviewed activation changes that state.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Mapping, Protocol

from .protocol_gate import Decision, ProtocolGate
from .protocol_audit import AuditSink, DecisionReceipt


INGRESS_SCHEMA = "protocol-ingress.v1"
_IDENTITY_SOURCE = "buzz-verified-identity"
_ENVELOPE_KEYS = frozenset(
    {"schema", "capability_id", "server_id", "tool", "arguments"}
)


class ProtocolIngressGate(Protocol):
    """Small gate surface used by the adapter and its fake-handler tests."""

    def admit_tool(
        self,
        community: str,
        agent_id: str,
        channel_id: str,
        capability_id: str,
        server_id: str,
        tool: str,
    ) -> Decision: ...


@dataclass(frozen=True)
class AuthenticatedIdentity:
    """Identity context supplied separately by a verified Buzz transport.

    A real integration must construct this object from Buzz-authenticated
    metadata, never from model output or ordinary message content.  This local
    contract cannot prove Buzz's authentication implementation; that remains
    an explicit prerequisite before connecting a live hook.
    """

    source: str
    verified: bool
    community_id: str
    agent_id: str
    channel_id: str


@dataclass(frozen=True)
class AuthorizedToolCall:
    """Typed request passed to downstream code after admission."""

    community_id: str
    agent_id: str
    channel_id: str
    capability_id: str
    server_id: str
    tool: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class IngressResult:
    """Observable result; ``forwarded`` proves whether the handler ran."""

    decision: Decision
    forwarded: bool
    result: Any = None
    error: str | None = None


DownstreamHandler = Callable[[AuthorizedToolCall], Any]


class ProtocolIngress:
    """Parse and admit one exact Protocol tool envelope.

    ``ProtocolGate`` is the production dependency.  A narrow gate protocol is
    accepted so tests can prove forwarding behavior with a fake decision; no
    global registry is changed and this class is not auto-registered anywhere.
    """

    def __init__(
        self,
        gate: ProtocolIngressGate | ProtocolGate,
        *,
        audit_sink: AuditSink | None = None,
        require_audit: bool = True,
    ) -> None:
        self.gate = gate
        self.audit_sink = audit_sink
        self.require_audit = require_audit

    def dispatch(
        self,
        identity: AuthenticatedIdentity | None,
        envelope: Mapping[str, Any],
        downstream: DownstreamHandler,
    ) -> IngressResult:
        """Admit and optionally forward one request, without retry/fallback."""

        identity_rejection = _validate_identity(identity)
        if identity_rejection is not None:
            return self._recorded_result(
                IngressResult(identity_rejection, forwarded=False)
            )

        assert identity is not None
        parsed, rejection = _parse_envelope(identity, envelope)
        if rejection is not None:
            return self._recorded_result(IngressResult(rejection, forwarded=False))

        assert parsed is not None
        try:
            decision = self.gate.admit_tool(
                parsed.community_id,
                parsed.agent_id,
                parsed.channel_id,
                parsed.capability_id,
                parsed.server_id,
                parsed.tool,
            )
        except Exception as exc:  # fail closed if the gate itself is unavailable
            decision = Decision(
                False,
                "PROTOCOL_GATE_ERROR",
                parsed.community_id,
                parsed.agent_id,
                parsed.channel_id,
                parsed.capability_id,
                parsed.server_id,
                parsed.tool,
            )
            return self._recorded_result(
                IngressResult(decision, forwarded=False, error=type(exc).__name__)
            )

        if not decision.allowed:
            return self._recorded_result(IngressResult(decision, forwarded=False))

        admission = self._audit(decision, forwarded=False)
        if admission is not None:
            return admission

        try:
            result = downstream(parsed)
        except Exception as exc:  # one attempt only; callers can inspect the error
            outcome = IngressResult(
                Decision(
                    False,
                    "DOWNSTREAM_ERROR",
                    parsed.community_id,
                    parsed.agent_id,
                    parsed.channel_id,
                    parsed.capability_id,
                    parsed.server_id,
                    parsed.tool,
                ),
                forwarded=True,
                error=type(exc).__name__,
            )
            self._recorded_result(outcome)
            return outcome
        return IngressResult(decision, forwarded=True, result=result)

    def _audit(
        self,
        decision: Decision,
        *,
        forwarded: bool,
    ) -> IngressResult | None:
        """Record an admission before forwarding; fail closed if required."""

        if self.audit_sink is None:
            if self.require_audit:
                return IngressResult(
                    _audit_failure(decision),
                    forwarded=False,
                    error="audit_sink_missing",
                )
            return None
        try:
            self.audit_sink(
                DecisionReceipt.from_decision(
                    decision,
                    phase="tool_ingress",
                    forwarded=forwarded,
                )
            )
        except Exception as exc:
            return IngressResult(
                _audit_failure(decision),
                forwarded=False,
                error=type(exc).__name__,
            )
        return None

    def _recorded_result(self, result: IngressResult) -> IngressResult:
        """Record a denial/error without ever including request arguments."""

        failure = self._audit(result.decision, forwarded=result.forwarded)
        if failure is not None:
            return failure
        return result


def _parse_envelope(
    identity: AuthenticatedIdentity,
    envelope: Mapping[str, Any],
) -> tuple[AuthorizedToolCall | None, Decision | None]:
    """Parse a strict tool payload and combine it with trusted identity."""

    if not isinstance(envelope, Mapping):
        return None, _invalid_decision("ENVELOPE_INVALID")
    if set(envelope) != _ENVELOPE_KEYS:
        return None, _invalid_decision("ENVELOPE_FIELDS_INVALID")

    string_fields = (
        "schema",
        "capability_id",
        "server_id",
        "tool",
    )
    if any(not isinstance(envelope[key], str) or not envelope[key] for key in string_fields):
        return None, _invalid_decision("ENVELOPE_TYPES_INVALID")
    if envelope["schema"] != INGRESS_SCHEMA:
        return None, _invalid_decision("SCHEMA_UNSUPPORTED")
    arguments = envelope["arguments"]
    if not isinstance(arguments, Mapping):
        return None, _invalid_decision("ARGUMENTS_INVALID")

    return (
        AuthorizedToolCall(
            community_id=identity.community_id,
            agent_id=identity.agent_id,
            channel_id=identity.channel_id,
            capability_id=envelope["capability_id"],
            server_id=envelope["server_id"],
            tool=envelope["tool"],
            arguments=MappingProxyType(dict(arguments)),
        ),
        None,
    )


def _invalid_decision(code: str) -> Decision:
    return Decision(False, code, "protocol")


def _audit_failure(decision: Decision) -> Decision:
    return Decision(
        False,
        "AUDIT_RECEIPT_FAILED",
        decision.community,
        decision.agent_id,
        decision.channel_id,
        decision.capability_id,
        decision.server_id,
        decision.tool,
    )


def _validate_identity(identity: AuthenticatedIdentity | None) -> Decision | None:
    if not isinstance(identity, AuthenticatedIdentity):
        return _invalid_decision("IDENTITY_CONTEXT_REQUIRED")
    if identity.source != _IDENTITY_SOURCE or identity.verified is not True:
        return _invalid_decision("IDENTITY_NOT_VERIFIED")
    if any(
        not isinstance(value, str) or not value
        for value in (identity.community_id, identity.agent_id, identity.channel_id)
    ):
        return _invalid_decision("IDENTITY_INVALID")
    return None
