from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from runtime.dispatcher import DispatchError
from runtime.knowledge import KnowledgeError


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


def verified_source(runtime, external_id="doi:10.1000/test", *, title="Primary source", stale_after_days=90):
    source_id = runtime.services.register_source(
        title,
        external_id,
        publisher="Test Institute",
        url="https://example.org/paper",
        doi="10.1000/test",
        publication_date="2026-01-01",
        quality=0.9,
        recency=0.95,
        trust_class="primary",
        source_kind="primary_research",
        integrity_status="current",
        tainted=True,
        actor="knowledge_scout",
    )
    verification_id = runtime.services.verify_sources(
        [source_id],
        assessments={
            source_id: {
                "dimensions": HIGH_DIMENSIONS,
                "method": "manual",
                "freshness_class": "fast",
                "stale_after_days": stale_after_days,
            }
        },
        actor="source_verifier",
    )[0]
    return source_id, verification_id


def supported_claim(runtime, source_id, verification_id, *, text="Negative feedback can stabilize a bounded system.", domain="systems"):
    claim_id = runtime.services.extract_supported_claims(
        source_id,
        [{"text": text, "domain": domain, "claim_type": "causal"}],
        actor="knowledge_synthesizer",
    )[0]
    evidence_id = runtime.services.verify_claim_support(
        claim_id,
        source_id,
        verification_id=verification_id,
        stance="support",
        support_strength=0.95,
        directness=0.95,
        independence_group=f"study:{source_id}",
        rationale="The source directly evaluates the normalized claim.",
        locator={"kind": "section", "value": "Results", "content_hash": "a" * 64},
        actor="source_verifier",
    )
    return claim_id, evidence_id


def reviewed_unit_and_digest(runtime):
    source_id, verification_id = verified_source(runtime)
    claim_id, _ = supported_claim(runtime, source_id, verification_id)
    unit_id = runtime.services.create_knowledge_unit(
        "Feedback control",
        [claim_id],
        domains=["systems", "engineering"],
        sources=[],
        limitations=["Delay and nonlinear dynamics can destabilize a loop."],
    )
    digest_id = runtime.services.create_digest(
        "Feedback control foundation",
        [unit_id],
        digest_type="foundation",
        key_points=["Negative feedback compares observed and desired state."],
        transfer_challenges=[{
            "source_domain": "control theory",
            "target_domain": "habit design",
            "mental_model": "feedback loop",
            "prompt": "Design a feedback loop for a habit and justify the signal.",
            "break_condition": "Human behavior is adaptive and not a linear plant.",
        }],
    )
    return source_id, verification_id, claim_id, unit_id, digest_id


def test_source_verification_records_dimensions_and_freshness(runtime):
    source_id, verification_id = verified_source(runtime)
    row = runtime.store.get(verification_id)
    assert row["payload"]["source_id"] == source_id
    assert row["payload"]["status"] == "verified"
    assert row["payload"]["quality_score"] > 0.85
    assert row["payload"]["freshness"]["status"] == "current"
    assert row["payload"]["method"] == "manual"


def test_retracted_source_is_rejected_and_cannot_support_claim(runtime):
    source_id = runtime.services.register_source(
        "Retracted paper", "doi:retracted", trust_class="primary",
        source_kind="primary_research", integrity_status="retracted",
    )
    verification_id = runtime.services.verify_sources(
        [source_id],
        assessments={source_id: {"integrity_status": "retracted", "method": "metadata"}},
    )[0]
    assert runtime.store.get(verification_id)["payload"]["status"] == "rejected"
    claim_id = runtime.services.extract_supported_claims(source_id, ["A claim"])[0]
    with pytest.raises(KnowledgeError, match="rejected source"):
        runtime.services.verify_claim_support(
            claim_id, source_id, verification_id=verification_id,
            rationale="This must not pass."
        )


def test_claim_extraction_does_not_equal_claim_support(runtime):
    source_id, _ = verified_source(runtime)
    claim_id = runtime.services.extract_supported_claims(source_id, ["Candidate claim"])[0]
    claim = runtime.store.get(claim_id)
    assert claim["payload"]["status"] == "candidate"
    assert claim["payload"]["data"]["evidence_link_ids"] == []


def test_claim_evidence_stores_locator_hash_not_raw_excerpt(runtime):
    source_id, verification_id = verified_source(runtime)
    claim_id, evidence_id = supported_claim(runtime, source_id, verification_id)
    evidence = runtime.store.get(evidence_id)["payload"]
    assert evidence["claim_id"] == claim_id
    assert evidence["locator"]["raw_excerpt_persisted"] is False
    assert evidence["locator"]["content_hash"] == "a" * 64
    assert "excerpt" not in evidence["locator"]


def test_correlated_duplicate_sources_do_not_double_confidence(runtime):
    source_a, verification_a = verified_source(runtime, "source:a", title="Study A")
    source_b, verification_b = verified_source(runtime, "source:b", title="Study B")
    claim_id = runtime.services.knowledge_engine.create_claim(
        "A bounded feedback signal can improve correction.",
        [source_a, source_b], domain="systems", claim_type="causal"
    )
    runtime.services.verify_claim_support(
        claim_id, source_a, verification_id=verification_a,
        independence_group="same-dataset", support_strength=0.9,
        directness=0.9, rationale="First analysis of shared dataset."
    )
    confidence_one = runtime.store.get(claim_id)["payload"]["data"]["confidence"]
    runtime.services.verify_claim_support(
        claim_id, source_b, verification_id=verification_b,
        independence_group="same-dataset", support_strength=0.9,
        directness=0.9, rationale="Second analysis of same dataset."
    )
    confidence_two = runtime.store.get(claim_id)["payload"]["data"]["confidence"]
    assert confidence_two == pytest.approx(confidence_one)


def test_opposing_evidence_marks_claim_contested(runtime):
    source_a, verification_a = verified_source(runtime, "source:support", title="Support")
    source_b, verification_b = verified_source(runtime, "source:oppose", title="Oppose")
    claim_id = runtime.services.knowledge_engine.create_claim(
        "Intervention X improves outcome Y.", [source_a, source_b],
        domain="science", claim_type="empirical"
    )
    runtime.services.verify_claim_support(
        claim_id, source_a, verification_id=verification_a,
        stance="support", support_strength=0.9, directness=0.9,
        independence_group="trial-a", rationale="Positive independent study."
    )
    runtime.services.verify_claim_support(
        claim_id, source_b, verification_id=verification_b,
        stance="oppose", support_strength=0.9, directness=0.9,
        independence_group="trial-b", rationale="Negative independent study."
    )
    assert runtime.store.get(claim_id)["payload"]["status"] == "contested"


def test_explicit_conflict_blocks_publication_gate(runtime):
    source_a, verification_a = verified_source(runtime, "source:one", title="One")
    source_b, verification_b = verified_source(runtime, "source:two", title="Two")
    claim_a, _ = supported_claim(runtime, source_a, verification_a, text="Effect is positive.")
    claim_b, _ = supported_claim(runtime, source_b, verification_b, text="Effect is negative.")
    conflict_id = runtime.services.detect_source_conflict(
        [claim_a, claim_b], conflict_type="direct", severity=0.9,
        summary="Two independently verified claims make incompatible directional assertions."
    )
    assert runtime.store.get(conflict_id)["payload"]["status"] == "open"
    unit_id = runtime.services.create_knowledge_unit(
        "Contested effect", [claim_a], domains=["science"], sources=[]
    )
    with pytest.raises(KnowledgeError, match="reviewed knowledge units"):
        runtime.services.create_digest("Blocked digest", [unit_id])
    gate = runtime.store.get(unit_id)["payload"]["publication_gate"]
    assert gate["ready"] is False
    assert any("conflict" in reason for reason in gate["reasons"])


def test_convenience_path_is_draft_and_cannot_publish(runtime):
    unit_id = runtime.services.create_knowledge_unit(
        "Unreviewed unit",
        ["A generated sentence is not verified knowledge."],
        domains=["epistemology"],
        sources=[{"source_id": "generated", "title": "Generated input"}],
    )
    unit = runtime.store.get(unit_id)
    assert unit["payload"]["status"] == "draft"
    assert unit["payload"]["publication_gate"]["ready"] is False
    with pytest.raises(KnowledgeError, match="reviewed knowledge units"):
        runtime.services.create_digest("Should fail", [unit_id])


def test_verified_pipeline_creates_digest_learning_and_review_graph(runtime):
    _, _, _, unit_id, digest_id = reviewed_unit_and_digest(runtime)
    unit = runtime.store.get(unit_id)
    digest = runtime.store.get(digest_id)
    assert unit["payload"]["status"] == "reviewed"
    assert digest["payload"]["status"] == "active"
    data = digest["payload"]["data"]
    assert data["learning_objective_ids"]
    assert data["retrieval_prompt_ids"]
    assert data["application_exercise_ids"]
    assert data["transfer_challenge_ids"]
    assert data["review_schedule_ids"]
    assert runtime.store.query(["capability_state"], max_sensitivity="private") == []


def test_digest_does_not_inflate_human_capability(runtime):
    reviewed_unit_and_digest(runtime)
    assert runtime.store.query(["capability_assessment"], max_sensitivity="private") == []
    assert runtime.store.query(["capability_state"], max_sensitivity="private") == []


def test_demonstrated_assessment_updates_capability_state(runtime):
    assessment_id = runtime.services.assess_capability(
        "feedback control", "explains",
        [{"artifact": "teach-back", "score": 0.86}],
    )
    state = runtime.store.query(["capability_state"], max_sensitivity="private")[0]
    assert state["payload"]["highest_confirmed_level"] == "explains"
    assert state["payload"]["last_assessment_id"] == assessment_id
    assert state["payload"]["next_review_id"]


def test_failed_higher_assessment_does_not_raise_confirmed_level(runtime):
    runtime.services.assess_capability(
        "systems", "recalls", [{"artifact": "quiz", "score": 0.9}]
    )
    runtime.services.assess_capability(
        "systems", "transfers", [{"artifact": "weak analogy", "score": 0.2}]
    )
    state = runtime.store.query(["capability_state"], max_sensitivity="private")[0]
    assert state["payload"]["highest_confirmed_level"] == "recalls"


def test_transfer_completion_requires_evidence_and_records_assessment(runtime):
    _, _, _, _, digest_id = reviewed_unit_and_digest(runtime)
    challenge_id = runtime.store.get(digest_id)["payload"]["data"]["transfer_challenge_ids"][0]
    with pytest.raises(KnowledgeError, match="demonstrated evidence"):
        runtime.services.record_transfer(challenge_id, [])
    result = runtime.services.record_transfer(
        challenge_id,
        [{"artifact": "cross-domain design", "score": 0.88}],
        score=0.88,
    )
    assert runtime.store.get(challenge_id)["payload"]["status"] == "completed"
    assert runtime.store.get(result["assessment_id"])["payload"]["level"] == "transfers"


def test_stale_refresh_marks_source_claim_unit_and_digest(runtime):
    source_id, verification_id = verified_source(runtime, stale_after_days=1)
    claim_id, _ = supported_claim(runtime, source_id, verification_id)
    unit_id = runtime.services.create_knowledge_unit(
        "Fresh unit", [claim_id], domains=["systems"], sources=[]
    )
    digest_id = runtime.services.create_digest("Fresh digest", [unit_id])
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    result = runtime.services.refresh_stale_knowledge(as_of=future)
    assert verification_id in result["source_verifications"]
    assert claim_id in result["claims"]
    assert unit_id in result["units"]
    assert digest_id in result["digests"]
    assert runtime.store.get(unit_id)["payload"]["status"] == "stale"
    assert runtime.store.get(digest_id)["payload"]["status"] == "stale"


def test_source_deletion_propagates_through_digest_lineage(runtime):
    source_id, _, claim_id, unit_id, digest_id = reviewed_unit_and_digest(runtime)
    affected = runtime.store.delete_with_lineage(source_id, "source retracted", actor="user")
    assert claim_id in affected
    assert unit_id in affected
    assert digest_id in affected
    assert runtime.store.get(digest_id) is None


def test_dispatcher_enforces_kce_role_grants_and_actor_binding(runtime):
    with pytest.raises(DispatchError, match="tainted research data plane"):
        runtime.dispatcher.dispatch(
            "knowledge_scout", "register_source",
            title="Manual standard", source_id="standard:1",
            trust_class="authoritative", source_kind="official_standard",
            actor="life_orchestrator",
        )
    with pytest.raises(DispatchError, match="tainted research data plane"):
        runtime.dispatcher.dispatch(
            "source_verifier", "verify_sources", source_ids=["x"],
            assessments={}, actor="life_orchestrator",
        )


def test_candidate_score_is_bounded_and_penalizes_hype(runtime):
    strong = runtime.services.rank_knowledge_candidate(
        relevance=1, importance=1, reliability=1, durability=1, transfer=1,
        cognitive_cost=0.1, hype_risk=0.0,
    )
    weak = runtime.services.rank_knowledge_candidate(
        relevance=0.2, importance=0.2, reliability=0.1, durability=0.1,
        transfer=0.1, cognitive_cost=1, hype_risk=1,
    )
    assert 0 <= weak < strong <= 1
