from __future__ import annotations

import json

from personal.protocol.runtime.protocol_buzz_verifier import (
    NostrEvent,
    _G,
    _N,
    _point_mul,
    _tagged_hash,
    compute_event_id,
)
from personal.protocol.runtime.protocol_verified_relay_gateway import (
    ProtocolVerifiedRelayGateway,
    RelayGatewayConfig,
)


RELAY = "wss://protocol.communities.buzz.xyz"
OWNER_PUBKEY = "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
AGENT_PUBKEY = "b25e4ae88ddfc65541112a5e15e2741f527e42a30da72e20c11c1cf9481913aa"
CHANNEL = "96ba4018-8533-4534-adbd-96ea546b0125"
NOW = 1_700_000_000


def _sign(message: bytes, secret: int = 1) -> str:
    point = _point_mul(_G, secret)
    assert point is not None
    adjusted_secret = secret if point[1] % 2 == 0 else _N - secret
    public_x = point[0].to_bytes(32, "big")
    masked = bytes(
        left ^ right
        for left, right in zip(
            adjusted_secret.to_bytes(32, "big"),
            _tagged_hash("BIP0340/aux", bytes(32)),
        )
    )
    nonce = int.from_bytes(
        _tagged_hash("BIP0340/nonce", masked + public_x + message), "big"
    ) % _N
    assert nonce
    nonce_point = _point_mul(_G, nonce)
    assert nonce_point is not None
    adjusted_nonce = nonce if nonce_point[1] % 2 == 0 else _N - nonce
    challenge = int.from_bytes(
        _tagged_hash(
            "BIP0340/challenge",
            nonce_point[0].to_bytes(32, "big") + public_x + message,
        ),
        "big",
    ) % _N
    scalar = (adjusted_nonce + challenge * adjusted_secret) % _N
    return (nonce_point[0].to_bytes(32, "big") + scalar.to_bytes(32, "big")).hex()


def _event(*, content: str = "hello", created_at: int = NOW, channel: str = CHANNEL) -> dict[str, object]:
    tags = [["h", channel]]
    unsigned = NostrEvent(
        event_id="0" * 64,
        pubkey=OWNER_PUBKEY,
        created_at=created_at,
        kind=9,
        tags=(("h", channel),),
        content=content,
        sig="0" * 128,
    )
    event_id = compute_event_id(unsigned)
    return {
        "id": event_id,
        "pubkey": OWNER_PUBKEY,
        "created_at": created_at,
        "kind": 9,
        "tags": tags,
        "content": content,
        "sig": _sign(bytes.fromhex(event_id)),
    }


def _gateway(**overrides: object) -> ProtocolVerifiedRelayGateway:
    values: dict[str, object] = {
        "relay_url": RELAY,
        "community_id": "protocol",
        "agent_id": "PPL-01",
        "agent_pubkey": AGENT_PUBKEY,
        "owner_pubkey": OWNER_PUBKEY,
        "channel_uuid": CHANNEL,
        "config_digest": "a" * 64,
        "subscription_id": "protocol-ppl-01",
    }
    values.update(overrides)
    return ProtocolVerifiedRelayGateway(
        RelayGatewayConfig(**values),  # type: ignore[arg-type]
        enabled=True,
        clock=lambda: NOW,
    )


def test_gateway_is_disabled_by_default_and_only_builds_local_frames() -> None:
    gateway = ProtocolVerifiedRelayGateway(
        RelayGatewayConfig(
            relay_url=RELAY,
            community_id="protocol",
            agent_id="PPL-01",
            agent_pubkey=AGENT_PUBKEY,
            owner_pubkey=OWNER_PUBKEY,
            channel_uuid=CHANNEL,
            config_digest="a" * 64,
            subscription_id="sub-1",
        ),
        clock=lambda: NOW,
    )

    assert gateway.process_frame(["EOSE", "sub-1"]).code == "GATEWAY_DISABLED"
    assert gateway.subscription_request()[0:2] == ["REQ", "sub-1"]
    assert gateway.close_subscription() == ["CLOSE", "sub-1"]


def test_valid_owner_event_is_verified_and_forwarded_once() -> None:
    gateway = _gateway()
    received: list[object] = []
    frame = ["EVENT", "protocol-ppl-01", _event()]

    result = gateway.process_json(json.dumps(frame), received.append)

    assert result.code == "EVENT_FORWARDED"
    assert result.accepted and result.forwarded
    assert result.verified_event is not None
    assert result.verified_event.sender_role == "owner"
    assert result.verified_event.content == "hello"
    assert len(received) == 1


def test_forged_signature_never_reaches_handler() -> None:
    gateway = _gateway()
    event = _event()
    event["sig"] = "0" * 128
    received: list[object] = []

    result = gateway.process_frame(["EVENT", "protocol-ppl-01", event], handler=received.append)

    assert result.code == "EVENT_SIGNATURE_UNVERIFIED"
    assert not result.accepted
    assert received == []


def test_relay_controls_and_malformed_frames_are_not_agent_text() -> None:
    gateway = _gateway()

    assert gateway.process_frame(["EOSE", "protocol-ppl-01"]).code == "END_OF_STORED_EVENTS"
    assert gateway.process_frame(["NOTICE", "maintenance"]).code == "RELAY_NOTICE"
    assert gateway.process_frame(["EVENT", "other", _event()]).code == "SUBSCRIPTION_MISMATCH"
    assert gateway.process_frame(["AUTH", "challenge"]).code == "FRAME_TYPE_UNSUPPORTED"
    assert gateway.process_frame(["EVENT", "protocol-ppl-01", {"id": "x"}]).code == "EVENT_FRAME_INVALID"


def test_channel_kind_size_time_and_replay_gates_fail_closed() -> None:
    gateway = _gateway(max_content_bytes=4, replay_cache_size=1)
    too_large = gateway.process_frame(
        ["EVENT", "protocol-ppl-01", _event(content="hello")]
    )
    assert too_large.code == "EVENT_CONTENT_TOO_LARGE"

    wrong_channel = gateway.process_frame(
        ["EVENT", "protocol-ppl-01", _event(content="ok", channel="other")]
    )
    assert wrong_channel.code == "EVENT_CHANNEL_MISMATCH"

    stale = _gateway().process_frame(
        ["EVENT", "protocol-ppl-01", _event(created_at=NOW - 301)]
    )
    assert stale.code == "EVENT_STALE"

    first_gateway = _gateway(replay_cache_size=1)
    first = first_gateway.process_frame(["EVENT", "protocol-ppl-01", _event()])
    replay = first_gateway.process_frame(["EVENT", "protocol-ppl-01", _event()])
    assert first.code == "EVENT_VERIFIED"
    assert replay.code == "EVENT_REPLAY"

    second_event = _event(content="next")
    full = first_gateway.process_frame(["EVENT", "protocol-ppl-01", second_event])
    assert full.code == "REPLAY_CACHE_FULL"
