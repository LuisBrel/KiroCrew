from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.dispatcher import DispatchError
from runtime.encrypted_store import EncryptedLifeStore
from runtime.model_contracts import ContractError
from runtime.model_provider import (
    BackendResponse,
    CallableModelBackend,
    CircuitBreaker,
    CircuitOpenError,
    EnvironmentSecretResolver,
    FixtureModelBackend,
    ModelBudgetError,
    ModelGateway,
    ModelRunBudget,
    ProviderDescriptor,
    ProviderUnavailable,
    RetryableModelError,
)
from runtime.services import LifeOSServices, ServiceError
from runtime.store import LifeStore

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "model-runtime-encrypted-store-passphrase"


def journal_fixture() -> dict:
    return {
        "summary": "Luis reported one difficult study session.",
        "proposals": [
            {
                "statement": "Luis felt frustrated during the session.",
                "proposal_type": "emotion_state",
                "confidence": 0.92,
                "needs_confirmation": False,
            }
        ],
        "questions": ["Was the task unclear, difficult, or both?"],
    }


def reflection_fixture(mode: str = "reflect") -> dict:
    return {
        "mode": mode,
        "observations": ["You described delaying the assignment."],
        "inferences": [
            {"text": "Task ambiguity may have contributed.", "confidence": 0.55}
        ],
        "alternatives": ["Fatigue or competing priorities may also explain it."],
        "next_steps": ["Define a ten-minute first action."],
        "safety": {
            "high_stakes": False,
            "escalation_needed": False,
            "note": "No high-stakes signal in the bounded text.",
        },
    }


def calibration_fixture(domain: str = "study_preferences") -> dict:
    return {
        "question": "When structure helps, do you prefer it in the plan or in the task itself?",
        "target_domain": domain,
        "reason": "Current evidence does not separate two forms of structure.",
        "uncertainty": 0.7,
        "relevance": 0.8,
        "sensitivity": "private",
    }


def luis_b_fixture(evidence_id: str, *, confirmation: bool = True) -> dict:
    return {
        "claim": "Luis may prefer a clearly defined first action before studying.",
        "domain": "study_preferences",
        "epistemic_type": "inferred",
        "confidence": 0.72,
        "evidence_ids": [evidence_id],
        "requires_confirmation": confirmation,
    }


def knowledge_fixture(source_id: str = "source-1") -> dict:
    return {
        "title": "Feedback loops across domains",
        "claims": ["Feedback changes subsequent system behavior."],
        "domains": ["systems", "biology"],
        "sources": [
            {
                "source_id": source_id,
                "claim_support": "The bounded source describes feedback control.",
                "quality": 0.9,
            }
        ],
        "limitations": ["The analogy does not imply identical mechanisms."],
        "transfer_links": [
            {
                "domain": "learning",
                "connection": "Assessment feedback can alter later practice.",
                "break_condition": "Human motivation is not a simple linear controller.",
            }
        ],
        "confidence": 0.83,
    }


def contradiction_fixture(a: str, b: str) -> dict:
    return {
        "claim_a_id": a,
        "claim_b_id": b,
        "reason": "The statements concern different time periods.",
        "relationship": "temporal_change",
        "confidence": 0.84,
    }


def audit_rows(store) -> list[dict]:
    return store.query(["model_run_record"], max_sensitivity="ordinary", limit=100)


def test_default_provider_is_disabled_and_failure_is_metadata_only_audited(tmp_path):
    secret_prompt = "DO-NOT-PERSIST-PROMPT-9b7a"
    secret_context = "DO-NOT-PERSIST-CONTEXT-31c2"
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        with pytest.raises(ProviderUnavailable, match="disabled"):
            runtime.services.model_gateway.run(
                contract="journal_interpretation",
                prompt=secret_prompt,
                context={"private": secret_context},
            )
        rows = audit_rows(runtime.store)
        assert len(rows) == 1
        payload = rows[0]["payload"]
        assert payload["status"] == "error"
        assert payload["requested_provider"] == "disabled"
        assert payload["raw_prompt_persisted"] is False
        assert payload["raw_context_persisted"] is False
        assert payload["raw_output_persisted"] is False
        assert payload["credentials_persisted"] is False
        serialized = json.dumps(payload, sort_keys=True)
        assert secret_prompt not in serialized
        assert secret_context not in serialized


def test_offline_fallback_is_explicit_and_structured(tmp_path):
    fixtures = {"journal_interpretation": journal_fixture()}
    with build_runtime(ROOT, tmp_path / "lifeos.db", model_fixtures=fixtures) as runtime:
        with pytest.raises(ProviderUnavailable):
            runtime.services.model_interpret_journal("A difficult day")
        result = runtime.services.model_interpret_journal(
            "A difficult day", allow_offline_fallback=True
        )
        assert result["provider_id"] == "fixture"
        assert result["fallback_used"] is True
        assert result["payload"] == journal_fixture()
        rows = audit_rows(runtime.store)
        assert [row["payload"]["status"] for row in rows] == ["fallback", "error"]


def test_direct_fixture_provider_does_not_require_fallback(tmp_path):
    fixtures = {"reflection_response": reflection_fixture("challenge")}
    with build_runtime(ROOT, tmp_path / "lifeos.db", model_fixtures=fixtures) as runtime:
        result = runtime.services.model_reflect(
            "I always fail at this.", mode="challenge", provider_id="fixture"
        )
        assert result["fallback_used"] is False
        assert result["provider_id"] == "fixture"
        assert result["payload"]["mode"] == "challenge"


def test_malformed_model_output_fails_contract_and_is_not_returned(tmp_path):
    fixtures = {
        "journal_interpretation": {
            "summary": "invalid because required fields are absent",
            "proposals": [],
        }
    }
    with build_runtime(ROOT, tmp_path / "lifeos.db", model_fixtures=fixtures) as runtime:
        with pytest.raises(ContractError):
            runtime.services.model_interpret_journal(
                "text", provider_id="fixture"
            )
        row = audit_rows(runtime.store)[0]["payload"]
        assert row["status"] == "error"
        assert row["error_class"] == "ContractError"
        assert row["output_shape_sha256"] is None


def test_model_service_postvalidation_rejects_changed_scope_and_invented_ids(tmp_path):
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        evidence_id = runtime.services.submit_personal_evidence(
            "I work better when the first step is concrete."
        )["id"]
        claim_a = runtime.services.propose_luis_b_update(
            "Luis prefers concrete first actions", [evidence_id], confidence=0.9,
            domain="study_preferences", epistemic_type="explicit"
        )
        claim_b = runtime.services.propose_luis_b_update(
            "Luis sometimes explores without a fixed plan", [evidence_id], confidence=0.7,
            domain="study_preferences", epistemic_type="inferred"
        )
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend({
            "reflection_response": reflection_fixture("listen"),
            "calibration_question": calibration_fixture("unrelated_domain"),
            "luis_b_update": luis_b_fixture("invented-evidence"),
            "knowledge_synthesis": knowledge_fixture("invented-source"),
            "contradiction_candidate": contradiction_fixture("invented-a", "invented-b"),
        })
        with pytest.raises(ServiceError, match="mode"):
            runtime.services.model_reflect("x", mode="reflect", provider_id="fixture")
        with pytest.raises(ServiceError, match="target domain"):
            runtime.services.model_generate_calibration_question(
                "study_preferences", {}, provider_id="fixture"
            )
        with pytest.raises(ServiceError, match="unauthorized evidence"):
            runtime.services.model_propose_luis_b_update(
                [evidence_id], {}, provider_id="fixture"
            )
        with pytest.raises(ServiceError, match="unauthorized source"):
            runtime.services.model_synthesize_knowledge(
                [{"source_id": "source-1", "text": "bounded"}],
                provider_id="fixture",
            )
        with pytest.raises(ServiceError, match="changed claim identifiers"):
            runtime.services.model_detect_contradiction(
                claim_a, claim_b, {}, provider_id="fixture"
            )


def test_inferred_luis_b_proposal_requires_confirmation(tmp_path):
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        evidence_id = runtime.services.submit_personal_evidence("I may prefer structure")["id"]
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend(
            {"luis_b_update": luis_b_fixture(evidence_id, confirmation=False)}
        )
        with pytest.raises(ServiceError, match="require confirmation"):
            runtime.services.model_propose_luis_b_update(
                [evidence_id], {}, provider_id="fixture"
            )


def test_all_six_model_proposal_skills_validate_on_happy_path(tmp_path):
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        evidence_id = runtime.services.submit_personal_evidence(
            "I prefer a concrete first study step."
        )["id"]
        claim_a = runtime.services.propose_luis_b_update(
            "Luis prefers concrete first steps", [evidence_id], confidence=0.9,
            domain="study_preferences", epistemic_type="explicit"
        )
        claim_b = runtime.services.propose_luis_b_update(
            "Luis enjoys open exploration", [evidence_id], confidence=0.6,
            domain="study_preferences", epistemic_type="inferred"
        )
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend({
            "journal_interpretation": journal_fixture(),
            "reflection_response": reflection_fixture("reflect"),
            "calibration_question": calibration_fixture(),
            "luis_b_update": luis_b_fixture(evidence_id),
            "knowledge_synthesis": knowledge_fixture(),
            "contradiction_candidate": contradiction_fixture(claim_a, claim_b),
        })
        assert runtime.services.model_interpret_journal("x", provider_id="fixture")["payload"]
        assert runtime.services.model_reflect("x", provider_id="fixture")["payload"]
        assert runtime.services.model_generate_calibration_question(
            "study_preferences", {}, provider_id="fixture"
        )["payload"]
        assert runtime.services.model_propose_luis_b_update(
            [evidence_id], {}, provider_id="fixture"
        )["payload"]
        assert runtime.services.model_synthesize_knowledge(
            [{"source_id": "source-1", "text": "bounded"}], provider_id="fixture"
        )["payload"]
        assert runtime.services.model_detect_contradiction(
            claim_a, claim_b, {}, provider_id="fixture"
        )["payload"]
        # Proposal skills do not create identity/knowledge objects themselves.
        assert len(runtime.store.query(["luis_b_claim"], limit=100)) == 2
        assert not runtime.store.query(["knowledge_unit"], limit=100)
        assert len(audit_rows(runtime.store)) == 6


def test_dispatcher_enforces_role_specific_model_grants(tmp_path):
    fixtures = {
        "reflection_response": reflection_fixture(),
        "knowledge_synthesis": knowledge_fixture(),
    }
    with build_runtime(ROOT, tmp_path / "lifeos.db", model_fixtures=fixtures) as runtime:
        allowed = runtime.dispatcher.dispatch(
            "reflection_companion", "model_reflect",
            text="I delayed the task", provider_id="fixture"
        )
        assert allowed.result["payload"]["mode"] == "reflect"
        with pytest.raises(DispatchError, match="not granted"):
            runtime.dispatcher.dispatch(
                "reflection_companion", "model_synthesize_knowledge",
                sources=[{"source_id": "source-1", "text": "bounded"}],
                provider_id="fixture",
            )
        with pytest.raises(DispatchError, match="not granted"):
            runtime.dispatcher.dispatch(
                "deep_researcher", "model_reflect",
                text="untrusted", provider_id="fixture"
            )


def test_budget_preflight_and_reported_usage_fail_closed(tmp_path):
    fixture = FixtureModelBackend({"journal_interpretation": journal_fixture()})
    descriptors = {
        "fixture": ProviderDescriptor(
            "fixture", "fixture-budget", status="sandbox", offline=True,
            max_input_tokens=1000, max_output_tokens=1000, max_retries=0,
        )
    }
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    try:
        gateway = ModelGateway(
            root=ROOT, store=store, descriptors=descriptors,
            backends={"fixture": fixture}, default_provider="fixture",
        )
        with pytest.raises(ModelBudgetError, match="input-token"):
            gateway.run(
                contract="journal_interpretation", prompt="x" * 500,
                budget=ModelRunBudget(max_input_tokens=5, max_output_tokens=10,
                                      max_total_tokens=15, max_attempts=1),
            )
        class ExcessUsage(FixtureModelBackend):
            def generate(self, request, *, secret):
                return BackendResponse(journal_fixture(), input_tokens=10, output_tokens=9999)
        gateway.backends["fixture"] = ExcessUsage()
        with pytest.raises(ModelBudgetError, match="reported model output"):
            gateway.run(
                contract="journal_interpretation", prompt="small",
                budget=ModelRunBudget(max_input_tokens=100, max_output_tokens=100,
                                      max_total_tokens=200, max_attempts=1),
            )
    finally:
        store.close()


def test_cost_guard_enforces_preflight_and_postflight(tmp_path):
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    descriptor = ProviderDescriptor(
        "paid", "paid-model", status="configured", offline=False,
        max_input_tokens=1000, max_output_tokens=1000,
        input_usd_per_million=1_000_000.0,
        output_usd_per_million=1_000_000.0,
        max_retries=0,
    )
    try:
        gateway = ModelGateway(
            root=ROOT, store=store, descriptors={"paid": descriptor},
            backends={"paid": FixtureModelBackend({"journal_interpretation": journal_fixture()})},
            default_provider="paid",
        )
        with pytest.raises(ModelBudgetError, match="preflight"):
            gateway.run(
                contract="journal_interpretation", prompt="x",
                budget=ModelRunBudget(max_input_tokens=100, max_output_tokens=10,
                                      max_total_tokens=110, max_cost_usd=0.01,
                                      max_attempts=1),
            )
        class CostLiar(FixtureModelBackend):
            def generate(self, request, *, secret):
                return BackendResponse(journal_fixture(), input_tokens=1, output_tokens=1,
                                       cost_usd=10.0)
        cheap = ProviderDescriptor(
            "cheap", "cheap-model", status="configured", offline=False,
            max_input_tokens=1000, max_output_tokens=1000, max_retries=0,
        )
        gateway = ModelGateway(
            root=ROOT, store=store, descriptors={"cheap": cheap},
            backends={"cheap": CostLiar()}, default_provider="cheap",
        )
        with pytest.raises(ModelBudgetError, match="reported model cost"):
            gateway.run(
                contract="journal_interpretation", prompt="x",
                budget=ModelRunBudget(max_input_tokens=100, max_output_tokens=100,
                                      max_total_tokens=200, max_cost_usd=0.05,
                                      max_attempts=1),
            )
    finally:
        store.close()


def test_retry_and_circuit_breaker_are_bounded(tmp_path):
    class AlwaysRetry(FixtureModelBackend):
        def generate(self, request, *, secret):
            raise RetryableModelError("transient")

    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    descriptor = ProviderDescriptor(
        "unstable", "unstable-model", status="configured", offline=False,
        max_retries=1,
    )
    breaker = CircuitBreaker(failure_threshold=2, cooldown_seconds=60)
    gateway = ModelGateway(
        root=ROOT, store=store, descriptors={"unstable": descriptor},
        backends={"unstable": AlwaysRetry()}, default_provider="unstable",
        circuit_breaker=breaker,
    )
    try:
        with pytest.raises(RetryableModelError):
            gateway.run(
                contract="journal_interpretation", prompt="x",
                budget=ModelRunBudget(max_attempts=2),
            )
        assert breaker.status("unstable") == "open"
        with pytest.raises(CircuitOpenError):
            gateway.run(
                contract="journal_interpretation", prompt="x",
                budget=ModelRunBudget(max_attempts=1),
            )
    finally:
        store.close()


def test_secret_resolver_is_allowlisted_and_secret_is_not_persisted(tmp_path, monkeypatch):
    secret = "provider-secret-never-store-8d1b"
    monkeypatch.setenv("LIFEOS_TEST_PROVIDER_SECRET", secret)
    captured = {}

    def backend_call(request, supplied_secret):
        captured["secret"] = supplied_secret
        return BackendResponse(journal_fixture(), input_tokens=5, output_tokens=5, cost_usd=0)

    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    descriptor = ProviderDescriptor(
        "reviewed", "reviewed-model", status="configured", offline=False,
        secret_ref="reviewed_api_key", max_retries=0,
    )
    gateway = ModelGateway(
        root=ROOT, store=store, descriptors={"reviewed": descriptor},
        backends={"reviewed": CallableModelBackend(backend_call)},
        default_provider="reviewed",
        secret_resolver=EnvironmentSecretResolver(
            {"reviewed_api_key": "LIFEOS_TEST_PROVIDER_SECRET"}
        ),
    )
    try:
        result = gateway.run(contract="journal_interpretation", prompt="bounded")
        assert result.provider_id == "reviewed"
        assert captured["secret"] == secret
        records = audit_rows(store)
        assert records[0]["payload"]["credentials_persisted"] is False
        assert secret not in json.dumps(records, sort_keys=True)
        assert secret.encode() not in (tmp_path / "lifeos.db").read_bytes()
    finally:
        store.close()

    resolver = EnvironmentSecretResolver({})
    with pytest.raises(ProviderUnavailable, match="allow-listed"):
        resolver.resolve("agent_supplied_secret_name")


def test_encrypted_store_persists_only_metadata_audit_not_prompt_context_or_secret(tmp_path, monkeypatch):
    path = tmp_path / "lifeos.db.enc"
    secret = "live-provider-secret-64ac"
    prompt_marker = "PRIVATE-PROMPT-MARKER-551c"
    context_marker = "PRIVATE-CONTEXT-MARKER-ec9e"
    monkeypatch.setenv("LIFEOS_TEST_PROVIDER_SECRET", secret)

    def backend_call(request, supplied_secret):
        assert supplied_secret == secret
        assert context_marker in json.dumps(request.context)
        return BackendResponse(journal_fixture(), input_tokens=7, output_tokens=11, cost_usd=0)

    descriptor = ProviderDescriptor(
        "reviewed", "reviewed-model", status="configured", offline=False,
        secret_ref="reviewed_api_key", max_retries=0,
    )
    store = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    try:
        gateway = ModelGateway(
            root=ROOT, store=store, descriptors={"reviewed": descriptor},
            backends={"reviewed": CallableModelBackend(backend_call)},
            default_provider="reviewed",
            secret_resolver=EnvironmentSecretResolver(
                {"reviewed_api_key": "LIFEOS_TEST_PROVIDER_SECRET"}
            ),
        )
        result = gateway.run(
            contract="journal_interpretation", prompt=prompt_marker,
            context={"private": context_marker},
        )
        audit_id = result.audit_id
    finally:
        store.close()
    raw = path.read_bytes()
    assert prompt_marker.encode() not in raw
    assert context_marker.encode() not in raw
    assert secret.encode() not in raw
    reopened = EncryptedLifeStore(path, PASSPHRASE, ROOT)
    try:
        row = reopened.get(audit_id)
        assert row["payload"]["status"] == "success"
        assert row["payload"]["credentials_persisted"] is False
        assert prompt_marker not in json.dumps(row)
        assert context_marker not in json.dumps(row)
        assert secret not in json.dumps(row)
    finally:
        reopened.close()


def test_provider_status_contains_capabilities_but_no_secret_values(tmp_path, monkeypatch):
    monkeypatch.setenv("LIFEOS_TEST_PROVIDER_SECRET", "status-secret")
    descriptor = ProviderDescriptor(
        "reviewed", "reviewed-model", status="configured", offline=False,
        secret_ref="reviewed_api_key",
    )
    gateway = ModelGateway(
        root=ROOT,
        descriptors={"reviewed": descriptor},
        backends={"reviewed": FixtureModelBackend({"journal_interpretation": journal_fixture()})},
        default_provider="reviewed",
        secret_resolver=EnvironmentSecretResolver(
            {"reviewed_api_key": "LIFEOS_TEST_PROVIDER_SECRET"}
        ),
    )
    status = gateway.status()
    assert status["providers"][0]["credential_available"] is True
    assert "status-secret" not in json.dumps(status)
    assert status["raw_prompt_persistence"] is False
    assert status["raw_context_persistence"] is False
    assert status["credentials_persistence"] is False


def test_offline_fallback_does_not_mask_contract_or_budget_failures(tmp_path):
    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    bad = FixtureModelBackend(
        {"journal_interpretation": {"summary": "malformed", "proposals": []}}
    )
    fallback = FixtureModelBackend({"journal_interpretation": journal_fixture()})
    descriptors = {
        "bad": ProviderDescriptor(
            "bad", "bad-model", status="configured", offline=False, max_retries=0
        ),
        "fixture": ProviderDescriptor(
            "fixture", "fixture-model", status="sandbox", offline=True, max_retries=0
        ),
    }
    gateway = ModelGateway(
        root=ROOT,
        store=store,
        descriptors=descriptors,
        backends={"bad": bad, "fixture": fallback},
        default_provider="bad",
        fallback_provider="fixture",
    )
    try:
        with pytest.raises(ContractError):
            gateway.run(
                contract="journal_interpretation",
                prompt="bounded",
                budget=ModelRunBudget(allow_offline_fallback=True),
            )
        assert len(bad.calls) == 1
        assert fallback.calls == []
    finally:
        store.close()


def test_provider_cannot_underreport_tokens_or_calculated_cost(tmp_path):
    class UnderReporter(FixtureModelBackend):
        def generate(self, request, *, secret):
            return BackendResponse(
                journal_fixture(), input_tokens=1, output_tokens=1, cost_usd=0.0
            )

    store = LifeStore(tmp_path / "lifeos.db", ROOT)
    descriptor = ProviderDescriptor(
        "under", "under-model", status="configured", offline=False,
        input_usd_per_million=1.0, output_usd_per_million=1.0, max_retries=0,
    )
    gateway = ModelGateway(
        root=ROOT, store=store, descriptors={"under": descriptor},
        backends={"under": UnderReporter()}, default_provider="under",
    )
    try:
        result = gateway.run(
            contract="journal_interpretation", prompt="bounded prompt",
            context={"bounded": "context"},
            budget=ModelRunBudget(max_input_tokens=1000, max_output_tokens=1000,
                                  max_total_tokens=2000, max_cost_usd=1.0,
                                  max_attempts=1),
        )
        assert result.input_tokens > 1
        assert result.output_tokens > 1
        assert result.cost_usd > 0
        with pytest.raises(ModelBudgetError, match="reported model output"):
            gateway.run(
                contract="journal_interpretation", prompt="bounded",
                budget=ModelRunBudget(max_input_tokens=1000, max_output_tokens=5,
                                      max_total_tokens=1005, max_cost_usd=1.0,
                                      max_attempts=1),
            )
    finally:
        store.close()


def test_model_io_must_be_json_bounded_before_or_after_provider(tmp_path):
    backend = FixtureModelBackend({"journal_interpretation": journal_fixture()})
    descriptor = ProviderDescriptor(
        "fixture", "fixture", status="sandbox", offline=True, max_retries=0
    )
    gateway = ModelGateway(
        root=ROOT, descriptors={"fixture": descriptor},
        backends={"fixture": backend}, default_provider="fixture",
    )
    with pytest.raises(ValueError, match="JSON serializable"):
        gateway.run(
            contract="journal_interpretation", prompt="bounded",
            context={"not_json": object()},
        )
    assert backend.calls == []

    oversized = journal_fixture()
    oversized["summary"] = "x" * (2 * 1024 * 1024 + 1)
    gateway.backends["fixture"] = FixtureModelBackend(
        {"journal_interpretation": oversized}
    )
    with pytest.raises(ModelBudgetError, match="output byte limit"):
        gateway.run(contract="journal_interpretation", prompt="bounded")


def test_secret_allowlist_rejects_non_environment_names():
    for invalid in ["NAME=value", "bad-name", "9STARTS_WITH_NUMBER", "", "HAS SPACE"]:
        with pytest.raises(ValueError, match="invalid model secret allow-list"):
            EnvironmentSecretResolver({"provider_secret": invalid})
