from __future__ import annotations

from pathlib import Path

from personal.protocol.runtime.protocol_buzz_transport import (
    BuzzTextEvent,
    ProtocolBuzzTransport,
)
from personal.protocol.runtime.protocol_buzz_verifier import (
    NostrEvent,
    _G,
    _N,
    _point_mul,
    _tagged_hash,
    compute_event_id,
    make_buzz_event_verifier,
    parse_nostr_event,
    verify_nip_oa_auth,
    verify_nostr_event,
)
from personal.protocol.runtime.protocol_supervisor import ProtocolSupervisor
from personal.protocol.runtime.protocol_audit import InMemoryAuditSink


ROOT = Path(__file__).resolve().parents[1]
RELAY = "wss://protocol.communities.buzz.xyz"
PPL_PUBKEY = "b25e4ae88ddfc65541112a5e15e2741f527e42a30da72e20c11c1cf9481913aa"
COMMAND_UUID = "96ba4018-8533-4534-adbd-96ea546b0125"
NOW = 1_700_000_000
OWNER_PUBKEY = "79be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"


def _sign_for_fixture(message: bytes, secret: int = 1) -> str:
    """Use fixed test-only key material to create deterministic BIP-340 data."""

    public_point = _point_mul(_G, secret)
    assert public_point is not None
    adjusted_secret = secret if public_point[1] % 2 == 0 else _N - secret
    adjusted = adjusted_secret.to_bytes(32, "big")
    public_x = public_point[0].to_bytes(32, "big")
    aux = bytes(32)
    masked = bytes(
        left ^ right
        for left, right in zip(adjusted, _tagged_hash("BIP0340/aux", aux))
    )
    nonce = int.from_bytes(
        _tagged_hash("BIP0340/nonce", masked + public_x + message),
        "big",
    ) % _N
    assert nonce != 0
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


def _owner_event(*, tags: tuple[tuple[str, ...], ...] = (("h", COMMAND_UUID),)) -> NostrEvent:
    unsigned = NostrEvent(
        event_id="0" * 64,
        pubkey=OWNER_PUBKEY,
        created_at=NOW,
        kind=1,
        tags=tags,
        content="hello",
        sig="0" * 128,
    )
    event_id = compute_event_id(unsigned)
    return NostrEvent(
        event_id=event_id,
        pubkey=OWNER_PUBKEY,
        created_at=NOW,
        kind=1,
        tags=tags,
        content="hello",
        sig=_sign_for_fixture(bytes.fromhex(event_id)),
    )


def _raw(event: NostrEvent, **overrides: object) -> BuzzTextEvent:
    value: dict[str, object] = {
        "event_id": event.event_id,
        "relay_url": RELAY,
        "community_id": "protocol",
        "agent_id": "PPL-01",
        "agent_pubkey": PPL_PUBKEY,
        "channel_uuid": COMMAND_UUID,
        "content": event.content,
        "sender_pubkey": "forged-raw-field",
        "sender_role": "agent",
        "signature_verified": False,
        "owner_attested": False,
        "issued_at": event.created_at,
        "received_at": NOW,
        "nonce": "delivery-1",
        "config_digest": "a" * 64,
        "nostr_id": event.event_id,
        "nostr_pubkey": event.pubkey,
        "nostr_created_at": event.created_at,
        "nostr_kind": event.kind,
        "nostr_tags": event.tags,
        "nostr_sig": event.sig,
    }
    value.update(overrides)
    return BuzzTextEvent(**value)  # type: ignore[arg-type]


def test_bip340_and_nostr_event_verification_accept_known_signed_event() -> None:
    event = _owner_event()

    assert verify_nostr_event(event)

    mutated = NostrEvent(
        event_id=event.event_id,
        pubkey=event.pubkey,
        created_at=event.created_at,
        kind=event.kind,
        tags=event.tags,
        content="tampered",
        sig=event.sig,
    )
    assert not verify_nostr_event(mutated)


def test_native_nostr_parser_is_exact_and_fail_closed() -> None:
    event = _owner_event()
    payload = {
        "id": event.event_id,
        "pubkey": event.pubkey,
        "created_at": event.created_at,
        "kind": event.kind,
        "tags": [list(tag) for tag in event.tags],
        "content": event.content,
        "sig": event.sig,
    }

    parsed = parse_nostr_event(payload)

    assert parsed == event
    for invalid in (
        {},
        {**payload, "extra": "reject"},
        {**payload, "tags": "not-a-list"},
        {**payload, "tags": [["h", 123]]},
    ):
        try:
            parse_nostr_event(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid Nostr payload was accepted")


def test_nip_oa_vector_and_invalid_conditions() -> None:
    event = NostrEvent(
        event_id="d892a65e7677e0554ebb70ee16deeb6a0727dba46450fb4bc001291d7bff971b",
        pubkey="c6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5",
        created_at=1713956400,
        kind=1,
        tags=(
            (
                "auth",
                OWNER_PUBKEY,
                "kind=1&created_at<1713957000",
                "8b7df2575caf0a108374f8471722b233c53f9ff827a8b0f91861966c3b9dd5cb2e189eae9f49d72187674c2f5bd244145e10ff86c9f257ffe65a1ee5f108b369",
            ),
        ),
        content="owner-attested agent event",
        sig="7fd38992b70b5e9e113644e51b4c8ee2227f3bdd402b1855f8786c0600394ab3ec2621742a7bad0b0000b93d4d1ae6e39525f286a3c1029f43f46c3359a6c76f",
    )

    assert verify_nostr_event(event)
    assert verify_nip_oa_auth(event, OWNER_PUBKEY)
    assert not verify_nip_oa_auth(
        NostrEvent(
            event_id=event.event_id,
            pubkey=event.pubkey,
            created_at=event.created_at,
            kind=event.kind,
            tags=(("auth", OWNER_PUBKEY, "kind=01", event.tags[0][3]),),
            content=event.content,
            sig=event.sig,
        ),
        OWNER_PUBKEY,
    )
    assert not verify_nip_oa_auth(
        NostrEvent(
            event_id=event.event_id,
            pubkey=event.pubkey,
            created_at=event.created_at,
            kind=event.kind,
            tags=event.tags + (event.tags[0],),
            content=event.content,
            sig=event.sig,
        ),
        OWNER_PUBKEY,
    )


def test_bound_buzz_verifier_ignores_forged_raw_trust_fields() -> None:
    event = _owner_event()
    verifier = make_buzz_event_verifier(
        relay_url=RELAY,
        community_id="protocol",
        agent_id="PPL-01",
        agent_pubkey=PPL_PUBKEY,
        owner_pubkey=OWNER_PUBKEY,
        expected_config_digest="a" * 64,
    )
    verified = verifier(_raw(event))

    assert verified is not None
    assert verified.sender_pubkey == OWNER_PUBKEY
    assert verified.sender_role == "owner"
    assert verified.content == "hello"


def test_bound_buzz_verifier_rejects_wrong_channel_or_signature() -> None:
    event = _owner_event()
    verifier = make_buzz_event_verifier(
        relay_url=RELAY,
        community_id="protocol",
        agent_id="PPL-01",
        agent_pubkey=PPL_PUBKEY,
        owner_pubkey=OWNER_PUBKEY,
        expected_config_digest="a" * 64,
    )

    wrong_channel = verifier(_raw(event, channel_uuid="not-the-h-tag"))
    bad_signature = verifier(_raw(event, nostr_sig="0" * 128))

    assert wrong_channel is None
    assert bad_signature is None


def test_real_verifier_reaches_disabled_supervisor_only_after_crypto_checks() -> None:
    event = _owner_event()
    verifier = make_buzz_event_verifier(
        relay_url=RELAY,
        community_id="protocol",
        agent_id="PPL-01",
        agent_pubkey=PPL_PUBKEY,
        owner_pubkey=OWNER_PUBKEY,
        expected_config_digest="a" * 64,
    )
    transport = ProtocolBuzzTransport(
        ProtocolSupervisor(ROOT),
        enabled=True,
        audit_sink=InMemoryAuditSink(),
        clock=lambda: NOW,
        event_verifier=verifier,
    )

    result = transport.ingest(_raw(event), lambda _message: None)

    assert result.decision.code == "PROTOCOL_SUPERVISOR_DISABLED"
    assert not result.routed
