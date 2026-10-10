import json
from pathlib import Path

import pytest

from runtime.schema_registry import SchemaError
from runtime.services import ServiceError
from runtime.adapters import BaseAdapter


def test_base_adapter_is_abstract() -> None:
    with pytest.raises(TypeError):
        BaseAdapter()


def test_fresh_runtime_integrity_and_version(runtime):
    assert runtime.store.integrity_check() == "ok"
    assert runtime.store.foreign_key_check() == []
    assert runtime.store.get_meta("storage_version") == 3


def test_system_health_is_local_and_telemetry_free(runtime):
    health = runtime.services.system_health()
    assert health["integrity"] == "ok"
    assert health["components"]["telemetry"] == "disabled"
    assert health["components"]["external_connectors"] == "disabled"
    assert health["schemas"] >= 100


def test_personal_evidence_persists_with_provenance(runtime):
    result = runtime.services.submit_personal_evidence(
        "Autonomy matters to me", tags=["values"]
    )
    assert result["persisted"] is True
    row = runtime.store.get(result["id"])
    assert row["payload"]["source_role"] == "user"
    assert row["payload"]["epistemic_type"] == "explicit"


def test_temporary_evidence_does_not_persist(runtime):
    result = runtime.services.submit_personal_evidence(
        "session only", privacy_mode="temporary"
    )
    assert result["persisted"] is False
    assert runtime.store.query(["personal_evidence"]) == []


def test_identity_claim_requires_existing_evidence(runtime):
    with pytest.raises(ServiceError, match="evidence lineage"):
        runtime.services.propose_luis_b_update(
            "claim", [], confidence=0.8, domain="identity"
        )
    with pytest.raises(ServiceError, match="not found"):
        runtime.services.propose_luis_b_update(
            "claim", ["missing"], confidence=0.8, domain="identity"
        )


def test_explicit_high_confidence_identity_claim_can_be_confirmed(runtime):
    evidence = runtime.services.submit_personal_evidence("I value accuracy")["id"]
    claim = runtime.services.propose_luis_b_update(
        "Accuracy is an important value",
        [evidence],
        confidence=1.0,
        domain="values",
        epistemic_type="explicit",
    )
    row = runtime.store.get(claim)
    assert row["payload"]["status"] == "confirmed"
    assert row["payload"]["requires_confirmation"] is False
    assert any(edge["source_id"] == evidence for edge in runtime.store.edges(claim))


def test_inferred_identity_claim_requires_confirmation(runtime):
    evidence = runtime.services.submit_personal_evidence("I chose option B")["id"]
    claim = runtime.services.propose_luis_b_update(
        "May prefer autonomy",
        [evidence],
        confidence=0.9,
        domain="preferences",
        epistemic_type="inferred",
    )
    assert runtime.store.get(claim)["payload"]["requires_confirmation"] is True
    runtime.services.confirm_luis_b_update(claim, principal="user")
    assert runtime.store.get(claim)["payload"]["status"] == "confirmed"


def test_claim_confirmation_requires_user(runtime):
    evidence = runtime.services.submit_personal_evidence("I like X")["id"]
    claim = runtime.services.propose_luis_b_update(
        "likes X", [evidence], confidence=0.6, domain="preferences"
    )
    with pytest.raises(PermissionError, match="explicit user"):
        runtime.services.confirm_luis_b_update(claim, principal="agent")


def test_luis_b_correction_preserves_history_and_supersedes(runtime):
    evidence = runtime.services.submit_personal_evidence("I prefer mornings")["id"]
    old = runtime.services.propose_luis_b_update(
        "Prefers mornings", [evidence], confidence=1.0, domain="preferences", epistemic_type="explicit"
    )
    result = runtime.services.correct_luis_b(
        old, "I now prefer afternoons", principal="user"
    )
    assert runtime.store.get(old, include_invalidated=True) is not None
    assert runtime.store.get(result["new_claim_id"])["payload"]["status"] == "confirmed"
    assert any(edge["relation"] == "superseded_by" for edge in runtime.store.edges(old))


def test_version_history_records_updates(runtime):
    goal = runtime.services.create_goal("Learn systems thinking")
    row = runtime.store.get(goal)
    payload = dict(row["payload"])
    payload["status"] = "completed"
    runtime.store.put(
        "goal", payload, object_id=goal, sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"]
    )
    versions = runtime.store.versions(goal)
    assert [v["version"] for v in versions] == [1, 2]


def test_full_text_search_excludes_sealed(runtime):
    runtime.services.submit_personal_evidence("ordinary searchable phrase")
    runtime.services.submit_personal_evidence(
        "sealed hidden phrase", sensitivity="restricted", privacy_mode="sealed"
    )
    assert runtime.store.search("ordinary searchable")
    assert runtime.store.search("sealed hidden") == []


def test_user_can_explicitly_retrieve_sealed_but_agent_cannot(runtime):
    runtime.services.submit_personal_evidence(
        "sealed user fact", sensitivity="restricted", privacy_mode="sealed"
    )
    with pytest.raises(PermissionError, match="sealed"):
        runtime.services.consult_luis_b(
            "sealed user fact", include_sealed=True, principal="agent"
        )
    rows = runtime.services.consult_luis_b(
        "sealed user fact", include_sealed=True, principal="user"
    )
    assert len(rows) == 1


def test_unknown_agent_cannot_consult(runtime):
    with pytest.raises(PermissionError, match="unknown agent"):
        runtime.services.consult_luis_b(agent_id="unknown")


def test_create_goal_plan_and_outcome_links(runtime):
    goal = runtime.services.create_goal("Pass exam", "Build durable mastery", ["Score >= 80%"])
    plan = runtime.services.create_plan("Exam plan", [{"task": "practice"}], horizon="week")
    outcome = runtime.services.record_outcome("Practice completed", goal_id=goal)
    assert runtime.store.get(goal)["object_type"] == "goal"
    assert runtime.store.get(plan)["object_type"] == "plan"
    assert runtime.store.get(outcome)["object_type"] == "outcome"
    assert any(edge["target_id"] == outcome and edge["relation"] == "has_outcome" for edge in runtime.store.edges(goal))


def test_create_project_task_and_update(runtime):
    goal = runtime.services.create_goal("Build LifeOS")
    project = runtime.services.create_project("Runtime", goal_id=goal)
    task = runtime.services.create_task("Write tests", project_id=project)
    runtime.services.update_task(task, status="done")
    assert runtime.store.get(task)["payload"]["status"] == "done"
    assert len(runtime.store.versions(task)) == 2


def test_create_memory_inherits_strongest_privacy(runtime):
    source = runtime.services.submit_personal_evidence(
        "restricted event", sensitivity="restricted", privacy_mode="sealed"
    )["id"]
    memory = runtime.services.create_memory("An important event", source_ids=[source])
    row = runtime.store.get(memory, include_sealed=True)
    assert row["sensitivity"] == "restricted"
    assert row["privacy_mode"] == "sealed"


def test_memory_requires_lineage(runtime):
    with pytest.raises(ServiceError, match="source lineage"):
        runtime.services.create_memory("unsupported", source_ids=[])


def test_lineage_invalidation_propagates(runtime):
    evidence = runtime.services.submit_personal_evidence("source")["id"]
    memory = runtime.services.create_memory("derived", source_ids=[evidence])
    affected = runtime.store.invalidate_with_lineage(evidence, "user erasure")
    assert evidence in affected and memory in affected
    assert runtime.store.get(memory) is None


def test_tombstoned_identifier_cannot_be_reused(runtime):
    goal = runtime.services.create_goal("Delete me")
    runtime.store.delete_with_lineage(goal, "user request")
    row = runtime.store.versions(goal)[0]["payload"]
    with pytest.raises(ValueError, match="tombstoned"):
        runtime.store.put("goal", row, object_id=goal, sensitivity="private", privacy_mode="private")


def test_export_validate_and_dry_run_import(runtime, tmp_path):
    runtime.services.create_goal("Portable goal")
    path = tmp_path / "state.jsonl"
    report = runtime.services.export_state(path, principal="user")
    assert Path(report["path"]).is_file()
    validation = runtime.store.validate_import(path)
    assert validation["valid"] is True
    dry = runtime.services.import_state(path, dry_run=True, principal="user")
    assert dry["dry_run"] is True


def test_export_excludes_invalidated_payloads_but_keeps_tombstone(runtime, tmp_path):
    goal = runtime.services.create_goal("Erase this export payload")
    runtime.store.delete_with_lineage(goal, "user erasure")
    path = tmp_path / "erasure.jsonl"
    runtime.services.export_state(path, principal="user")
    text = path.read_text(encoding="utf-8")
    assert "Erase this export payload" not in text
    assert goal in text  # bounded tombstone identity is retained for audit
    assert '"kind": "tombstone"' in text


def test_export_requires_user(runtime, tmp_path):
    with pytest.raises(PermissionError, match="explicit user"):
        runtime.services.export_state(tmp_path / "x.jsonl", principal="agent")


def test_schema_boundary_rejects_unknown_and_malformed(runtime):
    with pytest.raises(SchemaError, match="unknown"):
        runtime.store.put("not_a_type", {})
    with pytest.raises(SchemaError, match="validation"):
        runtime.store.put("goal", {"title": "missing fields"})


def test_audit_records_canonical_writes(runtime):
    goal = runtime.services.create_goal("Audit me")
    events = runtime.store.inspect_audit(object_id=goal)
    assert any(event["action"] == "put" for event in events)


def test_system_query_does_not_expose_raw_journal(runtime):
    runtime.services.journal_add("private raw text", privacy="private")
    assert runtime.services.personal_evidence() == []
    assert all(row["object_type"] != "journal_entry" for row in runtime.services.plans())
