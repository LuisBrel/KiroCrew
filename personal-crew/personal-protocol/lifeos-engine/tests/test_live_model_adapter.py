import json
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.live_model import (
    HTTPSJSONResponse,
    OPENAI_RESPONSES_ENDPOINT,
    LiveModelTransportError,
    parse_https_json_response,
    normalize_openai_endpoint,
    validate_resolved_addresses,
)
from runtime.model_grants import ModelGrantBudgetError, ModelGrantError
from runtime.model_provider import (
    ModelBudgetError,
    ModelProtocolError,
    ModelRefusalError,
    ModelRunBudget,
    ProviderPolicyError,
    ProviderUnavailable,
    RetryableModelError,
)

ROOT = Path(__file__).resolve().parents[1]
SECRET = "fixture-test-secret-not-persisted-71d5"


def journal_payload():
    return {
        "summary": "The user reported a difficult day.",
        "proposals": [
            {
                "statement": "The user explicitly described the day as difficult.",
                "proposal_type": "fact",
                "confidence": 0.9,
                "needs_confirmation": False,
            }
        ],
        "questions": [],
    }


def success_response(payload=None, *, request_id="req_safe_1"):
    value = payload or journal_payload()
    body = {
        "id": "resp_safe_1",
        "status": "completed",
        "output": [
            {
                "id": "msg_safe_1",
                "type": "message",
                "role": "assistant",
                "content": [
                    {
                        "type": "output_text",
                        "text": json.dumps(value, separators=(",", ":")),
                    }
                ],
            }
        ],
        "usage": {"input_tokens": 20, "output_tokens": 30, "total_tokens": 50},
    }
    return HTTPSJSONResponse(
        200,
        {"x-request-id": request_id, "content-type": "application/json"},
        json.dumps(body).encode(),
    )


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post_json(self, endpoint, *, headers, body, timeout_seconds, max_response_bytes):
        self.calls.append(
            {
                "endpoint": endpoint,
                "headers": dict(headers),
                "body": bytes(body),
                "timeout_seconds": timeout_seconds,
                "max_response_bytes": max_response_bytes,
            }
        )
        if not self.responses:
            raise AssertionError("unexpected live transport call")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def activation(*, contracts=("journal_interpretation",), max_retries=1):
    return {
        "model_id": "reviewed-deployment-model",
        "endpoint": OPENAI_RESPONSES_ENDPOINT,
        "secret_ref": "openai_api",
        "allowed_contracts": list(contracts),
        "input_usd_per_million": 1.0,
        "output_usd_per_million": 2.0,
        "pricing_verified_at": datetime.now(timezone.utc).isoformat(),
        "max_input_tokens": 4096,
        "max_output_tokens": 1024,
        "timeout_seconds": 5.0,
        "max_retries": max_retries,
        "max_response_bytes": 1_000_000,
        "safety_identifier": "a" * 64,
    }


def runtime_with_live(tmp_path, monkeypatch, transport, *, fixtures=None, activation_value=None, sleep=None):
    monkeypatch.setenv("LIFEOS_TEST_OPENAI_KEY", SECRET)
    return build_runtime(
        ROOT,
        tmp_path / "lifeos.db",
        storage_backend="encrypted_memory",
        passphrase="test-live-model-database-passphrase",
        model_fixtures=fixtures,
        model_secret_allowlist={"openai_api": "LIFEOS_TEST_OPENAI_KEY"},
        allow_live_model_network=True,
        live_model_activations={
            "openai_responses": activation_value or activation()
        },
        live_model_transports={"openai_responses": transport},
        model_sleep=sleep,
    )


def grant(runtime, *, grantee="reflection_companion", fallback=False, max_requests=10,
          max_cost=1.0, sensitivity="private", contracts=None):
    return runtime.services.create_model_provider_grant(
        grantee,
        ["openai_responses"],
        list(contracts or ["journal_interpretation"]),
        sensitivity_ceiling=sensitivity,
        ttl_seconds=3600,
        max_requests_total=max_requests,
        max_requests_per_minute=max_requests,
        max_cost_usd=max_cost,
        allow_offline_fallback=fallback,
        principal="user",
    )


def run_journal(runtime, grant_id, *, agent="reflection_companion", fallback=False):
    return runtime.services.model_interpret_journal(
        "Private journal marker 5aa2",
        provider_id="openai_responses",
        allow_offline_fallback=fallback,
        agent_id=agent,
        grant_id=grant_id,
    )



@pytest.mark.parametrize(
    "raw,error",
    [
        (b"HTTP/1.1 302 Found\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}", ProviderPolicyError),
        (b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n{}", LiveModelTransportError),
        (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 2\r\n\r\n{}", ProviderPolicyError),
        (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Encoding: gzip\r\nContent-Length: 2\r\n\r\n{}", ProviderPolicyError),
        (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\nContent-Length: 3\r\n\r\n{}", LiveModelTransportError),
        (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\nTransfer-Encoding: chunked\r\n\r\n{}", LiveModelTransportError),
        (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\nZ\r\n", LiveModelTransportError),
    ],
)
def test_https_response_parser_rejects_ambiguous_or_unsafe_framing(raw, error):
    with pytest.raises(error):
        parse_https_json_response(BytesIO(raw), max_bytes=4096)


def test_https_response_parser_accepts_bounded_json():
    raw=(
        b"HTTP/1.1 200 OK\r\nContent-Type: application/json; charset=utf-8\r\n"
        b"Content-Length: 2\r\nX-Request-Id: req_safe\r\n\r\n{}"
    )
    response=parse_https_json_response(BytesIO(raw),max_bytes=4096)
    assert response.status_code==200
    assert response.body==b"{}"
    assert response.headers["x-request-id"]=="req_safe"

def test_default_distribution_does_not_activate_network_from_api_key(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", SECRET)
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        state = runtime.services.model_status()
        provider = next(x for x in state["providers"] if x["provider_id"] == "openai_responses")
        assert provider["status"] == "disabled"
        assert provider["backend_installed"] is False
        assert provider["network_access"] is False
        with pytest.raises(ProviderUnavailable, match="disabled"):
            runtime.services.model_gateway.run(
                contract="journal_interpretation",
                prompt="test",
                provider_id="openai_responses",
            )


def test_activation_requires_explicit_network_authorization(tmp_path):
    with pytest.raises(ProviderPolicyError, match="explicit runtime network"):
        build_runtime(
            ROOT,
            tmp_path / "lifeos.db",
            storage_backend="encrypted_memory",
            passphrase="test-live-model-database-passphrase",
            live_model_activations={"openai_responses": activation()},
        )


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://api.openai.com/v1/responses",
        "https://api.openai.com:444/v1/responses",
        "https://api.openai.com/v1/responses?x=1",
        "https://api.openai.com/v1/responses#x",
        "https://user@api.openai.com/v1/responses",
        "https://example.com/v1/responses",
        "https://api.openai.com/v1/chat/completions",
        "https://API.OPENAI.COM/v1/responses",
        "https://api.openai.com:443/v1/responses",
    ],
)
def test_endpoint_allowlist_is_exact(endpoint):
    with pytest.raises(ProviderPolicyError):
        normalize_openai_endpoint(endpoint)
    assert normalize_openai_endpoint(OPENAI_RESPONSES_ENDPOINT)[0] == OPENAI_RESPONSES_ENDPOINT


def test_dns_rejects_any_non_public_answer():
    with pytest.raises(ProviderPolicyError, match="non-public"):
        validate_resolved_addresses(["93.184.216.34", "127.0.0.1"])
    assert validate_resolved_addresses(["93.184.216.34"]) == ("93.184.216.34",)


def test_success_request_is_storeless_toolless_strict_and_audited(tmp_path, monkeypatch):
    transport = FakeTransport([success_response()])
    with runtime_with_live(tmp_path, monkeypatch, transport) as runtime:
        grant_id = grant(runtime)
        result = run_journal(runtime, grant_id)
        assert result["provider_id"] == "openai_responses"
        assert result["agent_id"] == "reflection_companion"
        assert result["grant_id"] == grant_id
        call = transport.calls[0]
        request = json.loads(call["body"])
        assert call["endpoint"] == OPENAI_RESPONSES_ENDPOINT
        assert call["headers"]["Authorization"] == f"Bearer {SECRET}"
        assert request["store"] is False
        assert request["stream"] is False
        assert request["background"] is False
        assert "tools" not in request
        assert "conversation" not in request
        assert "previous_response_id" not in request
        fmt = request["text"]["format"]
        assert fmt["type"] == "json_schema"
        assert fmt["strict"] is True
        assert fmt["schema"]["additionalProperties"] is False
        audit = runtime.store.get(result["audit_id"])["payload"]
        assert audit["remote_store_requested"] is False
        assert audit["tools_requested"] is False
        assert audit["stream_requested"] is False
        assert audit["background_requested"] is False
        assert audit["raw_response_persisted"] is False
        assert audit["provider_request_id"] == "req_safe_1"
        assert audit["provider_response_id"] == "resp_safe_1"
        assert audit["client_request_id"]
        reservations = runtime.services.model_provider_grants()
        assert any(row["object_type"] == "model_provider_reservation" for row in reservations)
    raw = (tmp_path / "lifeos.db").read_bytes()
    assert SECRET.encode() not in raw
    assert b"Private journal marker 5aa2" not in raw


def test_live_call_requires_agent_bound_grant(tmp_path, monkeypatch):
    transport = FakeTransport([success_response()])
    with runtime_with_live(tmp_path, monkeypatch, transport) as runtime:
        with pytest.raises(ProviderPolicyError, match="agent-bound grant"):
            runtime.services.model_gateway.run(
                contract="journal_interpretation",
                prompt="test",
                provider_id="openai_responses",
                sensitivity="private",
            )
        assert transport.calls == []


def test_wrong_agent_contract_and_sensitivity_fail_before_transport(tmp_path, monkeypatch):
    transport = FakeTransport([success_response()])
    with runtime_with_live(tmp_path, monkeypatch, transport) as runtime:
        grant_id = grant(runtime, sensitivity="private")
        with pytest.raises(ModelGrantError, match="does not belong"):
            run_journal(runtime, grant_id, agent="life_orchestrator")
        with pytest.raises(ModelGrantError, match="sensitivity"):
            runtime.services.model_gateway.run(
                contract="journal_interpretation",
                prompt="test",
                provider_id="openai_responses",
                agent_id="reflection_companion",
                grant_id=grant_id,
                sensitivity="restricted",
            )
        with pytest.raises(ModelGrantError, match="contract"):
            runtime.services.model_gateway.run(
                contract="reflection_response",
                prompt="test",
                context={"requested_mode": "reflect"},
                provider_id="openai_responses",
                agent_id="reflection_companion",
                grant_id=grant_id,
                sensitivity="private",
            )
        assert transport.calls == []


def test_revocation_and_request_budget_fail_closed(tmp_path, monkeypatch):
    transport = FakeTransport([success_response()])
    with runtime_with_live(tmp_path, monkeypatch, transport) as runtime:
        grant_id = grant(runtime, max_requests=1)
        run_journal(runtime, grant_id)
        with pytest.raises(ModelGrantBudgetError, match="request budget"):
            run_journal(runtime, grant_id)
        runtime.services.revoke_model_provider_grant(grant_id, principal="user")
        with pytest.raises(ModelGrantError, match="not active"):
            run_journal(runtime, grant_id)
        assert len(transport.calls) == 1


def test_refusal_and_incomplete_outputs_never_fallback(tmp_path, monkeypatch):
    refusal = HTTPSJSONResponse(
        200,
        {"content-type": "application/json"},
        json.dumps({
            "id":"resp_refuse","status":"completed","output":[{
                "id":"msg_refuse","type":"message","role":"assistant",
                "content":[{"type":"refusal","refusal":"cannot comply"}]
            }],"usage":{"input_tokens":1,"output_tokens":1,"total_tokens":2}
        }).encode(),
    )
    incomplete = HTTPSJSONResponse(
        200,
        {"content-type": "application/json"},
        json.dumps({
            "id":"resp_short","status":"incomplete",
            "incomplete_details":{"reason":"max_output_tokens"},
            "output":[],"usage":{"input_tokens":1,"output_tokens":1,"total_tokens":2}
        }).encode(),
    )
    for response, error in [(refusal, ModelRefusalError), (incomplete, ModelBudgetError)]:
        transport = FakeTransport([response])
        with runtime_with_live(
            tmp_path / str(error.__name__), monkeypatch, transport,
            fixtures={"journal_interpretation": journal_payload()},
        ) as runtime:
            grant_id = grant(runtime, fallback=True)
            with pytest.raises(error):
                run_journal(runtime, grant_id, fallback=True)
            assert len(transport.calls) == 1
            fixture_backend = runtime.services.model_gateway.backends["fixture"]
            assert fixture_backend.calls == []


def test_tool_output_and_malformed_contract_are_rejected(tmp_path, monkeypatch):
    tool = HTTPSJSONResponse(
        200,
        {"content-type": "application/json"},
        json.dumps({
            "id":"resp_tool","status":"completed",
            "output":[{"id":"call_1","type":"function_call","name":"x","arguments":"{}"}],
            "usage":{"input_tokens":1,"output_tokens":1,"total_tokens":2}
        }).encode(),
    )
    malformed = success_response({"summary":"missing required fields"})
    for response, error in [(tool, ModelProtocolError), (malformed, Exception)]:
        transport = FakeTransport([response])
        with runtime_with_live(tmp_path / str(len(transport.calls)), monkeypatch, transport) as runtime:
            grant_id = grant(runtime)
            with pytest.raises(error):
                run_journal(runtime, grant_id)


def test_retry_after_is_bounded_and_spend_limit_is_not_retried(tmp_path, monkeypatch):
    waits=[]
    rate = HTTPSJSONResponse(
        429,
        {"retry-after":"99", "content-type":"application/json"},
        json.dumps({"error":{"type":"rate_limit_error","code":"rate_limit_exceeded"}}).encode(),
    )
    transport=FakeTransport([rate, success_response()])
    with runtime_with_live(tmp_path / "retry", monkeypatch, transport, sleep=waits.append) as runtime:
        grant_id=grant(runtime)
        result=run_journal(runtime,grant_id)
        assert result["attempts"]==2
        assert waits==[30.0]
    spend = HTTPSJSONResponse(
        429,
        {"retry-after":"1", "content-type":"application/json"},
        json.dumps({"error":{"type":"billing_error","code":"insufficient_quota"}}).encode(),
    )
    transport=FakeTransport([spend, success_response()])
    with runtime_with_live(tmp_path / "spend", monkeypatch, transport, sleep=waits.append) as runtime:
        grant_id=grant(runtime)
        with pytest.raises(ProviderPolicyError, match="insufficient_quota"):
            run_journal(runtime,grant_id)
        assert len(transport.calls)==1


def test_offline_fallback_requires_run_budget_and_grant_permission(tmp_path, monkeypatch):
    unavailable = RetryableModelError("temporary")
    fixtures={"journal_interpretation": journal_payload()}
    # Run budget permits fallback, but the grant does not.
    transport=FakeTransport([unavailable, RetryableModelError("temporary")])
    with runtime_with_live(tmp_path / "denied", monkeypatch, transport, fixtures=fixtures) as runtime:
        grant_id=grant(runtime, fallback=False)
        with pytest.raises(RetryableModelError):
            run_journal(runtime,grant_id,fallback=True)
    # Both permit fallback.
    transport=FakeTransport([RetryableModelError("temporary"), RetryableModelError("temporary")])
    with runtime_with_live(tmp_path / "allowed", monkeypatch, transport, fixtures=fixtures) as runtime:
        grant_id=grant(runtime, fallback=True)
        result=run_journal(runtime,grant_id,fallback=True)
        assert result["fallback_used"] is True
        assert result["provider_id"] == "fixture"


def test_dispatcher_binds_agent_and_user_controls_grant(tmp_path, monkeypatch):
    transport=FakeTransport([success_response()])
    with runtime_with_live(tmp_path, monkeypatch, transport) as runtime:
        created=runtime.dispatcher.dispatch(
            "permission_controller",
            "create_model_provider_grant",
            grantee="reflection_companion",
            provider_ids=["openai_responses"],
            allowed_contracts=["journal_interpretation"],
            sensitivity_ceiling="private",
            principal="user",
        ).result
        result=runtime.dispatcher.dispatch(
            "reflection_companion",
            "model_interpret_journal",
            text="private",
            provider_id="openai_responses",
            grant_id=created,
        ).result
        assert result["agent_id"] == "reflection_companion"
        with pytest.raises(PermissionError):
            runtime.dispatcher.dispatch(
                "permission_controller",
                "revoke_model_provider_grant",
                grant_id=created,
                principal="agent",
            )
        runtime.dispatcher.dispatch(
            "permission_controller",
            "revoke_model_provider_grant",
            grant_id=created,
            principal="user",
        )


def test_activation_contract_and_pricing_are_fail_closed(tmp_path):
    bad=activation(); bad["endpoint"]="https://example.com/v1/responses"
    with pytest.raises(ProviderPolicyError):
        build_runtime(
            ROOT,tmp_path/"bad.db",storage_backend="encrypted_memory",passphrase="test-live-model-database-passphrase",allow_live_model_network=True,
            live_model_activations={"openai_responses":bad},
        )
    stale=activation(); stale["pricing_verified_at"]="2020-01-01T00:00:00+00:00"
    with pytest.raises(ProviderPolicyError,match="stale"):
        build_runtime(
            ROOT,tmp_path/"stale.db",storage_backend="encrypted_memory",passphrase="test-live-model-database-passphrase",allow_live_model_network=True,
            live_model_activations={"openai_responses":stale},
        )


def test_live_activation_requires_encrypted_canonical_store(tmp_path):
    with pytest.raises(Exception, match="encrypted canonical store"):
        build_runtime(
            ROOT,
            tmp_path / "plain.db",
            allow_live_model_network=True,
            live_model_activations={"openai_responses": activation()},
        )


def test_live_transport_without_activation_and_backend_replacement_are_rejected(tmp_path, monkeypatch):
    transport = FakeTransport([success_response()])
    with pytest.raises(ProviderPolicyError, match="matching reviewed activation"):
        build_runtime(
            ROOT,
            tmp_path / "orphan.db",
            storage_backend="encrypted_memory",
            passphrase="test-live-model-database-passphrase",
            allow_live_model_network=True,
            live_model_transports={"openai_responses": transport},
        )
    from runtime.model_provider import FixtureModelBackend
    monkeypatch.setenv("LIFEOS_TEST_OPENAI_KEY", SECRET)
    with pytest.raises(ProviderPolicyError, match="cannot be replaced"):
        build_runtime(
            ROOT,
            tmp_path / "replace.db",
            storage_backend="encrypted_memory",
            passphrase="test-live-model-database-passphrase",
            allow_live_model_network=True,
            model_secret_allowlist={"openai_api": "LIFEOS_TEST_OPENAI_KEY"},
            live_model_activations={"openai_responses": activation()},
            model_backends={"openai_responses": FixtureModelBackend({})},
        )


def test_fallback_audit_links_live_reservation_and_charges_attempt(tmp_path, monkeypatch):
    transport = FakeTransport([
        RetryableModelError("temporary"), RetryableModelError("temporary")
    ])
    fixtures = {"journal_interpretation": journal_payload()}
    with runtime_with_live(tmp_path, monkeypatch, transport, fixtures=fixtures) as runtime:
        grant_id = grant(runtime, fallback=True)
        result = run_journal(runtime, grant_id, fallback=True)
        assert result["fallback_used"] is True
        assert result["reservation_id"] is not None
        assert result["cost_usd"] > 0
        audit = runtime.store.get(result["audit_id"])["payload"]
        assert audit["reservation_id"] == result["reservation_id"]
        assert audit["cost_usd"] == result["cost_usd"]
        reservation = runtime.store.get(result["reservation_id"])["payload"]
        assert reservation["status"] == "unavailable"
        assert reservation["actual_cost_usd"] > 0
        raw = (tmp_path / "lifeos.db").read_bytes()
        assert b"Private journal marker 5aa2" not in raw
