from __future__ import annotations

from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.dispatcher import DispatchError
from runtime.model_contracts import ContractError
from runtime.model_provider import FixtureModelBackend
from runtime.services import ServiceError

ROOT = Path(__file__).resolve().parents[1]


def fixture(source_id: str = "source-1") -> dict:
    return {
        "source_id": source_id,
        "claims": [
            {
                "statement": "Retrieval practice can improve later retention.",
                "claim_type": "empirical",
                "domain": "learning_science",
                "support_summary": "The bounded summary reports a comparison of retrieval and rereading.",
                "locator": {
                    "locator_type": "section",
                    "locator_value": "Results",
                    "content_hash": "b" * 64,
                    "raw_excerpt_persisted": False,
                },
                "confidence": 0.78,
                "requires_verification": True,
                "limitations": ["The source summary does not establish all boundary conditions."],
            }
        ],
        "limitations": ["Candidates require independent source and support verification."],
    }


def registered(runtime) -> str:
    return runtime.services.register_source(
        "Retrieval study", "source-1", trust_class="primary",
        source_kind="primary_research", tainted=True,
    )


def test_model_claim_extraction_is_ephemeral_and_source_bound(tmp_path):
    with build_runtime(
        ROOT, tmp_path / "lifeos.db",
        model_fixtures={"knowledge_claim_extraction": fixture()},
    ) as runtime:
        source_id = registered(runtime)
        # Fixture must use the canonical source identifier, not the external source id.
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend({
            "knowledge_claim_extraction": fixture(source_id)
        })
        before = runtime.store.query(["knowledge_claim", "claim_evidence"], limit=100)
        result = runtime.services.model_extract_knowledge_claims(
            source_id, {"summary": "Bounded untrusted summary."}, provider_id="fixture"
        )
        assert result["payload"]["source_id"] == source_id
        assert result["payload"]["claims"][0]["requires_verification"] is True
        assert result["payload"]["claims"][0]["locator"]["raw_excerpt_persisted"] is False
        assert runtime.store.query(["knowledge_claim", "claim_evidence"], limit=100) == before


def test_model_claim_extraction_rejects_invented_source(tmp_path):
    with build_runtime(
        ROOT, tmp_path / "lifeos.db",
        model_fixtures={"knowledge_claim_extraction": fixture("invented")},
    ) as runtime:
        source_id = registered(runtime)
        with pytest.raises(ServiceError, match="changed the source identifier"):
            runtime.services.model_extract_knowledge_claims(
                source_id, {"summary": "Bounded summary."}, provider_id="fixture"
            )


def test_model_claim_extraction_rejects_malformed_or_unverified_candidates(tmp_path):
    bad = fixture("placeholder")
    bad["claims"][0]["requires_verification"] = False
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        source_id = registered(runtime)
        bad["source_id"] = source_id
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend({
            "knowledge_claim_extraction": bad
        })
        with pytest.raises(ContractError):
            runtime.services.model_extract_knowledge_claims(
                source_id, {"summary": "Bounded summary."}, provider_id="fixture"
            )


def test_model_claim_extraction_requires_registered_source(tmp_path):
    with build_runtime(
        ROOT, tmp_path / "lifeos.db",
        model_fixtures={"knowledge_claim_extraction": fixture("missing")},
    ) as runtime:
        with pytest.raises(ServiceError, match="source not found"):
            runtime.services.model_extract_knowledge_claims(
                "missing", {"summary": "Bounded summary."}, provider_id="fixture"
            )


def test_dispatcher_grants_extraction_only_to_kce_roles(tmp_path):
    with build_runtime(ROOT, tmp_path / "lifeos.db") as runtime:
        source_id = registered(runtime)
        runtime.services.model_gateway.backends["fixture"] = FixtureModelBackend({
            "knowledge_claim_extraction": fixture(source_id)
        })
        result = runtime.dispatcher.dispatch(
            "knowledge_synthesizer", "model_extract_knowledge_claims",
            source_id=source_id, source_summary={"summary": "Bounded summary."},
            provider_id="fixture",
        )
        assert result.result["payload"]["source_id"] == source_id
        with pytest.raises(DispatchError, match="not granted"):
            runtime.dispatcher.dispatch(
                "reflection_companion", "model_extract_knowledge_claims",
                source_id=source_id, source_summary={"summary": "Bounded summary."},
                provider_id="fixture",
            )
