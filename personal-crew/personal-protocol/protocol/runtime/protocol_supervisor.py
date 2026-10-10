"""Disabled-by-default Protocol supervisor seam.

The supervisor accepts only a ``VerifiedBuzzEvent`` created by the transport
adapter after an injected provider verifier succeeds. It does not trust
caller-supplied ``verified`` booleans, message text, display names, tool
arguments, or model output.

This module is intentionally not connected to Buzz, a harness, an MCP server,
the network, or a worker process. It starts with zero tools.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Mapping

import yaml

from .protocol_gate import Decision, ProtocolGate
from .protocol_audit import AuditSink, DecisionReceipt
from .protocol_ingress import (
    AuthenticatedIdentity,
    DownstreamHandler,
    IngressResult,
    ProtocolIngress,
)
from .protocol_observation import (
    QuarantinedToolObservation,
    quarantine_tool_observation,
)


SUPERVISOR_SOURCE = "buzz-verified-identity"
_VERIFICATION_TOKEN = object()


@dataclass(frozen=True)
class VerifiedBuzzEvent:
    """Provider-verified event produced only by the transport adapter.

    ``_verification_token`` is private and is populated only by
    ``_mark_verified``. The real Buzz verifier must validate the signature,
    sender, owner attestation, relay, target agent, and configuration digest
    before creating this object.
    """

    event_id: str
    relay_url: str
    community_id: str
    agent_id: str
    agent_pubkey: str
    channel_uuid: str
    content: str
    sender_pubkey: str
    sender_role: str
    issued_at: int
    received_at: int
    nonce: str
    config_digest: str
    _verification_token: object = field(
        default=None, repr=False, compare=False, kw_only=True
    )


def _mark_verified(event: VerifiedBuzzEvent) -> VerifiedBuzzEvent:
    """Internal transport-only marker; never derive it from payload claims."""

    return VerifiedBuzzEvent(
        event_id=event.event_id,
        relay_url=event.relay_url,
        community_id=event.community_id,
        agent_id=event.agent_id,
        agent_pubkey=event.agent_pubkey,
        channel_uuid=event.channel_uuid,
        content=event.content,
        sender_pubkey=event.sender_pubkey,
        sender_role=event.sender_role,
        issued_at=event.issued_at,
        received_at=event.received_at,
        nonce=event.nonce,
        config_digest=event.config_digest,
        _verification_token=_VERIFICATION_TOKEN,
    )


def _is_marked_verified(event: object) -> bool:
    """Return whether the transport-only verification marker is present."""

    return isinstance(event, VerifiedBuzzEvent) and event._verification_token is _VERIFICATION_TOKEN


@dataclass(frozen=True)
class UntrustedMessage:
    """Incoming text kept as data; it cannot grant authority."""

    text: str
    community_id: str
    agent_id: str
    channel_id: str
    event_id: str


@dataclass(frozen=True)
class MessageResult:
    decision: Decision
    routed: bool
    result: Any = None
    error: str | None = None


TextHandler = Callable[[UntrustedMessage], Any]


class ProtocolSupervisor:
    """Outer Protocol admission boundary, disabled until explicitly wired."""

    def __init__(
        self,
        root: Path,
        *,
        enabled: bool = False,
        max_message_bytes: int = 64 * 1024,
        audit_sink: AuditSink | None = None,
        require_audit: bool = True,
    ) -> None:
        if max_message_bytes <= 0:
            raise ValueError("max_message_bytes must be positive")
        self.root = Path(root).resolve()
        self.enabled = enabled
        self.max_message_bytes = max_message_bytes
        self.audit_sink = audit_sink
        self.require_audit = require_audit
        self.gate = ProtocolGate(self.root)
        self.ingress = ProtocolIngress(
            self.gate,
            audit_sink=audit_sink,
            require_audit=require_audit,
        )

        scope = _load_scope(self.root / "runtime" / "buzz_scope.yaml")
        self.relay_url = _required_string(scope, "relay_url")
        self.community = _required_string(scope, "community_stable_name")
        self.agent_pubkeys = _required_mapping(scope, "agent_pubkeys")
        raw_channels = _required_mapping(scope, "channels")
        self.channel_by_uuid = MappingProxyType(
            {str(uuid): str(name) for name, uuid in raw_channels.items()}
        )

    def list_tools(self, event: VerifiedBuzzEvent | None = None) -> tuple[str, ...]:
        """Return the effective tool list; Protocol starts with no tools."""

        del event
        return ()

    def quarantine_tool_observation(
        self,
        event: VerifiedBuzzEvent | None,
        observation: Mapping[str, Any],
    ) -> tuple[Decision, QuarantinedToolObservation | None]:
        """Keep a worker result as immutable data; never pass it to planning."""

        authenticated, rejection = self._authenticate(event)
        if rejection is not None:
            return self._record_observation_decision(rejection), None
        assert authenticated is not None
        if not self.enabled:
            return self._record_observation_decision(
                Decision(False, "PROTOCOL_SUPERVISOR_DISABLED", self.community)
            ), None
        channel_decision = self.gate.check_channel(
            self.community,
            authenticated.agent_id,
            authenticated.channel_id,
            "read",
        )
        if not channel_decision.allowed:
            return self._record_observation_decision(channel_decision), None
        try:
            quarantined = quarantine_tool_observation(observation)
        except (TypeError, ValueError):
            return self._record_observation_decision(
                Decision(False, "TOOL_OBSERVATION_INVALID", self.community)
            ), None
        decision = Decision(
            True,
            "TOOL_OBSERVATION_QUARANTINED",
            self.community,
            authenticated.agent_id,
            authenticated.channel_id,
            server_id=quarantined.server_id,
            tool=quarantined.tool,
        )
        recorded = self._record_observation_decision(decision)
        if not recorded.allowed:
            return recorded, None
        return recorded, quarantined

    def receive_verified_event(
        self,
        event: VerifiedBuzzEvent | None,
        handler: TextHandler,
    ) -> MessageResult:
        """Route one verified-channel message as untrusted text data."""

        authenticated, rejection = self._authenticate(event)
        if rejection is not None:
            return self._record_message_result(MessageResult(rejection, routed=False))
        assert authenticated is not None
        assert isinstance(event, VerifiedBuzzEvent)

        if not self.enabled:
            return self._record_message_result(MessageResult(
                Decision(False, "PROTOCOL_SUPERVISOR_DISABLED", self.community),
                routed=False,
            ))
        if not event.content or len(event.content.encode("utf-8")) > self.max_message_bytes:
            return self._record_message_result(MessageResult(
                Decision(False, "MESSAGE_INVALID", self.community),
                routed=False,
            ))
        if event.sender_role != "owner":
            return self._record_message_result(MessageResult(
                Decision(False, "SENDER_NOT_OWNER", self.community),
                routed=False,
            ))

        channel_decision = self.gate.check_channel(
            self.community,
            authenticated.agent_id,
            authenticated.channel_id,
            "read",
        )
        if not channel_decision.allowed:
            return self._record_message_result(MessageResult(channel_decision, routed=False))

        message = UntrustedMessage(
            text=event.content,
            community_id=self.community,
            agent_id=authenticated.agent_id,
            channel_id=authenticated.channel_id,
            event_id=event.event_id,
        )
        admission = Decision(
            True,
            "PROTOCOL_MESSAGE_ADMITTED",
            self.community,
            authenticated.agent_id,
            authenticated.channel_id,
        )
        audit_failure = self._audit_message_decision(admission)
        if audit_failure is not None:
            return audit_failure
        try:
            return MessageResult(
                admission,
                routed=True,
                result=handler(message),
            )
        except Exception as exc:
            return MessageResult(
                Decision(
                    False,
                    "MESSAGE_HANDLER_ERROR",
                    self.community,
                    authenticated.agent_id,
                    authenticated.channel_id,
                ),
                routed=True,
                error=type(exc).__name__,
            )

    def _audit_message_decision(self, decision: Decision) -> MessageResult | None:
        """Record admission before a handler can run; fail closed if required."""

        if not self.enabled:
            return None
        if self.audit_sink is None:
            if self.require_audit:
                return MessageResult(_audit_failure(decision), routed=False, error="audit_sink_missing")
            return None
        try:
            self.audit_sink(
                DecisionReceipt.from_decision(
                    decision,
                    phase="supervisor",
                    forwarded=False,
                )
            )
        except Exception as exc:
            return MessageResult(_audit_failure(decision), routed=False, error=type(exc).__name__)
        return None

    def _record_message_result(self, result: MessageResult) -> MessageResult:
        """Record denials without ever adding message text or handler output."""

        if result.decision.allowed:
            return result
        failure = self._audit_message_decision(result.decision)
        return failure if failure is not None else result

    def _record_observation_decision(self, decision: Decision) -> Decision:
        failure = self._audit_message_decision(decision)
        return failure.decision if failure is not None else decision

    def dispatch_tool(
        self,
        event: VerifiedBuzzEvent | None,
        envelope: Mapping[str, Any],
        downstream: DownstreamHandler,
    ) -> IngressResult:
        """Keep the future tool path behind verified event and Protocol ingress."""

        authenticated, rejection = self._authenticate(event)
        if rejection is not None:
            failure = self._audit_message_decision(rejection)
            return IngressResult(
                failure.decision if failure is not None else rejection,
                forwarded=False,
                error=failure.error if failure is not None else None,
            )
        assert authenticated is not None
        if not self.enabled:
            decision = Decision(False, "PROTOCOL_SUPERVISOR_DISABLED", self.community)
            failure = self._audit_message_decision(decision)
            return IngressResult(
                failure.decision if failure is not None else decision,
                forwarded=False,
                error=failure.error if failure is not None else None,
            )
        return self.ingress.dispatch(authenticated, envelope, downstream)

    def _authenticate(
        self,
        event: VerifiedBuzzEvent | None,
    ) -> tuple[AuthenticatedIdentity | None, Decision | None]:
        if not isinstance(event, VerifiedBuzzEvent):
            return None, _deny("VERIFIED_EVENT_REQUIRED", self.community)
        if event._verification_token is not _VERIFICATION_TOKEN:
            return None, _deny("VERIFIED_EVENT_REQUIRED", self.community)
        if event.relay_url != self.relay_url:
            return None, _deny("RELAY_NOT_ALLOWED", self.community)
        if event.community_id != self.community:
            return None, _deny("COMMUNITY_NOT_ALLOWED", event.community_id)
        if not event.event_id:
            return None, _deny("EVENT_ID_REQUIRED", self.community)
        if not event.nonce:
            return None, _deny("NONCE_REQUIRED", self.community)
        if not event.config_digest:
            return None, _deny("CONFIG_DIGEST_REQUIRED", self.community)
        if event.sender_role not in {"owner", "agent"}:
            return None, _deny("SENDER_ROLE_INVALID", self.community)

        expected_pubkey = self.agent_pubkeys.get(event.agent_id)
        if not isinstance(expected_pubkey, str) or event.agent_pubkey != expected_pubkey:
            return None, _deny("AGENT_IDENTITY_MISMATCH", self.community)

        channel_id = self.channel_by_uuid.get(event.channel_uuid)
        if channel_id is None:
            return None, _deny("CHANNEL_UUID_NOT_ALLOWED", self.community)

        return (
            AuthenticatedIdentity(
                source=SUPERVISOR_SOURCE,
                verified=True,
                community_id=self.community,
                agent_id=event.agent_id,
                channel_id=channel_id,
            ),
            None,
        )


def _load_scope(path: Path) -> Mapping[str, Any]:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"cannot load Buzz scope: {path}: {exc}") from exc
    if not isinstance(document, Mapping):
        raise ValueError("Buzz scope must be a mapping")
    return document


def _required_string(document: Mapping[str, Any], key: str) -> str:
    value = document.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Buzz scope requires non-empty {key}")
    return value


def _required_mapping(document: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = document.get(key)
    if not isinstance(value, Mapping) or not value:
        raise ValueError(f"Buzz scope requires non-empty {key}")
    return value


def _deny(code: str, community: str) -> Decision:
    return Decision(False, code, community)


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
