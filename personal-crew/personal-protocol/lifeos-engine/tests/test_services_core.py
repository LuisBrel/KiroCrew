from __future__ import annotations

from pathlib import Path

import pytest

from runtime.dispatcher import DispatchError
from runtime.knowledge import KnowledgeError
from runtime.schema_registry import SchemaError


def test_temporary_and_private_journal_modes(runtime) -> None:
    assert runtime.services.journal_add("temporary")["persisted"] is False
    private = runtime.services.journal_add("private", privacy="private")
    assert private["persisted"] is True
    assert runtime.store.get(private["id"])["payload"]["text"] == "private"


def test_personal_evidence_and_claim_keep_lineage(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("Autonomy matters")["id"]
    claim = runtime.services.propose_luis_b_update(
        "Autonomy is a high value", [evidence], confidence=0.7, domain="values"
    )
    row = runtime.store.get(claim)
    assert row["payload"]["requires_confirmation"] is True
    assert evidence in row["payload"]["evidence_ids"]
    assert any(edge["source_id"] == evidence for edge in runtime.store.edges(claim))


def test_evidence_does_not_silently_become_identity(runtime) -> None:
    runtime.services.submit_personal_evidence(
        "Agent hypothesis", epistemic_type="inferred", source_role="agent"
    )
    assert runtime.services.luis_b_claims() == []


def test_calibration_coverage_and_debt(runtime) -> None:
    runtime.services.set_calibration_coverage("values", 0.25, 0.4, freshness=0.8)
    runtime.services.set_calibration_coverage("food", 0.9, 0.9, freshness=1.0)
    coverage = runtime.services.calibration_coverage()
    assert {row["payload"]["domain"] for row in coverage} == {"values", "food"}
    debt = runtime.services.calibration_debt()
    assert debt[0]["payload"]["domain"] == "values"


def test_goal_and_plan_views(runtime) -> None:
    goal = runtime.services.create_goal("Pass analysis", why="degree progress")
    plan = runtime.services.create_plan("Study week", [{"goal_id": goal}], horizon="week")
    assert {row["id"] for row in runtime.services.goals()} == {goal}
    assert plan in {row["id"] for row in runtime.services.plans()}


def test_knowledge_requires_sources_and_persists_unit(runtime) -> None:
    with pytest.raises(Exception, match="source"):
        runtime.services.create_knowledge_unit(
            "Unsupported", ["claim"], domains=["science"], sources=[]
        )
    unit = runtime.services.create_knowledge_unit(
        "Feedback loops",
        ["Negative feedback can stabilize a bounded system."],
        domains=["control theory", "biology"],
        sources=[{"source_id": "source-1", "title": "Primary source", "quality": 0.9}],
        limitations=["The analogy breaks when system dynamics differ."],
    )
    assert runtime.store.get(unit)["object_type"] == "knowledge_unit"
    assert runtime.services.knowledge()


def test_capability_mastery_requires_demonstrated_evidence(runtime) -> None:
    with pytest.raises(KnowledgeError, match="evidence"):
        runtime.services.assess_capability("physics", "explains", [])
    assessment = runtime.services.assess_capability(
        "physics", "explains", [{"artifact": "teach-back-1", "score": 0.86}]
    )
    assert assessment in {row["id"] for row in runtime.services.capabilities()}


def test_portable_export_validates_before_import(runtime, tmp_path: Path) -> None:
    runtime.services.create_goal("Portable")
    path = tmp_path / "state.jsonl"
    runtime.services.export_state(path, principal="user")
    result = runtime.services.import_state(path, dry_run=True, principal="user")
    assert result["status"] == "validated"


def test_dispatcher_grants_and_redacted_trace(runtime) -> None:
    with pytest.raises(DispatchError, match="granted"):
        runtime.dispatcher.dispatch("deep_researcher", "submit_personal_evidence", statement="x")
    result = runtime.dispatcher.dispatch(
        "life_orchestrator", "create_goal", title="Governed goal"
    )
    assert runtime.store.get(result.result)["object_type"] == "goal"
    traces = runtime.services.inspect_traces(skill_id="create_goal")
    assert traces and traces[0]["payload"]["argument_keys"] == ["title"]


def test_transitive_erasure_invalidates_derived_claim(runtime) -> None:
    evidence = runtime.services.submit_personal_evidence("I like X")["id"]
    claim = runtime.services.propose_luis_b_update(
        "likes X", [evidence], confidence=0.9, domain="preferences"
    )
    affected = runtime.store.invalidate_with_lineage(evidence, "user erasure")
    assert claim in affected
    assert runtime.store.get(claim) is None


def test_unknown_canonical_type_fails_closed(runtime) -> None:
    with pytest.raises(SchemaError, match="unknown"):
        runtime.store.put("not_a_type", {})
