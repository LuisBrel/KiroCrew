from __future__ import annotations

import asyncio
import json

from personal.protocol.runtime import protocol_live_relay as live_relay
from personal.protocol.runtime.protocol_buzz_verifier import (
    NostrEvent,
    compute_event_id,
    verify_nostr_event,
)
from personal.protocol.runtime.protocol_live_relay import (
    build_subscription,
    decode_nsec,
    make_auth_event,
    observe_connection,
    secret_to_pubkey,
    sign_bip340,
)
from personal.protocol.runtime.protocol_verified_relay_gateway import (
    ProtocolVerifiedRelayGateway,
    RelayGatewayConfig,
)


RELAY = "wss://protocol.communities.buzz.xyz"
CHANNEL = "96ba4018-8533-4534-adbd-96ea546b0125"
NOW = 1_700_000_000


def _convertbits(data: list[int], from_bits: int, to_bits: int) -> list[int]:
    acc = 0
    bits = 0
    result: list[int] = []
    mask = (1 << to_bits) - 1
    for value in data:
        acc = (acc << from_bits) | value
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            result.append((acc >> bits) & mask)
    if bits:
        result.append((acc << (to_bits - bits)) & mask)
    return result


def _encode_nsec(secret: bytes) -> str:
    charset = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    data = _convertbits(list(secret), 8, 5)
    hrp = "nsec"
    values = [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp] + data + [0] * 6
    generators = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    polymod = 1
    for value in values:
        top = polymod >> 25
        polymod = ((polymod & 0x1FFFFFF) << 5) ^ value
        for index, generator in enumerate(generators):
            if (top >> index) & 1:
                polymod ^= generator
    checksum = polymod ^ 1
    check = [(checksum >> (5 * (5 - index))) & 31 for index in range(6)]
    return hrp + "1" + "".join(charset[value] for value in data + check)


def _event(*, signature_secret: int = 1, content: str = "hello") -> dict[str, object]:
    pubkey = secret_to_pubkey(signature_secret.to_bytes(32, "big"))
    unsigned = NostrEvent(
        event_id="0" * 64,
        pubkey=pubkey,
        created_at=NOW,
        kind=9,
        tags=(("h", CHANNEL),),
        content=content,
        sig="0" * 128,
    )
    event_id = compute_event_id(unsigned)
    return {
        "id": event_id,
        "pubkey": pubkey,
        "created_at": NOW,
        "kind": 9,
        "tags": [["h", CHANNEL]],
        "content": content,
        "sig": sign_bip340(signature_secret.to_bytes(32, "big"), bytes.fromhex(event_id)),
    }


def _gateway() -> ProtocolVerifiedRelayGateway:
    return ProtocolVerifiedRelayGateway(
        RelayGatewayConfig(
            relay_url=RELAY,
            community_id="protocol",
            agent_id="PPL-01",
            agent_pubkey=secret_to_pubkey((2).to_bytes(32, "big")),
            owner_pubkey=secret_to_pubkey((1).to_bytes(32, "big")),
            channel_uuid=CHANNEL,
            config_digest="a" * 64,
            subscription_id="protocol-ppl-01",
        ),
        enabled=True,
        clock=lambda: NOW,
    )


class _FakeConnection:
    def __init__(
        self,
        event: dict[str, object],
        *,
        forged: bool = False,
        event_after_eose: bool = False,
    ) -> None:
        self.frames = [json.dumps(["AUTH", "test-challenge"])]
        self.sent: list[list[object]] = []
        self.event = dict(event)
        self.event_after_eose = event_after_eose
        if forged:
            self.event["sig"] = "0" * 128

    async def send(self, data: str) -> None:
        frame = json.loads(data)
        self.sent.append(frame)
        if frame[0] == "AUTH":
            self.frames.append(json.dumps(["OK", frame[1]["id"], True, "ok"]))
        elif frame[0] == "REQ":
            if self.event_after_eose:
                self.frames.append(json.dumps(["EOSE", frame[1]]))
                self.frames.append(json.dumps(["EVENT", frame[1], self.event]))
            else:
                self.frames.append(json.dumps(["EVENT", frame[1], self.event]))
                self.frames.append(json.dumps(["EOSE", frame[1]]))

    async def recv(self) -> str:
        if not self.frames:
            raise RuntimeError("fake connection exhausted")
        return self.frames.pop(0)


def test_nsec_round_trip_and_auth_event_are_local_and_verifiable() -> None:
    secret = (1).to_bytes(32, "big")
    assert decode_nsec(_encode_nsec(secret)) == secret

    auth = make_auth_event(
        challenge="challenge",
        relay_url=RELAY,
        secret=secret,
        created_at=NOW,
    )
    assert verify_nostr_event(NostrEvent(
        event_id=auth["id"],
        pubkey=auth["pubkey"],
        created_at=auth["created_at"],
        kind=auth["kind"],
        tags=tuple(tuple(tag) for tag in auth["tags"]),
        content=auth["content"],
        sig=auth["sig"],
    ))


def test_subscription_is_narrow_and_live_owner_event_is_verified() -> None:
    gateway = _gateway()
    request = build_subscription(gateway)
    assert request == [
        "REQ",
        "protocol-ppl-01",
        {
            "authors": [secret_to_pubkey((1).to_bytes(32, "big"))],
            "#h": [CHANNEL],
            "kinds": [9],
            "limit": 1,
        },
    ]
    connection = _FakeConnection(_event())
    observation = asyncio.run(
        observe_connection(connection, gateway=gateway, secret=(2).to_bytes(32, "big"), timeout_seconds=5)
    )
    assert observation.code == "LIVE_VERIFIED_EVENT_OBSERVED"
    assert observation.auth_accepted
    assert observation.subscription_sent
    assert observation.events_verified == 1
    assert connection.sent[0][0] == "AUTH"
    assert connection.sent[1] == request


def test_forged_live_event_is_rejected_and_never_verified() -> None:
    connection = _FakeConnection(_event(), forged=True)
    observation = asyncio.run(
        observe_connection(connection, gateway=_gateway(), secret=(2).to_bytes(32, "big"), timeout_seconds=5)
    )
    assert observation.code == "LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT"
    assert observation.events_received == 1
    assert observation.events_verified == 0
    assert "EVENT_SIGNATURE_UNVERIFIED" in observation.rejected_event_codes


def test_verified_event_callback_runs_only_after_gateway_admission() -> None:
    received: list[object] = []
    connection = _FakeConnection(_event(content="untrusted text"))
    observation = asyncio.run(
        observe_connection(
            connection,
            gateway=_gateway(),
            secret=(2).to_bytes(32, "big"),
            timeout_seconds=5,
            verified_handler=received.append,
        )
    )
    assert observation.code == "LIVE_VERIFIED_EVENT_OBSERVED"
    assert len(received) == 1


def test_live_window_can_receive_event_after_eose() -> None:
    connection = _FakeConnection(_event(content="after eose"), event_after_eose=True)
    observation = asyncio.run(
        observe_connection(
            connection,
            gateway=_gateway(),
            secret=(2).to_bytes(32, "big"),
            timeout_seconds=2,
            wait_after_eose_seconds=1,
        )
    )
    assert observation.code == "LIVE_VERIFIED_EVENT_OBSERVED"
    assert observation.eose_seen
    assert observation.events_verified == 1


def test_cli_does_not_treat_no_verified_event_as_success(monkeypatch, capsys) -> None:
    monkeypatch.setenv("PROTOCOL_LIVE_RELAY_LATCH", "1")
    monkeypatch.setattr(live_relay, "load_live_identity", lambda *_args: object())
    monkeypatch.setattr(live_relay, "build_live_gateway", lambda *_args: object())
    monkeypatch.setattr(live_relay, "load_owner_secret", lambda *_args: b"x" * 32)

    async def no_event(**_kwargs: object) -> live_relay.LiveRelayObservation:
        return live_relay.LiveRelayObservation(
            code="LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT",
            auth_attempted=True,
            auth_accepted=True,
            subscription_sent=True,
            eose_seen=True,
        )

    monkeypatch.setattr(live_relay, "observe_relay", no_event)

    assert live_relay.main(["--observe-once"]) == 1
    assert json.loads(capsys.readouterr().out)["code"] == "LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT"
