"""Governed autobiographical life graph for Luis-B.

The graph stores user-confirmed or evidence-backed records separately from
interpretations.  Agent-created records remain proposed until the user confirms
them.  References among people, places, contexts, relationships, epochs and
events are non-derivation edges; source evidence and interpretations are
lineage-bearing derivations so correction and erasure propagate safely.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any, Iterable

from .store import SENSITIVITY_ORDER, sha256_text, utc_now


class LifeGraphError(RuntimeError):
    pass


GRAPH_TYPES = {
    "life_epoch",
    "autobiographical_event",
    "person",
    "relationship",
    "relationship_event",
    "place",
    "context",
    "interpretation_record",
}

SOURCE_TYPES = {
    "personal_evidence",
    "memory",
    "calibration_answer",
    "journal_proposal",
    "selected_conversation_excerpt",
    "luis_b_claim",
}

ERASABLE_TYPES = GRAPH_TYPES | {
    "life_graph_correction_request",
    "memory",
    "personal_evidence",
    "luis_b_claim",
    "calibration_answer",
    "journal_entry",
}

PRIVACY_ORDER = {"normal": 0, "private": 1, "restricted": 2, "sealed": 3}

REFERENCE_RELATIONS = {
    "part_of_epoch",
    "involves_person",
    "occurred_at_place",
    "has_context",
    "concerns_relationship",
    "relates_to_person",
    "describes_event",
    "requests_erasure_of",
}

CORRECTABLE_FIELDS: dict[str, set[str]] = {
    "life_epoch": {"title", "summary", "start_time", "end_time", "temporal_precision", "confidence", "review_status"},
    "autobiographical_event": {"title", "summary", "event_time", "end_time", "temporal_precision", "event_type", "significance", "confidence", "review_status"},
    "person": {"display_name", "aliases", "relationship_context", "status", "confidence", "review_status"},
    "relationship": {"title", "relationship_type", "summary", "status", "start_time", "end_time", "temporal_precision", "confidence", "review_status"},
    "relationship_event": {"title", "summary", "event_time", "confidence", "review_status"},
    "place": {"name", "place_type", "coarse_location", "location_detail_scope", "start_time", "end_time", "confidence", "review_status"},
    "context": {"title", "context_type", "summary", "start_time", "end_time", "confidence", "review_status"},
    "interpretation_record": {"interpretation", "perspective", "confidence", "review_status", "valid_from", "valid_to"},
}


@dataclass(frozen=True)
class ErasurePreview:
    target_ids: list[str]
    affected_ids: list[str]
    digest: str
    execution_allowed: bool
    blocked_reason: str | None


class AutobiographyManager:
    def __init__(self, store: Any) -> None:
        self.store = store

    # ------------------------------------------------------------------
    # Validation and common persistence helpers
    # ------------------------------------------------------------------
    def _row(
        self,
        object_id: str,
        expected: str | set[str] | None = None,
        *,
        include_sealed: bool = True,
    ) -> dict[str, Any]:
        row = self.store.get(object_id, include_sealed=include_sealed)
        if not row:
            raise LifeGraphError(f"object not found: {object_id}")
        if expected is not None:
            allowed = {expected} if isinstance(expected, str) else set(expected)
            if row["object_type"] not in allowed:
                raise LifeGraphError(
                    f"expected {sorted(allowed)}, got {row['object_type']}"
                )
        return row

    def _sources(self, source_ids: Iterable[str]) -> list[dict[str, Any]]:
        ids = list(dict.fromkeys(str(item) for item in source_ids if str(item)))
        if not ids:
            raise LifeGraphError("autobiographical records require source lineage")
        rows = []
        for source_id in ids:
            row = self._row(source_id, SOURCE_TYPES)
            rows.append(row)
        return rows

    def _privacy(
        self,
        source_rows: list[dict[str, Any]],
        requested_sensitivity: str,
        requested_mode: str,
    ) -> tuple[str, str]:
        if requested_sensitivity not in SENSITIVITY_ORDER:
            raise LifeGraphError("unknown sensitivity")
        if requested_mode not in PRIVACY_ORDER:
            raise LifeGraphError("unknown privacy mode")
        sensitivity = max(
            [requested_sensitivity, *(row["sensitivity"] for row in source_rows)],
            key=lambda value: SENSITIVITY_ORDER[value],
        )
        privacy_mode = max(
            [requested_mode, *(row["privacy_mode"] for row in source_rows)],
            key=lambda value: PRIVACY_ORDER[value],
        )
        return sensitivity, privacy_mode

    @staticmethod
    def _review_status(actor: str, requested: str | None = None) -> str:
        if actor == "user":
            return "confirmed" if requested in {None, "confirmed", "proposed"} else requested
        if requested in {"disputed", "archived"}:
            return requested
        return "proposed"

    def _verify_refs(self, refs: Iterable[str], expected: str) -> list[str]:
        ids = list(dict.fromkeys(str(item) for item in refs if str(item)))
        for object_id in ids:
            self._row(object_id, expected)
        return ids

    def _put_sourced(
        self,
        object_type: str,
        payload: dict[str, Any],
        *,
        source_ids: list[str],
        sensitivity: str,
        privacy_mode: str,
        actor: str,
        reference_edges: list[dict[str, Any]] | None = None,
    ) -> str:
        rows = self._sources(source_ids)
        final_sensitivity, final_mode = self._privacy(
            rows, sensitivity, privacy_mode
        )
        oid = str(uuid.uuid4())
        edges = [
            {"source": source_id, "target": oid, "relation": "supports"}
            for source_id in source_ids
        ]
        edges.extend(reference_edges or [])
        self.store.put_graph(
            [
                {
                    "object_type": object_type,
                    "payload": payload,
                    "object_id": oid,
                    "sensitivity": final_sensitivity,
                    "privacy_mode": final_mode,
                }
            ],
            edges,
            actor=actor,
        )
        return oid

    # ------------------------------------------------------------------
    # Canonical graph creation
    # ------------------------------------------------------------------
    def create_epoch(
        self,
        title: str,
        summary: str,
        *,
        source_ids: list[str],
        start_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        now = utc_now()
        payload = {
            "title": title,
            "summary": summary,
            "start_time": start_time,
            "end_time": end_time,
            "temporal_precision": temporal_precision,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        return self._put_sourced(
            "life_epoch", payload, source_ids=payload["source_ids"],
            sensitivity=sensitivity, privacy_mode=privacy_mode, actor=actor,
        )

    def create_person(
        self,
        display_name: str,
        *,
        source_ids: list[str],
        aliases: list[str] | None = None,
        relationship_context: str | None = None,
        status: str = "active",
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        now = utc_now()
        payload = {
            "display_name": display_name,
            "aliases": list(dict.fromkeys(aliases or [])),
            "relationship_context": relationship_context,
            "status": status,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        return self._put_sourced(
            "person", payload, source_ids=payload["source_ids"],
            sensitivity=sensitivity, privacy_mode=privacy_mode, actor=actor,
        )

    def create_place(
        self,
        name: str,
        *,
        source_ids: list[str],
        place_type: str = "other",
        coarse_location: str | None = None,
        location_detail_scope: str = "not_stored",
        start_time: str | None = None,
        end_time: str | None = None,
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        now = utc_now()
        payload = {
            "name": name,
            "place_type": place_type,
            "coarse_location": coarse_location,
            "location_detail_scope": location_detail_scope,
            "start_time": start_time,
            "end_time": end_time,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        return self._put_sourced(
            "place", payload, source_ids=payload["source_ids"],
            sensitivity=sensitivity, privacy_mode=privacy_mode, actor=actor,
        )

    def create_context(
        self,
        title: str,
        *,
        source_ids: list[str],
        context_type: str = "other",
        summary: str = "",
        start_time: str | None = None,
        end_time: str | None = None,
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        now = utc_now()
        payload = {
            "title": title,
            "context_type": context_type,
            "summary": summary,
            "start_time": start_time,
            "end_time": end_time,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        return self._put_sourced(
            "context", payload, source_ids=payload["source_ids"],
            sensitivity=sensitivity, privacy_mode=privacy_mode, actor=actor,
        )

    def create_relationship(
        self,
        title: str,
        person_ids: list[str],
        *,
        source_ids: list[str],
        relationship_type: str = "other",
        summary: str = "",
        status: str = "active",
        start_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        persons = self._verify_refs(person_ids, "person")
        now = utc_now()
        oid = str(uuid.uuid4())
        payload = {
            "title": title,
            "person_ids": persons,
            "relationship_type": relationship_type,
            "summary": summary,
            "status": status,
            "start_time": start_time,
            "end_time": end_time,
            "temporal_precision": temporal_precision,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        sources = self._sources(payload["source_ids"])
        referenced = [self._row(person_id, "person") for person_id in persons]
        final_sensitivity, final_mode = self._privacy(
            [*sources, *referenced], sensitivity, privacy_mode
        )
        edges = [
            {"source": source_id, "target": oid, "relation": "supports"}
            for source_id in payload["source_ids"]
        ] + [
            {"source": oid, "target": person_id, "relation": "relates_to_person"}
            for person_id in persons
        ]
        self.store.put_graph(
            [{"object_type": "relationship", "payload": payload, "object_id": oid,
              "sensitivity": final_sensitivity, "privacy_mode": final_mode}],
            edges, actor=actor,
        )
        return oid

    def create_event(
        self,
        title: str,
        summary: str,
        *,
        source_ids: list[str],
        event_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        event_type: str = "other",
        significance: float = 0.5,
        confidence: float = 1.0,
        epistemic_type: str = "explicit",
        review_status: str | None = None,
        epoch_ids: list[str] | None = None,
        person_ids: list[str] | None = None,
        place_ids: list[str] | None = None,
        context_ids: list[str] | None = None,
        relationship_ids: list[str] | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        epochs = self._verify_refs(epoch_ids or [], "life_epoch")
        people = self._verify_refs(person_ids or [], "person")
        places = self._verify_refs(place_ids or [], "place")
        contexts = self._verify_refs(context_ids or [], "context")
        relationships = self._verify_refs(relationship_ids or [], "relationship")
        now = utc_now()
        oid = str(uuid.uuid4())
        payload = {
            "title": title,
            "summary": summary,
            "event_time": event_time,
            "end_time": end_time,
            "temporal_precision": temporal_precision,
            "event_type": event_type,
            "significance": float(significance),
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "epistemic_type": epistemic_type,
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        sources = self._sources(payload["source_ids"])
        referenced = [
            *(self._row(item, "life_epoch") for item in epochs),
            *(self._row(item, "person") for item in people),
            *(self._row(item, "place") for item in places),
            *(self._row(item, "context") for item in contexts),
            *(self._row(item, "relationship") for item in relationships),
        ]
        final_sensitivity, final_mode = self._privacy(
            [*sources, *referenced], sensitivity, privacy_mode
        )
        edges = [
            {"source": source_id, "target": oid, "relation": "supports"}
            for source_id in payload["source_ids"]
        ]
        edges.extend({"source": oid, "target": item, "relation": "part_of_epoch"} for item in epochs)
        edges.extend({"source": oid, "target": item, "relation": "involves_person"} for item in people)
        edges.extend({"source": oid, "target": item, "relation": "occurred_at_place"} for item in places)
        edges.extend({"source": oid, "target": item, "relation": "has_context"} for item in contexts)
        edges.extend({"source": oid, "target": item, "relation": "concerns_relationship"} for item in relationships)
        self.store.put_graph(
            [{"object_type": "autobiographical_event", "payload": payload,
              "object_id": oid, "sensitivity": final_sensitivity,
              "privacy_mode": final_mode}],
            list(edges), actor=actor,
        )
        return oid

    def create_relationship_event(
        self,
        relationship_id: str,
        title: str,
        summary: str,
        *,
        source_ids: list[str],
        event_id: str | None = None,
        event_time: str | None = None,
        confidence: float = 1.0,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        self._row(relationship_id, "relationship")
        if event_id is not None:
            self._row(event_id, "autobiographical_event")
        now = utc_now()
        oid = str(uuid.uuid4())
        payload = {
            "relationship_id": relationship_id,
            "event_id": event_id,
            "title": title,
            "summary": summary,
            "event_time": event_time,
            "source_ids": list(dict.fromkeys(source_ids)),
            "confidence": float(confidence),
            "review_status": self._review_status(actor, review_status),
            "created_at": now,
            "updated_at": now,
        }
        sources = self._sources(payload["source_ids"])
        referenced = [self._row(relationship_id, "relationship")]
        if event_id:
            referenced.append(self._row(event_id, "autobiographical_event"))
        final_sensitivity, final_mode = self._privacy(
            [*sources, *referenced], sensitivity, privacy_mode
        )
        edges = [
            {"source": source_id, "target": oid, "relation": "supports"}
            for source_id in payload["source_ids"]
        ]
        edges.append({"source": relationship_id, "target": oid, "relation": "has_relationship_event"})
        if event_id:
            edges.append({"source": oid, "target": event_id, "relation": "describes_event"})
        self.store.put_graph(
            [{"object_type": "relationship_event", "payload": payload,
              "object_id": oid, "sensitivity": final_sensitivity,
              "privacy_mode": final_mode}],
            edges, actor=actor,
        )
        return oid

    def create_interpretation(
        self,
        target_id: str,
        interpretation: str,
        *,
        source_ids: list[str],
        perspective: str = "user_now",
        epistemic_type: str = "explicit",
        confidence: float = 1.0,
        replaces_id: str | None = None,
        valid_from: str | None = None,
        valid_to: str | None = None,
        review_status: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "memory_steward",
    ) -> str:
        target = self._row(target_id, GRAPH_TYPES | {"memory", "luis_b_claim"})
        old = None
        if replaces_id:
            old = self._row(replaces_id, "interpretation_record")
            if old["payload"]["target_id"] != target_id:
                raise LifeGraphError("replacement interpretation targets another object")
        now = utc_now()
        oid = str(uuid.uuid4())
        payload = {
            "target_id": target_id,
            "target_type": target["object_type"],
            "interpretation": interpretation,
            "perspective": perspective,
            "epistemic_type": epistemic_type,
            "confidence": float(confidence),
            "source_ids": list(dict.fromkeys(source_ids)),
            "review_status": self._review_status(actor, review_status),
            "replaces_id": replaces_id,
            "valid_from": valid_from,
            "valid_to": valid_to,
            "created_by": actor,
            "created_at": now,
            "updated_at": now,
        }
        sources = self._sources(payload["source_ids"])
        inherited = [target]
        if old:
            inherited.append(old)
        final_sensitivity, final_mode = self._privacy(
            [*sources, *inherited], sensitivity, privacy_mode
        )
        edges = [
            {"source": source_id, "target": oid, "relation": "supports"}
            for source_id in payload["source_ids"]
        ]
        edges.append({"source": target_id, "target": oid, "relation": "interpreted_by"})
        if replaces_id:
            edges.append({"source": replaces_id, "target": oid, "relation": "superseded_by"})
        self.store.put_graph(
            [{"object_type": "interpretation_record", "payload": payload,
              "object_id": oid, "sensitivity": final_sensitivity,
              "privacy_mode": final_mode}],
            edges, actor=actor,
        )
        if old:
            old_payload = dict(old["payload"])
            old_payload["review_status"] = "superseded"
            old_payload["valid_to"] = old_payload.get("valid_to") or now
            old_payload["updated_at"] = now
            self.store.put(
                "interpretation_record", old_payload, object_id=replaces_id,
                sensitivity=old["sensitivity"], privacy_mode=old["privacy_mode"],
                actor=actor,
            )
        return oid

    def confirm(self, object_id: str, *, actor: str = "user") -> str:
        row = self._row(object_id, GRAPH_TYPES)
        payload = dict(row["payload"])
        if payload.get("review_status") == "archived":
            raise LifeGraphError("archived object cannot be confirmed")
        payload["review_status"] = "confirmed"
        payload["updated_at"] = utc_now()
        self.store.put(
            row["object_type"], payload, object_id=object_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        return object_id

    # ------------------------------------------------------------------
    # Corrections and interpretation history
    # ------------------------------------------------------------------
    def request_correction(
        self,
        target_id: str,
        *,
        action: str,
        changes: dict[str, Any],
        reason: str | None,
        supporting_evidence_id: str,
        actor: str = "user",
    ) -> str:
        target = self._row(target_id, set(CORRECTABLE_FIELDS))
        evidence = self._row(supporting_evidence_id, "personal_evidence")
        if action not in {"correct_fields", "annotate", "unlink_reference"}:
            raise LifeGraphError("unknown correction action")
        if not isinstance(changes, dict) or not changes:
            raise LifeGraphError("correction changes are required")
        if action == "correct_fields":
            disallowed = set(changes) - CORRECTABLE_FIELDS[target["object_type"]]
            if disallowed:
                raise LifeGraphError(f"uncorrectable fields: {sorted(disallowed)}")
        elif action == "annotate":
            if set(changes) != {"interpretation"} or not str(changes["interpretation"]).strip():
                raise LifeGraphError("annotation requires exactly one interpretation")
        else:
            required = {"relation", "related_id", "direction"}
            if set(changes) != required:
                raise LifeGraphError("unlink requires relation, related_id and direction")
            if changes["relation"] not in REFERENCE_RELATIONS:
                raise LifeGraphError("only non-derivation reference edges can be unlinked")
            if changes["direction"] not in {"out", "in"}:
                raise LifeGraphError("unknown unlink direction")
        previous = json.dumps(target["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        payload = {
            "target_id": target_id,
            "target_type": target["object_type"],
            "action": action,
            "changes": changes,
            "reason": reason,
            "supporting_evidence_id": supporting_evidence_id,
            "status": "pending",
            "requested_at": utc_now(),
            "resolved_at": None,
            "result_object_id": None,
            "previous_version": int(target["version"]),
            "previous_payload_sha256": sha256_text(previous),
        }
        oid = str(uuid.uuid4())
        self.store.put_graph(
            [{"object_type": "life_graph_correction_request", "payload": payload,
              "object_id": oid, "sensitivity": max(target["sensitivity"], evidence["sensitivity"], key=lambda x:SENSITIVITY_ORDER[x]),
              "privacy_mode": max(target["privacy_mode"], evidence["privacy_mode"], key=lambda x:PRIVACY_ORDER[x])}],
            [
                {"source": supporting_evidence_id, "target": oid, "relation": "supports"},
                {"source": target_id, "target": oid, "relation": "corrected_by"},
            ],
            actor=actor,
        )
        return oid

    def apply_correction(self, request_id: str, *, actor: str = "user") -> dict[str, Any]:
        request = self._row(request_id, "life_graph_correction_request")
        rp = dict(request["payload"])
        if rp["status"] != "pending":
            raise LifeGraphError("correction request is not pending")
        target = self._row(rp["target_id"], rp["target_type"])
        current = json.dumps(target["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if int(target["version"]) != int(rp["previous_version"]) or sha256_text(current) != rp["previous_payload_sha256"]:
            raise LifeGraphError("correction request is stale; preview the current record again")
        evidence_id = rp["supporting_evidence_id"]
        result_id = target["id"]
        if rp["action"] == "correct_fields":
            payload = dict(target["payload"])
            payload.update(rp["changes"])
            payload["source_ids"] = list(dict.fromkeys([*payload.get("source_ids", []), evidence_id]))
            payload["updated_at"] = utc_now()
            payload["review_status"] = "confirmed"
            self.store.put(
                target["object_type"], payload, object_id=target["id"],
                sensitivity=target["sensitivity"], privacy_mode=target["privacy_mode"],
                actor=actor,
            )
            self.store.link(evidence_id, target["id"], "supports", actor=actor)
        elif rp["action"] == "annotate":
            result_id = self.create_interpretation(
                target["id"], str(rp["changes"]["interpretation"]),
                source_ids=[evidence_id], perspective="user_now",
                epistemic_type="explicit", confidence=1.0,
                sensitivity=target["sensitivity"], privacy_mode=target["privacy_mode"],
                actor=actor,
            )
        else:
            changes = rp["changes"]
            if changes["direction"] == "out":
                source, destination = target["id"], changes["related_id"]
            else:
                source, destination = changes["related_id"], target["id"]
            if not self.store.unlink(source, destination, changes["relation"], actor=actor):
                raise LifeGraphError("reference edge not found")
        rp["status"] = "applied"
        rp["resolved_at"] = utc_now()
        rp["result_object_id"] = result_id
        rp["resolution_summary"] = rp.get("reason") or "explicit user correction applied"
        self.store.put(
            "life_graph_correction_request", rp, object_id=request_id,
            sensitivity=request["sensitivity"], privacy_mode=request["privacy_mode"],
            actor=actor,
        )
        self.store.link(request_id, result_id, "resulted_in", actor=actor)
        return {"request_id": request_id, "target_id": target["id"], "result_object_id": result_id}

    # ------------------------------------------------------------------
    # Erasure preview and execution
    # ------------------------------------------------------------------
    def _preview(self, target_ids: list[str], scope: str) -> ErasurePreview:
        if scope not in {"target_only", "derived_lineage"}:
            raise LifeGraphError("unknown erasure scope")
        targets = list(dict.fromkeys(target_ids))
        if not targets:
            raise LifeGraphError("erasure requires at least one target")
        affected: set[str] = set()
        blocked_reason = None
        for object_id in targets:
            row = self._row(object_id, ERASABLE_TYPES, include_sealed=False)
            if row["privacy_mode"] == "sealed":
                raise LifeGraphError("sealed objects require a non-browser explicit-user workflow")
            descendants = [item for item in self.store.descendants(object_id) if self.store.get(item, include_sealed=True)]
            affected.add(object_id)
            if scope == "derived_lineage":
                affected.update(descendants)
            elif descendants:
                blocked_reason = "target-only erasure is unsafe because derived records exist"
        snapshot = []
        for object_id in sorted(affected):
            row = self.store.get(object_id, include_sealed=True)
            if not row:
                continue
            payload = json.dumps(row["payload"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            snapshot.append({
                "id": object_id,
                "object_type": row["object_type"],
                "version": int(row["version"]),
                "payload_sha256": sha256_text(payload),
            })
        digest = hashlib.sha256(
            json.dumps({"target_ids": targets, "scope": scope, "snapshot": snapshot}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return ErasurePreview(targets, [item["id"] for item in snapshot], digest, blocked_reason is None, blocked_reason)

    def preview_erasure(
        self,
        target_ids: list[str],
        *,
        scope: str = "derived_lineage",
        reason: str | None = None,
        actor: str = "user",
    ) -> str:
        preview = self._preview(target_ids, scope)
        now = utc_now()
        payload = {
            "target_ids": preview.target_ids,
            "scope": scope,
            "reason": reason,
            "status": "previewed",
            "requested_at": now,
            "previewed_at": now,
            "confirmed_at": None,
            "executed_at": None,
            "affected_ids": preview.affected_ids,
            "affected_count": len(preview.affected_ids),
            "confirmation_digest": preview.digest,
            "execution_allowed": preview.execution_allowed,
            "blocked_reason": preview.blocked_reason,
        }
        oid = str(uuid.uuid4())
        edges = [
            {"source": oid, "target": target_id, "relation": "requests_erasure_of"}
            for target_id in preview.target_ids
        ]
        self.store.put_graph(
            [{"object_type": "erasure_request", "payload": payload,
              "object_id": oid, "sensitivity": "sensitive",
              "privacy_mode": "restricted"}],
            edges, actor=actor,
        )
        return oid

    def execute_erasure(
        self,
        request_id: str,
        confirmation_digest: str,
        *,
        actor: str = "user",
    ) -> dict[str, Any]:
        request = self._row(request_id, "erasure_request", include_sealed=False)
        payload = dict(request["payload"])
        if payload["status"] != "previewed":
            raise LifeGraphError("erasure request is not awaiting confirmation")
        if not payload["execution_allowed"]:
            raise LifeGraphError(payload.get("blocked_reason") or "erasure is blocked")
        if confirmation_digest != payload["confirmation_digest"]:
            raise LifeGraphError("erasure confirmation digest mismatch")
        fresh = self._preview(payload["target_ids"], payload["scope"])
        if fresh.digest != confirmation_digest or fresh.affected_ids != payload["affected_ids"]:
            raise LifeGraphError("erasure preview is stale; create a new preview")
        payload["status"] = "confirmed"
        payload["confirmed_at"] = utc_now()
        self.store.put(
            "erasure_request", payload, object_id=request_id,
            sensitivity=request["sensitivity"], privacy_mode=request["privacy_mode"],
            actor=actor,
        )
        payload["status"] = "executing"
        self.store.put(
            "erasure_request", payload, object_id=request_id,
            sensitivity=request["sensitivity"], privacy_mode=request["privacy_mode"],
            actor=actor,
        )
        actual: set[str] = set()
        try:
            for target_id in payload["target_ids"]:
                if payload["scope"] == "derived_lineage":
                    actual.update(self.store.delete_with_lineage(target_id, payload.get("reason") or "explicit user erasure", actor=actor))
                else:
                    actual.update(self.store.invalidate_only(target_id, payload.get("reason") or "explicit user erasure", actor=actor))
        except Exception as exc:
            payload["status"] = "failed"
            payload["failure_reason"] = type(exc).__name__
            self.store.put(
                "erasure_request", payload, object_id=request_id,
                sensitivity=request["sensitivity"], privacy_mode=request["privacy_mode"],
                actor=actor,
            )
            raise
        payload["status"] = "executed"
        payload["executed_at"] = utc_now()
        payload["affected_ids"] = sorted(actual)
        payload["affected_count"] = len(actual)
        self.store.put(
            "erasure_request", payload, object_id=request_id,
            sensitivity=request["sensitivity"], privacy_mode=request["privacy_mode"],
            actor=actor,
        )
        return {"request_id": request_id, "affected_ids": sorted(actual), "affected_count": len(actual)}

    def cancel_erasure(self, request_id: str, *, actor: str = "user") -> str:
        row = self._row(request_id, "erasure_request")
        payload = dict(row["payload"])
        if payload["status"] not in {"previewed", "confirmed"}:
            raise LifeGraphError("erasure request cannot be cancelled")
        payload["status"] = "cancelled"
        self.store.put(
            "erasure_request", payload, object_id=request_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        return request_id

    # ------------------------------------------------------------------
    # Inspection
    # ------------------------------------------------------------------
    def history(self, target_id: str, *, include_sealed: bool = False) -> dict[str, Any]:
        target = self._row(target_id, include_sealed=include_sealed)
        if target["privacy_mode"] == "sealed" and not include_sealed:
            raise LifeGraphError("sealed history requires explicit user access")
        interpretations = [
            row for row in self.store.query(
                ["interpretation_record"], max_sensitivity="restricted",
                privacy_modes=("normal", "private", "restricted", "sealed") if include_sealed else ("normal", "private", "restricted"),
                limit=1000,
            ) if row["payload"].get("target_id") == target_id
        ]
        corrections = [
            row for row in self.store.query(
                ["life_graph_correction_request"], max_sensitivity="restricted",
                privacy_modes=("normal", "private", "restricted"), limit=1000,
            ) if row["payload"].get("target_id") == target_id
        ]
        return {
            "target": target,
            "versions": self.store.versions(target_id),
            "interpretations": interpretations,
            "corrections": corrections,
            "edges": self.store.edges(target_id),
        }

    def dashboard(self, *, limit: int = 1000) -> dict[str, Any]:
        types = [
            "life_epoch", "autobiographical_event", "person", "relationship",
            "relationship_event", "place", "context", "interpretation_record",
            "life_graph_correction_request", "erasure_request", "contradiction_case",
        ]
        rows = self.store.query(
            types, max_sensitivity="sensitive",
            privacy_modes=("normal", "private", "restricted"), limit=limit,
        )
        groups: dict[str, list[dict[str, Any]]] = {name: [] for name in types}
        ids = set()
        for row in rows:
            safe = dict(row)
            safe["version_count"] = len(self.store.versions(row["id"]))
            groups[row["object_type"]].append(safe)
            ids.add(row["id"])
        edge_rows: dict[tuple[str, str, str], dict[str, Any]] = {}
        for object_id in ids:
            for edge in self.store.edges(object_id):
                key = (edge["source_id"], edge["target_id"], edge["relation"])
                if key in edge_rows:
                    continue
                if edge["source_id"] in ids and edge["target_id"] in ids:
                    edge_rows[key] = edge
        return {
            "epochs": groups["life_epoch"],
            "events": groups["autobiographical_event"],
            "people": groups["person"],
            "relationships": groups["relationship"],
            "relationship_events": groups["relationship_event"],
            "places": groups["place"],
            "contexts": groups["context"],
            "interpretations": groups["interpretation_record"],
            "corrections": groups["life_graph_correction_request"],
            "erasure_requests": groups["erasure_request"],
            "contradictions": groups["contradiction_case"],
            "edges": sorted(edge_rows.values(), key=lambda row: (row["relation"], row["source_id"], row["target_id"])),
            "counts": {name: len(items) for name, items in groups.items()},
            "principles": {
                "model_inference_is_biography": False,
                "agent_proposals_require_confirmation": True,
                "historical_and_current_interpretations_are_separate": True,
                "reference_edges_trigger_erasure": False,
                "source_lineage_erasure_propagates": True,
                "sealed_content_exposed": False,
            },
        }
