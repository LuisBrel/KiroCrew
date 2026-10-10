"""Explicit-user command preparation, confirmation, and idempotent execution.

This module intentionally exposes no generic skill dispatcher and no connector
execution primitive.  Every command maps to a small deterministic allow-list.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import jsonschema

from .store import utc_now
from .autobiography import GRAPH_TYPES, ERASABLE_TYPES

MAX_IDEMPOTENCY_KEY_BYTES = 256
MAX_REAUTH_ATTEMPTS = 5
REAUTH_WINDOW_SECONDS = 60


class CommandError(RuntimeError):
    def __init__(self, message: str, *, code: str = "command_error", status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise CommandError("command payload must be JSON serializable") from exc


def command_digest(command_type: str, payload: Mapping[str, Any]) -> str:
    return hashlib.sha256(
        _canonical({"command_type": command_type, "payload": dict(payload)})
    ).hexdigest()


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class CommandContractRegistry:
    def __init__(self, root: str | Path) -> None:
        directory = Path(root).resolve() / "schemas" / "commands"
        self.schemas: dict[str, dict[str, Any]] = {}
        self.validators: dict[str, jsonschema.Draft202012Validator] = {}
        for path in sorted(directory.glob("*.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator.check_schema(schema)
            self.schemas[path.stem] = schema
            self.validators[path.stem] = jsonschema.Draft202012Validator(schema)
        try:
            scope = json.loads(
                (Path(root).resolve() / "config/release_scope.json").read_text(
                    encoding="utf-8"
                )
            )
        except (OSError, ValueError):
            scope = {}
        self.retired_commands = {
            command_id: item
            for item in scope.get("retired_engine_contracts", [])
            for command_id in item.get("command_ids", [])
        }
        if not self.schemas:
            raise CommandError("command contracts are unavailable", status=503)

    def contract_name(self, command_type: str) -> str:
        retired = self.retired_commands.get(command_type)
        if retired:
            raise CommandError(
                "retired engine learning command: "
                f"{command_type}; use {retired['replacement_path']}",
                code="retired_command",
                status=410,
            )
        mapping = {
            "onboarding.initialize": "onboarding_initialize",
            "journal.create": "journal_create",
            "journal.reflect": "journal_reflect",
            "iics.answer": "iics_answer",
            "iics.disposition": "iics_disposition",
            "luis_b.confirm": "luis_b_confirm",
            "luis_b.correct": "luis_b_correct",
            "life_graph.epoch.create": "life_graph_epoch_create",
            "life_graph.person.create": "life_graph_person_create",
            "life_graph.place.create": "life_graph_place_create",
            "life_graph.context.create": "life_graph_context_create",
            "life_graph.relationship.create": "life_graph_relationship_create",
            "life_graph.relationship_event.create": "life_graph_relationship_event_create",
            "life_graph.event.create": "life_graph_event_create",
            "life_graph.interpretation.create": "life_graph_interpretation_create",
            "life_graph.confirm": "life_graph_confirm",
            "life_graph.story.start": "life_graph_story_start",
            "life_graph.correction.request": "life_graph_correction_request",
            "life_graph.correction.apply": "life_graph_correction_apply",
            "life_graph.erasure.preview": "life_graph_erasure_preview",
            "life_graph.erasure.execute": "life_graph_erasure_execute",
            "life_graph.erasure.cancel": "life_graph_erasure_cancel",
            "life_graph.contradiction.resolve": "life_graph_contradiction_resolve",
            "goal.create": "goal_create",
            "task.create": "task_create",
            "task.update": "task_update",
            "plan.create": "plan_create",
            "outcome.record": "outcome_record",
            "capability.assess": "capability_assess",
            "review.complete": "review_complete",
            "kce.watchlist.create": "kce_watchlist_create",
            "kce.watchlist.status": "kce_watchlist_status",
            "kce.watchlist.refresh": "kce_watchlist_refresh",
            "research.grant.create": "research_grant_create",
            "research.grant.revoke": "research_grant_revoke",
            "calendar.grant.create": "calendar_grant_create",
            "calendar.grant.revoke": "calendar_grant_revoke",
            "personal.grant.create": "personal_connector_grant_create",
            "personal.grant.revoke": "personal_connector_grant_revoke",
            "notification.create": "local_notification_create",
            "notification.dismiss": "local_notification_dismiss",
            "notification.snooze": "local_notification_snooze",
            "consent.grant": "consent_grant",
            "consent.revoke": "consent_revoke",
            "action.approve": "action_decide",
            "action.deny": "action_decide",
        }
        try:
            return mapping[command_type]
        except KeyError as exc:
            raise CommandError("unsupported user command", code="unsupported_command") from exc

    def validate(self, command_type: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, Mapping):
            raise CommandError("command payload must be an object")
        normalized = json.loads(_canonical(dict(payload)).decode("utf-8"))
        if command_type == "action.approve":
            normalized["decision"] = "approve"
        elif command_type == "action.deny":
            normalized["decision"] = "deny"
        name = self.contract_name(command_type)
        errors = sorted(self.validators[name].iter_errors(normalized), key=lambda e: list(e.path))
        if errors:
            location = ".".join(str(part) for part in errors[0].path) or "$"
            raise CommandError(
                f"command contract violation at {location}: {errors[0].message}",
                code="contract_violation",
            )
        return normalized


@dataclass(frozen=True)
class PreparedCommand:
    confirmation_token: str
    command_digest: str
    action_level: str
    expires_in_seconds: int


class CommandSecurity:
    """Process-local reauthentication and one-time confirmation tokens."""

    def __init__(
        self,
        reauth_secret: str,
        *,
        reauth_ttl_seconds: int = 300,
        confirmation_ttl_seconds: int = 120,
    ) -> None:
        if not isinstance(reauth_secret, str) or len(reauth_secret.encode("utf-8")) < 16:
            raise CommandError("reauthentication secret must be at least 16 bytes")
        self._salt = secrets.token_bytes(16)
        self._secret_hash = hashlib.scrypt(
            reauth_secret.encode("utf-8"), salt=self._salt, n=2**14, r=8, p=1, dklen=32
        )
        self.reauth_ttl_seconds = int(reauth_ttl_seconds)
        self.confirmation_ttl_seconds = int(confirmation_ttl_seconds)
        self._reauth: dict[str, float] = {}
        self._confirmations: dict[str, tuple[str, float]] = {}
        self._failed_attempts: list[float] = []
        self._lock = threading.Lock()

    def _prune(self) -> None:
        now = time.monotonic()
        self._reauth = {key: expiry for key, expiry in self._reauth.items() if expiry > now}
        self._confirmations = {
            key: value for key, value in self._confirmations.items() if value[1] > now
        }
        self._failed_attempts = [
            stamp for stamp in self._failed_attempts if now - stamp < REAUTH_WINDOW_SECONDS
        ]

    def reauthenticate(self, supplied_secret: str) -> dict[str, Any]:
        with self._lock:
            self._prune()
            if len(self._failed_attempts) >= MAX_REAUTH_ATTEMPTS:
                raise CommandError(
                    "reauthentication temporarily rate limited",
                    code="reauth_rate_limited",
                    status=429,
                )
            try:
                candidate = hashlib.scrypt(
                    str(supplied_secret).encode("utf-8"),
                    salt=self._salt,
                    n=2**14,
                    r=8,
                    p=1,
                    dklen=32,
                )
            except Exception as exc:
                raise CommandError("reauthentication failed", code="reauth_failed", status=401) from exc
            if not hmac.compare_digest(candidate, self._secret_hash):
                self._failed_attempts.append(time.monotonic())
                raise CommandError("reauthentication failed", code="reauth_failed", status=401)
            token = secrets.token_urlsafe(32)
            self._reauth[_token_digest(token)] = time.monotonic() + self.reauth_ttl_seconds
            return {"reauth_token": token, "expires_in_seconds": self.reauth_ttl_seconds}

    def prepare(self, reauth_token: str, digest: str, action_level: str) -> PreparedCommand:
        with self._lock:
            self._prune()
            if _token_digest(reauth_token) not in self._reauth:
                raise CommandError("reauthentication token is invalid or expired", code="reauth_required", status=401)
            token = secrets.token_urlsafe(32)
            self._confirmations[_token_digest(token)] = (
                digest,
                time.monotonic() + self.confirmation_ttl_seconds,
            )
            return PreparedCommand(token, digest, action_level, self.confirmation_ttl_seconds)

    def consume_confirmation(self, token: str, digest: str) -> None:
        with self._lock:
            self._prune()
            stored = self._confirmations.pop(_token_digest(token), None)
            if stored is None:
                raise CommandError("confirmation token is invalid, expired, or already used", code="confirmation_required", status=401)
            if not hmac.compare_digest(stored[0], digest):
                raise CommandError("confirmation token does not match the command", code="confirmation_mismatch", status=409)


class UserCommandService:
    """Fixed deterministic user-command allow-list with crash-safe idempotency."""

    ACTION_LEVELS = {
        "onboarding.initialize": "A3",
        "journal.create": "A2",
        "journal.reflect": "A1",
        "iics.answer": "A2",
        "iics.disposition": "A2",
        "luis_b.confirm": "A3",
        "luis_b.correct": "A3",
        "life_graph.epoch.create": "A3",
        "life_graph.person.create": "A3",
        "life_graph.place.create": "A3",
        "life_graph.context.create": "A3",
        "life_graph.relationship.create": "A3",
        "life_graph.relationship_event.create": "A3",
        "life_graph.event.create": "A3",
        "life_graph.interpretation.create": "A3",
        "life_graph.confirm": "A3",
        "life_graph.story.start": "A2",
        "life_graph.correction.request": "A3",
        "life_graph.correction.apply": "A3",
        "life_graph.erasure.preview": "A3",
        "life_graph.erasure.execute": "A4",
        "life_graph.erasure.cancel": "A2",
        "life_graph.contradiction.resolve": "A3",
        "goal.create": "A3",
        "task.create": "A3",
        "task.update": "A3",
        "plan.create": "A3",
        "outcome.record": "A3",
        "capability.assess": "A3",
        "review.complete": "A3",
        "kce.watchlist.create": "A3",
        "kce.watchlist.status": "A3",
        "kce.watchlist.refresh": "A2",
        "research.grant.create": "A4",
        "research.grant.revoke": "A4",
        "calendar.grant.create": "A4",
        "calendar.grant.revoke": "A4",
        "personal.grant.create": "A4",
        "personal.grant.revoke": "A4",
        "notification.create": "A3",
        "notification.dismiss": "A2",
        "notification.snooze": "A2",
        "consent.grant": "A4",
        "consent.revoke": "A4",
        "action.approve": "A4",
        "action.deny": "A3",
    }

    def __init__(self, services, root: str | Path | None = None) -> None:
        self.services = services
        self.store = services.store
        self.root = Path(root or services.root).resolve()
        self.contracts = CommandContractRegistry(self.root)

    def _row(self, object_id: str, expected_type: str) -> dict[str, Any]:
        row = self.store.get(object_id, include_sealed=True)
        if not row or row["object_type"] != expected_type:
            raise CommandError(f"{expected_type.replace('_', ' ')} not found", status=404)
        if row["privacy_mode"] == "sealed":
            raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
        return row

    def validate(self, command_type: str, payload: Mapping[str, Any]) -> tuple[dict[str, Any], str, str]:
        normalized = self.contracts.validate(command_type, payload)
        action_level = self.ACTION_LEVELS[command_type]
        if command_type in {"luis_b.confirm", "luis_b.correct"}:
            self._row(normalized["claim_id"], "luis_b_claim")
        elif command_type == "life_graph.relationship.create":
            for object_id in normalized["person_ids"]:
                self._row(object_id, "person")
        elif command_type == "life_graph.relationship_event.create":
            self._row(normalized["relationship_id"], "relationship")
            if normalized.get("event_id"):
                self._row(normalized["event_id"], "autobiographical_event")
        elif command_type == "life_graph.event.create":
            for object_id in normalized["epoch_ids"]:
                self._row(object_id, "life_epoch")
            for object_id in normalized["person_ids"]:
                self._row(object_id, "person")
            for object_id in normalized["place_ids"]:
                self._row(object_id, "place")
            for object_id in normalized["context_ids"]:
                self._row(object_id, "context")
            for object_id in normalized["relationship_ids"]:
                self._row(object_id, "relationship")
        elif command_type == "life_graph.interpretation.create":
            target = self.store.get(normalized["target_id"], include_sealed=True)
            if not target or target["object_type"] not in GRAPH_TYPES | {"memory", "luis_b_claim"}:
                raise CommandError("life-graph interpretation target not found", status=404)
            if target["privacy_mode"] == "sealed":
                raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
            if normalized.get("replaces_id"):
                self._row(normalized["replaces_id"], "interpretation_record")
        elif command_type == "life_graph.confirm":
            target = self.store.get(normalized["object_id"], include_sealed=True)
            if not target or target["object_type"] not in GRAPH_TYPES:
                raise CommandError("life-graph object not found", status=404)
            if target["privacy_mode"] == "sealed":
                raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
        elif command_type == "life_graph.correction.request":
            target = self.store.get(normalized["target_id"], include_sealed=True)
            if not target or target["object_type"] not in GRAPH_TYPES:
                raise CommandError("life-graph correction target not found", status=404)
            if target["privacy_mode"] == "sealed":
                raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
        elif command_type == "life_graph.correction.apply":
            self._row(normalized["request_id"], "life_graph_correction_request")
        elif command_type == "life_graph.erasure.preview":
            for object_id in normalized["target_ids"]:
                target = self.store.get(object_id, include_sealed=True)
                if not target or target["object_type"] not in ERASABLE_TYPES:
                    raise CommandError("erasable personal object not found", status=404)
                if target["privacy_mode"] == "sealed":
                    raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
        elif command_type in {"life_graph.erasure.execute", "life_graph.erasure.cancel"}:
            self._row(normalized["request_id"], "erasure_request")
        elif command_type == "life_graph.contradiction.resolve":
            self._row(normalized["case_id"], "contradiction_case")
            if normalized.get("chosen_claim_id"):
                self._row(normalized["chosen_claim_id"], "luis_b_claim")
        elif command_type in {"iics.answer", "iics.disposition"}:
            self._row(normalized["question_id"], "calibration_question")
        elif command_type == "outcome.record" and normalized.get("goal_id"):
            self._row(normalized["goal_id"], "goal")
        elif command_type == "task.update":
            self._row(normalized["task_id"], "task")
        elif command_type == "review.complete":
            row = self.store.get(normalized["review_id"], include_sealed=True)
            if not row or row["object_type"] not in {"review_schedule", "review_item"}:
                raise CommandError("review item not found", status=404)
            if row["privacy_mode"] == "sealed":
                raise CommandError("sealed objects cannot be changed through the browser command layer", code="sealed_denied", status=403)
        elif command_type == "kce.watchlist.create":
            self._row(normalized["grant_id"], "research_grant")
            for source_id in normalized["source_ids"]:
                self._row(source_id, "knowledge_source")
        elif command_type in {"kce.watchlist.status", "kce.watchlist.refresh"}:
            self._row(normalized["watchlist_id"], "scholarly_watchlist")
        elif command_type == "research.grant.revoke":
            self._row(normalized["grant_id"], "research_grant")
        elif command_type == "calendar.grant.revoke":
            self._row(normalized["grant_id"], "calendar_grant")
        elif command_type == "personal.grant.revoke":
            self._row(normalized["grant_id"], "personal_connector_grant")
        elif command_type in {"notification.dismiss", "notification.snooze"}:
            self._row(normalized["notification_id"], "local_notification")
        elif command_type == "consent.revoke":
            self._row(normalized["consent_id"], "consent_grant")
        elif command_type in {"action.approve", "action.deny"}:
            action = self._row(normalized["action_id"], "action_proposal")
            staged_level = action["payload"].get("action_level")
            if staged_level == "A6" and command_type == "action.approve":
                raise CommandError("A6 high-impact actions can never be approved", code="a6_denied", status=403)
            if command_type == "action.approve" and staged_level in {"A4", "A5"}:
                action_level = staged_level
        return normalized, action_level, command_digest(command_type, normalized)

    @staticmethod
    def _idempotency_hash(key: str) -> str:
        if not isinstance(key, str) or not key.strip():
            raise CommandError("Idempotency-Key is required", code="idempotency_required")
        if len(key.encode("utf-8")) > MAX_IDEMPOTENCY_KEY_BYTES:
            raise CommandError("Idempotency-Key is too large")
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    def _receipt_by_key(self, key_hash: str) -> dict[str, Any] | None:
        for row in self.store.query(
            ["command_receipt"], max_sensitivity="private", privacy_modes=("private",), limit=5000
        ):
            if row["payload"].get("idempotency_key_sha256") == key_hash:
                return row
        return None

    @staticmethod
    def _summary(primary_id: str | None, refs: list[str], *, persisted: bool = True, object_type: str = "") -> dict[str, Any]:
        return {
            "operation_status": "completed",
            "persisted": bool(persisted),
            "primary_id": primary_id,
            "related_count": max(0, len(refs) - (1 if primary_id else 0)),
            "object_type": object_type,
        }

    def execute(
        self,
        command_type: str,
        payload: Mapping[str, Any],
        *,
        idempotency_key: str,
        confirmation_verified: bool,
    ) -> dict[str, Any]:
        if confirmation_verified is not True:
            raise CommandError("one-time confirmation is required", code="confirmation_required", status=401)
        normalized, action_level, digest = self.validate(command_type, payload)
        if not (
            getattr(self.store, "encrypted_at_rest", False)
            and getattr(self.store, "at_rest_encryption_verified", False)
        ):
            raise CommandError(
                "user command execution requires encrypted canonical storage",
                code="storage_encryption_required",
                status=403,
            )
        key_hash = self._idempotency_hash(idempotency_key)
        existing = self._receipt_by_key(key_hash)
        if existing:
            prior = existing["payload"]
            if prior["command_digest"] != digest:
                raise CommandError("idempotency key was already used for another command", code="idempotency_conflict", status=409)
            if prior["status"] == "succeeded":
                return {"receipt_id": existing["id"], "receipt": prior, "replayed": True}
            raise CommandError(
                "prior command outcome requires reconciliation and will not be replayed",
                code="reconciliation_required",
                status=409,
            )
        receipt = {
            "command_type": command_type,
            "command_digest": digest,
            "idempotency_key_sha256": key_hash,
            "principal": "user",
            "action_level": action_level,
            "status": "executing",
            "confirmation_verified": True,
            "connector_execution": False,
            "argument_keys": sorted(normalized),
            "result_refs": [],
            "created_at": utc_now(),
        }
        receipt_id = self.store.put(
            "command_receipt", receipt, sensitivity="private", privacy_mode="private", actor="user_command_layer"
        )
        try:
            outcome = self._execute_allowlisted(command_type, normalized)
            if len(outcome) == 2:
                refs, summary = outcome
                ephemeral_result = None
            else:
                refs, summary, ephemeral_result = outcome
            receipt.update(
                status="succeeded",
                result_refs=refs,
                result_summary=summary,
                completed_at=utc_now(),
            )
            self.store.put(
                "command_receipt", receipt, object_id=receipt_id,
                sensitivity="private", privacy_mode="private", actor="user_command_layer"
            )
            response = {"receipt_id": receipt_id, "receipt": receipt, "replayed": False}
            if ephemeral_result is not None:
                response["ephemeral_result"] = ephemeral_result
            return response
        except Exception as exc:
            receipt.update(status="failed", error_class=type(exc).__name__, completed_at=utc_now())
            try:
                self.store.put(
                    "command_receipt", receipt, object_id=receipt_id,
                    sensitivity="private", privacy_mode="private", actor="user_command_layer"
                )
            except Exception:
                # The existing executing receipt prevents automatic duplicate execution.
                pass
            raise

    def _execute_allowlisted(self, command_type: str, payload: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
        if command_type == "onboarding.initialize":
            result = self.services.initialize_onboarding(
                payload["preferred_name"], payload["timezone"], payload["locale"],
                payload["journal_default_privacy"], payload["calibration_mode"],
                selected_domains=payload["selected_domains"],
                privacy_acknowledged=payload["privacy_acknowledged"],
                seed_questions=payload.get("seed_questions", True),
                principal="user",
            )
            refs = [result["onboarding_id"]]
            return refs, self._summary(result["onboarding_id"], refs, object_type="onboarding_state")
        if command_type == "journal.create":
            result = self.services.journal_add(payload["text"], privacy=payload["privacy"])
            primary = result.get("id")
            refs = [primary] if primary else []
            return refs, self._summary(primary, refs, persisted=result["persisted"], object_type="journal_entry")
        if command_type == "journal.reflect":
            result = self.services.reflect_on_journal(
                payload["text"], mode=payload["mode"],
                context_scope=payload["context_scope"],
                provider_id=payload.get("provider_id"),
                allow_offline_fallback=payload["allow_offline_fallback"],
            )
            return [], self._summary(
                None, [], persisted=False, object_type="reflection_response"
            ), result
        if command_type == "iics.answer":
            result = self.services.iics.answer(
                payload["question_id"], payload["answer"],
                event_time=payload.get("event_time"), sensitivity=payload.get("sensitivity", "private"), actor="user"
            )
            refs = [x for x in [result.get("answer_id"), result.get("evidence_id")] if x]
            return refs, self._summary(result.get("answer_id"), refs, object_type="calibration_answer")
        if command_type == "iics.disposition":
            result = self.services.disposition_calibration_question(
                payload["question_id"], payload["action"], principal="user"
            )
            return [payload["question_id"]], self._summary(
                payload["question_id"], [payload["question_id"]],
                object_type="calibration_question",
            )
        if command_type == "luis_b.confirm":
            object_id = self.services.confirm_luis_b_update(payload["claim_id"], principal="user")
            return [object_id], self._summary(object_id, [object_id], object_type="luis_b_claim")
        if command_type == "luis_b.correct":
            result = self.services.correct_luis_b(
                payload["claim_id"], payload["correction"], principal="user", domain=payload.get("domain")
            )
            refs = [result["evidence_id"], result["new_claim_id"]]
            return refs, self._summary(result["new_claim_id"], refs, object_type="luis_b_claim")
        if command_type == "life_graph.epoch.create":
            result = self.services.create_life_epoch(
                payload["title"], payload["summary"], source_statement=payload.get("source_statement"),
                start_time=payload.get("start_time"), end_time=payload.get("end_time"),
                temporal_precision=payload["temporal_precision"], confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="life_epoch")
        if command_type == "life_graph.person.create":
            result = self.services.create_person_record(
                payload["display_name"], aliases=payload["aliases"],
                relationship_context=payload.get("relationship_context"), status=payload["status"],
                source_statement=payload.get("source_statement"), confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="person")
        if command_type == "life_graph.place.create":
            result = self.services.create_place_record(
                payload["name"], place_type=payload["place_type"],
                coarse_location=payload.get("coarse_location"),
                location_detail_scope=payload["location_detail_scope"],
                start_time=payload.get("start_time"), end_time=payload.get("end_time"),
                source_statement=payload.get("source_statement"), confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="place")
        if command_type == "life_graph.context.create":
            result = self.services.create_context_record(
                payload["title"], context_type=payload["context_type"], summary=payload["summary"],
                start_time=payload.get("start_time"), end_time=payload.get("end_time"),
                source_statement=payload.get("source_statement"), confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="context")
        if command_type == "life_graph.relationship.create":
            result = self.services.create_relationship_record(
                payload["title"], payload["person_ids"],
                relationship_type=payload["relationship_type"], summary=payload["summary"],
                status=payload["status"], start_time=payload.get("start_time"),
                end_time=payload.get("end_time"), temporal_precision=payload["temporal_precision"],
                source_statement=payload.get("source_statement"), confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="relationship")
        if command_type == "life_graph.relationship_event.create":
            result = self.services.create_relationship_event_record(
                payload["relationship_id"], payload["title"], payload["summary"],
                event_id=payload.get("event_id"), event_time=payload.get("event_time"),
                source_statement=payload.get("source_statement"), confidence=payload["confidence"],
                privacy_mode=payload["privacy_mode"], principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="relationship_event")
        if command_type == "life_graph.event.create":
            result = self.services.create_autobiographical_event(
                payload["title"], payload["summary"], event_time=payload.get("event_time"),
                end_time=payload.get("end_time"), temporal_precision=payload["temporal_precision"],
                event_type=payload["event_type"], significance=payload["significance"],
                confidence=payload["confidence"], epoch_ids=payload["epoch_ids"],
                person_ids=payload["person_ids"], place_ids=payload["place_ids"],
                context_ids=payload["context_ids"], relationship_ids=payload["relationship_ids"],
                source_statement=payload.get("source_statement"), privacy_mode=payload["privacy_mode"],
                principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="autobiographical_event")
        if command_type == "life_graph.interpretation.create":
            result = self.services.create_life_interpretation(
                payload["target_id"], payload["interpretation"],
                perspective=payload["perspective"], confidence=payload["confidence"],
                replaces_id=payload.get("replaces_id"), valid_from=payload.get("valid_from"),
                valid_to=payload.get("valid_to"), privacy_mode=payload["privacy_mode"],
                principal="user", actor="user",
            )
            refs = [result["object_id"], *result["source_ids"]]
            return refs, self._summary(result["object_id"], refs, object_type="interpretation_record")
        if command_type == "life_graph.confirm":
            object_id = self.services.confirm_life_graph_object(payload["object_id"], principal="user")
            return [object_id], self._summary(object_id, [object_id], object_type="life_graph_object")
        if command_type == "life_graph.story.start":
            result = self.services.start_life_story_session(
                focus_domains=payload["focus_domains"], time_budget_minutes=payload["time_budget_minutes"],
                principal="user", actor="user",
            )
            refs = [result["session_id"], *result["question_ids"]]
            return refs, self._summary(result["session_id"], refs, object_type="calibration_session")
        if command_type == "life_graph.correction.request":
            result = self.services.request_life_graph_correction(
                payload["target_id"], action=payload["action"], changes=payload["changes"],
                reason=payload.get("reason"), principal="user", actor="user",
            )
            refs = [result["request_id"], result["evidence_id"]]
            return refs, self._summary(result["request_id"], refs, object_type="life_graph_correction_request")
        if command_type == "life_graph.correction.apply":
            result = self.services.apply_life_graph_correction(payload["request_id"], principal="user", actor="user")
            refs = list(dict.fromkeys([result["request_id"], result["target_id"], result["result_object_id"]]))
            return refs, self._summary(result["request_id"], refs, object_type="life_graph_correction_request")
        if command_type == "life_graph.erasure.preview":
            object_id = self.services.preview_life_graph_erasure(
                payload["target_ids"], scope=payload["scope"], reason=payload.get("reason"),
                principal="user", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="erasure_request")
        if command_type == "life_graph.erasure.execute":
            result = self.services.execute_life_graph_erasure(
                payload["request_id"], payload["confirmation_digest"], principal="user", actor="user",
            )
            refs = [result["request_id"], *result["affected_ids"]]
            return refs, self._summary(result["request_id"], refs, object_type="erasure_request")
        if command_type == "life_graph.erasure.cancel":
            object_id = self.services.cancel_life_graph_erasure(payload["request_id"], principal="user", actor="user")
            return [object_id], self._summary(object_id, [object_id], object_type="erasure_request")
        if command_type == "life_graph.contradiction.resolve":
            object_id = self.services.resolve_identity_contradiction(
                payload["case_id"], resolution=payload["resolution"], notes=payload["notes"],
                chosen_claim_id=payload.get("chosen_claim_id"), principal="user", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="contradiction_case")
        if command_type == "goal.create":
            object_id = self.services.create_goal(
                payload["title"], payload.get("why"), payload.get("success_criteria", []), payload.get("status", "active")
            )
            return [object_id], self._summary(object_id, [object_id], object_type="goal")
        if command_type == "task.create":
            object_id = self.services.create_task(
                payload["title"], project_id=payload.get("project_id"), status=payload.get("status", "next"), due_at=payload.get("due_at")
            )
            return [object_id], self._summary(object_id, [object_id], object_type="task")
        if command_type == "task.update":
            object_id = self.services.update_task(payload["task_id"], **payload["changes"])
            return [object_id], self._summary(object_id, [object_id], object_type="task")
        if command_type == "plan.create":
            object_id = self.services.create_plan(
                payload["title"], payload["items"], horizon=payload["horizon"],
                status=payload.get("status", "draft"), actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="plan")
        if command_type == "outcome.record":
            object_id = self.services.record_outcome(
                payload["summary"], goal_id=payload.get("goal_id"),
                result=payload.get("result"), lessons=payload.get("lessons"),
                actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="outcome")
        if command_type == "capability.assess":
            object_id = self.services.assess_capability(
                payload["topic"], payload["level"], payload["evidence"], actor="user"
            )
            return [object_id], self._summary(
                object_id, [object_id], object_type="capability_assessment"
            )
        if command_type == "review.complete":
            object_id = self.services.complete_review(
                payload["review_id"], payload["result"], principal="user"
            )
            return [object_id], self._summary(object_id, [object_id], object_type="review_schedule")
        if command_type == "kce.watchlist.create":
            object_id = self.services.create_scholarly_watchlist(
                payload["title"], payload["source_ids"], payload["grant_id"],
                provider_id=payload["provider_id"],
                update_types=payload["update_types"],
                refresh_interval_days=payload["refresh_interval_days"],
                max_sources_per_run=payload["max_sources_per_run"],
                use_discovery_query=payload["use_discovery_query"],
                mode=payload.get("mode", "doi_status"),
                publication_query=payload.get("publication_query"),
                publication_lookback_days=payload.get("publication_lookback_days") or 7,
                principal="user", actor="user",
            )
            return [object_id], self._summary(
                object_id, [object_id], object_type="scholarly_watchlist"
            )
        if command_type == "kce.watchlist.status":
            object_id = self.services.set_scholarly_watchlist_status(
                payload["watchlist_id"], payload["status"],
                principal="user", actor="user",
            )
            return [object_id], self._summary(
                object_id, [object_id], object_type="scholarly_watchlist"
            )
        if command_type == "kce.watchlist.refresh":
            result = self.services.refresh_scholarly_watchlist(
                payload["watchlist_id"], actor="source_verifier",
                force=payload["force"], max_sources=payload["max_sources"],
                from_index_date=payload.get("from_index_date"),
                until_index_date=payload.get("until_index_date"),
                from_submitted_at=payload.get("from_submitted_at"),
                until_submitted_at=payload.get("until_submitted_at"),
            )
            refs = [result["run_id"], *result.get("observation_ids", [])]
            if result.get("discovery_id"):
                refs.append(result["discovery_id"])
            if result.get("publication_discovery_id"):
                refs.append(result["publication_discovery_id"])
            return refs, self._summary(
                result["run_id"], refs, object_type="scholarly_watchlist_run"
            )
        if command_type == "research.grant.create":
            object_id = self.services.create_research_grant(
                payload["grantee"], payload["provider_ids"], payload["allowed_domains"],
                principal="user",
                expires_at=payload.get("expires_at"),
                **{key: payload[key] for key in [
                    "max_requests_total", "max_requests_per_minute", "max_response_bytes",
                    "max_cost_usd", "cache_ttl_seconds", "max_stale_seconds",
                    "allow_offline_fallback",
                ] if key in payload},
            )
            return [object_id], self._summary(object_id, [object_id], object_type="research_grant")
        if command_type == "research.grant.revoke":
            object_id = self.services.revoke_research_grant(
                payload["grant_id"], principal="user",
                reason=payload.get("reason") or "user revocation",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="research_grant")
        if command_type == "calendar.grant.create":
            object_id = self.services.create_calendar_grant(
                payload["grantee"], payload["provider_ids"], payload["allowed_calendar_ids"],
                allow_calendar_discovery=payload["allow_calendar_discovery"],
                detail_ceiling=payload["detail_ceiling"],
                expires_at=payload.get("expires_at"),
                principal="user", actor="user",
                **{key: payload[key] for key in [
                    "max_requests_total", "max_requests_per_minute",
                    "max_events_per_request", "max_window_days",
                    "max_response_bytes", "max_cost_usd",
                    "allow_offline_fallback",
                ] if key in payload},
            )
            return [object_id], self._summary(object_id, [object_id], object_type="calendar_grant")
        if command_type == "calendar.grant.revoke":
            object_id = self.services.revoke_calendar_grant(
                payload["grant_id"], principal="user",
                reason=payload.get("reason") or "user revocation", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="calendar_grant")
        if command_type == "personal.grant.create":
            object_id = self.services.create_personal_connector_grant(
                payload["service"], payload["agent_id"], payload["provider"],
                payload["account_alias"], payload["operations"],
                payload["detail_ceiling"], payload["expires_at"],
                principal="user", actor="user",
                **{key: payload[key] for key in [
                    "request_total", "request_per_minute", "item_limit",
                    "response_byte_limit", "cost_limit",
                ] if key in payload},
            )
            return [object_id], self._summary(object_id, [object_id], object_type="personal_connector_grant")
        if command_type == "personal.grant.revoke":
            object_id = self.services.revoke_personal_connector_grant(
                payload["grant_id"], principal="user", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="personal_connector_grant")
        if command_type == "notification.create":
            object_id = self.services.create_local_notification(
                payload["title"], principal="user", actor="user",
                **{key: payload[key] for key in [
                    "body", "due_at", "priority", "source_type", "source_id",
                    "sensitivity", "external_untrusted",
                ] if key in payload},
            )
            return [object_id], self._summary(object_id, [object_id], object_type="local_notification")
        if command_type == "notification.dismiss":
            object_id = self.services.dismiss_local_notification(
                payload["notification_id"], principal="user", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="local_notification")
        if command_type == "notification.snooze":
            object_id = self.services.snooze_local_notification(
                payload["notification_id"], payload["until"], principal="user", actor="user",
            )
            return [object_id], self._summary(object_id, [object_id], object_type="local_notification")
        if command_type == "consent.grant":
            consent_payload = {
                "grantee": payload["grantee"],
                "scopes": payload["scopes"],
                "sensitivity_ceiling": payload["sensitivity_ceiling"],
                "status": "active",
                "created_at": utc_now(),
                "expires_at": payload.get("expires_at"),
            }
            object_id = self.store.put(
                "consent_grant", consent_payload, sensitivity="private", privacy_mode="private", actor="user"
            )
            return [object_id], self._summary(object_id, [object_id], object_type="consent_grant")
        if command_type == "consent.revoke":
            row = self._row(payload["consent_id"], "consent_grant")
            updated = dict(row["payload"])
            updated.update(
                status="revoked", revoked_at=utc_now(), revocation_reason=payload.get("reason") or "user revocation"
            )
            self.store.put(
                "consent_grant", updated, object_id=row["id"], sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor="user"
            )
            return [row["id"]], self._summary(row["id"], [row["id"]], object_type="consent_grant")
        if command_type in {"action.approve", "action.deny"}:
            row = self._row(payload["action_id"], "action_proposal")
            if command_type == "action.approve":
                if row["payload"].get("action_level") == "A6":
                    raise CommandError("A6 high-impact actions can never be approved", code="a6_denied", status=403)
                self.services.actions.approve(row["id"], principal="user")
            else:
                self.services.actions.deny(row["id"], principal="user")
            return [row["id"]], self._summary(row["id"], [row["id"]], object_type="action_proposal")
        raise CommandError("command is not executable", code="unsupported_command")
