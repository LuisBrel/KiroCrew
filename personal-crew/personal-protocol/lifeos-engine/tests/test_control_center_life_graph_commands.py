from __future__ import annotations

import json

import pytest

from runtime.app import build_runtime
from runtime.command_layer import CommandError, UserCommandService

DB_SECRET = "life-graph-command-encrypted-store-passphrase"


def _runtime(root, tmp_path):
    return build_runtime(
        root,
        tmp_path / "state" / "lifeos.db.enc",
        storage_backend="encrypted_memory",
        passphrase=DB_SECRET,
    )


def _execute(commands, command_type, payload, key):
    return commands.execute(
        command_type,
        payload,
        idempotency_key=key,
        confirmation_verified=True,
    )


def _primary(result):
    return result["receipt"]["result_summary"]["primary_id"]


def test_encrypted_life_graph_command_lifecycle(root, tmp_path) -> None:
    marker = "ENCRYPTED-LIFE-GRAPH-MARKER-8bb1"
    path = tmp_path / "state" / "lifeos.db.enc"
    runtime = _runtime(root, tmp_path)
    try:
        commands = UserCommandService(runtime.services, root)
        epoch = _primary(_execute(commands, "life_graph.epoch.create", {
            "title": "University years",
            "summary": marker + " educational chapter",
            "start_time": "2024",
            "end_time": None,
            "temporal_precision": "year",
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-epoch-1"))
        person = _primary(_execute(commands, "life_graph.person.create", {
            "display_name": "Study partner",
            "aliases": [],
            "relationship_context": "Collaborated on difficult coursework",
            "status": "active",
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-person-1"))
        place = _primary(_execute(commands, "life_graph.place.create", {
            "name": "University library",
            "place_type": "school",
            "coarse_location": "Madrid",
            "location_detail_scope": "coarse",
            "start_time": "2024",
            "end_time": None,
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-place-1"))
        context = _primary(_execute(commands, "life_graph.context.create", {
            "title": "Mathematics degree",
            "context_type": "education",
            "summary": "Formal study context",
            "start_time": "2024",
            "end_time": None,
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-context-1"))
        relationship = _primary(_execute(commands, "life_graph.relationship.create", {
            "title": "Study partnership",
            "person_ids": [person],
            "relationship_type": "classmate",
            "summary": "A collaborative academic relationship",
            "status": "active",
            "start_time": "2025",
            "end_time": None,
            "temporal_precision": "year",
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-relationship-1"))
        event = _primary(_execute(commands, "life_graph.event.create", {
            "title": "Passed a difficult analysis assessment",
            "summary": marker + " after a sustained study period",
            "event_time": "2026-06",
            "end_time": None,
            "temporal_precision": "month",
            "event_type": "achievement",
            "significance": 0.8,
            "epoch_ids": [epoch],
            "person_ids": [person],
            "place_ids": [place],
            "context_ids": [context],
            "relationship_ids": [relationship],
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-event-1"))
        relationship_event = _primary(_execute(commands, "life_graph.relationship_event.create", {
            "relationship_id": relationship,
            "event_id": event,
            "title": "Shared academic milestone",
            "summary": "The partnership contributed to the assessment outcome.",
            "event_time": "2026-06",
            "source_statement": None,
            "privacy_mode": "private",
            "confidence": 1,
        }, "life-relationship-event-1"))

        interpretation = _primary(_execute(commands, "life_graph.interpretation.create", {
            "target_id": event,
            "interpretation": "This showed that structured retrieval practice works for me.",
            "perspective": "user_now",
            "confidence": 1,
            "replaces_id": None,
            "valid_from": "2026-06",
            "valid_to": None,
            "privacy_mode": "private",
        }, "life-interpretation-1"))

        correction_result = _execute(commands, "life_graph.correction.request", {
            "target_id": event,
            "action": "correct_fields",
            "changes": {"title": "Passed the Analysis assessment"},
            "reason": "Use the official course wording.",
        }, "life-correction-request-1")
        correction = _primary(correction_result)
        _execute(commands, "life_graph.correction.apply", {
            "request_id": correction,
        }, "life-correction-apply-1")
        assert runtime.store.get(event)["payload"]["title"] == "Passed the Analysis assessment"

        preview_result = _execute(commands, "life_graph.erasure.preview", {
            "target_ids": [interpretation],
            "scope": "target_only",
            "reason": "Remove this interpretation while preserving the event.",
        }, "life-erasure-preview-1")
        request_id = _primary(preview_result)
        digest = runtime.store.get(request_id)["payload"]["confirmation_digest"]
        _execute(commands, "life_graph.erasure.execute", {
            "request_id": request_id,
            "confirmation_digest": digest,
        }, "life-erasure-execute-1")
        assert runtime.store.get(interpretation) is None
        assert runtime.store.get(event) is not None

        dashboard = runtime.services.life_graph()
        assert {row["id"] for row in dashboard["events"]} == {event}
        assert {row["id"] for row in dashboard["people"]} == {person}
        assert {row["id"] for row in dashboard["relationships"]} == {relationship}
        assert {row["id"] for row in dashboard["relationship_events"]} == {relationship_event}
        assert runtime.store.integrity_check() == "ok"
    finally:
        runtime.close()

    ciphertext = path.read_bytes()
    assert marker.encode("utf-8") not in ciphertext
    assert b"Passed the Analysis assessment" not in ciphertext


def test_browser_command_path_rejects_sealed_life_graph_mutation(root, tmp_path) -> None:
    runtime = _runtime(root, tmp_path)
    try:
        source = runtime.services.submit_personal_evidence(
            "sealed source",
            sensitivity="restricted",
            privacy_mode="sealed",
        )["id"]
        event = runtime.services.create_autobiographical_event(
            "Sealed event",
            "A sealed event",
            source_ids=[source],
            actor="memory_steward",
        )["object_id"]
        commands = UserCommandService(runtime.services, root)
        with pytest.raises(CommandError, match="sealed"):
            commands.validate("life_graph.correction.request", {
                "target_id": event,
                "action": "correct_fields",
                "changes": {"title": "Changed"},
                "reason": "Should fail",
            })
        with pytest.raises(CommandError, match="sealed"):
            commands.validate("life_graph.erasure.preview", {
                "target_ids": [event],
                "scope": "derived_lineage",
                "reason": None,
            })
    finally:
        runtime.close()
