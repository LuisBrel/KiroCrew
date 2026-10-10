"""Strict, offline Buzz-event adapter for the Protocol supervisor.

This module does not open a relay, read credentials, spawn a process, or send
messages. A future Buzz connector must supply a provider-verified event to an
injected verifier. The verifier must return a ``VerifiedBuzzEvent`` marked by
the transport boundary; raw claims such as ``signature_verified`` are never
accepted as proof. The adapter adds freshness and replay checks, then
delegates to the standalone Protocol supervisor. It is disabled by default
because the current Buzz app does not expose a verified per-agent transport
hook.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Callable

from .protocol_audit import AuditSink, DecisionReceipt
from .protocol_gate import Decision
from .protocol_supervisor import (
    MessageResult,
    ProtocolSupervisor,
    UntrustedMessage,
    VerifiedBuzzEvent,
    _is_marked_verified,
)


@dataclass(frozen=True)
class BuzzTextEvent:
    """Raw connector event; its verification fields are untrusted claims."""

    event_id: str
    relay_url: str
    community_id: str
    agent_id: str
    agent_pubkey: str
    channel_uuid: str
    content: str
    sender_pubkey: str
    sender_role: str
    signature_verified: bool
    owner_attested: bool
    issued_at: int
    received_at: int
    nonce: str
    config_digest: str
    # Native Buzz/Nostr fields. They are required by the real verifier, but
    # optional here so the transport seam can still test disabled behavior
    # without constructing a signed event.
    nostr_id: str = ""
    nostr_pubkey: str = ""
    nostr_created_at: int = 0
    nostr_kind: int = 0
    nostr_tags: tuple[tuple[str, ...], ...] = ()
    nostr_sig: str = ""


TextHandler = Callable[[UntrustedMessage], object]
EventVerifier = Callable[[BuzzTextEvent], VerifiedBuzzEvent | None]


class ProtocolBuzzTransport:
    """Freshness/replay gate in front of the disabled Protocol supervisor."""

    def __init__(
        self,
        supervisor: ProtocolSupervisor,
        *,
        enabled: bool = False,
        max_age_seconds: int = 300,
        future_skew_seconds: int = 30,
        clock: Callable[[], float] = time.time,
        event_verifier: EventVerifier | None = None,
        replay_cache_size: int = 4096,
        audit_sink: AuditSink | None = None,
        require_audit: bool = True,
    ) -> None:
        if max_age_seconds <= 0 or future_skew_seconds < 0:
            raise ValueError("invalid event time bounds")
        if replay_cache_size <= 0:
            raise ValueError("replay_cache_size must be positive")
        self.supervisor = supervisor
        self.enabled = enabled
        self.max_age_seconds = max_age_seconds
        self.future_skew_seconds = future_skew_seconds
        self.clock = clock
        self.event_verifier = event_verifier
        self._seen_event_ids: set[str] = set()
        self._replay_order: deque[str] = deque()
        self.replay_cache_size = replay_cache_size
        self.audit_sink = audit_sink
        self.require_audit = require_audit

    def ingest(self, event: BuzzTextEvent, handler: TextHandler) -> MessageResult:
        """Validate one connector-provided event and route it exactly once."""

        if not self.enabled:
            return self._record(MessageResult(self._decision("BUZZ_TRANSPORT_DISABLED"), routed=False))
        if not isinstance(event, BuzzTextEvent):
            return self._record(MessageResult(self._decision("EVENT_INVALID"), routed=False))
        if not event.event_id:
            return self._record(MessageResult(self._decision("EVENT_ID_REQUIRED"), routed=False))
        if self.event_verifier is None:
            return self._record(MessageResult(self._decision("EVENT_VERIFIER_UNAVAILABLE"), routed=False))

        try:
            verified = self.event_verifier(event)
        except Exception:
            return self._record(MessageResult(self._decision("EVENT_VERIFIER_ERROR"), routed=False))

        if verified is None:
            return self._record(MessageResult(self._decision("EVENT_SIGNATURE_UNVERIFIED"), routed=False))
        if not _is_marked_verified(verified):
            return self._record(MessageResult(self._decision("EVENT_VERIFIER_INVALID"), routed=False))
        if verified.event_id != event.event_id:
            return self._record(MessageResult(self._decision("EVENT_ID_MISMATCH"), routed=False))
        if verified.event_id in self._seen_event_ids:
            return self._record(MessageResult(self._decision("EVENT_REPLAY"), routed=False))

        now = int(self.clock())
        if verified.issued_at < now - self.max_age_seconds:
            return self._record(MessageResult(self._decision("EVENT_STALE"), routed=False))
        if verified.issued_at > now + self.future_skew_seconds:
            return self._record(MessageResult(self._decision("EVENT_FROM_FUTURE"), routed=False))

        admission = Decision(
            True,
            "EVENT_VERIFIED_FOR_DELIVERY",
            "protocol",
            verified.agent_id,
            verified.channel_uuid,
        )
        audit_failure = self._audit(admission)
        if audit_failure is not None:
            return audit_failure
        self._remember_event(verified.event_id)
        return self.supervisor.receive_verified_event(verified, handler)

    def _remember_event(self, event_id: str) -> None:
        self._seen_event_ids.add(event_id)
        self._replay_order.append(event_id)
        while len(self._replay_order) > self.replay_cache_size:
            expired = self._replay_order.popleft()
            self._seen_event_ids.discard(expired)

    def _decision(self, code: str) -> Decision:
        return Decision(False, code, "protocol")

    def _audit(self, decision: Decision) -> MessageResult | None:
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
                    phase="buzz_transport",
                    forwarded=False,
                )
            )
        except Exception as exc:
            return MessageResult(_audit_failure(decision), routed=False, error=type(exc).__name__)
        return None

    def _record(self, result: MessageResult) -> MessageResult:
        if result.decision.allowed:
            return result
        failure = self._audit(result.decision)
        return failure if failure is not None else result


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
