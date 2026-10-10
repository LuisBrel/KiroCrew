"""Pure, offline relay-frame admission for the Protocol community.

This is the smallest safe boundary between a future Nostr relay connector and
the Protocol supervisor.  It deliberately does not open sockets, read keys,
perform NIP-42 authentication, start a worker, or register itself with Buzz.
Those responsibilities belong to a separately reviewed adapter.

The gateway accepts only the exact relay ``EVENT`` frame for one configured
subscription.  It verifies the native Nostr event with the existing bound
BIP-340/NIP-OA verifier, applies freshness and replay checks, and emits only
the verifier-marked ``VerifiedBuzzEvent``.  Relay control frames are observed
but never forwarded as agent text.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from .protocol_buzz_transport import BuzzTextEvent
from .protocol_buzz_verifier import make_buzz_event_verifier, parse_nostr_event
from .protocol_supervisor import VerifiedBuzzEvent


_SUBSCRIPTION_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_ALLOWED_FRAME_TYPES = frozenset({"EVENT", "EOSE", "NOTICE"})
# Buzz community channel messages are NIP-29 group-chat events.
PROTOCOL_MESSAGE_KIND = 9


@dataclass(frozen=True)
class RelayGatewayConfig:
    """Exact identity and policy binding for one Protocol agent/channel."""

    relay_url: str
    community_id: str
    agent_id: str
    agent_pubkey: str
    owner_pubkey: str
    channel_uuid: str
    config_digest: str
    subscription_id: str
    allowed_kinds: frozenset[int] = frozenset({PROTOCOL_MESSAGE_KIND})
    max_age_seconds: int = 300
    future_skew_seconds: int = 30
    replay_cache_size: int = 4096
    max_frame_bytes: int = 65_536
    max_content_bytes: int = 8_192


@dataclass(frozen=True)
class RelayGatewayResult:
    """One observable, non-secret result from frame admission."""

    code: str
    accepted: bool = False
    forwarded: bool = False
    verified_event: VerifiedBuzzEvent | None = None
    notice: str | None = None


VerifiedEventHandler = Callable[[VerifiedBuzzEvent], Any]


class ProtocolVerifiedRelayGateway:
    """Validate relay frames without creating a network or process boundary."""

    def __init__(
        self,
        config: RelayGatewayConfig,
        *,
        enabled: bool = False,
        clock: Callable[[], float] = time.time,
    ) -> None:
        _validate_config(config)
        self.config = config
        self.enabled = enabled
        self.clock = clock
        # Keep IDs for the whole freshness window.  If the bounded cache is
        # full, fail closed instead of evicting a still-valid ID and allowing
        # a replay before the event can naturally expire.
        self._seen_event_ids: dict[str, int] = {}
        self._verifier = make_buzz_event_verifier(
            relay_url=config.relay_url,
            community_id=config.community_id,
            agent_id=config.agent_id,
            agent_pubkey=config.agent_pubkey,
            owner_pubkey=config.owner_pubkey,
            expected_config_digest=config.config_digest,
        )

    def subscription_request(self) -> list[Any]:
        """Return the narrow upstream filter; this does not send it."""

        return [
            "REQ",
            self.config.subscription_id,
            {
                "authors": [self.config.owner_pubkey],
                "#h": [self.config.channel_uuid],
                "kinds": sorted(self.config.allowed_kinds),
            },
        ]

    def close_subscription(self) -> list[str]:
        """Return the upstream close frame; this does not send it."""

        return ["CLOSE", self.config.subscription_id]

    def process_json(
        self,
        frame: str | bytes,
        handler: VerifiedEventHandler | None = None,
    ) -> RelayGatewayResult:
        """Decode one relay frame and pass it to :meth:`process_frame`."""

        if not isinstance(frame, (str, bytes)):
            return RelayGatewayResult("FRAME_INVALID")
        raw = frame.encode("utf-8") if isinstance(frame, str) else frame
        if len(raw) > self.config.max_frame_bytes:
            return RelayGatewayResult("FRAME_TOO_LARGE")
        try:
            decoded = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return RelayGatewayResult("FRAME_INVALID")
        return self.process_frame(decoded, handler=handler)

    def process_frame(
        self,
        frame: object,
        *,
        handler: VerifiedEventHandler | None = None,
    ) -> RelayGatewayResult:
        """Admit one already-decoded relay frame, fail closed."""

        if not self.enabled:
            return RelayGatewayResult("GATEWAY_DISABLED")
        if not isinstance(frame, (list, tuple)) or not frame:
            return RelayGatewayResult("FRAME_INVALID")
        try:
            encoded_frame = json.dumps(
                frame,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, UnicodeEncodeError, ValueError):
            return RelayGatewayResult("FRAME_INVALID")
        if len(encoded_frame) > self.config.max_frame_bytes:
            return RelayGatewayResult("FRAME_TOO_LARGE")
        frame_type = frame[0]
        if not isinstance(frame_type, str) or frame_type not in _ALLOWED_FRAME_TYPES:
            return RelayGatewayResult("FRAME_TYPE_UNSUPPORTED")

        if frame_type == "EOSE":
            if len(frame) != 2 or frame[1] != self.config.subscription_id:
                return RelayGatewayResult("SUBSCRIPTION_MISMATCH")
            return RelayGatewayResult("END_OF_STORED_EVENTS", accepted=True)

        if frame_type == "NOTICE":
            if len(frame) != 2 or not isinstance(frame[1], str):
                return RelayGatewayResult("NOTICE_INVALID")
            return RelayGatewayResult("RELAY_NOTICE", notice=frame[1][:512])

        if len(frame) != 3 or frame[1] != self.config.subscription_id:
            return RelayGatewayResult("SUBSCRIPTION_MISMATCH")
        if not isinstance(frame[2], Mapping):
            return RelayGatewayResult("EVENT_FRAME_INVALID")
        try:
            event = parse_nostr_event(frame[2])
        except ValueError:
            return RelayGatewayResult("EVENT_FRAME_INVALID")

        if (
            isinstance(event.created_at, bool)
            or not isinstance(event.created_at, int)
            or isinstance(event.kind, bool)
            or not isinstance(event.kind, int)
            or not isinstance(event.content, str)
        ):
            return RelayGatewayResult("EVENT_FRAME_INVALID")
        if event.kind not in self.config.allowed_kinds:
            return RelayGatewayResult("EVENT_KIND_NOT_ALLOWED")
        if len(event.content.encode("utf-8")) > self.config.max_content_bytes:
            return RelayGatewayResult("EVENT_CONTENT_TOO_LARGE")
        h_tags = [tag for tag in event.tags if tag and tag[0] == "h"]
        if len(h_tags) != 1 or len(h_tags[0]) != 2:
            return RelayGatewayResult("EVENT_CHANNEL_INVALID")
        if h_tags[0][1] != self.config.channel_uuid:
            return RelayGatewayResult("EVENT_CHANNEL_MISMATCH")

        now = int(self.clock())
        if event.created_at < now - self.config.max_age_seconds:
            return RelayGatewayResult("EVENT_STALE")
        if event.created_at > now + self.config.future_skew_seconds:
            return RelayGatewayResult("EVENT_FROM_FUTURE")
        self._purge(now)
        if event.event_id in self._seen_event_ids:
            return RelayGatewayResult("EVENT_REPLAY")
        if len(self._seen_event_ids) >= self.config.replay_cache_size:
            return RelayGatewayResult("REPLAY_CACHE_FULL")

        raw = BuzzTextEvent(
            event_id=event.event_id,
            relay_url=self.config.relay_url,
            community_id=self.config.community_id,
            agent_id=self.config.agent_id,
            agent_pubkey=self.config.agent_pubkey,
            channel_uuid=self.config.channel_uuid,
            content=event.content,
            sender_pubkey=event.pubkey,
            sender_role="owner",
            signature_verified=True,
            owner_attested=True,
            issued_at=event.created_at,
            received_at=now,
            nonce=event.event_id,
            config_digest=self.config.config_digest,
            nostr_id=event.event_id,
            nostr_pubkey=event.pubkey,
            nostr_created_at=event.created_at,
            nostr_kind=event.kind,
            nostr_tags=event.tags,
            nostr_sig=event.sig,
        )
        try:
            verified = self._verifier(raw)
        except Exception:
            verified = None
        if verified is None or verified.sender_role != "owner":
            return RelayGatewayResult("EVENT_SIGNATURE_UNVERIFIED")

        self._remember(event.event_id, now)
        if handler is None:
            return RelayGatewayResult(
                "EVENT_VERIFIED",
                accepted=True,
                verified_event=verified,
            )
        try:
            handler(verified)
        except Exception:
            return RelayGatewayResult(
                "DOWNSTREAM_ERROR",
                accepted=True,
                forwarded=True,
                verified_event=verified,
            )
        return RelayGatewayResult(
            "EVENT_FORWARDED",
            accepted=True,
            forwarded=True,
            verified_event=verified,
        )

    def _purge(self, now: int) -> None:
        cutoff = now - self.config.max_age_seconds
        expired = [
            event_id
            for event_id, received_at in self._seen_event_ids.items()
            if received_at < cutoff
        ]
        for event_id in expired:
            self._seen_event_ids.pop(event_id, None)

    def _remember(self, event_id: str, received_at: int) -> None:
        self._seen_event_ids[event_id] = received_at


def _validate_config(config: RelayGatewayConfig) -> None:
    if not isinstance(config, RelayGatewayConfig):
        raise TypeError("gateway config is required")
    if not config.relay_url.startswith("wss://"):
        raise ValueError("gateway relay must use wss")
    for value in (
        config.community_id,
        config.agent_id,
        config.agent_pubkey,
        config.owner_pubkey,
        config.channel_uuid,
        config.config_digest,
    ):
        if not isinstance(value, str) or not value:
            raise ValueError("gateway identity fields are required")
    if not _SUBSCRIPTION_ID.fullmatch(config.subscription_id):
        raise ValueError("subscription ID is invalid")
    if not config.allowed_kinds or any(
        isinstance(kind, bool) or not isinstance(kind, int) or kind < 0
        for kind in config.allowed_kinds
    ):
        raise ValueError("allowed event kinds are invalid")
    if config.max_age_seconds <= 0 or config.future_skew_seconds < 0:
        raise ValueError("invalid event time bounds")
    if config.replay_cache_size <= 0:
        raise ValueError("replay cache size must be positive")
    if config.max_frame_bytes <= 0 or config.max_content_bytes <= 0:
        raise ValueError("frame and content limits must be positive")
