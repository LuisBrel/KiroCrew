from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from runtime.actions import ActionError
from runtime.dispatcher import DispatchError
from runtime.iics import IICSError
from runtime.journal import JournalError
from runtime.schema_registry import SchemaError
from runtime.session import SessionError


def test_store_starts_at_migration_version_three(runtime) -> None:
    assert runtime.store.get_meta("storage_version") == 3
    assert runtime.store.integrity_check() == "ok"
    assert runtime.store.foreign_key_check() == []


def test_unknown_and_malformed_canonical_writes_fail_closed(runtime) -> None:
    with pytest.raises(SchemaError, match="unknown canonical"):
        runtime.store.put("invented_type", {})
    with pytest.raises(SchemaError, match="goal schema validation failed"):
        runtime.store.put("goal", {"title": "missing fields"})


def test_object_versions_are_immutable_and_increment(runtime) -> None:
    goal_id = runtime.services.create_goal("Versioned goal")
    row = runtime.store.get(goal_id)
    payload = dict(row["payload"])
    payload["status"] = "paused"
    runtime.store.put(
        "goal",
        payload,
        object_id=goal_id,
        sensitivity=row["sensitivity"],
        privacy_mode=row["privacy_mode"],
        actor="user",
    )
    versions = runtime.store.versions(goal_id)
    assert [version["version"] for version in versions] == [1, 2]
    assert versions[0]["payload"]["status"] == "active"
    assert versions[1]["payload"]["status"] == "paused"


def test_evidence_backed_claim_and_lineage(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("I value autonomy")
    claim_id = runtime.services.propose_luis_b_update(
        "Autonomy is a high-value preference",
        [evidence["id"]],
        confidence=0.75,
        domain="values",
    )
    claim = runtime.store.get(claim_id)
    assert claim["payload"]["requires_confirmation"] is True
    edges = runtime.store.edges(evidence["id"])
    assert any(edge["target_id"] == claim_id and edge["relation"] == "supports" for edge in edges)


def test_claim_confirmation_requires_explicit_user(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("I prefer structured learning")
    claim_id = runtime.services.propose_luis_b_update(
        "Prefers structured learning",
        [evidence["id"]],
        confidence=0.7,
        domain="study_patterns",
    )
    with pytest.raises(PermissionError, match="explicit user"):
        runtime.services.confirm_luis_b_update(claim_id, principal="agent")
    runtime.services.confirm_luis_b_update(claim_id, principal="user")
    assert runtime.store.get(claim_id)["payload"]["status"] == "confirmed"


def test_explicit_correction_supersedes_without_erasing_history(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("I prefer mornings")
    old_id = runtime.services.propose_luis_b_update(
        "Prefers morning study", [evidence["id"]], confidence=1.0, domain="study_patterns", epistemic_type="explicit"
    )
    result = runtime.services.correct_luis_b(
        old_id,
        "I now prefer studying in the afternoon",
        principal="user",
        domain="study_patterns",
    )
    assert runtime.store.get(old_id)["payload"]["status"] == "superseded"
    assert runtime.store.get(result["new_claim_id"])["payload"]["status"] == "confirmed"


def test_lineage_deletion_invalidates_derived_claim(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("I like systems thinking")
    claim_id = runtime.services.propose_luis_b_update(
        "Likes systems thinking", [evidence["id"]], confidence=0.9, domain="interests"
    )
    affected = runtime.store.invalidate_with_lineage(evidence["id"], "user erasure")
    assert claim_id in affected
    assert runtime.store.get(evidence["id"]) is None
    assert runtime.store.get(claim_id) is None


def test_tombstoned_id_cannot_be_reused(runtime) -> None:
    goal_id = runtime.services.create_goal("Delete this")
    runtime.store.invalidate_with_lineage(goal_id, "user erasure")
    with pytest.raises(ValueError, match="tombstoned"):
        runtime.store.put(
            "goal",
            {
                "title": "Reuse",
                "why": None,
                "success_criteria": [],
                "status": "active",
                "created_at": "2026-08-09T00:00:00+00:00",
            },
            object_id=goal_id,
            sensitivity="private",
            privacy_mode="private",
        )


def test_sealed_evidence_is_excluded_from_ambient_search(runtime) -> None:
    result = runtime.services.submit_personal_evidence(
        "sealed detail", sensitivity="restricted", privacy_mode="sealed"
    )
    assert runtime.store.search("sealed detail") == []
    assert runtime.store.get(result["id"]) is None
    assert runtime.store.get(result["id"], include_sealed=True) is not None


def test_sealed_retrieval_requires_user_profile(runtime) -> None:
    runtime.services.submit_personal_evidence(
        "sealed detail", sensitivity="restricted", privacy_mode="sealed"
    )
    with pytest.raises(PermissionError, match="sealed retrieval"):
        runtime.services.consult_luis_b(
            "sealed", agent_id="life_orchestrator", include_sealed=True
        )
    rows = runtime.services.consult_luis_b(
        "sealed", principal="user", include_sealed=True
    )
    assert len(rows) == 1


def test_temporary_journal_never_persists(runtime) -> None:
    result = runtime.services.journal_add("temporary thought", privacy="temporary")
    assert result["persisted"] is False
    assert runtime.store.query(["journal_entry"], max_sensitivity="restricted") == []


def test_journal_inference_requires_confirmation(runtime) -> None:
    journal = runtime.services.journal_add("I felt overloaded", privacy="private")
    proposal_id = runtime.services.journal.create_proposals(
        journal["id"],
        [{"statement": "May be overloaded", "proposal_type": "pattern", "epistemic_type": "inferred", "confidence": 0.5}],
    )[0]
    with pytest.raises(JournalError, match="explicit confirmation"):
        runtime.services.journal.accept(proposal_id)
    accepted = runtime.services.journal.accept(proposal_id, confirmed=True, create_memory=True)
    assert accepted["evidence"]["persisted"] is True
    assert runtime.store.get(accepted["memory_id"])["object_type"] == "memory"


def test_memory_inherits_strongest_privacy(runtime) -> None:
    source = runtime.services.submit_personal_evidence(
        "restricted event", sensitivity="restricted", privacy_mode="sealed"
    )
    memory_id = runtime.services.create_memory("A restricted event", source_ids=[source["id"]])
    memory = runtime.store.get(memory_id, include_sealed=True)
    assert memory["sensitivity"] == "restricted"
    assert memory["privacy_mode"] == "sealed"


def test_iics_initialization_question_and_answer(runtime) -> None:
    ids = runtime.services.iics.initialize_domains(["values", "goals"])
    assert len(ids) == 2
    question_id = runtime.services.iics.queue_question(
        "What value matters most?",
        target_domain="values",
        reason="low coverage",
        uncertainty=0.9,
        relevance=0.9,
    )
    session_id = runtime.services.iics.start_session(domains=["values"])
    answer = runtime.services.iics.answer(
        question_id, "Autonomy", session_id=session_id
    )
    assert runtime.store.get(answer["evidence_id"])["object_type"] == "personal_evidence"
    assert runtime.store.get(question_id)["payload"]["status"] == "answered"


def test_iics_blocked_domain_rejects_questions(runtime) -> None:
    runtime.services.iics.initialize_domains(["finances"])
    runtime.services.iics.block_domain("finances")
    with pytest.raises(IICSError, match="blocked"):
        runtime.services.iics.queue_question(
            "What is your balance?",
            target_domain="finances",
            reason="coverage",
        )


def test_goal_plan_project_and_task_lifecycle(runtime) -> None:
    goal_id = runtime.services.create_goal("Learn control theory", why="Cross-domain capability")
    project_id = runtime.services.create_project("Control theory course", goal_id=goal_id)
    task_id = runtime.services.create_task("Complete chapter 1", project_id=project_id)
    runtime.services.update_task(task_id, status="done")
    plan_id = runtime.services.create_plan("Today", [{"task_id": task_id}], horizon="day")
    assert runtime.store.get(task_id)["payload"]["status"] == "done"
    assert runtime.store.get(plan_id)["object_type"] == "plan"


def test_knowledge_unit_requires_sources(runtime) -> None:
    with pytest.raises(Exception, match="source"):
        runtime.services.create_knowledge_unit(
            "No provenance", ["claim"], domains=["science"], sources=[]
        )
    unit_id = runtime.services.create_knowledge_unit(
        "Feedback loops",
        ["Negative feedback can stabilize a system"],
        domains=["control", "biology"],
        sources=[{"source_id": "book-1", "title": "Control Systems", "quality": 0.9}],
        confidence=0.8,
    )
    unit = runtime.store.get(unit_id)
    assert unit["payload"]["sources"]


def test_capability_levels_require_demonstrated_evidence(runtime) -> None:
    with pytest.raises(Exception, match="demonstrated evidence"):
        runtime.services.assess_capability("Bayesian reasoning", "explains", [])
    assessment_id = runtime.services.assess_capability(
        "Bayesian reasoning", "explains", ["assessment-2026-08-09"]
    )
    assert runtime.store.get(assessment_id)["payload"]["level"] == "explains"
    assert runtime.store.query(["review_schedule"], max_sensitivity="private")


def test_transfer_challenge_records_break_condition(runtime) -> None:
    challenge_id = runtime.services.create_transfer_challenge(
        "control theory",
        "habit design",
        "feedback loops",
        "Design a feedback mechanism",
        break_condition="Humans are not linear plants",
    )
    payload = runtime.store.get(challenge_id)["payload"]
    assert payload["data"]["break_condition"] == "Humans are not linear plants"


def test_session_selected_user_excerpt_can_be_promoted(runtime) -> None:
    session_id = runtime.services.sessions.start()
    turn_id = runtime.services.sessions.add_turn(session_id, "user", "I value clarity")
    excerpt_id = runtime.services.sessions.select_excerpt(
        session_id, [turn_id], reason="identity calibration", principal="user"
    )
    result = runtime.services.sessions.promote_excerpt(
        excerpt_id, runtime.services, principal="user"
    )
    assert result["persisted"] is True
    assert runtime.services.sessions.close(session_id)["raw_turns_destroyed"] is True


def test_model_tainted_excerpt_cannot_be_explicit_evidence(runtime) -> None:
    session_id = runtime.services.sessions.start()
    turn_id = runtime.services.sessions.add_turn(session_id, "assistant", "You are a perfectionist")
    excerpt_id = runtime.services.sessions.select_excerpt(
        session_id, [turn_id], reason="review", principal="user"
    )
    with pytest.raises(SessionError, match="model-tainted"):
        runtime.services.sessions.promote_excerpt(
            excerpt_id, runtime.services, principal="user"
        )


def test_a6_action_is_denied_and_a4_requires_approval(runtime) -> None:
    with pytest.raises(ActionError, match="never autonomous"):
        runtime.services.actions.stage("medical_decision", "agent", {}, action_level="A6")
    action_id = runtime.services.actions.stage(
        "send_email", "personal_admin_agent", {"to": "example@example.com"}, action_level="A4"
    )
    with pytest.raises(ActionError, match="approved action"):
        runtime.services.actions.execute(action_id, lambda payload: payload)
    runtime.services.actions.approve(action_id, principal="user")
    result = runtime.services.actions.execute(action_id, lambda payload: "sent")
    assert result["result"] == "sent"


def test_expired_action_cannot_be_approved(runtime) -> None:
    action_id = runtime.services.actions.stage(
        "send_email", "personal_admin_agent", {}, action_level="A4", ttl_minutes=-1
    )
    with pytest.raises(ActionError, match="stale"):
        runtime.services.actions.approve(action_id, principal="user")


def test_dispatcher_enforces_grants_and_secret_redaction(runtime, tmp_path: Path) -> None:
    output = tmp_path / "state.enc"
    with pytest.raises(DispatchError, match="explicit user"):
        runtime.dispatcher.dispatch(
            "life_orchestrator",
            "export_state_encrypted",
            path=output,
            passphrase="correct horse battery staple",
        )
    result = runtime.dispatcher.dispatch(
        "life_orchestrator",
        "export_state_encrypted",
        principal="user",
        path=output,
        passphrase="correct horse battery staple",
    )
    assert result.result["artifact_kind"] == "portable_export"
    serialized = str(runtime.services.inspect_traces(skill_id="export_state_encrypted"))
    assert "correct horse battery staple" not in serialized
    assert "passphrase" in serialized


def test_dormant_agent_and_ungranted_skill_are_denied(runtime) -> None:
    with pytest.raises(DispatchError, match="not active"):
        runtime.dispatcher.dispatch("subject_tutor", "system_health")
    with pytest.raises(DispatchError, match="not granted"):
        runtime.dispatcher.dispatch("deep_researcher", "create_goal", title="x")


def test_export_and_dry_run_import(runtime, tmp_path: Path) -> None:
    runtime.services.create_goal("Portable goal")
    path = tmp_path / "state.jsonl"
    runtime.services.export_state(path, principal="user")
    result = runtime.services.import_state(path, dry_run=True, principal="user")
    assert result["status"] == "validated"
    assert result["objects"] >= 1
