"""Offline Nostr/BIP-340 and NIP-OA verification for Protocol events.

This is a pure verifier boundary. It reads no keys, opens no sockets, starts
no process, and does not connect itself to Buzz. A future Buzz connector can
adapt its normalized event into ``BuzzTextEvent`` and inject the returned
verifier into ``ProtocolBuzzTransport``.

The elliptic-curve code is a small, non-constant-time verifier intended for
offline admission tests and a reviewable reference boundary. A production
connector should prefer Buzz's vetted secp256k1 implementation or another
audited cryptographic library, while preserving this fail-closed contract.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

from .protocol_supervisor import VerifiedBuzzEvent, _mark_verified


_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HEX128 = re.compile(r"^[0-9a-f]{128}$")
_CONDITION_KIND = re.compile(r"^kind=(0|[1-9][0-9]*)$")
_CONDITION_CREATED_BEFORE = re.compile(r"^created_at<(0|[1-9][0-9]*)$")
_CONDITION_CREATED_AFTER = re.compile(r"^created_at>(0|[1-9][0-9]*)$")

Point = tuple[int, int]
BuzzEventVerifier = Callable[[Any], VerifiedBuzzEvent | None]
_NOSTR_FIELDS = frozenset(
    {"id", "pubkey", "created_at", "kind", "tags", "content", "sig"}
)


@dataclass(frozen=True)
class NostrEvent:
    """The signed Nostr event fields needed for offline verification."""

    event_id: str
    pubkey: str
    created_at: int
    kind: int
    tags: tuple[tuple[str, ...], ...]
    content: str
    sig: str


def parse_nostr_event(payload: Mapping[str, Any]) -> NostrEvent:
    """Parse one exact native Nostr event mapping without trusting it."""

    if not isinstance(payload, Mapping) or set(payload) != _NOSTR_FIELDS:
        raise ValueError("Nostr event fields are invalid")
    tags = payload["tags"]
    if not isinstance(tags, (list, tuple)):
        raise ValueError("Nostr tags must be a sequence")
    normalized_tags: list[tuple[str, ...]] = []
    for tag in tags:
        if not isinstance(tag, (list, tuple)) or not all(
            isinstance(value, str) for value in tag
        ):
            raise ValueError("Nostr tag shape is invalid")
        normalized_tags.append(tuple(tag))
    return NostrEvent(
        event_id=payload["id"],
        pubkey=payload["pubkey"],
        created_at=payload["created_at"],
        kind=payload["kind"],
        tags=tuple(normalized_tags),
        content=payload["content"],
        sig=payload["sig"],
    )


def canonical_event_bytes(event: NostrEvent) -> bytes:
    """Return the NIP-01 canonical JSON bytes used to compute ``id``."""

    _validate_event_shape(event)
    payload = [
        0,
        event.pubkey,
        event.created_at,
        event.kind,
        [list(tag) for tag in event.tags],
        event.content,
    ]
    try:
        return json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (UnicodeEncodeError, TypeError, ValueError) as exc:
        raise ValueError("event cannot be canonically encoded") from exc


def compute_event_id(event: NostrEvent) -> str:
    """Compute the lowercase SHA-256 Nostr event ID."""

    return hashlib.sha256(canonical_event_bytes(event)).hexdigest()


def verify_nostr_event(event: NostrEvent) -> bool:
    """Verify shape, canonical event ID, and BIP-340 event signature."""

    try:
        _validate_event_shape(event)
        if compute_event_id(event) != event.event_id:
            return False
        return verify_bip340_signature(
            bytes.fromhex(event.pubkey),
            bytes.fromhex(event.event_id),
            bytes.fromhex(event.sig),
        )
    except (TypeError, ValueError, UnicodeError):
        return False


def verify_bip340_signature(pubkey: bytes, message: bytes, signature: bytes) -> bool:
    """Verify one BIP-340 signature over a 32-byte message."""

    if len(pubkey) != 32 or len(message) != 32 or len(signature) != 64:
        return False
    pub_point = _lift_x(int.from_bytes(pubkey, "big"))
    r = int.from_bytes(signature[:32], "big")
    s = int.from_bytes(signature[32:], "big")
    if pub_point is None or r >= _P or s >= _N:
        return False

    challenge = int.from_bytes(
        _tagged_hash(
            "BIP0340/challenge",
            signature[:32] + pubkey + message,
        ),
        "big",
    ) % _N
    point = _point_add(
        _point_mul(_G, s),
        _point_mul(pub_point, _N - challenge),
    )
    return point is not None and point[1] % 2 == 0 and point[0] == r


def verify_nip_oa_auth(event: NostrEvent, expected_owner_pubkey: str) -> bool:
    """Verify exactly one NIP-OA ``auth`` tag and all of its conditions."""

    try:
        if not verify_nostr_event(event):
            return False
        _validate_hex(expected_owner_pubkey, 64, "owner public key")
        auth_tags = [tag for tag in event.tags if tag and tag[0] == "auth"]
        if len(auth_tags) != 1:
            return False
        tag = auth_tags[0]
        if len(tag) != 4:
            return False
        _, owner_pubkey, conditions, signature = tag
        _validate_hex(owner_pubkey, 64, "owner public key")
        if owner_pubkey != expected_owner_pubkey or owner_pubkey == event.pubkey:
            return False
        _validate_hex(signature, 128, "owner signature")
        if not _conditions_hold(event, conditions):
            return False
        preimage = (
            "nostr:agent-auth:" + event.pubkey + ":" + conditions
        ).encode("ascii")
        message = hashlib.sha256(preimage).digest()
        return verify_bip340_signature(
            bytes.fromhex(owner_pubkey),
            message,
            bytes.fromhex(signature),
        )
    except (TypeError, ValueError, UnicodeError):
        return False


def make_buzz_event_verifier(
    *,
    relay_url: str,
    community_id: str,
    agent_id: str,
    agent_pubkey: str,
    owner_pubkey: str,
    expected_config_digest: str,
) -> BuzzEventVerifier:
    """Create a strict verifier bound to one Protocol agent configuration.

    The verifier infers the sender role from the signed Nostr pubkey. It never
    trusts the raw event's ``sender_role``, ``sender_pubkey``,
    ``signature_verified``, or ``owner_attested`` fields. Owner-signed events
    are ``owner`` messages; agent-signed events must carry valid NIP-OA and are
    marked ``agent`` for the supervisor to apply its own policy.
    """

    if not relay_url or not community_id or not agent_id:
        raise ValueError("relay, community, and agent ID are required")
    _validate_hex(agent_pubkey, 64, "agent public key")
    _validate_hex(owner_pubkey, 64, "owner public key")
    _validate_hex(expected_config_digest, 64, "configuration digest")

    def verify(raw: Any) -> VerifiedBuzzEvent | None:
        try:
            if (
                raw.relay_url != relay_url
                or raw.community_id != community_id
                or raw.agent_id != agent_id
                or raw.agent_pubkey != agent_pubkey
                or raw.config_digest != expected_config_digest
                or not raw.nonce
            ):
                return None
            event = NostrEvent(
                event_id=raw.nostr_id,
                pubkey=raw.nostr_pubkey,
                created_at=raw.nostr_created_at,
                kind=raw.nostr_kind,
                tags=tuple(tuple(tag) for tag in raw.nostr_tags),
                content=raw.content,
                sig=raw.nostr_sig,
            )
            if event.created_at != raw.issued_at or not verify_nostr_event(event):
                return None
            h_tags = [tag for tag in event.tags if tag and tag[0] == "h"]
            if len(h_tags) != 1 or len(h_tags[0]) != 2:
                return None
            if h_tags[0][1] != raw.channel_uuid:
                return None

            if event.pubkey == owner_pubkey:
                sender_role = "owner"
            elif event.pubkey == agent_pubkey and verify_nip_oa_auth(event, owner_pubkey):
                sender_role = "agent"
            else:
                return None

            return _mark_verified(
                VerifiedBuzzEvent(
                    event_id=event.event_id,
                    relay_url=raw.relay_url,
                    community_id=raw.community_id,
                    agent_id=raw.agent_id,
                    agent_pubkey=raw.agent_pubkey,
                    channel_uuid=raw.channel_uuid,
                    content=event.content,
                    sender_pubkey=event.pubkey,
                    sender_role=sender_role,
                    issued_at=event.created_at,
                    received_at=raw.received_at,
                    nonce=raw.nonce,
                    config_digest=raw.config_digest,
                )
            )
        except (AttributeError, TypeError, ValueError, UnicodeError):
            return None

    return verify


def _conditions_hold(event: NostrEvent, conditions: str) -> bool:
    if not isinstance(conditions, str) or any(ord(char) > 127 for char in conditions):
        return False
    if not conditions:
        return True
    clauses = conditions.split("&")
    if any(not clause for clause in clauses):
        return False
    for clause in clauses:
        match = _CONDITION_KIND.fullmatch(clause)
        if match:
            value = int(match.group(1))
            if value > 65535 or event.kind != value:
                return False
            continue
        match = _CONDITION_CREATED_BEFORE.fullmatch(clause)
        if match:
            value = int(match.group(1))
            if value > 0xFFFFFFFF or event.created_at >= value:
                return False
            continue
        match = _CONDITION_CREATED_AFTER.fullmatch(clause)
        if match:
            value = int(match.group(1))
            if value > 0xFFFFFFFF or event.created_at <= value:
                return False
            continue
        return False
    return True


def _validate_event_shape(event: NostrEvent) -> None:
    if not isinstance(event, NostrEvent):
        raise ValueError("event type is invalid")
    _validate_hex(event.event_id, 64, "event ID")
    _validate_hex(event.pubkey, 64, "event public key")
    _validate_hex(event.sig, 128, "event signature")
    if isinstance(event.created_at, bool) or not isinstance(event.created_at, int):
        raise ValueError("created_at must be an integer")
    if event.created_at < 0 or event.created_at > 0xFFFFFFFF:
        raise ValueError("created_at is out of range")
    if isinstance(event.kind, bool) or not isinstance(event.kind, int):
        raise ValueError("kind must be an integer")
    if event.kind < 0 or event.kind > 0xFFFFFFFF:
        raise ValueError("kind is out of range")
    if not isinstance(event.content, str):
        raise ValueError("content must be text")
    if not isinstance(event.tags, (tuple, list)):
        raise ValueError("tags must be a sequence")
    for tag in event.tags:
        if not isinstance(tag, (tuple, list)) or not all(isinstance(value, str) for value in tag):
            raise ValueError("tag shape is invalid")


def _validate_hex(value: object, length: int, label: str) -> None:
    pattern = _HEX64 if length == 64 else _HEX128
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError(f"{label} must be lowercase hex")


def _tagged_hash(tag: str, message: bytes) -> bytes:
    tag_hash = hashlib.sha256(tag.encode("ascii")).digest()
    return hashlib.sha256(tag_hash + tag_hash + message).digest()


def _lift_x(x_value: int) -> Point | None:
    if x_value >= _P:
        return None
    y_squared = (pow(x_value, 3, _P) + 7) % _P
    y_value = pow(y_squared, (_P + 1) // 4, _P)
    if pow(y_value, 2, _P) != y_squared:
        return None
    return (x_value, y_value if y_value % 2 == 0 else _P - y_value)


def _point_add(first: Point | None, second: Point | None) -> Point | None:
    if first is None:
        return second
    if second is None:
        return first
    x1, y1 = first
    x2, y2 = second
    if x1 == x2 and (y1 + y2) % _P == 0:
        return None
    if first == second:
        if y1 == 0:
            return None
        slope = (3 * x1 * x1 * pow(2 * y1, _P - 2, _P)) % _P
    else:
        slope = ((y2 - y1) * pow((x2 - x1) % _P, _P - 2, _P)) % _P
    x3 = (slope * slope - x1 - x2) % _P
    return (x3, (slope * (x1 - x3) - y1) % _P)


def _point_mul(point: Point, scalar: int) -> Point | None:
    result: Point | None = None
    current: Point | None = point
    while scalar:
        if scalar & 1:
            result = _point_add(result, current)
        current = _point_add(current, current)
        scalar >>= 1
    return result
