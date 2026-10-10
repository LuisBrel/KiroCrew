"""Create, import, decide, and apply privacy-minimized external tutor handoffs."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import secrets
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

try:
    from .state_store import (
        StateStore,
        StateStoreError,
        bounded_path,
        canonical_bytes,
        digest_json,
        read_json,
        require_safe_id,
        utc_now,
    )
except ImportError:
    from state_store import (  # type: ignore
        StateStore,
        StateStoreError,
        bounded_path,
        canonical_bytes,
        digest_json,
        read_json,
        require_safe_id,
        utc_now,
    )


START_MARKER = "<<<LEARNING_PROTOCOL_REPORT_JSON>>>"
END_MARKER = "<<<END_LEARNING_PROTOCOL_REPORT_JSON>>>"
MAX_REPORT_BYTES = 1024 * 1024
STAGES = {
    "none",
    "recognition",
    "recall",
    "explanation",
    "guided-execution",
    "independent-execution",
    "transfer",
    "delayed-retention",
}
EVIDENCE_STAGES = STAGES - {"none"}
PROPOSAL_DOMAINS = {"progress", "reviews", "misconceptions", "roadmap", "projects", "exact_next_action"}
PROPOSAL_OPERATIONS = {"add", "update", "replace", "schedule"}
FORBIDDEN_EXTERNAL_KEYS = {
    "confirmed",
    "evidence_id",
    "canonical_id",
    "transaction_id",
    "workspace_revision",
}


def _expect_object(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise StateStoreError(f"{where} must be an object")
    return value


def _expect_list(value: Any, where: str, maximum: int) -> list[Any]:
    if not isinstance(value, list) or len(value) > maximum:
        raise StateStoreError(f"{where} must be an array with at most {maximum} items")
    return value


def _closed_keys(value: dict[str, Any], required: set[str], optional: set[str], where: str) -> None:
    missing = required - set(value)
    unknown = set(value) - required - optional
    if missing:
        raise StateStoreError(f"{where} is missing required fields: {sorted(missing)}")
    if unknown:
        raise StateStoreError(f"{where} contains unknown fields: {sorted(unknown)}")


def _bounded_string(value: Any, where: str, maximum: int, *, allow_empty: bool = True) -> str:
    if not isinstance(value, str) or len(value) > maximum or (not allow_empty and not value):
        raise StateStoreError(f"{where} must be a string of at most {maximum} characters")
    return value


def _bounded_number(value: Any, where: str, *, nullable: bool = False) -> float | None:
    if value is None and nullable:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise StateStoreError(f"{where} must be between 0 and 1")
    return float(value)


def _validate_json_shape(value: Any, where: str = "payload", depth: int = 0) -> None:
    if depth > 8:
        raise StateStoreError(f"{where} exceeds the maximum nesting depth")
    if isinstance(value, dict):
        if len(value) > 64:
            raise StateStoreError(f"{where} has too many fields")
        for key, child in value.items():
            if not isinstance(key, str) or len(key) > 128:
                raise StateStoreError(f"{where} contains an invalid key")
            if key.lower() in FORBIDDEN_EXTERNAL_KEYS:
                raise StateStoreError(f"External reports may not set governed field {key!r}")
            _validate_json_shape(child, f"{where}.{key}", depth + 1)
    elif isinstance(value, list):
        if len(value) > 256:
            raise StateStoreError(f"{where} has too many array items")
        for index, child in enumerate(value):
            _validate_json_shape(child, f"{where}[{index}]", depth + 1)
    elif isinstance(value, str):
        if len(value) > 8000:
            raise StateStoreError(f"{where} contains an oversized string")
    elif value is not None and not isinstance(value, (bool, int, float)):
        raise StateStoreError(f"{where} contains a non-JSON value")


def validate_report(report: Any) -> dict[str, Any]:
    report = _expect_object(report, "report")
    required = {
        "schema_version", "report_id", "handoff_id", "session_id", "binding_nonce",
        "base_revision", "provider", "timing", "learner_work", "evaluations",
        "state_proposals", "uncertainties", "privacy_declaration",
    }
    _closed_keys(report, required, set(), "report")
    if report["schema_version"] != "1.0":
        raise StateStoreError("Unsupported report schema_version")
    require_safe_id(report["report_id"], "report_id")
    require_safe_id(report["handoff_id"], "handoff_id")
    require_safe_id(report["session_id"], "session_id")
    if not isinstance(report["binding_nonce"], str) or len(report["binding_nonce"]) != 64:
        raise StateStoreError("binding_nonce must be a 64-character nonce")
    if not isinstance(report["base_revision"], int) or report["base_revision"] < 0:
        raise StateStoreError("base_revision must be a non-negative integer")

    provider = _expect_object(report["provider"], "provider")
    _closed_keys(provider, {"label", "model", "external_conversation_id"}, set(), "provider")
    _bounded_string(provider["label"], "provider.label", 128, allow_empty=False)
    _bounded_string(provider["model"], "provider.model", 128, allow_empty=False)
    if provider["external_conversation_id"] is not None:
        _bounded_string(provider["external_conversation_id"], "provider.external_conversation_id", 256)

    timing = _expect_object(report["timing"], "timing")
    _closed_keys(timing, {"claimed_started_at", "claimed_ended_at"}, set(), "timing")
    for key in ("claimed_started_at", "claimed_ended_at"):
        if timing[key] is not None:
            _bounded_string(timing[key], f"timing.{key}", 64)

    attempt_ids: set[str] = set()
    work_items = _expect_list(report["learner_work"], "learner_work", 64)
    for index, raw in enumerate(work_items):
        item = _expect_object(raw, f"learner_work[{index}]")
        _closed_keys(
            item,
            {"attempt_local_id", "topic_id", "stage", "response_summary", "response_sha256", "support_used", "artifacts"},
            set(),
            f"learner_work[{index}]",
        )
        attempt_id = require_safe_id(item["attempt_local_id"], "attempt_local_id")
        if attempt_id in attempt_ids:
            raise StateStoreError(f"Duplicate attempt_local_id: {attempt_id}")
        attempt_ids.add(attempt_id)
        _bounded_string(item["topic_id"], "topic_id", 256, allow_empty=False)
        if item["stage"] not in EVIDENCE_STAGES:
            raise StateStoreError(f"Invalid evidence stage: {item['stage']}")
        _bounded_string(item["response_summary"], "response_summary", 4000)
        if not isinstance(item["response_sha256"], str) or len(item["response_sha256"]) != 64:
            raise StateStoreError("response_sha256 must be a SHA-256 digest")
        for support in _expect_list(item["support_used"], "support_used", 32):
            _bounded_string(support, "support_used item", 500)
        for artifact in _expect_list(item["artifacts"], "artifacts", 32):
            artifact = _expect_object(artifact, "artifact")
            _closed_keys(artifact, {"logical_ref", "sha256", "size_bytes", "media_type"}, set(), "artifact")
            logical_ref = _bounded_string(artifact["logical_ref"], "artifact.logical_ref", 256, allow_empty=False)
            if logical_ref.startswith("/") or ".." in Path(logical_ref).parts:
                raise StateStoreError("Artifact logical_ref must be a bounded relative reference")
            if not isinstance(artifact["sha256"], str) or len(artifact["sha256"]) != 64:
                raise StateStoreError("Artifact sha256 must be a SHA-256 digest")
            if not isinstance(artifact["size_bytes"], int) or not 0 <= artifact["size_bytes"] <= 100 * 1024 * 1024:
                raise StateStoreError("Artifact size_bytes is invalid")
            _bounded_string(artifact["media_type"], "artifact.media_type", 128)

    evaluations = _expect_list(report["evaluations"], "evaluations", 64)
    for index, raw in enumerate(evaluations):
        item = _expect_object(raw, f"evaluations[{index}]")
        _closed_keys(
            item,
            {"attempt_local_id", "topic_id", "stage", "result", "score", "confidence", "rubric", "rationale", "verification", "status"},
            set(),
            f"evaluations[{index}]",
        )
        if item["attempt_local_id"] not in attempt_ids:
            raise StateStoreError("Each evaluation must reference learner_work in the same report")
        if item["stage"] not in EVIDENCE_STAGES or item["result"] not in {"pass", "partial", "fail", "not-scored"}:
            raise StateStoreError("Evaluation stage or result is invalid")
        if item["status"] != "proposed":
            raise StateStoreError("External evaluations must have status 'proposed'")
        _bounded_number(item["score"], "evaluation.score", nullable=True)
        _bounded_number(item["confidence"], "evaluation.confidence", nullable=True)
        _bounded_string(item["topic_id"], "evaluation.topic_id", 256, allow_empty=False)
        _bounded_string(item["rationale"], "evaluation.rationale", 2000)
        for dimension in _expect_list(item["rubric"], "evaluation.rubric", 32):
            dimension = _expect_object(dimension, "rubric dimension")
            _closed_keys(dimension, {"dimension", "score", "comment"}, set(), "rubric dimension")
            _bounded_string(dimension["dimension"], "rubric.dimension", 128)
            _bounded_number(dimension["score"], "rubric.score", nullable=True)
            _bounded_string(dimension["comment"], "rubric.comment", 500)
        for check in _expect_list(item["verification"], "evaluation.verification", 32):
            _bounded_string(check, "verification item", 500)

    proposal_ids: set[str] = set()
    for index, raw in enumerate(_expect_list(report["state_proposals"], "state_proposals", 128)):
        proposal = _expect_object(raw, f"state_proposals[{index}]")
        _closed_keys(proposal, {"proposal_local_id", "domain", "operation", "target_ref", "rationale", "payload"}, set(), f"state_proposals[{index}]")
        local_id = require_safe_id(proposal["proposal_local_id"], "proposal_local_id")
        if local_id in proposal_ids:
            raise StateStoreError(f"Duplicate proposal_local_id: {local_id}")
        proposal_ids.add(local_id)
        if proposal["domain"] not in PROPOSAL_DOMAINS or proposal["operation"] not in PROPOSAL_OPERATIONS:
            raise StateStoreError("State proposal has an unsupported domain or operation")
        if proposal["target_ref"] is not None:
            _bounded_string(proposal["target_ref"], "proposal.target_ref", 256)
        _bounded_string(proposal["rationale"], "proposal.rationale", 2000, allow_empty=False)
        _expect_object(proposal["payload"], "proposal.payload")
        _validate_json_shape(proposal["payload"])

    for uncertainty in _expect_list(report["uncertainties"], "uncertainties", 32):
        _bounded_string(uncertainty, "uncertainty", 1000)
    privacy = _expect_object(report["privacy_declaration"], "privacy_declaration")
    _closed_keys(privacy, {"raw_transcript_excluded", "sensitive_data_present", "redaction_performed", "notes"}, set(), "privacy_declaration")
    if privacy["raw_transcript_excluded"] is not True:
        raise StateStoreError("Raw transcripts must be excluded from external reports")
    if not isinstance(privacy["sensitive_data_present"], bool) or not isinstance(privacy["redaction_performed"], bool):
        raise StateStoreError("Privacy declaration flags must be booleans")
    if privacy["sensitive_data_present"] and not privacy["redaction_performed"]:
        raise StateStoreError("A report containing sensitive data must declare redaction")
    _bounded_string(privacy["notes"], "privacy_declaration.notes", 1000)
    return report


def extract_marked_report(text: str) -> dict[str, Any]:
    if len(text.encode("utf-8")) > MAX_REPORT_BYTES:
        raise StateStoreError(f"External report exceeds {MAX_REPORT_BYTES} bytes")
    stripped = text.strip()
    if not stripped.startswith(START_MARKER) or not stripped.endswith(END_MARKER):
        raise StateStoreError("Report must contain only the required marked JSON block")
    if stripped.count(START_MARKER) != 1 or stripped.count(END_MARKER) != 1:
        raise StateStoreError("Report markers must occur exactly once")
    payload = stripped[len(START_MARKER):-len(END_MARKER)].strip()
    try:
        return validate_report(json.loads(payload))
    except json.JSONDecodeError as exc:
        raise StateStoreError(f"Marked report contains invalid JSON: {exc}") from exc


def _items(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        for key in ("items", "reviews", "misconceptions", "projects"):
            candidate = value.get(key)
            if isinstance(candidate, list):
                return [item for item in candidate if isinstance(item, dict)]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _parse_time(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise StateStoreError(f"Invalid timestamp: {value}") from exc


def _render_prompt(handoff: dict[str, Any]) -> str:
    template_path = Path(__file__).resolve().parents[1] / "templates" / "external-ai-session-prompt.md"
    template = template_path.read_text(encoding="utf-8")
    return template.replace("{{HANDOFF_JSON}}", json.dumps(handoff, indent=2, ensure_ascii=False))


def create_handoff(
    workspace: str | Path,
    *,
    topic_ids: Iterable[str],
    objective: str,
    acceptance_criteria: Iterable[str],
    required_evidence_stage: str = "recall",
    authoritative_source_ids: Iterable[str] = (),
    allowed_support: Iterable[str] = (),
    prohibited_actions: Iterable[str] = (),
    expires_hours: int = 24,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    topics = list(dict.fromkeys(str(item) for item in topic_ids))
    criteria = [str(item) for item in acceptance_criteria]
    if not topics or len(topics) > 32 or not criteria:
        raise StateStoreError("A handoff requires 1-32 topics and at least one acceptance criterion")
    if required_evidence_stage not in STAGES:
        raise StateStoreError(f"Unknown evidence stage: {required_evidence_stage}")
    if not 1 <= expires_hours <= 168:
        raise StateStoreError("expires_hours must be between 1 and 168")
    _bounded_string(objective, "objective", 2000, allow_empty=False)
    store = StateStore(workspace)
    with store.lock():
        current = store.ensure_current_locked()
        domains = {name: store.get_object(digest) for name, digest in current["objects"].items()}
        progress = domains["progress"] if isinstance(domains["progress"], dict) else {}
        progress_topics = progress.get("topics", {}) if isinstance(progress.get("topics", {}), dict) else {}
        evidence_stages = {
            topic: str(progress_topics.get(topic, {}).get("highest_evidence_stage", "none"))
            for topic in topics
        }
        review_summaries = []
        for item in _items(domains["reviews"]):
            topic = str(item.get("topic_id", ""))
            if topic in topics and len(review_summaries) < 32:
                review_summaries.append({
                    "review_ref": str(item.get("id") or item.get("review_id") or "unidentified-review")[:256],
                    "topic_id": topic[:256],
                    "due_at": item.get("due_at"),
                    "stage": item.get("stage"),
                })
        misconception_summaries = []
        for item in _items(domains["misconceptions"]):
            topic = str(item.get("topic_id", ""))
            status = str(item.get("status", "active"))
            if topic in topics and status in {"active", "monitoring", "open"} and len(misconception_summaries) < 32:
                summary = item.get("summary") or item.get("description") or item.get("pattern") or "Recorded misconception"
                misconception_summaries.append({
                    "misconception_ref": str(item.get("id") or item.get("misconception_id") or "unidentified-misconception")[:256],
                    "topic_id": topic[:256],
                    "status": status[:64],
                    "summary": str(summary)[:500],
                })
        created = datetime.now(timezone.utc).replace(microsecond=0)
        handoff = {
            "schema_version": "1.0",
            "handoff_id": f"hnd_{secrets.token_hex(12)}",
            "session_id": f"ses_{secrets.token_hex(12)}",
            "binding_nonce": secrets.token_hex(32),
            "created_at": created.isoformat().replace("+00:00", "Z"),
            "expires_at": (created + timedelta(hours=expires_hours)).isoformat().replace("+00:00", "Z"),
            "learner_ref": f"lrn_{secrets.token_hex(12)}",
            "base_revision": current["revision"],
            "base_state_hashes": current["objects"],
            "track_id": progress.get("active_track_id"),
            "topic_ids": topics,
            "current_evidence_stages": evidence_stages,
            "objective": objective,
            "required_evidence_stage": required_evidence_stage,
            "acceptance_criteria": criteria,
            "authoritative_source_ids": list(dict.fromkeys(str(item) for item in authoritative_source_ids))[:64],
            "blocking_reviews": review_summaries,
            "misconception_summaries": misconception_summaries,
            "allowed_support": [str(item) for item in allowed_support][:32],
            "prohibited_actions": list(dict.fromkeys([
                "Do not claim mastery or alter canonical learner state.",
                "Do not include raw transcripts, credentials, personal identifiers, or unrestricted local paths.",
                "Do not invent source references, learner work, scores, or verification.",
                *[str(item) for item in prohibited_actions],
            ]))[:32],
            "privacy_contract": {
                "raw_transcript_exported": False,
                "personal_identifiers_exported": False,
                "artifact_policy": "Use logical references plus hashes, byte sizes, and media types; never embed local paths.",
                "retention_note": "Return only the bounded end-of-session report needed for governed local review.",
            },
            "report_contract": {
                "start_marker": START_MARKER,
                "end_marker": END_MARKER,
                "max_report_bytes": MAX_REPORT_BYTES,
                "schema": "schemas/external-session-report.schema.json",
            },
        }
        store.write_record_once("handoffs-open", handoff["handoff_id"], handoff)
        prompt = _render_prompt(handoff)
        target = output_path or f"reports/external-session-{handoff['handoff_id']}.md"
        prompt_path = bounded_path(store.workspace, target)
        prompt_path.parent.mkdir(parents=True, exist_ok=True)
        if prompt_path.exists():
            raise StateStoreError(f"Refusing to overwrite prompt: {prompt_path}")
        prompt_path.write_text(prompt, encoding="utf-8")
        return {"handoff": handoff, "prompt_path": str(prompt_path)}


def _receipt_id(report_digest: str) -> str:
    return f"irc_{hashlib.sha256(('receipt|' + report_digest).encode()).hexdigest()[:24]}"


def _proposal_id(handoff_id: str, report_digest: str, ordinal: int) -> str:
    material = f"{handoff_id}|{report_digest}|proposal|{ordinal}".encode()
    return f"prp_{hashlib.sha256(material).hexdigest()[:24]}"


def import_report(
    workspace: str | Path,
    *,
    report_path: str | Path | None = None,
    report_text: str | None = None,
) -> dict[str, Any]:
    store = StateStore(workspace)
    if (report_path is None) == (report_text is None):
        raise StateStoreError("Provide exactly one of report_path or report_text")
    if report_path is not None:
        source = bounded_path(store.workspace, report_path, must_exist=True)
        if source.stat().st_size > MAX_REPORT_BYTES:
            raise StateStoreError(f"External report exceeds {MAX_REPORT_BYTES} bytes")
        report_text = source.read_text(encoding="utf-8")
    report = extract_marked_report(report_text or "")
    report_digest = digest_json(report)
    report_id = report["report_id"]
    handoff_id = report["handoff_id"]
    received_at = utc_now()
    with store.lock():
        current = store.ensure_current_locked()
        provisional_path = store.record_path("provisional", report_id)
        if provisional_path.exists():
            previous = read_json(provisional_path)
            if previous.get("report_digest") == report_digest:
                receipt = dict(previous["receipt"])
                receipt["status"] = "replayed"
                return receipt
            conflict_id = f"cfl_{secrets.token_hex(12)}"
            conflict = {
                "schema_version": "1.0",
                "conflict_id": conflict_id,
                "kind": "report-id-digest-mismatch",
                "report_id": report_id,
                "handoff_id": handoff_id,
                "existing_digest": previous.get("report_digest"),
                "received_digest": report_digest,
                "received_at": received_at,
            }
            store.write_record_once("conflicts", conflict_id, conflict)
            return {
                "schema_version": "1.0",
                "receipt_id": _receipt_id(report_digest),
                "report_id": report_id,
                "handoff_id": handoff_id,
                "report_digest": report_digest,
                "status": "conflict",
                "provisional_object_hash": None,
                "workspace_revision": current["revision"],
                "received_at": received_at,
                "conflict_id": conflict_id,
                "warnings": ["The same report_id was reused with different content; no state changed."],
            }
        handoff_path = store.record_path("handoffs-open", handoff_id)
        if not handoff_path.exists():
            raise StateStoreError("Handoff is missing, closed, or unknown")
        handoff = read_json(handoff_path)
        for field in ("session_id", "binding_nonce", "base_revision"):
            if report[field] != handoff[field]:
                raise StateStoreError(f"Report does not match handoff field {field}")
        if _parse_time(handoff["expires_at"]) < datetime.now(timezone.utc):
            raise StateStoreError("Handoff has expired")
        allowed_topics = set(handoff["topic_ids"])
        reported_topics = {item["topic_id"] for item in report["learner_work"] + report["evaluations"]}
        if not reported_topics.issubset(allowed_topics):
            raise StateStoreError("Report references topics outside the handoff")
        closed_path = store.record_path("handoffs-closed", handoff_id)
        if closed_path.exists():
            raise StateStoreError("Handoff already has a report")
        proposals = []
        for ordinal, proposal in enumerate(report["state_proposals"]):
            enriched = copy.deepcopy(proposal)
            enriched["canonical_proposal_id"] = _proposal_id(handoff_id, report_digest, ordinal)
            proposals.append(enriched)
        bundle = {
            "schema_version": "1.0",
            "kind": "provisional-external-session",
            "report_digest": report_digest,
            "received_at": received_at,
            "base_revision": handoff["base_revision"],
            "base_state_hashes": handoff["base_state_hashes"],
            "report": report,
            "proposals": proposals,
            "governance": {
                "canonical_state_mutated": False,
                "external_evaluations_confirmed": False,
                "requires_explicit_decision": True,
            },
        }
        object_hash = store.put_object(bundle)
        receipt = {
            "schema_version": "1.0",
            "receipt_id": _receipt_id(report_digest),
            "report_id": report_id,
            "handoff_id": handoff_id,
            "report_digest": report_digest,
            "status": "imported",
            "provisional_object_hash": object_hash,
            "workspace_revision": current["revision"],
            "received_at": received_at,
            "conflict_id": None,
            "warnings": ["Imported provisionally. External evaluations remain unconfirmed."],
        }
        store.write_record_once("provisional", report_id, {
            "schema_version": "1.0",
            "report_id": report_id,
            "handoff_id": handoff_id,
            "report_digest": report_digest,
            "object_hash": object_hash,
            "receipt": receipt,
        })
        store.write_record_once("handoffs-closed", handoff_id, {
            "schema_version": "1.0",
            "handoff_id": handoff_id,
            "report_id": report_id,
            "report_digest": report_digest,
            "closed_at": received_at,
        })
        return receipt


def record_decision(
    workspace: str | Path,
    *,
    report_id: str,
    decision: str,
    accepted_proposal_ids: Iterable[str] = (),
    confirmed_attempt_ids: Iterable[str] = (),
    actor_role: str = "learner",
    reason: str = "",
) -> dict[str, Any]:
    if decision not in {"approve", "reject"} or actor_role not in {"learner", "reviewer"}:
        raise StateStoreError("Decision or actor role is invalid")
    accepted = sorted(set(accepted_proposal_ids))
    confirmed = sorted(set(confirmed_attempt_ids))
    if actor_role != "learner" and confirmed:
        raise StateStoreError("Only the learner may explicitly confirm external-session evidence")
    if decision == "reject" and (accepted or confirmed):
        raise StateStoreError("A rejected report cannot accept proposals or confirm attempts")
    store = StateStore(workspace)
    with store.lock():
        current = store.ensure_current_locked()
        provisional = store.read_record("provisional", require_safe_id(report_id, "report_id"))
        bundle = store.get_object(provisional["object_hash"])
        proposal_ids = {item["canonical_proposal_id"] for item in bundle["proposals"]}
        attempt_ids = {item["attempt_local_id"] for item in bundle["report"]["learner_work"]}
        if not set(accepted).issubset(proposal_ids):
            raise StateStoreError("Decision references an unknown proposal")
        if not set(confirmed).issubset(attempt_ids):
            raise StateStoreError("Decision references an unknown learner attempt")
        material = canonical_bytes({
            "report_digest": provisional["report_digest"],
            "revision": current["revision"],
            "decision": decision,
            "accepted": accepted,
            "confirmed": confirmed,
            "actor_role": actor_role,
        })
        decision_id = f"dec_{hashlib.sha256(material).hexdigest()[:24]}"
        decision_record = {
            "schema_version": "1.0",
            "decision_id": decision_id,
            "report_id": report_id,
            "report_digest": provisional["report_digest"],
            "decision": decision,
            "accepted_proposal_ids": accepted,
            "confirmed_attempt_ids": confirmed,
            "actor_role": actor_role,
            "reason": str(reason)[:2000],
            "expected_revision": current["revision"],
            "expected_state_hashes": current["objects"],
            "created_at": utc_now(),
        }
        path = store.record_path("decisions", decision_id)
        if path.exists():
            existing = read_json(path)
            if existing != decision_record:
                raise StateStoreError("Decision ID collision")
            return existing
        store.write_record_once("decisions", decision_id, decision_record)
        return decision_record


def _collection_update(document: Any, proposal: dict[str, Any], canonical_id: str) -> Any:
    result = copy.deepcopy(document) if isinstance(document, dict) else {"schema_version": "1.0", "items": []}
    items = result.setdefault("items", [])
    if not isinstance(items, list):
        raise StateStoreError("Canonical collection does not expose an items array")
    payload = copy.deepcopy(proposal["payload"])
    target = proposal.get("target_ref")
    if proposal["operation"] in {"add", "schedule"}:
        payload.setdefault("id", canonical_id)
        items.append(payload)
        return result
    for index, item in enumerate(items):
        if isinstance(item, dict) and target in {item.get("id"), item.get("review_id"), item.get("misconception_id"), item.get("project_id")}:
            merged = dict(item)
            merged.update(payload)
            items[index] = merged
            return result
    raise StateStoreError(f"Proposal target was not found: {target}")


def _apply_proposal(domains: dict[str, Any], proposal: dict[str, Any]) -> set[str]:
    domain = proposal["domain"]
    operation = proposal["operation"]
    payload = copy.deepcopy(proposal["payload"])
    canonical_id = proposal["canonical_proposal_id"]
    changed: set[str] = set()
    if domain == "exact_next_action":
        value = payload.get("value", payload.get("exact_next_action"))
        if not isinstance(value, str) or not value.strip() or len(value) > 2000:
            raise StateStoreError("exact_next_action requires a bounded non-empty value")
        progress = copy.deepcopy(domains["progress"])
        progress["exact_next_action"] = value
        progress["updated_at"] = utc_now()
        domains["progress"] = progress
        return {"progress"}
    if domain == "progress":
        if operation == "replace":
            raise StateStoreError("External reports may not replace the complete progress record")
        progress = copy.deepcopy(domains["progress"])
        topics = progress.setdefault("topics", {})
        if not isinstance(topics, dict):
            raise StateStoreError("Progress topics must be an object")
        topic_id = proposal.get("target_ref") or payload.pop("topic_id", None)
        if not isinstance(topic_id, str) or not topic_id:
            raise StateStoreError("Progress proposals require a topic target")
        changes = payload.pop("changes", payload)
        if not isinstance(changes, dict):
            raise StateStoreError("Progress changes must be an object")
        if changes.get("status") in {"mastered", "mastered-pending-retention"}:
            raise StateStoreError("External proposals cannot directly set mastery status")
        current_topic = dict(topics.get(topic_id, {}))
        current_topic.update(changes)
        topics[topic_id] = current_topic
        progress["updated_at"] = utc_now()
        domains["progress"] = progress
        return {"progress"}
    if domain in {"reviews", "misconceptions", "projects"}:
        domains[domain] = _collection_update(domains[domain], proposal, canonical_id)
        return {domain}
    if domain == "roadmap":
        if operation == "replace":
            if not isinstance(payload, dict) or not payload:
                raise StateStoreError("Roadmap replacement requires a complete object")
            domains["roadmap"] = payload
        else:
            roadmap = copy.deepcopy(domains["roadmap"])
            roadmap.update(payload)
            domains["roadmap"] = roadmap
        return {"roadmap"}
    raise StateStoreError(f"Unsupported proposal domain: {domain}")


def _append_external_evidence(
    progress: dict[str, Any],
    bundle: dict[str, Any],
    relevant_topics: set[str],
    confirmed_attempts: set[str],
) -> None:
    evidence = progress.setdefault("evidence", [])
    if not isinstance(evidence, list):
        raise StateStoreError("Progress evidence must be an array")
    work = {item["attempt_local_id"]: item for item in bundle["report"]["learner_work"]}
    existing = {item.get("id") for item in evidence if isinstance(item, dict)}
    for evaluation in bundle["report"]["evaluations"]:
        attempt_id = evaluation["attempt_local_id"]
        if evaluation["topic_id"] not in relevant_topics and attempt_id not in confirmed_attempts:
            continue
        evidence_id = f"evd_{hashlib.sha256((bundle['report_digest'] + '|' + attempt_id).encode()).hexdigest()[:24]}"
        if evidence_id in existing:
            continue
        evidence.append({
            "id": evidence_id,
            "topic_id": evaluation["topic_id"],
            "stage": evaluation["stage"],
            "created_at": utc_now(),
            "result": evaluation["result"],
            "score": evaluation["score"],
            "confidence": evaluation["confidence"],
            "support_used": work.get(attempt_id, {}).get("support_used", []),
            "artifact_path": None,
            "notes": "External tutor evaluation imported as governed evidence.",
            "confirmed": attempt_id in confirmed_attempts,
            "source_version": bundle["report_digest"],
        })


def apply_decision(
    workspace: str | Path,
    *,
    decision_id: str,
    expected_revision: int,
) -> dict[str, Any]:
    store = StateStore(workspace)
    with store.lock():
        current = store.ensure_current_locked()
        decision = store.read_record("decisions", require_safe_id(decision_id, "decision_id"))
        accepted_path = store.record_path("accepted", decision["report_id"])
        if accepted_path.exists():
            return read_json(accepted_path)
        if current["revision"] != expected_revision or decision["expected_revision"] != expected_revision:
            transaction_id = current.get("last_transaction_id")
            if transaction_id:
                transaction = store.read_record("transactions", transaction_id)
                if transaction.get("metadata", {}).get("decision_id") == decision_id:
                    return {
                        "schema_version": "1.0",
                        "status": "applied",
                        "decision_id": decision_id,
                        "report_id": decision["report_id"],
                        "workspace_revision": current["revision"],
                        "transaction_id": transaction_id,
                        "replayed": True,
                    }
            raise StateStoreError("Decision is stale and must be reviewed against the current revision")
        provisional = store.read_record("provisional", decision["report_id"])
        if provisional["report_digest"] != decision["report_digest"]:
            raise StateStoreError("Decision digest does not match the provisional report")
        if current["objects"] != decision["expected_state_hashes"]:
            raise StateStoreError("State hashes changed after approval")
        if decision["decision"] == "reject":
            result = {
                "schema_version": "1.0",
                "status": "rejected",
                "decision_id": decision_id,
                "report_id": decision["report_id"],
                "workspace_revision": current["revision"],
                "transaction_id": None,
                "replayed": False,
            }
            store.write_record_once("accepted", decision["report_id"], result)
            return result
        bundle = store.get_object(provisional["object_hash"])
        selected = {
            proposal["canonical_proposal_id"]: proposal for proposal in bundle["proposals"]
            if proposal["canonical_proposal_id"] in set(decision["accepted_proposal_ids"])
        }
        domains = {name: store.get_object(digest) for name, digest in current["objects"].items()}
        changed: set[str] = set()
        relevant_progress_topics: set[str] = set()
        for proposal_id in decision["accepted_proposal_ids"]:
            proposal = selected[proposal_id]
            changed.update(_apply_proposal(domains, proposal))
            if proposal["domain"] == "progress":
                topic_id = proposal.get("target_ref") or proposal["payload"].get("topic_id")
                if topic_id:
                    relevant_progress_topics.add(str(topic_id))
        confirmed_attempts = set(decision["confirmed_attempt_ids"])
        if relevant_progress_topics or confirmed_attempts:
            progress = copy.deepcopy(domains["progress"])
            _append_external_evidence(progress, bundle, relevant_progress_topics, confirmed_attempts)
            progress["updated_at"] = utc_now()
            domains["progress"] = progress
            changed.add("progress")
        if not changed:
            result_revision = current["revision"]
            transaction_id = None
        else:
            next_current = store.commit_locked(
                {domain: domains[domain] for domain in changed},
                expected_revision=expected_revision,
                metadata={"kind": "external-session-apply", "decision_id": decision_id, "report_id": decision["report_id"]},
            )
            result_revision = next_current["revision"]
            transaction_id = next_current["last_transaction_id"]
        result = {
            "schema_version": "1.0",
            "status": "applied",
            "decision_id": decision_id,
            "report_id": decision["report_id"],
            "workspace_revision": result_revision,
            "transaction_id": transaction_id,
            "replayed": False,
        }
        store.write_record_once("accepted", decision["report_id"], result)
        return result


def verify_handoffs(workspace: str | Path) -> dict[str, Any]:
    store = StateStore(workspace)
    result = store.verify()
    problems = list(result["problems"])
    for path in store.list_records("provisional"):
        try:
            record = read_json(path)
            bundle = store.get_object(record["object_hash"])
            if bundle.get("report_digest") != record.get("report_digest"):
                problems.append(f"Provisional digest mismatch: {path.name}")
        except (KeyError, StateStoreError) as exc:
            problems.append(f"Invalid provisional record {path.name}: {exc}")
    result.update({
        "ok": not problems,
        "problems": problems,
        "open_handoffs": len(store.list_records("handoffs-open")) - len(store.list_records("handoffs-closed")),
        "provisional_reports": len(store.list_records("provisional")),
        "conflicts": len(store.list_records("conflicts")),
    })
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("--topic-id", action="append", required=True)
    create.add_argument("--objective", required=True)
    create.add_argument("--acceptance", action="append", required=True)
    create.add_argument("--stage", default="recall", choices=sorted(STAGES))
    create.add_argument("--source-id", action="append", default=[])
    create.add_argument("--allowed-support", action="append", default=[])
    create.add_argument("--prohibited-action", action="append", default=[])
    create.add_argument("--expires-hours", type=int, default=24)
    create.add_argument("--output")
    importer = commands.add_parser("import")
    importer.add_argument("--report", required=True)
    decide = commands.add_parser("decide")
    decide.add_argument("--report-id", required=True)
    decide.add_argument("--decision", choices=("approve", "reject"), required=True)
    decide.add_argument("--accept-proposal", action="append", default=[])
    decide.add_argument("--confirm-attempt", action="append", default=[])
    decide.add_argument("--actor-role", choices=("learner", "reviewer"), default="learner")
    decide.add_argument("--reason", default="")
    apply_parser = commands.add_parser("apply")
    apply_parser.add_argument("--decision-id", required=True)
    apply_parser.add_argument("--expected-revision", type=int, required=True)
    commands.add_parser("verify")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "create":
            result = create_handoff(
                args.workspace,
                topic_ids=args.topic_id,
                objective=args.objective,
                acceptance_criteria=args.acceptance,
                required_evidence_stage=args.stage,
                authoritative_source_ids=args.source_id,
                allowed_support=args.allowed_support,
                prohibited_actions=args.prohibited_action,
                expires_hours=args.expires_hours,
                output_path=args.output,
            )
        elif args.command == "import":
            result = import_report(args.workspace, report_path=args.report)
        elif args.command == "decide":
            result = record_decision(
                args.workspace,
                report_id=args.report_id,
                decision=args.decision,
                accepted_proposal_ids=args.accept_proposal,
                confirmed_attempt_ids=args.confirm_attempt,
                actor_role=args.actor_role,
                reason=args.reason,
            )
        elif args.command == "apply":
            result = apply_decision(
                args.workspace,
                decision_id=args.decision_id,
                expected_revision=args.expected_revision,
            )
        else:
            result = verify_handoffs(args.workspace)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("ok", True) else 1
    except (OSError, StateStoreError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
