from __future__ import annotations

import json

import pytest

from runtime.autobiography import LifeGraphError
from runtime.services import ServiceError


def _user_event(runtime, title: str = "Moved school"):
    return runtime.services.create_autobiographical_event(
        title,
        "I moved to a different school and had to rebuild my routines.",
        event_time="2014",
        temporal_precision="year",
        event_type="education",
        principal="user",
    )


def test_explicit_user_record_creates_evidence_and_is_confirmed(runtime) -> None:
    result = runtime.services.create_life_epoch(
        "Secondary school",
        "A formative educational period.",
        start_time="2012",
        end_time="2018",
        temporal_precision="range",
        principal="user",
    )
    row = runtime.store.get(result["object_id"])
    assert row["object_type"] == "life_epoch"
    assert row["payload"]["review_status"] == "confirmed"
    assert row["payload"]["source_ids"] == result["source_ids"]
    evidence = runtime.store.get(result["source_ids"][0])
    assert evidence["object_type"] == "personal_evidence"
    assert evidence["payload"]["source_role"] == "user"
    assert any(
        edge["source_id"] == evidence["id"]
        and edge["target_id"] == row["id"]
        and edge["relation"] == "supports"
        for edge in runtime.store.edges(row["id"])
    )


def test_agent_record_requires_source_and_remains_proposed(runtime) -> None:
    with pytest.raises((PermissionError, ServiceError, LifeGraphError), match="source|user|authorization"):
        runtime.services.create_person_record(
            "Hypothetical person", actor="memory_steward"
        )
    source = runtime.services.submit_personal_evidence(
        "Luis described an influential teacher.",
        epistemic_type="explicit",
        source_role="user",
        privacy_mode="private",
    )["id"]
    result = runtime.services.create_person_record(
        "Teacher",
        source_ids=[source],
        relationship_context="An influential teacher",
        actor="memory_steward",
    )
    row = runtime.store.get(result["object_id"])
    assert row["payload"]["review_status"] == "proposed"
    runtime.services.confirm_life_graph_object(row["id"], principal="user")
    assert runtime.store.get(row["id"])["payload"]["review_status"] == "confirmed"


def test_privacy_is_inherited_from_strongest_source(runtime) -> None:
    source = runtime.services.submit_personal_evidence(
        "Restricted autobiographical source",
        sensitivity="restricted",
        privacy_mode="sealed",
    )["id"]
    result = runtime.services.create_context_record(
        "Sensitive life context",
        source_ids=[source],
        sensitivity="ordinary",
        privacy_mode="normal",
        actor="memory_steward",
    )
    row = runtime.store.get(result["object_id"], include_sealed=True)
    assert row["sensitivity"] == "restricted"
    assert row["privacy_mode"] == "sealed"
    assert row not in runtime.services.life_graph()["contexts"]


def test_reference_edges_do_not_create_erasure_cascade(runtime) -> None:
    epoch = runtime.services.create_life_epoch(
        "School years", "Education period", principal="user"
    )["object_id"]
    person = runtime.services.create_person_record(
        "A classmate", relationship_context="classmate", principal="user"
    )["object_id"]
    place = runtime.services.create_place_record(
        "School", place_type="school", principal="user"
    )["object_id"]
    context = runtime.services.create_context_record(
        "Education", context_type="education", principal="user"
    )["object_id"]
    event = runtime.services.create_autobiographical_event(
        "First day",
        "Started at a new school.",
        epoch_ids=[epoch], person_ids=[person], place_ids=[place], context_ids=[context],
        event_type="education", principal="user",
    )["object_id"]
    descendants = runtime.store.descendants(event)
    assert epoch not in descendants
    assert person not in descendants
    assert place not in descendants
    assert context not in descendants
    request = runtime.services.preview_life_graph_erasure(
        [event], scope="derived_lineage", principal="user"
    )
    preview = runtime.store.get(request)["payload"]
    assert epoch not in preview["affected_ids"]
    assert person not in preview["affected_ids"]
    assert place not in preview["affected_ids"]
    assert context not in preview["affected_ids"]


def test_source_erasure_propagates_to_event_and_interpretation(runtime) -> None:
    result = _user_event(runtime)
    event_id = result["object_id"]
    source_id = result["source_ids"][0]
    interpretation = runtime.services.create_life_interpretation(
        event_id,
        "At the time I experienced it as a loss; now I see it as adaptive training.",
        principal="user",
    )["object_id"]
    affected = runtime.store.delete_with_lineage(source_id, "explicit source erasure")
    assert event_id in affected
    assert interpretation in affected
    assert runtime.store.get(event_id) is None
    assert runtime.store.get(interpretation) is None


def test_correction_preserves_versions_and_rejects_stale_request(runtime) -> None:
    event_id = _user_event(runtime)["object_id"]
    correction = runtime.services.request_life_graph_correction(
        event_id,
        action="correct_fields",
        changes={"title": "Changed schools"},
        reason="The previous title was imprecise.",
        principal="user",
    )["request_id"]
    before_versions = len(runtime.store.versions(event_id))
    applied = runtime.services.apply_life_graph_correction(
        correction, principal="user"
    )
    assert applied["target_id"] == event_id
    assert runtime.store.get(event_id)["payload"]["title"] == "Changed schools"
    assert len(runtime.store.versions(event_id)) == before_versions + 1

    stale = runtime.services.request_life_graph_correction(
        event_id,
        action="correct_fields",
        changes={"title": "Another title"},
        reason="Test stale protection.",
        principal="user",
    )["request_id"]
    row = runtime.store.get(event_id)
    payload = dict(row["payload"])
    payload["summary"] = "A separate user-authorized update happened first."
    runtime.store.put(
        row["object_type"], payload, object_id=event_id,
        sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor="user",
    )
    with pytest.raises(LifeGraphError, match="stale"):
        runtime.services.apply_life_graph_correction(stale, principal="user")


def test_interpretations_are_temporal_and_supersede_without_overwrite(runtime) -> None:
    event_id = _user_event(runtime)["object_id"]
    old = runtime.services.create_life_interpretation(
        event_id,
        "I believed the change was entirely negative.",
        perspective="user_then",
        valid_from="2014",
        principal="user",
    )["object_id"]
    new = runtime.services.create_life_interpretation(
        event_id,
        "I now see both disruption and long-term growth.",
        perspective="user_now",
        replaces_id=old,
        valid_from="2026",
        principal="user",
    )["object_id"]
    assert runtime.store.get(old)["payload"]["review_status"] == "superseded"
    assert runtime.store.get(old)["payload"]["valid_to"] is not None
    assert runtime.store.get(new)["payload"]["replaces_id"] == old
    history = runtime.services.life_graph_history(event_id, principal="user")
    assert {row["id"] for row in history["interpretations"]} == {old, new}


def test_erasure_preview_is_state_bound_and_lineage_aware(runtime) -> None:
    result = _user_event(runtime)
    event_id = result["object_id"]
    runtime.services.create_life_interpretation(
        event_id, "A current interpretation.", principal="user"
    )
    blocked = runtime.services.preview_life_graph_erasure(
        [event_id], scope="target_only", principal="user"
    )
    blocked_payload = runtime.store.get(blocked)["payload"]
    assert blocked_payload["execution_allowed"] is False
    with pytest.raises(LifeGraphError, match="unsafe|blocked"):
        runtime.services.execute_life_graph_erasure(
            blocked, blocked_payload["confirmation_digest"], principal="user"
        )

    allowed = runtime.services.preview_life_graph_erasure(
        [event_id], scope="derived_lineage", principal="user"
    )
    digest = runtime.store.get(allowed)["payload"]["confirmation_digest"]
    row = runtime.store.get(event_id)
    payload = dict(row["payload"])
    payload["summary"] += " Updated after preview."
    runtime.store.put(
        row["object_type"], payload, object_id=event_id,
        sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor="user",
    )
    with pytest.raises(LifeGraphError, match="stale"):
        runtime.services.execute_life_graph_erasure(
            allowed, digest, principal="user"
        )

    fresh = runtime.services.preview_life_graph_erasure(
        [event_id], scope="derived_lineage", principal="user"
    )
    fresh_payload = runtime.store.get(fresh)["payload"]
    result = runtime.services.execute_life_graph_erasure(
        fresh, fresh_payload["confirmation_digest"], principal="user"
    )
    assert event_id in result["affected_ids"]
    assert runtime.store.get(event_id) is None
    receipt = runtime.store.get(fresh)
    assert receipt["payload"]["status"] == "executed"


def test_life_story_session_is_bounded_and_does_not_create_biography(runtime) -> None:
    before = runtime.services.life_graph()["counts"]
    result = runtime.services.start_life_story_session(
        focus_domains=["life_timeline", "childhood", "important_people"],
        time_budget_minutes=10,
        principal="user",
    )
    assert result["domains"] == ["life_timeline", "childhood"]
    assert len(result["question_ids"]) == 2
    after = runtime.services.life_graph()["counts"]
    assert before == after
    for question_id in result["question_ids"]:
        assert runtime.store.get(question_id)["object_type"] == "calibration_question"


def test_dashboard_excludes_sealed_and_keeps_raw_journals_out(runtime) -> None:
    runtime.services.create_person_record("Visible person", principal="user")
    sealed_source = runtime.services.submit_personal_evidence(
        "Sealed person source", sensitivity="restricted", privacy_mode="sealed"
    )["id"]
    runtime.services.create_person_record(
        "Sealed person", source_ids=[sealed_source], actor="memory_steward"
    )
    runtime.services.journal_add("raw journal marker", privacy="private")
    serialized = json.dumps(runtime.services.life_graph())
    assert "Visible person" in serialized
    assert "Sealed person" not in serialized
    assert "raw journal marker" not in serialized


def test_reference_privacy_raises_event_relationship_and_interpretation(runtime) -> None:
    sealed_source = runtime.services.submit_personal_evidence(
        "sealed person source", sensitivity="restricted", privacy_mode="sealed"
    )["id"]
    sealed_person = runtime.services.create_person_record(
        "Sealed person", source_ids=[sealed_source], actor="memory_steward"
    )["object_id"]
    ordinary_source = runtime.services.submit_personal_evidence(
        "ordinary relationship source", sensitivity="ordinary", privacy_mode="normal"
    )["id"]
    relationship = runtime.services.create_relationship_record(
        "Sensitive relationship", [sealed_person], source_ids=[ordinary_source],
        sensitivity="ordinary", privacy_mode="normal", actor="memory_steward",
    )["object_id"]
    relationship_row = runtime.store.get(relationship, include_sealed=True)
    assert relationship_row["sensitivity"] == "restricted"
    assert relationship_row["privacy_mode"] == "sealed"

    event = runtime.services.create_autobiographical_event(
        "Sensitive linked event", "Linked to a sealed relationship.",
        source_ids=[ordinary_source], relationship_ids=[relationship],
        sensitivity="ordinary", privacy_mode="normal", actor="memory_steward",
    )["object_id"]
    event_row = runtime.store.get(event, include_sealed=True)
    assert event_row["sensitivity"] == "restricted"
    assert event_row["privacy_mode"] == "sealed"

    interpretation = runtime.services.create_life_interpretation(
        event, "An agent hypothesis about a sealed event.", source_ids=[ordinary_source],
        sensitivity="ordinary", privacy_mode="normal", actor="memory_steward",
    )["object_id"]
    interpretation_row = runtime.store.get(interpretation, include_sealed=True)
    assert interpretation_row["privacy_mode"] == "sealed"
    assert interpretation not in {row["id"] for row in runtime.services.life_graph()["interpretations"]}


def test_relationship_event_is_linked_private_and_user_confirmed(runtime) -> None:
    person = runtime.services.create_person_record("Friend", principal="user")["object_id"]
    relationship = runtime.services.create_relationship_record(
        "Friendship", [person], relationship_type="friend", principal="user"
    )["object_id"]
    event = runtime.services.create_autobiographical_event(
        "Reconnected", "We resumed contact after a long interval.",
        event_type="relationship", relationship_ids=[relationship], principal="user",
    )["object_id"]
    result = runtime.services.create_relationship_event_record(
        relationship, "Reconnection", "Contact resumed.",
        event_id=event, event_time="2025", principal="user",
    )
    row = runtime.store.get(result["object_id"])
    assert row["object_type"] == "relationship_event"
    assert row["payload"]["review_status"] == "confirmed"
    assert row["payload"]["relationship_id"] == relationship
    assert row["payload"]["event_id"] == event
    relations = {(e["source_id"], e["target_id"], e["relation"]) for e in runtime.store.edges(row["id"])}
    assert (relationship, row["id"], "has_relationship_event") in relations
    assert (row["id"], event, "describes_event") in relations
    assert row["id"] in {item["id"] for item in runtime.services.life_graph()["relationship_events"]}


def test_identity_contradiction_resolution_preserves_temporal_explanation(runtime) -> None:
    evidence_a = runtime.services.submit_personal_evidence(
        "I preferred studying alone in 2024.", event_time="2024"
    )["id"]
    evidence_b = runtime.services.submit_personal_evidence(
        "I prefer group study for mathematics in 2026.", event_time="2026"
    )["id"]
    claim_a = runtime.services.propose_luis_b_update(
        "Prefers studying alone", [evidence_a], confidence=0.9,
        domain="study_preferences", epistemic_type="explicit",
    )
    claim_b = runtime.services.propose_luis_b_update(
        "Prefers group study for mathematics", [evidence_b], confidence=0.9,
        domain="study_preferences", epistemic_type="explicit",
    )
    case = runtime.services.identity.open_contradiction(
        claim_a, claim_b,
        reason="The preferences differ across time and subject context.",
        relationship="temporal_change",
    )
    runtime.services.resolve_identity_contradiction(
        case,
        resolution="temporal_change",
        notes="Both records remain valid for their respective periods and contexts.",
        principal="user",
    )
    row = runtime.store.get(case)
    assert row["payload"]["status"] == "resolved"
    assert row["payload"]["resolution"] == "temporal_change"
    assert runtime.store.get(claim_a)["payload"]["status"] != "contradicted"
    assert runtime.store.get(claim_b)["payload"]["status"] != "contradicted"
