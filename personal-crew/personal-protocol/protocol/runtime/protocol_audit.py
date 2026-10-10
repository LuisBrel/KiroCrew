"""Metadata-only decision receipts for the Protocol admission boundary.

Receipts deliberately contain no message text, tool arguments, credential
material, or model output.  They are useful for local negative tests and for a
future provider adapter that can supply an append-only audit sink.  A missing
sink is not treated as proof of auditing; callers that require receipts must
set ``require_audit=True`` on their boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .protocol_gate import Decision


RECEIPT_SCHEMA = "protocol-decision-receipt.v1"


@dataclass(frozen=True)
class DecisionReceipt:
    """A redacted admission decision suitable for a local audit sink."""

    phase: str
    allowed: bool
    code: str
    community: str
    agent_id: str | None = None
    channel_id: str | None = None
    capability_id: str | None = None
    server_id: str | None = None
    tool: str | None = None
    forwarded: bool = False

    @classmethod
    def from_decision(
        cls,
        decision: Decision,
        *,
        phase: str,
        forwarded: bool = False,
    ) -> "DecisionReceipt":
        return cls(
            phase=phase,
            allowed=decision.allowed,
            code=decision.code,
            community=decision.community,
            agent_id=decision.agent_id,
            channel_id=decision.channel_id,
            capability_id=decision.capability_id,
            server_id=decision.server_id,
            tool=decision.tool,
            forwarded=forwarded,
        )

    def as_dict(self) -> dict[str, object]:
        """Return only fixed metadata; never include request payload data."""

        return {
            "schema": RECEIPT_SCHEMA,
            "phase": self.phase,
            "allowed": self.allowed,
            "code": self.code,
            "community": self.community,
            "agent_id": self.agent_id,
            "channel_id": self.channel_id,
            "capability_id": self.capability_id,
            "server_id": self.server_id,
            "tool": self.tool,
            "forwarded": self.forwarded,
        }


AuditSink = Callable[[DecisionReceipt], None]


class InMemoryAuditSink:
    """Small test/in-process sink; it stores receipts, not request content."""

    def __init__(self) -> None:
        self._receipts: list[DecisionReceipt] = []

    def __call__(self, receipt: DecisionReceipt) -> None:
        self._receipts.append(receipt)

    @property
    def receipts(self) -> tuple[DecisionReceipt, ...]:
        return tuple(self._receipts)
