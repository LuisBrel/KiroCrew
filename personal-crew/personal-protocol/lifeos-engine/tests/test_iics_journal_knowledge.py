from datetime import datetime, timezone, timedelta

import pytest

from runtime.iics import DEFAULT_DOMAINS, IICSError
from runtime.journal import JournalError
from runtime.knowledge import KnowledgeError, CAPABILITY_LEVELS


def test_iics_initializes_full_domain_map(runtime):
    ids = runtime.services.iics.initialize_domains()
    assert len(ids) == len(DEFAULT_DOMAINS)
    assert len(runtime.services.iics.coverage()) == len(DEFAULT_DOMAINS)
    assert runtime.services.iics.initialize_domains() == []


def test_iics_score_is_bounded_and_prioritizes_relevance(runtime):
    low = runtime.services.iics.score(uncertainty=0.1, relevance=0.1)
    high = runtime.services.iics.score(uncertainty=1.0, relevance=1.0, contradiction=1.0)
    assert 0 <= low <= high <= 1


def test_calibration_question_ranking_and_interruption_budget(runtime):
    runtime.services.iics.initialize_domains(["values", "career"])
    low = runtime.services.queue_calibration_question(
        "Low value?", target_domain="values", reason="minor", uncertainty=0.2, relevance=0.2, interruption_cost=0.2
    )
    high = runtime.services.queue_calibration_question(
        "What career direction matters now?", target_domain="career", reason="goal planning", uncertainty=0.9, relevance=1.0, contradiction=0.6, interruption_cost=0.2
    )
    assert runtime.services.iics.next_question()["id"] == high
    costly = runtime.services.queue_calibration_question(
        "Long sensitive interview?", target_domain="values", reason="deep", uncertainty=1, relevance=1, interruption_cost=0.9
    )
    assert runtime.services.iics.next_question(dedicated=False)["id"] != costly
    assert runtime.services.iics.next_question(dedicated=True) is not None


def test_iics_urgent_context_suppresses_questions(runtime):
    runtime.services.iics.initialize_domains(["identity"])
    runtime.services.queue_calibration_question(
        "Who are you?", target_domain="identity", reason="coverage"
    )
    assert runtime.services.iics.next_question(urgent=True) is None


def test_iics_answer_creates_evidence_and_updates_coverage(runtime):
    runtime.services.iics.initialize_domains(["values"])
    qid = runtime.services.queue_calibration_question(
        "What matters most?", target_domain="values", reason="low coverage"
    )
    sid = runtime.services.iics.start_session(mode="values", domains=["values"])
    before = next(r for r in runtime.services.iics.coverage() if r["payload"]["domain"] == "values")
    result = runtime.services.iics.answer(qid, "Autonomy and accuracy", session_id=sid)
    assert result["evidence"]["persisted"] is True
    evidence = runtime.store.get(result["evidence"]["id"])
    assert evidence["payload"]["source_role"] == "iics_answer"
    after = next(r for r in runtime.services.iics.coverage() if r["payload"]["domain"] == "values")
    assert after["payload"]["coverage"] > before["payload"]["coverage"]
    assert runtime.store.get(sid)["payload"]["answered"] == 1


@pytest.mark.parametrize("action,status", [("later", "deferred"), ("skip", "skipped")])
def test_iics_question_dispositions(runtime, action, status):
    runtime.services.iics.initialize_domains(["preferences"])
    qid = runtime.services.queue_calibration_question(
        "Preference?", target_domain="preferences", reason="unknown"
    )
    result = runtime.services.iics.disposition(qid, action)
    assert result["status"] == status


def test_iics_never_ask_blocks_domain_and_future_questions(runtime):
    runtime.services.iics.initialize_domains(["finances"])
    qid = runtime.services.queue_calibration_question(
        "Money attitudes?", target_domain="finances", reason="unknown"
    )
    runtime.services.iics.disposition(qid, "never_ask")
    domain = next(r for r in runtime.services.iics.coverage() if r["payload"]["domain"] == "finances")
    assert domain["payload"]["blocked"] is True
    with pytest.raises(IICSError, match="blocked"):
        runtime.services.queue_calibration_question(
            "Again?", target_domain="finances", reason="retry"
        )


def test_set_calibration_coverage_validates_bounds(runtime):
    oid = runtime.services.set_calibration_coverage("identity", 0.5, 0.6)
    assert runtime.store.get(oid)["payload"]["calibration_debt"] == pytest.approx(0.45)
    with pytest.raises(Exception, match="coverage"):
        runtime.services.set_calibration_coverage("identity", 1.2, 0.6)


def test_temporary_journal_is_ephemeral(runtime):
    result = runtime.services.journal_add("Do not retain", privacy="temporary")
    assert result["persisted"] is False
    assert runtime.store.query(["journal_entry"]) == []


@pytest.mark.parametrize(
    "privacy,sensitivity",
    [("normal", "ordinary"), ("private", "private"), ("restricted", "sensitive"), ("sealed", "restricted")],
)
def test_journal_privacy_maps_to_sensitivity(runtime, privacy, sensitivity):
    result = runtime.services.journal_add("Journal entry", privacy=privacy)
    row = runtime.store.get(result["id"], include_sealed=True)
    assert row["privacy_mode"] == privacy
    assert row["sensitivity"] == sensitivity


def test_journal_proposals_are_separate_from_identity(runtime):
    jid = runtime.services.journal_add("I avoided an assignment", privacy="private")["id"]
    pids = runtime.services.journal.create_proposals(
        jid,
        [{"statement": "Task ambiguity may have contributed", "proposal_type": "pattern", "epistemic_type": "inferred", "confidence": 0.6}],
    )
    assert len(pids) == 1
    assert runtime.store.query(["luis_b_claim"]) == []
    assert runtime.store.get(pids[0])["payload"]["status"] == "proposed"


def test_inferred_journal_proposal_requires_confirmation(runtime):
    jid = runtime.services.journal_add("I felt stuck", privacy="private")["id"]
    pid = runtime.services.journal.create_proposals(
        jid,
        [{"statement": "May avoid ambiguous tasks", "epistemic_type": "inferred"}],
    )[0]
    with pytest.raises(JournalError, match="confirmation"):
        runtime.services.journal.accept(pid)
    result = runtime.services.journal.accept(pid, confirmed=True, create_memory=True)
    assert result["evidence"]["persisted"] is True
    assert runtime.store.get(result["memory_id"])["object_type"] == "memory"


def test_explicit_journal_proposal_can_be_accepted(runtime):
    jid = runtime.services.journal_add("I explicitly want to study physics", privacy="private")["id"]
    pid = runtime.services.journal.create_proposals(
        jid,
        [{"statement": "I want to study physics", "proposal_type": "goal_signal", "epistemic_type": "explicit", "needs_confirmation": False}],
    )[0]
    result = runtime.services.journal.accept(pid)
    assert runtime.store.get(result["evidence"]["id"])["payload"]["source_role"] == "journal"


def test_rejected_journal_proposal_stays_rejected(runtime):
    jid = runtime.services.journal_add("Raw thought", privacy="private")["id"]
    pid = runtime.services.journal.create_proposals(
        jid, [{"statement": "Unsupported inference"}]
    )[0]
    runtime.services.journal.reject(pid)
    assert runtime.store.get(pid)["payload"]["status"] == "rejected"


def test_journal_lineage_deletion_removes_derived_memory(runtime):
    jid = runtime.services.journal_add("Important event", privacy="private")["id"]
    pid = runtime.services.journal.create_proposals(
        jid,
        [{"statement": "Important event occurred", "epistemic_type": "explicit", "needs_confirmation": False}],
    )[0]
    accepted = runtime.services.journal.accept(pid, create_memory=True)
    affected = runtime.store.invalidate_with_lineage(jid, "erase journal")
    assert accepted["memory_id"] in affected


def test_knowledge_unit_has_source_claim_and_unit_lineage(runtime):
    unit = runtime.services.create_knowledge_unit(
        "Feedback loops",
        ["Negative feedback can stabilize a system."],
        domains=["systems", "engineering"],
        sources=[{"source_id": "textbook-1", "title": "Systems textbook", "quality": 0.9, "trust_class": "primary"}],
        confidence=0.9,
        limitations=["Nonlinear delays can destabilize feedback."],
    )
    row = runtime.store.get(unit)
    assert row["payload"]["sources"]
    assert row["payload"]["limitations"]
    assert any(edge["relation"] == "summarized_into" for edge in runtime.store.edges(unit))


def test_knowledge_without_sources_is_rejected(runtime):
    with pytest.raises(Exception, match="source"):
        runtime.services.create_knowledge_unit(
            "Unsupported", ["claim"], domains=["science"], sources=[]
        )


@pytest.mark.parametrize("level", CAPABILITY_LEVELS[:3])
def test_low_capability_levels_can_be_recorded_without_performance_evidence(runtime, level):
    oid = runtime.services.assess_capability("calculus", level, [])
    assert runtime.store.get(oid)["payload"]["level"] == level


@pytest.mark.parametrize("level", CAPABILITY_LEVELS[3:])
def test_recall_or_higher_requires_evidence(runtime, level):
    with pytest.raises(KnowledgeError, match="evidence"):
        runtime.services.assess_capability("calculus", level, [])


def test_demonstrated_capability_schedules_review(runtime):
    oid = runtime.services.assess_capability(
        "calculus", "explains", [{"artifact": "worked proof", "score": 0.9}]
    )
    reviews = runtime.store.query(["review_schedule"])
    assert any(review["payload"]["target_id"] == oid for review in reviews)


def test_transfer_challenge_records_break_condition(runtime):
    oid = runtime.services.create_transfer_challenge(
        "control theory", "habit design", "feedback loop", "Design a feedback loop", break_condition="Humans are not linear plants"
    )
    data = runtime.store.get(oid)["payload"]["data"]
    assert data["break_condition"] == "Humans are not linear plants"


def test_due_review_detection(runtime):
    target = runtime.services.assess_capability("logic", "exposed", [])
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    runtime.services.review.schedule(target, due_at=past)
    assert runtime.services.review.due()
