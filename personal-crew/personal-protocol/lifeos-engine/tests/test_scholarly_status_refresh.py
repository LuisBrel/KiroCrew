from __future__ import annotations

import json
from pathlib import Path

import pytest

from runtime.app import build_runtime
from runtime.dispatcher import DispatchError
from runtime.scholarly_status import (
    ScholarlyStatusIntegrityError,
    ScholarlyStatusProviderUnavailable,
    crossref_work_url,
    normalize_doi,
    parse_crossref_metadata,
)

ROOT = Path(__file__).resolve().parents[1]
DOI = "10.1000/scholarly-test"
URL = crossref_work_url("https://api.crossref.org/v1/works/", DOI)

HIGH_DIMENSIONS = {
    "identity": 0.95,
    "authority": 0.90,
    "methodological_rigor": 0.90,
    "directness": 0.90,
    "independence": 0.85,
    "transparency": 0.90,
    "recency": 0.95,
    "applicability": 0.85,
}


def response(status="current", *, doi=DOI):
    updates = []
    if status == "corrected":
        updates = [{"DOI": "10.1000/correction", "type": "correction", "source": "crossref", "label": "Correction"}]
    elif status == "retracted":
        updates = [{"DOI": "10.1000/retraction", "type": "retraction", "source": "crossref", "label": "Retraction"}]
    elif status == "expression_of_concern":
        updates = [{"DOI": "10.1000/concern", "type": "expression-of-concern", "source": "crossref", "label": "Expression of concern"}]
    return json.dumps({
        "status": "ok",
        "message": {
            "DOI": doi,
            "title": ["A source"],
            "updated-by": updates,
            "update-policy": "https://example.org/crossmark-policy",
        },
    })


def update_notice_response(status="retracted", *, notice_doi=DOI, target_doi="10.1000/original"):
    update_type = {
        "retracted": "retraction",
        "corrected": "correction",
        "expression_of_concern": "expression-of-concern",
    }[status]
    return json.dumps({
        "status": "ok",
        "message": {
            "DOI": notice_doi,
            "title": ["Update notice"],
            "update-to": [{
                "DOI": target_doi,
                "type": update_type,
                "source": "publisher",
                "label": update_type,
            }],
        },
    })


def make_runtime(tmp_path, *, metadata=None):
    return build_runtime(
        ROOT,
        tmp_path / "lifeos.db",
        research_fixtures={
            URL: {
                "content": metadata or response("current"),
                "title": "Crossref metadata",
                "publisher": "Crossref",
                "trust_class": "authoritative",
                "media_type": "application/json",
            }
        },
    )


def source_graph(runtime, *, integrity="current"):
    source_id = runtime.services.register_source(
        "Scholarly source",
        "doi:" + DOI,
        publisher="Test Institute",
        url="https://doi.org/" + DOI,
        doi=DOI,
        publication_date="2026-01-01",
        quality=0.9,
        recency=0.95,
        trust_class="primary",
        source_kind="primary_research",
        integrity_status=integrity,
        tainted=True,
        actor="knowledge_scout",
    )
    verification_id = runtime.services.verify_sources(
        [source_id],
        assessments={source_id: {
            "dimensions": HIGH_DIMENSIONS,
            "method": "manual",
            "freshness_class": "fast",
            "stale_after_days": 90,
            "integrity_status": integrity,
        }},
        actor="source_verifier",
    )[0]
    claim_id = runtime.services.extract_supported_claims(
        source_id,
        [{"text": "The intervention has a bounded effect.", "domain": "science", "claim_type": "empirical"}],
        actor="knowledge_synthesizer",
    )[0]
    if integrity == "current":
        runtime.services.verify_claim_support(
            claim_id,
            source_id,
            verification_id=verification_id,
            stance="support",
            support_strength=0.95,
            directness=0.95,
            independence_group="trial:scholarly",
            rationale="Directly supported by the source.",
            locator={"kind": "section", "value": "Results", "content_hash": "c" * 64},
            actor="source_verifier",
        )
        unit_id = runtime.services.create_knowledge_unit(
            "Bounded effect",
            [claim_id],
            domains=["science"],
            sources=[],
        )
        digest_id = runtime.services.create_digest("Bounded effect", [unit_id])
    else:
        unit_id = digest_id = None
    return source_id, verification_id, claim_id, unit_id, digest_id


def grant(runtime):
    return runtime.services.create_research_grant(
        "source_verifier",
        ["fixture_offline"],
        ["api.crossref.org"],
        principal="user",
        max_requests_total=10,
    )


def test_doi_normalization_and_crossref_url_are_bounded():
    assert normalize_doi(" DOI:10.1000/ABC ") == "10.1000/abc"
    with pytest.raises(Exception, match="whitespace"):
        crossref_work_url("https://api.crossref.org/v1/works/", "https://doi.org/10.1000/A B")


def test_default_provider_is_disabled(runtime):
    status = runtime.services.scholarly_status()
    assert status["default_provider"] == "disabled"
    assert next(item for item in status["providers"] if item["provider_id"] == "crossref_rest")["status"] == "disabled"
    source_id = runtime.services.register_source("Source", "doi:" + DOI, doi=DOI)
    with pytest.raises(ScholarlyStatusProviderUnavailable, match="disabled"):
        runtime.services.refresh_scholarly_status(source_id, "missing", actor="source_verifier")


def test_parse_rejects_doi_mismatch_and_malformed_json():
    with pytest.raises(ScholarlyStatusIntegrityError, match="does not match"):
        parse_crossref_metadata(response("current", doi="10.1000/other"), DOI)
    with pytest.raises(ScholarlyStatusIntegrityError, match="valid JSON"):
        parse_crossref_metadata("not-json", DOI)


@pytest.mark.parametrize(
    "metadata,expected",
    [
        (response("corrected"), "corrected"),
        (response("retracted"), "retracted"),
        (response("expression_of_concern"), "expression_of_concern"),
        (response("current"), "unknown"),
    ],
)
def test_crossref_status_mapping(metadata, expected):
    parsed = parse_crossref_metadata(metadata, DOI)
    assert parsed["proposed_integrity_status"] == expected
    assert parsed["crossmark"]["absence_is_not_proof_of_current_status"] is True


def test_update_to_on_notice_does_not_mark_notice_itself_retracted():
    parsed = parse_crossref_metadata(update_notice_response(), DOI)
    assert parsed["proposed_integrity_status"] == "unknown"
    assert parsed["status_basis"] == "ambiguous_update"
    assert parsed["update_records"][0]["direction"] == "queried_work_updates_other"


def test_updated_by_and_reverse_relation_are_direct_status_signals():
    direct = parse_crossref_metadata(response("retracted"), DOI)
    assert direct["proposed_integrity_status"] == "retracted"
    assert direct["status_basis"] == "direct_update"
    assert direct["update_records"][0]["direction"] == "updates_queried_work"
    related = parse_crossref_metadata(json.dumps({
        "status": "ok",
        "message": {
            "DOI": DOI,
            "title": ["A source"],
            "relation": {"is-corrected-by": [{"id": "10.1000/correction"}]},
        },
    }), DOI)
    assert related["proposed_integrity_status"] == "corrected"
    assert related["update_records"][0]["direction"] == "updates_queried_work"


def test_refresh_requires_active_agent_bound_research_grant(tmp_path):
    runtime = make_runtime(tmp_path)
    try:
        source_id, *_ = source_graph(runtime)
        wrong = runtime.services.create_research_grant(
            "knowledge_scout", ["fixture_offline"], ["api.crossref.org"], principal="user"
        )
        with pytest.raises(Exception, match="does not belong"):
            runtime.services.refresh_scholarly_status(
                source_id, wrong, actor="source_verifier", provider_id="fixture_crossref"
            )
        good = grant(runtime)
        runtime.services.revoke_research_grant(good, principal="user")
        with pytest.raises(Exception, match="not active"):
            runtime.services.refresh_scholarly_status(
                source_id, good, actor="source_verifier", provider_id="fixture_crossref"
            )
    finally:
        runtime.close()


def test_refresh_creates_pending_observation_without_silent_rewrite(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("retracted"))
    try:
        source_id, _, _, unit_id, digest_id = source_graph(runtime)
        capability_before = runtime.services.assess_capability(
            "Bounded effect", "explains", [{"artifact": "explanation", "score": 0.9}]
        )
        source_before = runtime.store.get(source_id)
        capability_rows_before = runtime.store.query(["capability_state"], max_sensitivity="private")
        observation_id = runtime.dispatcher.dispatch(
            "source_verifier",
            "refresh_scholarly_status",
            source_id=source_id,
            grant_id=grant(runtime),
            provider_id="fixture_crossref",
        ).result
        observation = runtime.store.get(observation_id)
        assert observation["payload"]["status"] == "pending_review"
        assert observation["payload"]["proposed_integrity_status"] == "retracted"
        assert observation["payload"]["raw_content_persisted"] is False
        assert "update-to" not in json.dumps(observation)
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == source_before["payload"]["integrity_status"] == "current"
        assert runtime.store.get(unit_id)["payload"]["status"] == "reviewed"
        assert runtime.store.get(digest_id)["payload"]["status"] == "active"
        assert runtime.store.query(["capability_state"], max_sensitivity="private") == capability_rows_before
        assert runtime.store.get(capability_before)["object_type"] == "capability_assessment"
    finally:
        runtime.close()


def test_only_source_verifier_can_apply_observation_and_application_propagates(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("retracted"))
    try:
        source_id, _, claim_id, unit_id, digest_id = source_graph(runtime)
        observation_id = runtime.dispatcher.dispatch(
            "source_verifier",
            "refresh_scholarly_status",
            source_id=source_id,
            grant_id=runtime.services.create_research_grant(
                "source_verifier", ["fixture_offline"], ["api.crossref.org"], principal="user"
            ),
            provider_id="fixture_crossref",
        ).result
        with pytest.raises(DispatchError, match="not granted"):
            runtime.dispatcher.dispatch(
                "knowledge_scout", "review_scholarly_status",
                observation_id=observation_id, decision="apply"
            )
        result = runtime.dispatcher.dispatch(
            "source_verifier",
            "review_scholarly_status",
            observation_id=observation_id,
            decision="apply",
        ).result
        assert result["status"] == "applied"
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "retracted"
        assert claim_id in result["propagation"]["claims"]
        assert unit_id in result["propagation"]["units"]
        assert digest_id in result["propagation"]["digests"]
        assert runtime.store.get(unit_id)["payload"]["status"] == "stale"
        assert runtime.store.get(digest_id)["payload"]["status"] == "stale"
        assert runtime.store.get(result["applied_verification_id"])["payload"]["status"] == "rejected"
    finally:
        runtime.close()


def test_no_update_observation_cannot_clear_prior_warning(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("current"))
    try:
        source_id, *_ = source_graph(runtime, integrity="corrected")
        observation_id = runtime.services.refresh_scholarly_status(
            source_id,
            grant(runtime),
            actor="source_verifier",
            provider_id="fixture_crossref",
        )
        observation = runtime.store.get(observation_id)
        assert observation["payload"]["proposed_integrity_status"] == "unknown"
        assert observation["payload"]["status_basis"] == "absence_only"
        assert observation["payload"]["confidence"] < 0.5
        with pytest.raises(ScholarlyStatusIntegrityError, match="unknown or ambiguous"):
            runtime.services.review_scholarly_status(
                observation_id, "apply", actor="source_verifier"
            )
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "corrected"
        assert runtime.store.get(observation_id)["payload"]["status"] == "pending_review"
    finally:
        runtime.close()


def test_metadata_cannot_downgrade_retraction_to_correction(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("corrected"))
    try:
        source_id, *_ = source_graph(runtime, integrity="retracted")
        observation_id = runtime.services.refresh_scholarly_status(
            source_id, grant(runtime), actor="source_verifier", provider_id="fixture_crossref"
        )
        with pytest.raises(ScholarlyStatusIntegrityError, match="cannot downgrade"):
            runtime.services.review_scholarly_status(
                observation_id, "apply", actor="source_verifier"
            )
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "retracted"
    finally:
        runtime.close()


def test_unknown_source_is_not_promoted_to_current_from_absence(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("current"))
    try:
        source_id, *_ = source_graph(runtime, integrity="unknown")
        observation_id = runtime.services.refresh_scholarly_status(
            source_id, grant(runtime), actor="source_verifier", provider_id="fixture_crossref"
        )
        with pytest.raises(ScholarlyStatusIntegrityError, match="unknown or ambiguous"):
            runtime.services.review_scholarly_status(
                observation_id, "apply", actor="source_verifier"
            )
        assert runtime.store.get(source_id)["payload"]["integrity_status"] == "unknown"
    finally:
        runtime.close()


def test_direct_service_review_rejects_non_verifier_actor(tmp_path):
    runtime = make_runtime(tmp_path, metadata=response("corrected"))
    try:
        source_id, *_ = source_graph(runtime)
        observation_id = runtime.services.refresh_scholarly_status(
            source_id,
            runtime.services.create_research_grant(
                "knowledge_scout", ["fixture_offline"], ["api.crossref.org"], principal="user"
            ),
            actor="knowledge_scout",
            provider_id="fixture_crossref",
        )
        with pytest.raises(Exception, match="only the source verifier"):
            runtime.services.review_scholarly_status(
                observation_id, "apply", actor="knowledge_scout"
            )
    finally:
        runtime.close()


def test_pending_observation_is_deduplicated_and_raw_metadata_not_canonical(tmp_path):
    marker = "RAW_METADATA_SHOULD_NOT_PERSIST"
    metadata = json.loads(response("corrected"))
    metadata["message"]["container-title"] = [marker]
    runtime = make_runtime(tmp_path, metadata=json.dumps(metadata))
    try:
        source_id, *_ = source_graph(runtime)
        grant_id = grant(runtime)
        one = runtime.services.refresh_scholarly_status(
            source_id, grant_id, actor="source_verifier", provider_id="fixture_crossref"
        )
        two = runtime.services.refresh_scholarly_status(
            source_id, grant_id, actor="source_verifier", provider_id="fixture_crossref"
        )
        assert one == two
        serialized = json.dumps(runtime.store.query(
            ["scholarly_status_observation", "research_fetch", "research_request"],
            max_sensitivity="ordinary",
            limit=100,
        ))
        assert marker not in serialized
    finally:
        runtime.close()
