"""Unregistered, disabled-by-default Buzz adapter contract for Protocol.

There is no live Buzz hook in this module.  It is a provider-specific seam for
future integration: a verified Buzz transport can pass an
``AuthenticatedIdentity`` and a typed ``BuzzToolRequest`` to the adapter.
Nothing is registered globally, and the default ``enabled=False`` prevents
forwarding even if this file is imported accidentally.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from .protocol_gate import Decision
from .protocol_ingress import (
    INGRESS_SCHEMA,
    AuthenticatedIdentity,
    DownstreamHandler,
    IngressResult,
    ProtocolIngress,
)


@dataclass(frozen=True)
class BuzzToolRequest:
    """Tool request data extracted by a future verified Buzz hook."""

    capability_id: str
    server_id: str
    tool: str
    arguments: Mapping[str, Any]


class BuzzProtocolAdapter:
    """Explicit Protocol adapter; no registration or live Buzz integration."""

    def __init__(self, ingress: ProtocolIngress, *, enabled: bool = False) -> None:
        self.ingress = ingress
        self.enabled = enabled

    def dispatch(
        self,
        identity: AuthenticatedIdentity | None,
        request: BuzzToolRequest,
        downstream: DownstreamHandler,
    ) -> IngressResult:
        """Translate one typed Buzz request and delegate exactly once if enabled."""

        if not self.enabled:
            community = identity.community_id if isinstance(identity, AuthenticatedIdentity) else "protocol"
            return IngressResult(
                Decision(False, "PROTOCOL_ADAPTER_DISABLED", community),
                forwarded=False,
            )

        envelope = {
            "schema": INGRESS_SCHEMA,
            "capability_id": request.capability_id,
            "server_id": request.server_id,
            "tool": request.tool,
            "arguments": request.arguments,
        }
        return self.ingress.dispatch(identity, envelope, downstream)
