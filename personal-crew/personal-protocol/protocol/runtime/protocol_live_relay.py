"""Read-only live relay observer for the Protocol verification boundary.

This module is intentionally not an agent runner.  It can authenticate one
provider-managed Protocol identity, subscribe to one allowlisted channel, and
pass raw relay events through :class:`ProtocolVerifiedRelayGateway`.  It never
publishes events, starts a worker, reads MCP configuration, or forwards text to
an agent.

The command-line entry point is disabled unless the caller supplies both an
explicit observation flag and ``PROTOCOL_LIVE_RELAY_LATCH=1``.  Credentials are
read from Buzz's owner-only managed files only for the duration of the
observation and are never printed, serialized, or returned in result objects.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import inspect
import json
import os
import re
import stat
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Protocol

import yaml

from .protocol_buzz_verifier import (
    NostrEvent,
    _G,
    _N,
    _point_mul,
    _tagged_hash,
    compute_event_id,
    verify_nostr_event,
)
from .protocol_verified_relay_gateway import (
    ProtocolVerifiedRelayGateway,
    RelayGatewayConfig,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_APP_SUPPORT = Path.home() / "Library" / "Application Support" / "xyz.block.buzz.app"
DEFAULT_OWNER_KEY = DEFAULT_APP_SUPPORT / "identity.key"
DEFAULT_MANAGED_STORE = DEFAULT_APP_SUPPORT / "agents" / "managed-agents.json"
LIVE_LATCH = "PROTOCOL_LIVE_RELAY_LATCH"
_BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_AUTH_SIG = re.compile(r"^[0-9a-f]{128}$")


class AsyncConnection(Protocol):
    async def send(self, data: str) -> Any: ...

    async def recv(self) -> str | bytes: ...


@dataclass(frozen=True)
class LiveIdentity:
    """Public identity metadata plus an in-memory signing key."""

    agent_id: str
    agent_pubkey: str
    owner_pubkey: str
    relay_url: str
    community_id: str
    _secret: bytes

    def __repr__(self) -> str:  # pragma: no cover - defensive log hygiene
        return (
            "LiveIdentity("
            f"agent_id={self.agent_id!r}, agent_pubkey={self.agent_pubkey!r}, "
            f"owner_pubkey={self.owner_pubkey!r}, relay_url={self.relay_url!r}, "
            f"community_id={self.community_id!r})"
        )


@dataclass(frozen=True)
class LiveRelayObservation:
    """Non-secret observation receipt from one bounded relay session."""

    code: str
    auth_attempted: bool = False
    auth_accepted: bool = False
    subscription_sent: bool = False
    eose_seen: bool = False
    events_received: int = 0
    events_verified: int = 0
    verified_event_id: str | None = None
    verified_channel_uuid: str | None = None
    rejected_event_codes: tuple[str, ...] = ()
    auth_reason_class: str | None = None


VerifiedEventHandler = Any


def decode_nsec(value: str) -> bytes:
    """Decode and checksum-verify one bech32 ``nsec`` value."""

    if not isinstance(value, str) or not value or value.lower() != value:
        raise ValueError("invalid nsec")
    separator = value.rfind("1")
    if separator <= 0 or value[:separator] != "nsec":
        raise ValueError("invalid nsec prefix")
    try:
        data = [_BECH32_CHARSET.index(char) for char in value[separator + 1 :]]
    except ValueError as exc:
        raise ValueError("invalid nsec characters") from exc
    if len(data) < 6 or _bech32_polymod(_hrp_expand("nsec") + data) != 1:
        raise ValueError("invalid nsec checksum")
    payload = _convertbits(data[:-6], 5, 8, pad=False)
    if len(payload) != 32:
        raise ValueError("invalid nsec length")
    secret = bytes(payload)
    scalar = int.from_bytes(secret, "big")
    if scalar <= 0 or scalar >= _N:
        raise ValueError("invalid nsec scalar")
    return secret


def secret_to_pubkey(secret: bytes) -> str:
    """Derive the x-only BIP-340 public key without returning the secret."""

    if not isinstance(secret, bytes) or len(secret) != 32:
        raise ValueError("invalid secret length")
    scalar = int.from_bytes(secret, "big")
    if scalar <= 0 or scalar >= _N:
        raise ValueError("invalid secret scalar")
    point = _point_mul(_G, scalar)
    if point is None:
        raise ValueError("invalid secret point")
    return point[0].to_bytes(32, "big").hex()


def make_auth_event(*, challenge: str, relay_url: str, secret: bytes, created_at: int | None = None) -> dict[str, Any]:
    """Create the NIP-42 AUTH event in memory."""

    if not isinstance(challenge, str) or not challenge or len(challenge.encode("utf-8")) > 2048:
        raise ValueError("invalid relay challenge")
    created = int(time.time() if created_at is None else created_at)
    pubkey = secret_to_pubkey(secret)
    tags = (("relay", relay_url), ("challenge", challenge))
    unsigned = NostrEvent(
        event_id="0" * 64,
        pubkey=pubkey,
        created_at=created,
        kind=22242,
        tags=tags,
        content="",
        sig="0" * 128,
    )
    event_id = compute_event_id(unsigned)
    signature = sign_bip340(secret, bytes.fromhex(event_id))
    event = {
        "id": event_id,
        "pubkey": pubkey,
        "created_at": created,
        "kind": 22242,
        "tags": [list(tag) for tag in tags],
        "content": "",
        "sig": signature,
    }
    if not verify_nostr_event(
        NostrEvent(
            event_id=event_id,
            pubkey=pubkey,
            created_at=created,
            kind=22242,
            tags=tags,
            content="",
            sig=signature,
        )
    ):
        raise ValueError("generated AUTH event failed local verification")
    return event


def sign_bip340(secret: bytes, message: bytes) -> str:
    """Sign one 32-byte message with deterministic BIP-340 testable logic."""

    if len(secret) != 32 or len(message) != 32:
        raise ValueError("BIP-340 inputs must be 32 bytes")
    scalar = int.from_bytes(secret, "big")
    point = _point_mul(_G, scalar)
    if point is None:
        raise ValueError("invalid signing key")
    adjusted_secret = scalar if point[1] % 2 == 0 else _N - scalar
    public_x = point[0].to_bytes(32, "big")
    masked = bytes(
        left ^ right
        for left, right in zip(
            adjusted_secret.to_bytes(32, "big"),
            _tagged_hash("BIP0340/aux", bytes(32)),
        )
    )
    nonce = int.from_bytes(
        _tagged_hash("BIP0340/nonce", masked + public_x + message),
        "big",
    ) % _N
    if nonce == 0:
        raise ValueError("invalid BIP-340 nonce")
    nonce_point = _point_mul(_G, nonce)
    if nonce_point is None:
        raise ValueError("invalid BIP-340 nonce point")
    adjusted_nonce = nonce if nonce_point[1] % 2 == 0 else _N - nonce
    challenge = int.from_bytes(
        _tagged_hash(
            "BIP0340/challenge",
            nonce_point[0].to_bytes(32, "big") + public_x + message,
        ),
        "big",
    ) % _N
    scalar_s = (adjusted_nonce + challenge * adjusted_secret) % _N
    return (nonce_point[0].to_bytes(32, "big") + scalar_s.to_bytes(32, "big")).hex()


def build_subscription(gateway: ProtocolVerifiedRelayGateway) -> list[Any]:
    """Build a one-event, read-only subscription from the gateway contract."""

    request = gateway.subscription_request()
    filters = dict(request[2])
    filters["limit"] = 1
    return [request[0], request[1], filters]


async def observe_connection(
    connection: AsyncConnection,
    *,
    gateway: ProtocolVerifiedRelayGateway,
    secret: bytes,
    timeout_seconds: float = 20.0,
    verified_handler: VerifiedEventHandler | None = None,
    wait_after_eose_seconds: float = 0.0,
) -> LiveRelayObservation:
    """Authenticate, subscribe once, and verify at most one live event."""

    if timeout_seconds <= 0 or timeout_seconds > 60:
        raise ValueError("timeout is outside the bounded range")
    if wait_after_eose_seconds < 0 or wait_after_eose_seconds > 60:
        raise ValueError("post-EOSE wait is outside the bounded range")
    deadline = time.monotonic() + timeout_seconds
    post_eose_deadline: float | None = None
    auth_attempted = False
    auth_accepted = False
    subscription_sent = False
    auth_event_id: str | None = None
    eose_seen = False
    events_received = 0
    events_verified = 0
    rejected: list[str] = []

    async def receive() -> str | bytes:
        active_deadline = post_eose_deadline or deadline
        remaining = active_deadline - time.monotonic()
        if remaining <= 0:
            raise asyncio.TimeoutError
        return await asyncio.wait_for(connection.recv(), timeout=remaining)

    while True:
        try:
            raw = await receive()
        except asyncio.TimeoutError:
            if eose_seen:
                return LiveRelayObservation(
                    "LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT",
                    auth_attempted,
                    auth_accepted,
                    subscription_sent,
                    eose_seen,
                    events_received,
                    events_verified,
                    rejected_event_codes=tuple(rejected),
                )
            return LiveRelayObservation(
                "RELAY_TIMEOUT",
                auth_attempted,
                auth_accepted,
                subscription_sent,
                eose_seen,
                events_received,
                events_verified,
                rejected_event_codes=tuple(rejected),
            )
        if isinstance(raw, bytes):
            if len(raw) > 65_536:
                return LiveRelayObservation("FRAME_TOO_LARGE", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            raw_text = raw.decode("utf-8", errors="strict")
        elif isinstance(raw, str):
            if len(raw.encode("utf-8")) > 65_536:
                return LiveRelayObservation("FRAME_TOO_LARGE", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            raw_text = raw
        else:
            return LiveRelayObservation("FRAME_INVALID", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
        try:
            frame = json.loads(raw_text)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return LiveRelayObservation("FRAME_INVALID", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
        if not isinstance(frame, list) or not frame or not isinstance(frame[0], str):
            return LiveRelayObservation("FRAME_INVALID", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
        frame_type = frame[0]
        if frame_type == "AUTH":
            if auth_attempted or len(frame) != 2 or not isinstance(frame[1], str):
                return LiveRelayObservation("AUTH_INVALID", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            auth_event = make_auth_event(challenge=frame[1], relay_url=gateway.config.relay_url, secret=secret)
            auth_event_id = auth_event["id"]
            await connection.send(json.dumps(["AUTH", auth_event], separators=(",", ":")))
            auth_attempted = True
            continue
        if frame_type == "OK":
            if len(frame) != 4 or not isinstance(frame[1], str) or frame[1] != auth_event_id:
                return LiveRelayObservation("AUTH_RESPONSE_INVALID", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            if frame[2] is not True:
                return LiveRelayObservation(
                    "AUTH_REJECTED",
                    auth_attempted,
                    False,
                    subscription_sent,
                    eose_seen,
                    events_received,
                    events_verified,
                    rejected_event_codes=tuple(rejected),
                    auth_reason_class=_classify_relay_reason(frame[3]),
                )
            auth_accepted = True
            await connection.send(json.dumps(build_subscription(gateway), separators=(",", ":")))
            subscription_sent = True
            continue
        if frame_type == "EVENT":
            if not subscription_sent:
                return LiveRelayObservation("EVENT_BEFORE_SUBSCRIPTION", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            events_received += 1
            result = gateway.process_json(raw_text)
            if result.accepted and result.verified_event is not None:
                events_verified += 1
                if verified_handler is not None:
                    try:
                        handled = verified_handler(result.verified_event)
                        if inspect.isawaitable(handled):
                            await handled
                    except Exception:
                        return LiveRelayObservation(
                            "VERIFIED_EVENT_HANDLER_ERROR",
                            auth_attempted,
                            auth_accepted,
                            subscription_sent,
                            eose_seen,
                            events_received,
                            events_verified,
                            result.verified_event.event_id,
                            result.verified_event.channel_uuid,
                            tuple(rejected),
                        )
                return LiveRelayObservation(
                    "LIVE_VERIFIED_EVENT_OBSERVED",
                    auth_attempted,
                    auth_accepted,
                    subscription_sent,
                    eose_seen,
                    events_received,
                    events_verified,
                    result.verified_event.event_id,
                    result.verified_event.channel_uuid,
                    tuple(rejected),
                )
            if len(rejected) < 8:
                rejected.append(result.code)
            continue
        if frame_type == "EOSE":
            if len(frame) != 2 or frame[1] != gateway.config.subscription_id:
                return LiveRelayObservation("SUBSCRIPTION_MISMATCH", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
            eose_seen = True
            if wait_after_eose_seconds > 0:
                post_eose_deadline = min(
                    deadline,
                    time.monotonic() + wait_after_eose_seconds,
                )
                continue
            return LiveRelayObservation(
                "LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT",
                auth_attempted,
                auth_accepted,
                subscription_sent,
                eose_seen,
                events_received,
                events_verified,
                rejected_event_codes=tuple(rejected),
            )
        if frame_type == "NOTICE":
            return LiveRelayObservation("RELAY_NOTICE", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))
        return LiveRelayObservation("FRAME_TYPE_UNSUPPORTED", auth_attempted, auth_accepted, subscription_sent, eose_seen, events_received, events_verified, rejected_event_codes=tuple(rejected))


async def observe_relay(
    *,
    gateway: ProtocolVerifiedRelayGateway,
    secret: bytes,
    timeout_seconds: float = 20.0,
    verified_handler: VerifiedEventHandler | None = None,
    wait_after_eose_seconds: float = 0.0,
) -> LiveRelayObservation:
    """Open one bounded WebSocket and run the read-only observation."""

    try:
        import websockets

        async with websockets.connect(
            gateway.config.relay_url,
            open_timeout=timeout_seconds,
            close_timeout=2,
            max_size=65_536,
        ) as connection:
            return await observe_connection(
                connection,
                gateway=gateway,
                secret=secret,
                timeout_seconds=timeout_seconds,
                verified_handler=verified_handler,
                wait_after_eose_seconds=wait_after_eose_seconds,
            )
    except ModuleNotFoundError as exc:
        if exc.name == "websockets":
            return LiveRelayObservation("RELAY_DEPENDENCY_MISSING")
        return LiveRelayObservation("RELAY_CONNECT_ERROR")
    except Exception:
        return LiveRelayObservation("RELAY_CONNECT_ERROR")


def load_live_identity(
    root: Path,
    agent_id: str,
    *,
    owner_key_path: Path = DEFAULT_OWNER_KEY,
    managed_store_path: Path = DEFAULT_MANAGED_STORE,
    require_owner_only: bool = True,
) -> LiveIdentity:
    """Load one exact Protocol identity without exposing credential values."""

    scope = _load_yaml(root / "runtime" / "buzz_scope.yaml")
    relay_url = _required_string(scope, "relay_url")
    community_id = _required_string(scope, "community_stable_name")
    agent_pubkeys = scope.get("agent_pubkeys")
    if not isinstance(agent_pubkeys, Mapping) or agent_id not in agent_pubkeys:
        raise ValueError("agent is not in the Protocol scope")
    expected_agent_pubkey = str(agent_pubkeys[agent_id])
    if not _HEX64.fullmatch(expected_agent_pubkey):
        raise ValueError("agent public key is invalid")

    _check_owner_file(owner_key_path, require_owner_only=require_owner_only)
    owner_secret = load_owner_secret(owner_key_path, require_owner_only=require_owner_only)
    owner_pubkey = secret_to_pubkey(owner_secret)
    if owner_pubkey == expected_agent_pubkey:
        raise ValueError("owner and agent identities must differ")

    _check_owner_file(managed_store_path, require_owner_only=require_owner_only)
    records = json.loads(managed_store_path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError("managed identity store is invalid")
    matches = [
        record
        for record in records
        if isinstance(record, Mapping) and record.get("pubkey") == expected_agent_pubkey
    ]
    if len(matches) != 1:
        raise ValueError("managed identity match is not unique")
    record = matches[0]
    private_value = record.get("private_key_nsec")
    auth_tag = record.get("auth_tag")
    if not isinstance(private_value, str) or not isinstance(auth_tag, str):
        raise ValueError("managed identity fields are unavailable")
    _validate_auth_tag(auth_tag, owner_pubkey)
    secret = decode_nsec(private_value)
    if secret_to_pubkey(secret) != expected_agent_pubkey:
        raise ValueError("managed identity does not match public scope")
    return LiveIdentity(
        agent_id=agent_id,
        agent_pubkey=expected_agent_pubkey,
        owner_pubkey=owner_pubkey,
        relay_url=relay_url,
        community_id=community_id,
        _secret=secret,
    )


def load_owner_secret(
    owner_key_path: Path = DEFAULT_OWNER_KEY,
    *,
    require_owner_only: bool = True,
) -> bytes:
    """Load the owner signer for one read-only relay authentication."""

    _check_owner_file(owner_key_path, require_owner_only=require_owner_only)
    return decode_nsec(owner_key_path.read_text(encoding="ascii").strip())


def build_live_gateway(
    root: Path,
    identity: LiveIdentity,
    channel_name: str,
) -> ProtocolVerifiedRelayGateway:
    """Build one enabled gateway for this read-only observer only."""

    scope = _load_yaml(root / "runtime" / "buzz_scope.yaml")
    channels = scope.get("channels")
    if not isinstance(channels, Mapping) or channel_name not in channels:
        raise ValueError("channel is not in the Protocol scope")
    channel_uuid = str(channels[channel_name])
    if not _HEX64.fullmatch(identity.agent_pubkey) or not _HEX64.fullmatch(identity.owner_pubkey):
        raise ValueError("identity public key is invalid")
    digest_payload = {
        "agent_id": identity.agent_id,
        "agent_pubkey": identity.agent_pubkey,
        "channel_name": channel_name,
        "channel_uuid": channel_uuid,
        "community_id": identity.community_id,
        "relay_url": identity.relay_url,
    }
    config_digest = hashlib.sha256(
        json.dumps(digest_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return ProtocolVerifiedRelayGateway(
        RelayGatewayConfig(
            relay_url=identity.relay_url,
            community_id=identity.community_id,
            agent_id=identity.agent_id,
            agent_pubkey=identity.agent_pubkey,
            owner_pubkey=identity.owner_pubkey,
            channel_uuid=channel_uuid,
            config_digest=config_digest,
            subscription_id=f"protocol-{identity.agent_id.lower()}-{channel_name}",
        ),
        enabled=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Observe one Protocol relay subscription without starting an agent")
    parser.add_argument("--observe-once", action="store_true")
    parser.add_argument("--agent-id", default="PPL-01")
    parser.add_argument("--channel", default="verify")
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--auth-as", choices=("owner", "agent"), default="owner")
    parser.add_argument("--wait-after-eose", type=float, default=0.0)
    args = parser.parse_args(argv)
    if not args.observe_once or os.environ.get(LIVE_LATCH) != "1":
        print(json.dumps({"code": "LIVE_OBSERVER_DISABLED"}, sort_keys=True))
        return 78
    try:
        identity = load_live_identity(ROOT, args.agent_id)
        gateway = build_live_gateway(ROOT, identity, args.channel)
        secret = load_owner_secret() if args.auth_as == "owner" else identity._secret
        observation = asyncio.run(
            observe_relay(
                gateway=gateway,
                secret=secret,
                timeout_seconds=args.timeout,
                wait_after_eose_seconds=args.wait_after_eose,
            )
        )
    except Exception:
        print(json.dumps({"code": "LIVE_OBSERVER_CONFIG_ERROR"}, sort_keys=True))
        return 78
    print(json.dumps(asdict(observation), sort_keys=True))
    # A healthy subscription with no fresh verified event is not a successful
    # handoff. Keep the CLI truthful for automation: only an observed,
    # verified event is exit 0.
    return 0 if observation.code == "LIVE_VERIFIED_EVENT_OBSERVED" else 1


def sign_bip340_for_test(secret: bytes, message: bytes) -> str:
    """Stable alias used by tests without exposing the live CLI path."""

    return sign_bip340(secret, message)


def _validate_auth_tag(value: str, expected_owner_pubkey: str) -> None:
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("auth tag is invalid") from exc
    if (
        not isinstance(parsed, list)
        or len(parsed) != 4
        or parsed[0] != "auth"
        or parsed[1] != expected_owner_pubkey
        or not isinstance(parsed[2], str)
        or not isinstance(parsed[3], str)
        or not _AUTH_SIG.fullmatch(parsed[3])
    ):
        raise ValueError("auth tag is invalid")


def _classify_relay_reason(value: object) -> str:
    """Keep relay diagnostics non-secret and bounded."""

    if not isinstance(value, str):
        return "missing"
    lowered = value.lower()
    if "not authorized" in lowered or "unauthorized" in lowered or "denied" in lowered:
        return "unauthorized"
    if "mismatch" in lowered:
        return "mismatch"
    if "invalid" in lowered:
        return "invalid"
    if "relay" in lowered and "url" in lowered:
        return "relay_url"
    for keyword in ("signature", "pubkey", "challenge", "timestamp", "relay", "auth", "kind", "event", "tag"):
        if keyword in lowered:
            return keyword
    return "other"


def _check_owner_file(path: Path, *, require_owner_only: bool) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    if require_owner_only and mode != 0o600:
        raise ValueError("credential file is not owner-only")
    if require_owner_only and path.stat().st_uid != os.getuid():
        raise ValueError("credential file owner is unexpected")


def _load_yaml(path: Path) -> Mapping[str, Any]:
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, Mapping):
        raise ValueError("scope is invalid")
    return loaded


def _required_string(value: Mapping[str, Any], key: str) -> str:
    result = value.get(key)
    if not isinstance(result, str) or not result:
        raise ValueError("scope field is invalid")
    return result


def _bech32_polymod(values: list[int]) -> int:
    generators = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1FFFFFF) << 5) ^ value
        for index, generator in enumerate(generators):
            if (top >> index) & 1:
                checksum ^= generator
    return checksum


def _hrp_expand(hrp: str) -> list[int]:
    return [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp]


def _convertbits(data: list[int], from_bits: int, to_bits: int, *, pad: bool) -> list[int]:
    accumulator = 0
    bits = 0
    result: list[int] = []
    max_value = (1 << to_bits) - 1
    for value in data:
        if value < 0 or value >> from_bits:
            raise ValueError("invalid bit conversion")
        accumulator = (accumulator << from_bits) | value
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            result.append((accumulator >> bits) & max_value)
    if pad:
        if bits:
            result.append((accumulator << (to_bits - bits)) & max_value)
    elif bits >= from_bits or ((accumulator << (to_bits - bits)) & max_value):
        raise ValueError("invalid padding")
    return result


if __name__ == "__main__":  # pragma: no cover - CLI integration path
    raise SystemExit(main())
