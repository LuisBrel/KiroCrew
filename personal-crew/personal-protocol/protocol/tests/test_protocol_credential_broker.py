from __future__ import annotations

from pathlib import Path

from personal.protocol.runtime.protocol_credential_broker import (
    CredentialBinding,
    ProtocolCredentialBroker,
)


ROOT = Path(__file__).resolve().parents[1]


def test_broker_is_disabled_and_returns_no_secret_value_by_default() -> None:
    broker = ProtocolCredentialBroker()

    decision = broker.authorize(
        agent_id="RES-01",
        capability_id="citation_verification",
        server_id="citation-verify",
        credential_id="api_key",
    )

    assert decision.code == "CREDENTIAL_BROKER_DISABLED"
    assert decision.allowed is False
    assert not hasattr(decision, "secret")


def test_enabled_broker_requires_exact_agent_capability_server_and_key() -> None:
    binding = CredentialBinding(
        agent_id="RES-01",
        capability_id="citation_verification",
        server_id="citation-verify",
        allowed_keys=frozenset({"public_api_key"}),
        enabled=True,
    )
    broker = ProtocolCredentialBroker((binding,), enabled=True)

    allowed = broker.authorize(
        agent_id="RES-01",
        capability_id="citation_verification",
        server_id="citation-verify",
        credential_id="public_api_key",
    )
    wrong_agent = broker.authorize(
        agent_id="PPL-01",
        capability_id="citation_verification",
        server_id="citation-verify",
        credential_id="public_api_key",
    )
    wrong_key = broker.authorize(
        agent_id="RES-01",
        capability_id="citation_verification",
        server_id="citation-verify",
        credential_id="private_key",
    )

    assert allowed.code == "CREDENTIAL_ACCESS_AUTHORIZED"
    assert wrong_agent.code == "CREDENTIAL_SCOPE_NOT_DECLARED"
    assert wrong_key.code == "CREDENTIAL_NOT_ALLOWLISTED"


def test_side_effect_credential_binding_stays_denied_by_latch() -> None:
    binding = CredentialBinding(
        agent_id="MEM-01",
        capability_id="memory_write",
        server_id="memory-tracker",
        allowed_keys=frozenset({"write_token"}),
        enabled=True,
        side_effect=True,
    )
    broker = ProtocolCredentialBroker((binding,), enabled=True)

    decision = broker.authorize(
        agent_id="MEM-01",
        capability_id="memory_write",
        server_id="memory-tracker",
        credential_id="write_token",
    )

    assert decision.code == "CREDENTIAL_SIDE_EFFECTS_DISABLED"
    assert not decision.allowed


def test_repository_binding_manifest_is_empty_and_deny_by_default() -> None:
    broker = ProtocolCredentialBroker.from_yaml(
        ROOT / "runtime" / "credential_bindings.yaml",
        enabled=True,
    )

    decision = broker.authorize(
        agent_id="PPL-01",
        capability_id="anything",
        server_id="anything",
        credential_id="anything",
    )

    assert decision.code == "CREDENTIAL_SCOPE_NOT_DECLARED"
