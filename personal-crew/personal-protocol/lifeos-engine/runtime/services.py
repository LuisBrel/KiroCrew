"""Governed, schema-enforced LifeOS service surface.

The methods named in ``config/skills.json`` are the only production dispatcher
handlers.  Compatibility aliases are retained for internal managers and older
fixtures, but agents receive only explicitly granted skills.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit

from .access import AccessProfiles
from .backup import BackupManager
from .store import SENSITIVITY_ORDER, utc_now


class ServiceError(RuntimeError):
    pass


class LifeOSServices:
    def __init__(
        self,
        store: Any,
        root: str | Path | None = None,
        model_gateway: Any | None = None,
        research_gateway: Any | None = None,
        calendar_gateway: Any | None = None,
        personal_gateway: Any | None = None,
        enabled_scholarly_providers: Iterable[str] | None = None,
    ) -> None:
        self.store = store
        self.root = Path(root or store.root).resolve()
        self.access = AccessProfiles(self.root)
        self.model_gateway = model_gateway
        self.research_gateway = research_gateway
        self.calendar_gateway = calendar_gateway
        self.personal_gateway = personal_gateway

        from .actions import ActionManager
        from .identity import IdentityManager
        from .autobiography import AutobiographyManager
        from .iics import IICSManager
        from .journal import JournalManager
        from .knowledge import KnowledgeEngine
        from .curriculum import CurriculumManager
        from .onboarding import OnboardingManager
        from .review import ReviewManager
        from .session import SessionManager

        self.review = ReviewManager(store)
        self.knowledge_engine = KnowledgeEngine(store, self.review)
        self.curriculum = CurriculumManager(store)
        self.iics = IICSManager(store, self)
        self.onboarding = OnboardingManager(store, self.iics, self.root)
        self.journal = JournalManager(store, self)
        self.identity = IdentityManager(store)
        self.autobiography = AutobiographyManager(store)
        self.actions = ActionManager(store)
        self.sessions = SessionManager(store)
        from .reflection import ReflectionCompanion
        self.reflection_companion = ReflectionCompanion(self)
        if self.research_gateway is None:
            from .research import ResearchGateway
            store_path = Path(getattr(store, "path", self.root / "data" / "lifeos.db"))
            cache_base = (
                store_path.parent.parent / "cache" / "research"
                if store_path.parent.name == "state"
                else store_path.parent / "research-cache"
            )
            self.research_gateway = ResearchGateway(
                self.root, store, cache_dir=cache_base
            )
        if self.calendar_gateway is None:
            from .calendar_connector import CalendarGateway
            self.calendar_gateway = CalendarGateway(self.root, store)
        if self.personal_gateway is None:
            from .personal_services import PersonalConnectorGateway
            self.personal_gateway = PersonalConnectorGateway(store)
        from .scholarly_status import ScholarlyStatusGateway
        self.scholarly_status_gateway = ScholarlyStatusGateway(
            self.root, store, self.research_gateway, self.knowledge_engine,
            enabled_live_providers=set(enabled_scholarly_providers or []),
        )
        from .scholarly_portfolio import ScholarlyPortfolioGateway
        self.scholarly_portfolio_gateway = ScholarlyPortfolioGateway(
            self.root, store, self.scholarly_status_gateway
        )
        from .scholarly_archive import ScholarlyPaperArchiveGateway
        self.scholarly_archive_gateway = ScholarlyPaperArchiveGateway(
            self.root, store, self.scholarly_portfolio_gateway, self.research_gateway
        )

    def close(self) -> None:
        """Release service-owned ephemeral state before canonical storage closes."""
        for component in (self.research_gateway, self.calendar_gateway, self.personal_gateway):
            close = getattr(component, "close", None)
            if callable(close):
                close()

    @staticmethod
    def _require_user(principal: str | None) -> None:
        if principal != "user":
            raise PermissionError("explicit user authorization required")

    # ------------------------------------------------------------------
    # Read-only Control Center / inspection skills
    # ------------------------------------------------------------------
    def _safe_query(
        self,
        object_types: Iterable[str],
        *,
        max_sensitivity: str = "private",
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        """Return ambiently inspectable rows; sealed/raw-journal data is excluded."""
        rows = self.store.query(
            list(object_types),
            max_sensitivity=max_sensitivity,
            privacy_modes=("normal", "private"),
            limit=limit,
        )
        forbidden = {"journal_entry", "session_record", "selected_conversation_excerpt"}
        return [
            row
            for row in rows
            if row["object_type"] not in forbidden and row["privacy_mode"] != "sealed"
        ]

    def personal_evidence(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["personal_evidence"], limit=limit)

    def luis_b_claims(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["luis_b_claim"], limit=limit)

    def life_graph(self, *, limit: int = 1000) -> dict[str, Any]:
        return self.autobiography.dashboard(limit=limit)

    def life_graph_history(
        self, target_id: str, *, principal: str, include_sealed: bool = False
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.autobiography.history(target_id, include_sealed=include_sealed)

    def calibration_coverage(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["calibration_domain"], limit=limit)

    def calibration_debt(self, *, limit: int = 500) -> list[dict[str, Any]]:
        rows = self.calibration_coverage(limit=limit)
        return sorted(
            rows,
            key=lambda row: (
                -float(row["payload"].get("calibration_debt", 0.0)),
                row["payload"].get("domain", ""),
            ),
        )

    def goals(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["goal"], limit=limit)

    def plans(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["plan", "project", "task"], limit=limit)

    def knowledge(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(
            [
                "knowledge_source", "source_verification", "knowledge_claim",
                "claim_evidence", "knowledge_conflict", "knowledge_unit",
                "knowledge_digest", "learning_objective", "retrieval_prompt",
                "application_exercise", "knowledge_curriculum",
                "curriculum_node", "scholarly_status_observation",
                "scholarly_publication_discovery",
            ],
            max_sensitivity="ordinary",
            limit=limit,
        )

    def capabilities(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(
            [
                "capability_assessment", "capability_state", "transfer_challenge",
                "review_schedule",
            ],
            limit=limit,
        )

    def kce_dashboard(self, *, as_of: str | None = None) -> dict[str, Any]:
        return self.curriculum.dashboard(as_of=as_of)

    def scholarly_status(self) -> dict[str, Any]:
        status = self.scholarly_status_gateway.status()
        status["candidates"] = self.scholarly_status_gateway.candidates(limit=500)
        status["observations"] = self._safe_query(
            ["scholarly_status_observation"], max_sensitivity="ordinary", limit=500
        )
        status["discoveries"] = self._safe_query(
            ["scholarly_update_discovery"], max_sensitivity="ordinary", limit=200
        )
        status["publication_discoveries"] = self._safe_query(
            ["scholarly_publication_discovery"], max_sensitivity="ordinary", limit=200
        )
        status["watchlists"] = self.scholarly_status_gateway.watchlists(limit=200)
        status["watchlist_runs"] = self._safe_query(
            ["scholarly_watchlist_run"], max_sensitivity="private", limit=200
        )
        grants = self._safe_query(
            ["research_grant"], max_sensitivity="private", limit=500
        )
        status["source_verifier_grants"] = [
            {
                "id": row["id"],
                "status": row["payload"].get("status"),
                "provider_ids": list(row["payload"].get("provider_ids", [])),
                "allowed_domains": list(row["payload"].get("allowed_domains", [])),
                "expires_at": row["payload"].get("expires_at"),
            }
            for row in grants
            if row["payload"].get("grantee") == "source_verifier"
        ]
        return status

    def onboarding_status(self) -> dict[str, Any]:
        return self.onboarding.status()

    def calibration_questions(self, *, limit: int = 100) -> list[dict[str, Any]]:
        rows = self._safe_query(["calibration_question"], limit=limit)
        return [
            row for row in rows
            if row["payload"].get("status") in {"queued", "deferred"}
        ]

    def journal_metadata(self, *, limit: int = 200) -> list[dict[str, Any]]:
        rows = self.store.query(
            ["journal_entry"], max_sensitivity="sensitive",
            privacy_modes=("normal", "private", "restricted"), limit=limit,
        )
        metadata = []
        for row in rows:
            if row["privacy_mode"] == "sealed":
                continue
            payload = row["payload"]
            metadata.append({
                "id": row["id"],
                "object_type": "journal_entry_metadata",
                "sensitivity": row["sensitivity"],
                "privacy_mode": row["privacy_mode"],
                "status": row["status"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "payload": {
                    "occurred_at": payload.get("occurred_at"),
                    "ingested_at": payload.get("ingested_at"),
                    "privacy_mode": payload.get("privacy_mode", row["privacy_mode"]),
                    "interpretation_status": payload.get("interpretation_status", "raw_only"),
                    "text_exposed": False,
                },
            })
        return metadata

    def tasks(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["task"], limit=limit)

    def reviews(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["review_schedule", "review_item"], limit=limit)

    def consents(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["consent_grant", "research_grant"], limit=limit)

    def staged_actions(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["action_proposal"], limit=limit)

    def command_receipts(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self._safe_query(["command_receipt"], limit=limit)

    def research_status(self) -> dict[str, Any]:
        return self.research_gateway.status()

    def research_activity(self, *, limit: int = 200) -> list[dict[str, Any]]:
        """Return redacted research audit metadata for local user inspection.

        Full URLs, raw queries, snippets, fetched content, credentials and
        model-facing text never cross this ambient read boundary.  Only the
        DNS hostname and bounded provenance/audit fields are returned.
        """
        rows = self._safe_query(
            ["research_request_record", "research_search_record", "research_fetch_record"],
            max_sensitivity="ordinary", limit=limit,
        )
        allowed = {
            "grant_id", "grantee", "provider_id", "operation", "request_sha256",
            "query_sha256", "query_length", "allowed_domains", "result_count",
            "max_results", "source_id", "content_sha256", "media_type",
            "trust_class", "tainted", "taint_reasons", "bytes", "cost_usd",
            "estimated_cost_usd", "actual_cost_usd", "cache_hit", "stale",
            "status", "started_at", "completed_at", "searched_at", "retrieved_at",
            "error_class", "raw_request_persisted", "raw_query_persisted",
            "raw_results_persisted", "raw_content_persisted", "credentials_persisted",
        }
        result: list[dict[str, Any]] = []
        for row in rows:
            payload = row["payload"]
            redacted = {key: payload[key] for key in allowed if key in payload}
            canonical_url = payload.get("canonical_url")
            if isinstance(canonical_url, str):
                try:
                    host = urlsplit(canonical_url).hostname
                except ValueError:
                    host = None
                if host:
                    redacted["source_host"] = host.lower().rstrip(".")
            result.append({
                "id": row["id"],
                "object_type": row["object_type"],
                "status": row["status"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "payload": redacted,
            })
        return result

    def calendar_status(self) -> dict[str, Any]:
        return self.calendar_gateway.status()

    def calendar_grants(self, *, principal: str) -> list[dict[str, Any]]:
        return self.calendar_gateway.grants(principal=principal)

    def calendar_activity(self, *, limit: int = 200) -> list[dict[str, Any]]:
        return self.calendar_gateway.activity(limit=limit)

    def create_calendar_grant(
        self,
        grantee: str,
        provider_ids: list[str],
        allowed_calendar_ids: list[str] | None = None,
        *,
        allow_calendar_discovery: bool = False,
        detail_ceiling: str = "availability",
        expires_at: str | None = None,
        principal: str,
        actor: str = "user",
        **overrides: Any,
    ) -> str:
        return self.calendar_gateway.create_grant(
            grantee, provider_ids, allowed_calendar_ids,
            allow_calendar_discovery=allow_calendar_discovery,
            detail_ceiling=detail_ceiling, expires_at=expires_at,
            principal=principal, actor=actor, **overrides,
        )

    def revoke_calendar_grant(
        self, grant_id: str, *, reason: str = "user revocation",
        principal: str, actor: str = "user",
    ) -> str:
        return self.calendar_gateway.revoke_grant(
            grant_id, reason=reason, principal=principal, actor=actor,
        )

    def calendar_list_calendars(
        self, grant_id: str, *, actor: str,
        provider_id: str | None = None, max_results: int = 50,
    ) -> dict[str, Any]:
        return self.calendar_gateway.list_calendars(
            grant_id, actor=actor, provider_id=provider_id, max_results=max_results,
        )

    def calendar_list_events(
        self, grant_id: str, calendar: str, time_min: str, time_max: str,
        *, actor: str, provider_id: str | None = None,
        detail_level: str = "availability", max_results: int | None = None,
    ) -> dict[str, Any]:
        return self.calendar_gateway.list_events(
            grant_id, calendar, time_min, time_max, actor=actor,
            provider_id=provider_id, detail_level=detail_level,
            max_results=max_results,
        )

    def calendar_agenda(
        self, grant_id: str, time_min: str, time_max: str,
        *, actor: str, provider_id: str | None = None,
        detail_level: str = "availability", max_results: int | None = None,
    ) -> dict[str, Any]:
        return self.calendar_gateway.agenda(
            grant_id, time_min, time_max, actor=actor,
            provider_id=provider_id, detail_level=detail_level,
            max_results=max_results,
        )

    def personal_services_status(self) -> dict[str, Any]:
        return dict(self.personal_gateway.status())

    def personal_connector_grants(self, *, principal: str) -> list[dict[str, Any]]:
        return [dict(item) for item in self.personal_gateway.grants(principal=principal)]

    def personal_connector_activity(self, *, limit: int = 200) -> list[dict[str, Any]]:
        return [dict(item) for item in self.personal_gateway.activity(limit=limit)]

    def create_personal_connector_grant(
        self, service: str, agent_id: str, provider: str, account_alias: str,
        operations: list[str], detail_ceiling: str, expires_at: str, *,
        principal: str, actor: str = "user", **overrides: Any,
    ) -> str:
        self._require_user(principal)
        agents={item["id"]:item for item in json.loads((self.root/"config"/"agents.json").read_text(encoding="utf-8"))["agents"]}
        if agent_id not in agents or agents[agent_id].get("status") != "active":
            raise ServiceError("personal-service grant requires an active registered agent")
        return self.personal_gateway.create_grant(
            service=service, agent_id=agent_id, provider=provider,
            account_alias=account_alias, operations=operations,
            detail_ceiling=detail_ceiling, expires_at=expires_at,
            actor=actor, **overrides,
        )

    def revoke_personal_connector_grant(
        self, grant_id: str, *, principal: str, actor: str = "user",
    ) -> str:
        self._require_user(principal)
        return self.personal_gateway.revoke_grant(grant_id, actor=actor)

    def email_list_metadata(
        self, grant_id: str, *, actor: str, limit: int = 25,
        detail: str = "metadata", page_token: str | None = None,
        label_ids: list[str] | tuple[str, ...] = (),
    ) -> dict[str, Any]:
        return dict(self.personal_gateway.list_email_metadata(
            grant_id=grant_id, agent_id=actor, limit=limit, detail=detail,
            page_token=page_token, label_ids=label_ids,
        ))

    def email_get_metadata(
        self, grant_id: str, message_ref: str, *, actor: str,
        detail: str = "metadata",
    ) -> dict[str, Any]:
        return dict(self.personal_gateway.get_email_metadata(
            grant_id=grant_id, agent_id=actor, message_ref=message_ref, detail=detail,
        ))

    def contacts_list(
        self, grant_id: str, *, actor: str, limit: int = 25,
        detail: str = "names", page_token: str | None = None,
    ) -> dict[str, Any]:
        return dict(self.personal_gateway.list_contacts(
            grant_id=grant_id, agent_id=actor, limit=limit, detail=detail,
            page_token=page_token,
        ))

    def contacts_get(
        self, grant_id: str, contact_ref: str, *, actor: str,
        detail: str = "names",
    ) -> dict[str, Any]:
        return dict(self.personal_gateway.get_contact(
            grant_id=grant_id, agent_id=actor, contact_ref=contact_ref, detail=detail,
        ))

    def local_notifications(
        self, *, states: list[str] | tuple[str, ...] = ("pending", "snoozed"),
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        return [dict(item) for item in self.personal_gateway.list_notifications(states=states, limit=limit)]

    def create_local_notification(
        self, title: str, *, principal: str, actor: str = "user", **kwargs: Any,
    ) -> str:
        self._require_user(principal)
        return self.personal_gateway.create_notification(title=title, actor=actor, **kwargs)

    def dismiss_local_notification(
        self, notification_id: str, *, principal: str, actor: str = "user",
    ) -> str:
        self._require_user(principal)
        return self.personal_gateway.dismiss_notification(notification_id, actor=actor)

    def snooze_local_notification(
        self, notification_id: str, until: str, *, principal: str, actor: str = "user",
    ) -> str:
        self._require_user(principal)
        return self.personal_gateway.snooze_notification(notification_id, until=until, actor=actor)

    def system_health(self) -> dict[str, Any]:
        counts = self.store.object_counts()
        components = {
            "canonical_store": "ok" if self.store.integrity_check() == "ok" else "failed",
            "foreign_keys": "ok" if not self.store.foreign_key_check() else "failed",
            "schemas": "ok" if self.store.registry.names() else "failed",
            "external_connectors": (
                "read_only"
                if self.calendar_gateway.status().get("live_network_enabled")
                or any(item.get("enabled") and item.get("live") for item in self.personal_gateway.status().get("email_providers", []))
                or any(item.get("enabled") and item.get("live") for item in self.personal_gateway.status().get("contacts_providers", []))
                else "disabled"
            ),
            "calendar_provider": self.calendar_gateway.default_provider,
            "personal_services": self.personal_gateway.status(),
            "model_provider": (
                self.model_gateway.default_provider
                if self.model_gateway is not None
                else "disabled"
            ),
            "telemetry": "disabled",
        }
        return {
            "integrity": self.store.integrity_check(),
            "storage_version": int(self.store.get_meta("storage_version", 0)),
            "checked_at": utc_now(),
            "components": components,
            "objects": sum(counts.values()),
            "object_counts": counts,
            "schemas": len(self.store.registry.names()),
        }

    # ------------------------------------------------------------------
    # Luis-B evidence and identity skills
    # ------------------------------------------------------------------
    def submit_personal_evidence(
        self,
        statement: str,
        *,
        epistemic_type: str = "explicit",
        source_role: str = "user",
        event_time: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "user",
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        payload = {
            "statement": statement,
            "epistemic_type": epistemic_type,
            "source_role": source_role,
            "learned_at": utc_now(),
            "event_time": event_time,
            "tags": tags or [],
            "status": "evidence",
        }
        if privacy_mode == "temporary":
            return {"persisted": False, "payload": payload}
        oid = self.store.put(
            "personal_evidence",
            payload,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor=actor,
        )
        return {"persisted": True, "id": oid}

    def propose_luis_b_update(
        self,
        claim: str,
        evidence_ids: list[str],
        *,
        confidence: float,
        domain: str,
        epistemic_type: str = "inferred",
        sensitivity: str = "private",
        privacy_mode: str = "private",
        actor: str = "luis_b_curator",
    ) -> str:
        if not evidence_ids:
            raise ServiceError("Luis-B claims require evidence lineage")
        if not 0 <= confidence <= 1:
            raise ServiceError("confidence must be in [0,1]")
        for evidence_id in evidence_ids:
            row = self.store.get(evidence_id, include_sealed=True)
            if not row or row["object_type"] != "personal_evidence":
                raise ServiceError(f"personal evidence not found: {evidence_id}")
        requires_confirmation = (
            epistemic_type in {"inferred", "predicted", "simulated"}
            or confidence < 0.8
        )
        payload = {
            "claim": claim,
            "domain": domain,
            "epistemic_type": epistemic_type,
            "confidence": float(confidence),
            "evidence_ids": evidence_ids,
            "status": "proposed" if requires_confirmation else "confirmed",
            "requires_confirmation": requires_confirmation,
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "luis_b_claim",
            payload,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor=actor,
        )
        for evidence_id in evidence_ids:
            self.store.link(evidence_id, oid, "supports", actor=actor)
        return oid

    def confirm_luis_b_update(
        self, claim_id: str, *, principal: str, actor: str = "user"
    ) -> str:
        self._require_user(principal)
        row = self.store.get(claim_id, include_sealed=True)
        if not row or row["object_type"] != "luis_b_claim":
            raise ServiceError("claim not found")
        payload = dict(row["payload"])
        payload["status"] = "confirmed"
        payload["requires_confirmation"] = False
        self.store.put(
            "luis_b_claim",
            payload,
            object_id=claim_id,
            sensitivity=row["sensitivity"],
            privacy_mode=row["privacy_mode"],
            actor=actor,
        )
        return claim_id

    def consult_luis_b(
        self,
        query: str | None = None,
        *,
        agent_id: str = "life_orchestrator",
        principal: str = "agent",
        domains: list[str] | None = None,
        include_sealed: bool = False,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        if principal == "user":
            profile = "user"
        else:
            agents = json.loads((self.root / "config/agents.json").read_text(encoding="utf-8"))["agents"]
            agent = next((item for item in agents if item["id"] == agent_id), None)
            if not agent:
                raise PermissionError("unknown agent")
            profile = agent["access_profile"]
        args = self.access.query_args(profile)
        object_types = domains or args["object_types"] or [
            "personal_evidence",
            "luis_b_claim",
            "memory",
            "goal",
            "preference",
            "value",
            "belief",
            "motivation",
            "future_self_scenario",
        ]
        if include_sealed:
            if not self.access.allows_sealed(profile, principal):
                raise PermissionError("sealed retrieval requires explicit user access")
            privacy_modes = ("normal", "private", "restricted", "sealed")
        else:
            privacy_modes = args["privacy_modes"]
        if query:
            if include_sealed:
                # Sealed records are deliberately absent from ambient FTS. An
                # explicit user retrieval performs a bounded in-memory match.
                needle = query.casefold()
                rows = self.store.query(
                    object_types,
                    max_sensitivity=args["max_sensitivity"],
                    privacy_modes=privacy_modes,
                    limit=max(limit * 10, 100),
                )
                def searchable(row):
                    return needle in json.dumps(row["payload"], ensure_ascii=False).casefold()
                return [row for row in rows if searchable(row)][:limit]
            return self.store.search(
                query,
                object_types=object_types,
                max_sensitivity=args["max_sensitivity"],
                privacy_modes=privacy_modes,
                limit=limit,
            )
        return self.store.query(
            object_types,
            max_sensitivity=args["max_sensitivity"],
            privacy_modes=privacy_modes,
            limit=limit,
        )

    def initialize_onboarding(
        self,
        preferred_name: str,
        timezone: str,
        locale: str,
        journal_default_privacy: str,
        calibration_mode: str,
        *,
        selected_domains: list[str] | None = None,
        privacy_acknowledged: bool,
        seed_questions: bool = True,
        principal: str,
        actor: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.onboarding.initialize(
            preferred_name,
            timezone,
            locale,
            journal_default_privacy,
            calibration_mode,
            selected_domains=selected_domains,
            privacy_acknowledged=privacy_acknowledged,
            seed_questions=seed_questions,
            actor=actor,
        )

    def disposition_calibration_question(
        self,
        question_id: str,
        action: str,
        *,
        principal: str,
        actor: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.iics.disposition(question_id, action, actor=actor)

    # ------------------------------------------------------------------
    # IICS skills
    # ------------------------------------------------------------------
    def set_calibration_coverage(
        self,
        domain: str,
        coverage: float,
        confidence: float,
        freshness: float = 1.0,
        calibration_debt: float | None = None,
        blocked: bool = False,
        *,
        actor: str = "iics",
    ) -> str:
        for value, name in ((coverage, "coverage"), (confidence, "confidence"), (freshness, "freshness")):
            if not 0 <= float(value) <= 1:
                raise ServiceError(f"{name} must be in [0,1]")
        existing = next(
            (row for row in self.iics.coverage() if row["payload"]["domain"] == domain),
            None,
        )
        debt = (
            max(0.0, min(1.0, 1.0 - (float(coverage) + float(confidence)) / 2))
            if calibration_debt is None
            else float(calibration_debt)
        )
        if not 0 <= debt <= 1:
            raise ServiceError("calibration_debt must be in [0,1]")
        payload = {
            "domain": domain,
            "coverage": float(coverage),
            "confidence": float(confidence),
            "freshness": float(freshness),
            "calibration_debt": debt,
            "updated_at": utc_now(),
            "blocked": bool(blocked),
        }
        return self.store.put(
            "calibration_domain",
            payload,
            object_id=existing["id"] if existing else None,
            sensitivity="private",
            privacy_mode="private",
            actor=actor,
        )

    def queue_calibration_question(self, question: str, **kwargs: Any) -> str:
        return self.iics.queue_question(question, **kwargs)

    # ------------------------------------------------------------------
    # Journaling and goals
    # ------------------------------------------------------------------
    def journal_add(
        self,
        text: str,
        *,
        privacy: str = "temporary",
        actor: str = "user",
    ) -> dict[str, Any]:
        return self.journal.ingest(text, privacy_mode=privacy, actor=actor)

    def create_goal(
        self,
        title: str,
        why: str | None = None,
        success_criteria: list[str] | None = None,
        status: str = "active",
        *,
        sensitivity: str = "private",
        actor: str = "user",
    ) -> str:
        payload = {
            "title": title,
            "why": why,
            "success_criteria": success_criteria or [],
            "status": status,
            "created_at": utc_now(),
        }
        return self.store.put(
            "goal",
            payload,
            sensitivity=sensitivity,
            privacy_mode="private",
            actor=actor,
        )

    def create_plan(
        self,
        title: str,
        items: list[Any],
        *,
        horizon: str = "day",
        status: str = "draft",
        actor: str = "planner",
    ) -> str:
        payload = {
            "title": title,
            "horizon": horizon,
            "items": items,
            "status": status,
            "created_at": utc_now(),
        }
        return self.store.put(
            "plan",
            payload,
            sensitivity="private",
            privacy_mode="private",
            actor=actor,
        )

    def record_outcome(
        self,
        summary: str,
        *,
        goal_id: str | None = None,
        evidence: list[str] | None = None,
        result: str | None = None,
        lessons: list[str] | None = None,
        sensitivity: str = "private",
        actor: str = "user",
    ) -> str:
        payload: dict[str, Any] = {
            "summary": summary,
            "goal_id": goal_id,
            "recorded_at": utc_now(),
            "evidence": evidence or [],
        }
        if result is not None:
            payload["result"] = result
        if lessons is not None:
            payload["lessons"] = lessons
        oid = self.store.put(
            "outcome",
            payload,
            sensitivity=sensitivity,
            privacy_mode="private",
            actor=actor,
        )
        if goal_id:
            self.store.link(goal_id, oid, "has_outcome", actor=actor)
        return oid

    # ------------------------------------------------------------------
    # Knowledge & Capability Engine skills
    # ------------------------------------------------------------------
    def create_knowledge_unit(
        self,
        title: str,
        claims: list[str],
        *,
        domains: list[str],
        sources: list[str | dict[str, Any]] | None = None,
        confidence: float = 0.5,
        transfer_links: list[Any] | None = None,
        limitations: list[str] | None = None,
        actor: str = "knowledge_synthesizer",
    ) -> str:
        """Create a draft unit while preserving the source/claim verification gate.

        Existing claim identifiers can be supplied directly.  Plain claim text is
        treated as an unreviewed candidate and receives only a ``derived_defaults``
        source assessment, which is deliberately insufficient for publication.
        """
        if not claims:
            raise ServiceError("knowledge unit requires at least one claim")
        existing_claims = [self.store.get(item) for item in claims]
        if all(
            row is not None and row["object_type"] == "knowledge_claim"
            for row in existing_claims
        ):
            claim_ids = [row["id"] for row in existing_claims if row]
            return self.knowledge_engine.create_unit(
                title, claim_ids, domains=domains, confidence=confidence,
                transfer_links=transfer_links, limitations=limitations,
                auto_review=False, actor=actor,
            )
        if not sources:
            raise ServiceError("knowledge unit requires source provenance")
        source_ids: list[str] = []
        verification_ids: dict[str, str] = {}
        for index, source in enumerate(sources):
            if isinstance(source, str):
                existing = self.store.get(source)
                if existing and existing["object_type"] == "knowledge_source":
                    source_id = source
                else:
                    source_id = self.knowledge_engine.register_source(
                        source, source, quality=0.5, recency=0.5,
                        trust_class="secondary", source_kind="user_material",
                        actor=actor,
                    )
            elif isinstance(source, dict):
                external_id = str(source.get("source_id") or f"source-{index}")
                existing = self.store.get(external_id)
                if existing and existing["object_type"] == "knowledge_source":
                    source_id = existing["id"]
                else:
                    source_id = self.knowledge_engine.register_source(
                        str(source.get("title") or external_id), external_id,
                        publisher=source.get("publisher"), url=source.get("url"),
                        doi=source.get("doi"),
                        publication_date=source.get("publication_date"),
                        quality=float(source.get("quality", 0.5)),
                        recency=float(source.get("recency", 0.5)),
                        trust_class=str(source.get("trust_class", "secondary")),
                        source_kind=str(source.get("source_kind", "user_material")),
                        integrity_status=str(source.get("integrity_status", "unknown")),
                        tainted=bool(source.get("tainted", False)),
                        metadata=dict(source.get("metadata", {})), actor=actor,
                    )
            else:
                raise ServiceError("unsupported source descriptor")
            source_ids.append(source_id)
            verification = self.knowledge_engine.latest_verification(source_id)
            if verification is None:
                verification_id = self.knowledge_engine.verify_source(
                    source_id, method="derived_defaults", actor=actor,
                    freshness_class="slow",
                    limitations=[
                        "Convenience-path source assessment; independent verification required before publication."
                    ],
                )
            else:
                verification_id = verification["id"]
            verification_ids[source_id] = verification_id
        claim_ids: list[str] = []
        for claim in claims:
            claim_id = self.knowledge_engine.create_claim(
                claim, source_ids, confidence=0.0,
                domain=domains[0] if domains else "general", actor=actor,
            )
            for source_id in source_ids:
                self.knowledge_engine.verify_claim_support(
                    claim_id, source_id,
                    verification_id=verification_ids[source_id],
                    stance="support", support_strength=float(confidence),
                    directness=0.65,
                    independence_group=f"convenience:{source_id}",
                    rationale=(
                        "Convenience-path support mapping; independent claim verification "
                        "is required before the unit can be reviewed."
                    ),
                    actor=actor,
                )
            claim_ids.append(claim_id)
        return self.knowledge_engine.create_unit(
            title, claim_ids, domains=domains, confidence=confidence,
            transfer_links=transfer_links, limitations=limitations,
            auto_review=False, actor=actor,
        )

    def rank_knowledge_candidate(self, **kwargs: Any) -> float:
        return self.knowledge_engine.candidate_score(**kwargs)

    def verify_sources(
        self, source_ids: list[str], *, assessments: dict[str, dict[str, Any]] | None = None,
        actor: str = "source_verifier",
    ) -> list[str]:
        return self.knowledge_engine.verify_sources(
            source_ids, assessments=assessments, actor=actor
        )

    def extract_supported_claims(
        self, source_id: str, claims: list[str | dict[str, Any]], *,
        actor: str = "knowledge_synthesizer",
    ) -> list[str]:
        return self.knowledge_engine.extract_supported_claims(
            source_id, claims, actor=actor
        )

    def verify_claim_support(
        self, claim_id: str, source_id: str, *, actor: str = "source_verifier",
        **kwargs: Any,
    ) -> str:
        return self.knowledge_engine.verify_claim_support(
            claim_id, source_id, actor=actor, **kwargs
        )

    def detect_source_conflict(
        self, claim_ids: list[str], *, conflict_type: str, severity: float,
        summary: str, status: str = "open", resolution: str | None = None,
        actor: str = "source_verifier",
    ) -> str:
        return self.knowledge_engine.create_conflict(
            claim_ids, conflict_type=conflict_type, severity=severity,
            summary=summary, status=status, resolution=resolution, actor=actor,
        )

    def assess_capability(
        self,
        topic: str,
        level: str,
        evidence: list[Any] | None,
        *,
        actor: str = "capability_transfer_coach",
        **kwargs: Any,
    ) -> str:
        return self.knowledge_engine.assess(
            topic, level, evidence or [], actor=actor, **kwargs
        )

    def record_transfer(
        self, challenge_id: str, evidence: list[Any], *, score: float | None = None,
        actor: str = "capability_transfer_coach",
    ) -> dict[str, str]:
        return self.knowledge_engine.record_transfer(
            challenge_id, evidence, score=score, actor=actor
        )

    def schedule_capability_review(
        self, target_id: str, *, level: str = "exposed", due_at: str | None = None,
        actor: str = "capability_transfer_coach",
    ) -> str:
        return self.knowledge_engine.schedule_capability_review(
            target_id, level=level, due_at=due_at, actor=actor
        )

    def refresh_stale_knowledge(
        self, *, as_of: str | None = None, actor: str = "knowledge_scout"
    ) -> dict[str, list[str]]:
        return self.knowledge_engine.refresh_stale_knowledge(
            as_of=as_of, actor=actor
        )

    def create_knowledge_curriculum(
        self, title: str, purpose: str, domains: list[str], nodes: list[dict[str, Any]],
        *, actor: str = "knowledge_capability_director", **kwargs: Any,
    ) -> str:
        return self.curriculum.create(
            title, purpose, domains, nodes, actor=actor, **kwargs
        )

    def refresh_knowledge_curriculum(
        self, curriculum_id: str, *, actor: str = "knowledge_capability_director"
    ) -> dict[str, Any]:
        return self.curriculum.refresh(curriculum_id, actor=actor)

    def refresh_scholarly_status(
        self, source_id: str, grant_id: str, *, actor: str = "source_verifier",
        provider_id: str | None = None, use_cache: bool = True,
    ) -> str:
        return self.scholarly_status_gateway.refresh(
            source_id, grant_id, actor=actor, provider_id=provider_id,
            use_cache=use_cache,
        )

    def review_scholarly_status(
        self, observation_id: str, decision: str, *,
        actor: str = "source_verifier", notes: list[str] | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_status_gateway.review(
            observation_id, decision, actor=actor, notes=notes
        )

    def scholarly_status_candidates(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self.scholarly_status_gateway.candidates(limit=limit)

    def scholarly_watchlists(self, *, limit: int = 500) -> list[dict[str, Any]]:
        return self.scholarly_status_gateway.watchlists(limit=limit)

    def discover_scholarly_updates(
        self,
        grant_id: str,
        *,
        actor: str = "source_verifier",
        provider_id: str | None = None,
        update_types: list[str] | tuple[str, ...] = ("retraction",),
        from_index_date: str | None = None,
        until_index_date: str | None = None,
        rows: int = 100,
        use_cache: bool = True,
    ) -> str:
        return self.scholarly_status_gateway.discover(
            grant_id,
            actor=actor,
            provider_id=provider_id,
            update_types=update_types,
            from_index_date=from_index_date,
            until_index_date=until_index_date,
            rows=rows,
            use_cache=use_cache,
        )

    def create_scholarly_watchlist(
        self,
        title: str,
        source_ids: list[str],
        grant_id: str,
        *,
        principal: str | None,
        provider_id: str | None = None,
        update_types: list[str] | tuple[str, ...] = (
            "retraction", "correction", "expression_of_concern", "withdrawal"
        ),
        refresh_interval_days: int = 7,
        max_sources_per_run: int = 25,
        use_discovery_query: bool = True,
        mode: str = "doi_status",
        publication_query: str | None = None,
        publication_lookback_days: int = 7,
        actor: str = "user",
    ) -> str:
        return self.scholarly_status_gateway.create_watchlist(
            title,
            source_ids,
            grant_id,
            principal=principal,
            provider_id=provider_id,
            update_types=update_types,
            refresh_interval_days=refresh_interval_days,
            max_sources_per_run=max_sources_per_run,
            use_discovery_query=use_discovery_query,
            mode=mode,
            publication_query=publication_query,
            publication_lookback_days=publication_lookback_days,
            actor=actor,
        )

    def set_scholarly_watchlist_status(
        self,
        watchlist_id: str,
        status: str,
        *,
        principal: str | None,
        actor: str = "user",
    ) -> str:
        return self.scholarly_status_gateway.set_watchlist_status(
            watchlist_id, status, principal=principal, actor=actor
        )

    def refresh_scholarly_watchlist(
        self,
        watchlist_id: str,
        *,
        actor: str = "source_verifier",
        force: bool = False,
        max_sources: int | None = None,
        from_index_date: str | None = None,
        until_index_date: str | None = None,
        from_submitted_at: str | None = None,
        until_submitted_at: str | None = None,
        use_cache: bool = True,
    ) -> dict[str, Any]:
        return self.scholarly_status_gateway.refresh_watchlist(
            watchlist_id,
            actor=actor,
            force=force,
            max_sources=max_sources,
            from_index_date=from_index_date,
            until_index_date=until_index_date,
            from_submitted_at=from_submitted_at,
            until_submitted_at=until_submitted_at,
            use_cache=use_cache,
        )

    def scholarly_portfolio_status(self, *, limit: int = 500) -> dict[str, Any]:
        return self.scholarly_portfolio_gateway.status(limit=limit)

    def refresh_scholarly_portfolio(
        self,
        grant_id: str,
        *,
        actor: str = "source_verifier",
        provider_id: str | None = None,
        group_ids: Iterable[str] | None = None,
        force: bool = False,
        from_submitted_at: str | None = None,
        until_submitted_at: str | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_portfolio_gateway.refresh(
            grant_id,
            actor=actor,
            provider_id=provider_id,
            group_ids=group_ids,
            force=force,
            from_submitted_at=from_submitted_at,
            until_submitted_at=until_submitted_at,
        )

    def scholarly_opportunity_cards(
        self, *, states: Iterable[str] | None = None, limit: int = 500
    ) -> list[dict[str, Any]]:
        return self.scholarly_portfolio_gateway.cards(states=states, limit=limit)

    def review_scholarly_opportunity(
        self,
        card_id: str,
        decision: str,
        *,
        principal: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_portfolio_gateway.review_card(
            card_id, decision, principal=principal, notes=notes
        )

    def assess_scholarly_opportunity(
        self,
        card_id: str,
        *,
        principal: str,
        capability_delta: str,
        why_now: str = "",
        confidence: str = "low",
        scoring: dict[str, Any] | None = None,
        scientific_outcomes: Iterable[str] | None = None,
        business_outcomes: Iterable[str] | None = None,
        limitations: Iterable[str] | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_portfolio_gateway.assess_card(
            card_id,
            principal=principal,
            capability_delta=capability_delta,
            why_now=why_now,
            confidence=confidence,
            scoring=scoring,
            scientific_outcomes=scientific_outcomes,
            business_outcomes=business_outcomes,
            limitations=limitations,
        )

    def publish_scholarly_digest(
        self,
        *,
        principal: str,
        card_ids: Iterable[str] | None = None,
        title: str = "Scholarly Breakthrough Digest",
        external_approval_sha256: str | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_portfolio_gateway.publish_digest(
            principal=principal,
            card_ids=card_ids,
            title=title,
            external_approval_sha256=external_approval_sha256,
        )

    def archive_scholarly_paper(
        self,
        card_id: str,
        *,
        principal: str,
        why_archived: str,
        grant_id: str,
        provider_id: str | None = None,
    ) -> dict[str, Any]:
        return self.scholarly_archive_gateway.archive_paper(
            card_id,
            principal=principal,
            why_archived=why_archived,
            grant_id=grant_id,
            provider_id=provider_id,
        )

    def scholarly_paper_archives(self, *, limit: int = 200) -> list[dict[str, Any]]:
        return self.scholarly_archive_gateway.archives(limit=limit)

    def complete_review(
        self, review_id: str, result: str, *, principal: str, actor: str = "user"
    ) -> str:
        self._require_user(principal)
        row = self.store.get(review_id)
        if not row or row["object_type"] not in {"review_schedule", "review_item"}:
            raise ServiceError("review item not found")
        if row["privacy_mode"] == "sealed":
            raise PermissionError("sealed review items require a dedicated user retrieval flow")
        payload = dict(row["payload"])
        payload.update(status="completed", completed_at=utc_now(), result=result)
        return self.store.put(
            row["object_type"], payload, object_id=review_id,
            sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"], actor=actor,
        )

    # ------------------------------------------------------------------
    # Research ingress skills
    # ------------------------------------------------------------------
    def create_research_grant(
        self, grantee: str, provider_ids: list[str], allowed_domains: list[str],
        *, principal: str, **kwargs: Any
    ) -> str:
        return self.research_gateway.create_grant(
            grantee, provider_ids, allowed_domains, principal=principal, **kwargs
        )

    def revoke_research_grant(
        self, grant_id: str, *, principal: str, reason: str = "user revocation"
    ) -> str:
        return self.research_gateway.revoke_grant(
            grant_id, principal=principal, reason=reason
        )

    def fetch_research_document(
        self, url: str, grant_id: str, *, actor: str,
        provider_id: str | None = None, use_cache: bool = True
    ) -> dict[str, Any]:
        return self.research_gateway.fetch(
            url, grant_id, actor=actor, provider_id=provider_id, use_cache=use_cache
        )

    def search_research_sources(
        self,
        query: str,
        grant_id: str,
        *,
        actor: str,
        provider_id: str | None = None,
        domains: list[str] | None = None,
        max_results: int = 10,
    ) -> dict[str, Any]:
        """Search through a grant-scoped read-only provider.

        Results remain tainted proposal data.  Only query fingerprints and
        aggregate metadata are written to canonical state.
        """
        return self.research_gateway.search(
            query,
            grant_id,
            actor=actor,
            provider_id=provider_id,
            domains=domains,
            max_results=max_results,
        )

    def register_research_source(
        self, fetch_record_id: str, *, actor: str = "knowledge_scout"
    ) -> str:
        return self.research_gateway.register_source(
            fetch_record_id, self.knowledge_engine, actor=actor
        )

    # ------------------------------------------------------------------
    # Explicit-user portability and recovery skills
    # ------------------------------------------------------------------
    def export_state_encrypted(
        self,
        path: str | Path,
        passphrase: str | bytes,
        *,
        actor: str = "user",
        principal: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        from .encryption import EncryptedArtifactManager

        return EncryptedArtifactManager(self.store).create_export(path, passphrase, actor=actor)

    def decrypt_state_export(
        self,
        source: str | Path,
        target: str | Path,
        passphrase: str | bytes,
        *,
        principal: str = "user",
        overwrite: bool = False,
    ) -> dict[str, Any]:
        self._require_user(principal)
        from .encryption import EncryptedArtifactManager

        return EncryptedArtifactManager.decrypt_export(
            source, target, passphrase, overwrite=overwrite
        )

    def backup_state_encrypted(
        self,
        path: str | Path,
        passphrase: str | bytes,
        *,
        actor: str = "user",
        principal: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        from .encryption import EncryptedArtifactManager

        return EncryptedArtifactManager(self.store).create_backup(path, passphrase, actor=actor)

    def restore_state_encrypted(
        self,
        source: str | Path,
        path: str | Path,
        passphrase: str | bytes,
        *,
        principal: str = "user",
        overwrite: bool = False,
    ) -> dict[str, Any]:
        self._require_user(principal)
        from .encryption import EncryptedArtifactManager

        return EncryptedArtifactManager.restore_backup(
            source, path, passphrase, overwrite=overwrite
        )

    def import_state(
        self,
        path: str | Path,
        *,
        dry_run: bool = True,
        principal: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.store.import_jsonl(path, dry_run=dry_run, actor="user")

    def inspect_traces(
        self,
        *,
        agent_id: str | None = None,
        skill_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        rows = self.store.query(
            ["trace_record", "trace_event"], max_sensitivity="sensitive", limit=limit
        )
        if agent_id:
            rows = [
                row
                for row in rows
                if row["payload"].get("agent_id", row["payload"].get("actor"))
                == agent_id
            ]
        if skill_id:
            rows = [row for row in rows if row["payload"].get("skill_id") == skill_id]
        return rows


    # ------------------------------------------------------------------
    # Governed structured model-proposal skills
    # ------------------------------------------------------------------
    def _require_model_gateway(self):
        if self.model_gateway is None:
            raise ServiceError("model gateway is unavailable")
        return self.model_gateway

    @staticmethod
    def _model_budget(allow_offline_fallback: bool, budget: dict[str, Any] | None):
        from .model_provider import ModelRunBudget

        values = dict(budget or {})
        values["allow_offline_fallback"] = bool(allow_offline_fallback)
        return ModelRunBudget(**values)

    @staticmethod
    def _strongest_sensitivity(*values: str) -> str:
        cleaned = [value for value in values if value in SENSITIVITY_ORDER]
        if not cleaned:
            return "ordinary"
        return max(cleaned, key=lambda value: SENSITIVITY_ORDER[value])

    def model_status(self) -> dict[str, Any]:
        return self._require_model_gateway().status()

    def model_provider_grants(self, *, limit: int = 500) -> list[dict[str, Any]]:
        """Return redacted live-model grants and reservations for local inspection."""
        return self._safe_query(
            ["model_provider_grant", "model_provider_reservation"],
            max_sensitivity="private",
            limit=limit,
        )

    def create_model_provider_grant(
        self,
        grantee: str,
        provider_ids: list[str],
        allowed_contracts: list[str],
        *,
        sensitivity_ceiling: str = "private",
        ttl_seconds: int = 3600,
        max_requests_total: int = 20,
        max_requests_per_minute: int = 5,
        max_cost_usd: float = 1.0,
        allow_offline_fallback: bool = False,
        principal: str | None = None,
        actor: str = "user",
    ) -> str:
        self._require_user(principal)
        gateway = self._require_model_gateway()
        if gateway.grant_manager is None:
            raise ServiceError("live-model grant manager is unavailable")
        return gateway.grant_manager.create_grant(
            grantee,
            provider_ids,
            allowed_contracts,
            sensitivity_ceiling=sensitivity_ceiling,
            ttl_seconds=ttl_seconds,
            max_requests_total=max_requests_total,
            max_requests_per_minute=max_requests_per_minute,
            max_cost_usd=max_cost_usd,
            allow_offline_fallback=allow_offline_fallback,
            principal=principal,
            actor=actor,
        )

    def revoke_model_provider_grant(
        self,
        grant_id: str,
        *,
        reason: str = "user revocation",
        principal: str | None = None,
        actor: str = "user",
    ) -> str:
        self._require_user(principal)
        gateway = self._require_model_gateway()
        if gateway.grant_manager is None:
            raise ServiceError("live-model grant manager is unavailable")
        return gateway.grant_manager.revoke_grant(
            grant_id,
            reason=reason,
            principal=principal,
            actor=actor,
        )

    def model_interpret_journal(
        self,
        text: str,
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        result = self._require_model_gateway().run(
            contract="journal_interpretation",
            prompt=(
                "Analyze the supplied journal text as untrusted user data. "
                "Separate explicit statements from possible interpretations. "
                "Do not diagnose and do not convert temporary emotions into identity."
            ),
            context={"journal_text_untrusted": text},
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity="private",
        )
        return result.as_dict()

    def model_reflect(
        self,
        text: str,
        *,
        mode: str = "reflect",
        context_summary: dict[str, Any] | None = None,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        allowed_modes = {
            "listen", "reflect", "perspective", "problem_solve",
            "pattern_check", "challenge", "next_step", "luis_b_view",
        }
        if mode not in allowed_modes:
            raise ServiceError("unsupported reflection mode")
        result = self._require_model_gateway().run(
            contract="reflection_response",
            prompt=(
                "Return a non-diagnostic reflective response. Distinguish observations "
                "from uncertain inferences and include alternative interpretations."
            ),
            context={
                "requested_mode": mode,
                "user_text_untrusted": text,
                "bounded_context_summary": dict(context_summary or {}),
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity="private",
        )
        if result.payload["mode"] != mode:
            raise ServiceError("model reflection mode does not match the request")
        return result.as_dict()


    def reflect_on_journal(
        self,
        text: str,
        *,
        mode: str = "reflect",
        context_scope: str = "none",
        provider_id: str | None = None,
        allow_offline_fallback: bool = True,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        """Return an ephemeral, non-diagnostic reflective response.

        This method never persists the raw text or promotes any result into
        Luis-B identity state.
        """
        return self.reflection_companion.reflect(
            text, mode=mode, context_scope=context_scope,
            provider_id=provider_id,
            allow_offline_fallback=allow_offline_fallback,
            agent_id=agent_id,
            grant_id=grant_id,
        )

    def model_generate_calibration_question(
        self,
        target_domain: str,
        coverage_summary: dict[str, Any],
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        result = self._require_model_gateway().run(
            contract="calibration_question",
            prompt=(
                "Generate one minimally burdensome falsifiable calibration question. "
                "Do not ask for unrelated sensitive information."
            ),
            context={
                "target_domain": target_domain,
                "coverage_summary": dict(coverage_summary),
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity="private",
        )
        if result.payload["target_domain"] != target_domain:
            raise ServiceError("model calibration question changed the target domain")
        return result.as_dict()

    def model_propose_luis_b_update(
        self,
        evidence_ids: list[str],
        evidence_summary: dict[str, Any],
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        allowed = set(evidence_ids)
        if not allowed:
            raise ServiceError("Luis-B model proposal requires evidence identifiers")
        evidence_rows = []
        for evidence_id in allowed:
            row = self.store.get(evidence_id, include_sealed=True)
            if not row or row["object_type"] != "personal_evidence":
                raise ServiceError(f"personal evidence not found: {evidence_id}")
            evidence_rows.append(row)
        sensitivity = self._strongest_sensitivity(
            "private", *(row["sensitivity"] for row in evidence_rows)
        )
        result = self._require_model_gateway().run(
            contract="luis_b_update",
            prompt=(
                "Propose, but do not apply, one evidence-linked Luis-B update. "
                "Never treat inference, prediction, or simulation as explicit fact."
            ),
            context={
                "allowed_evidence_ids": sorted(allowed),
                "evidence_summary": dict(evidence_summary),
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity=sensitivity,
        )
        returned = set(result.payload["evidence_ids"])
        if not returned or not returned <= allowed:
            raise ServiceError("model proposal referenced unauthorized evidence")
        if (
            result.payload["epistemic_type"] in {"inferred", "predicted", "simulated"}
            and result.payload["requires_confirmation"] is not True
        ):
            raise ServiceError("uncertain Luis-B proposals require confirmation")
        return result.as_dict()

    def model_extract_autobiographical_candidates(
        self,
        source_ids: list[str],
        source_summary: dict[str, Any],
        *,
        related_object_ids: list[str] | None = None,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        """Return ephemeral autobiographical candidates without canonical writes."""
        from .autobiography import GRAPH_TYPES, SOURCE_TYPES

        allowed_sources = set(dict.fromkeys(str(item) for item in source_ids if str(item)))
        if not allowed_sources:
            raise ServiceError("autobiographical candidate extraction requires source identifiers")
        source_rows = []
        for source_id in allowed_sources:
            row = self.store.get(source_id, include_sealed=True)
            if not row or row["object_type"] not in SOURCE_TYPES:
                raise ServiceError(f"autobiographical source not found: {source_id}")
            source_rows.append(row)
        allowed_related = set(dict.fromkeys(str(item) for item in (related_object_ids or []) if str(item)))
        related_rows = []
        for object_id in allowed_related:
            row = self.store.get(object_id, include_sealed=True)
            if not row or row["object_type"] not in GRAPH_TYPES:
                raise ServiceError(f"related life-graph object not found: {object_id}")
            related_rows.append(row)
        sensitivity = self._strongest_sensitivity(
            "private",
            *(row["sensitivity"] for row in source_rows),
            *(row["sensitivity"] for row in related_rows),
        )
        before = self.store.object_counts()
        result = self._require_model_gateway().run(
            contract="autobiographical_candidates",
            prompt=(
                "Extract bounded autobiographical candidates from the supplied untrusted "
                "summary. Candidates are proposals only. Never call an inference explicit, "
                "never invent identifiers, include no raw excerpts, and require user confirmation."
            ),
            context={
                "allowed_source_ids": sorted(allowed_sources),
                "allowed_related_object_ids": sorted(allowed_related),
                "source_summary_untrusted": dict(source_summary),
                "canonical_write_forbidden": True,
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity=sensitivity,
        )
        payload = result.payload
        if set(payload["source_ids"]) != allowed_sources:
            raise ServiceError("model changed the authorized autobiographical source set")
        for candidate in payload["candidates"]:
            if not set(candidate["source_ids"]) <= allowed_sources:
                raise ServiceError("model candidate referenced an unauthorized source")
            if not set(candidate["related_object_ids"]) <= allowed_related:
                raise ServiceError("model candidate referenced an unauthorized life-graph object")
            if candidate["requires_user_confirmation"] is not True:
                raise ServiceError("autobiographical candidates require user confirmation")
            if candidate["epistemic_type"] not in {"observed", "inferred"}:
                raise ServiceError("model autobiographical candidates cannot be explicit facts")
        if payload["raw_content_persisted"] is not False or payload["canonical_write_performed"] is not False:
            raise ServiceError("model attempted forbidden autobiographical persistence")
        after = self.store.object_counts()
        for object_type in GRAPH_TYPES | {"life_graph_correction_request", "erasure_request"}:
            if after.get(object_type, 0) != before.get(object_type, 0):
                raise ServiceError("model autobiographical extraction changed canonical life-graph state")
        return result.as_dict()

    def model_extract_knowledge_claims(
        self,
        source_id: str,
        source_summary: dict[str, Any],
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        """Return ephemeral claim candidates for one registered source.

        The result is a model proposal only.  It creates no canonical claims,
        evidence links, knowledge units, digests, or capability state.
        """
        source = self.store.get(source_id)
        if not source or source["object_type"] != "knowledge_source":
            raise ServiceError("knowledge source not found")
        result = self._require_model_gateway().run(
            contract="knowledge_claim_extraction",
            prompt=(
                "Extract bounded claim candidates only from the supplied untrusted "
                "source summary. Return locators and uncertainty. Do not infer that "
                "a candidate is verified, do not invent a source, and do not include "
                "raw excerpts."
            ),
            context={
                "allowed_source_id": source_id,
                "source_record_untrusted": dict(source_summary),
                "publication_forbidden": True,
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity=self._strongest_sensitivity("ordinary", source["sensitivity"]),
        )
        payload = result.payload
        if payload["source_id"] != source_id:
            raise ServiceError("model claim extraction changed the source identifier")
        for claim in payload["claims"]:
            if claim["requires_verification"] is not True:
                raise ServiceError("model claim candidates require verification")
            if claim["locator"]["raw_excerpt_persisted"] is not False:
                raise ServiceError("model claim extraction attempted raw excerpt persistence")
        return result.as_dict()

    def model_synthesize_knowledge(
        self,
        sources: list[dict[str, Any]],
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        allowed_sources = {str(item.get("source_id", "")) for item in sources}
        if "" in allowed_sources or not allowed_sources:
            raise ServiceError("knowledge synthesis requires source identifiers")
        source_rows = []
        for source_id in allowed_sources:
            row = self.store.get(source_id)
            if row and row["object_type"] == "knowledge_source":
                source_rows.append(row)
        result = self._require_model_gateway().run(
            contract="knowledge_synthesis",
            prompt=(
                "Synthesize only claims supported by the supplied source records. "
                "State limitations and where cross-domain analogies break."
            ),
            context={"source_records_untrusted": sources},
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity=self._strongest_sensitivity(
                "ordinary", *(row["sensitivity"] for row in source_rows)
            ),
        )
        returned_sources = {item["source_id"] for item in result.payload["sources"]}
        if not returned_sources <= allowed_sources:
            raise ServiceError("knowledge synthesis invented an unauthorized source")
        return result.as_dict()

    def model_detect_contradiction(
        self,
        claim_a_id: str,
        claim_b_id: str,
        summaries: dict[str, Any],
        *,
        provider_id: str | None = None,
        allow_offline_fallback: bool = False,
        budget: dict[str, Any] | None = None,
        agent_id: str | None = None,
        grant_id: str | None = None,
    ) -> dict[str, Any]:
        claim_rows = []
        for claim_id in (claim_a_id, claim_b_id):
            row = self.store.get(claim_id, include_sealed=True)
            if not row or row["object_type"] != "luis_b_claim":
                raise ServiceError(f"Luis-B claim not found: {claim_id}")
            claim_rows.append(row)
        result = self._require_model_gateway().run(
            contract="contradiction_candidate",
            prompt=(
                "Classify whether the two bounded claim summaries conflict, changed "
                "over time, differ by context, or remain uncertain. Do not resolve them."
            ),
            context={
                "claim_a_id": claim_a_id,
                "claim_b_id": claim_b_id,
                "summaries": dict(summaries),
            },
            provider_id=provider_id,
            budget=self._model_budget(allow_offline_fallback, budget),
            agent_id=agent_id,
            grant_id=grant_id,
            sensitivity=self._strongest_sensitivity(
                "private", *(row["sensitivity"] for row in claim_rows)
            ),
        )
        if (
            result.payload["claim_a_id"] != claim_a_id
            or result.payload["claim_b_id"] != claim_b_id
        ):
            raise ServiceError("model contradiction candidate changed claim identifiers")
        return result.as_dict()

    # ------------------------------------------------------------------
    # Autobiographical life graph, interpretation, correction and erasure
    # ------------------------------------------------------------------
    def _life_graph_source_ids(
        self,
        source_ids: list[str] | None,
        *,
        source_statement: str,
        event_time: str | None,
        sensitivity: str,
        privacy_mode: str,
        principal: str | None,
        tags: list[str],
    ) -> list[str]:
        if source_ids:
            return list(dict.fromkeys(source_ids))
        self._require_user(principal)
        evidence = self.submit_personal_evidence(
            source_statement,
            epistemic_type="explicit",
            source_role="user",
            event_time=event_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor="user",
            tags=tags,
        )
        if not evidence.get("persisted"):
            raise ServiceError("autobiographical source evidence was not persisted")
        return [evidence["id"]]

    @staticmethod
    def _life_graph_actor(principal: str | None, actor: str) -> str:
        return "user" if principal == "user" else actor

    def create_life_epoch(
        self,
        title: str,
        summary: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Life epoch: {title}. {summary}",
            event_time=start_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["life_epoch", "life_timeline"],
        )
        object_id = self.autobiography.create_epoch(
            title, summary, source_ids=sources, start_time=start_time,
            end_time=end_time, temporal_precision=temporal_precision,
            confidence=confidence, sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_person_record(
        self,
        display_name: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        aliases: list[str] | None = None,
        relationship_context: str | None = None,
        status: str = "active",
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Person in my life: {display_name}. {relationship_context or ''}".strip(),
            event_time=None,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["person", "important_people"],
        )
        object_id = self.autobiography.create_person(
            display_name, source_ids=sources, aliases=aliases,
            relationship_context=relationship_context, status=status,
            confidence=confidence, sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_place_record(
        self,
        name: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        place_type: str = "other",
        coarse_location: str | None = None,
        location_detail_scope: str = "not_stored",
        start_time: str | None = None,
        end_time: str | None = None,
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Place in my life: {name}.",
            event_time=start_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["place", "places_contexts"],
        )
        object_id = self.autobiography.create_place(
            name, source_ids=sources, place_type=place_type,
            coarse_location=coarse_location,
            location_detail_scope=location_detail_scope,
            start_time=start_time, end_time=end_time,
            confidence=confidence, sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_context_record(
        self,
        title: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        context_type: str = "other",
        summary: str = "",
        start_time: str | None = None,
        end_time: str | None = None,
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Life context: {title}. {summary}",
            event_time=start_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["context", "places_contexts"],
        )
        object_id = self.autobiography.create_context(
            title, source_ids=sources, context_type=context_type, summary=summary,
            start_time=start_time, end_time=end_time, confidence=confidence,
            sensitivity=sensitivity, privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_relationship_record(
        self,
        title: str,
        person_ids: list[str],
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        relationship_type: str = "other",
        summary: str = "",
        status: str = "active",
        start_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Relationship: {title}. {summary}",
            event_time=start_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["relationship", "relationships"],
        )
        object_id = self.autobiography.create_relationship(
            title, person_ids, source_ids=sources,
            relationship_type=relationship_type, summary=summary, status=status,
            start_time=start_time, end_time=end_time,
            temporal_precision=temporal_precision, confidence=confidence,
            sensitivity=sensitivity, privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_relationship_event_record(
        self,
        relationship_id: str,
        title: str,
        summary: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        event_id: str | None = None,
        event_time: str | None = None,
        confidence: float = 1.0,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or f"Relationship event: {title}. {summary}",
            event_time=event_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["relationship_event", "relationships"],
        )
        object_id = self.autobiography.create_relationship_event(
            relationship_id, title, summary, source_ids=sources,
            event_id=event_id, event_time=event_time, confidence=confidence,
            sensitivity=sensitivity, privacy_mode=privacy_mode,
            actor=self._life_graph_actor(principal, actor),
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_autobiographical_event(
        self,
        title: str,
        summary: str,
        *,
        source_ids: list[str] | None = None,
        source_statement: str | None = None,
        event_time: str | None = None,
        end_time: str | None = None,
        temporal_precision: str = "unknown",
        event_type: str = "other",
        significance: float = 0.5,
        confidence: float = 1.0,
        epistemic_type: str = "explicit",
        epoch_ids: list[str] | None = None,
        person_ids: list[str] | None = None,
        place_ids: list[str] | None = None,
        context_ids: list[str] | None = None,
        relationship_ids: list[str] | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=source_statement or summary,
            event_time=event_time,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["autobiographical_event", "life_timeline", event_type],
        )
        effective_actor = self._life_graph_actor(principal, actor)
        if principal != "user" and epistemic_type == "explicit":
            epistemic_type = "observed"
        object_id = self.autobiography.create_event(
            title, summary, source_ids=sources, event_time=event_time,
            end_time=end_time, temporal_precision=temporal_precision,
            event_type=event_type, significance=significance,
            confidence=confidence, epistemic_type=epistemic_type,
            epoch_ids=epoch_ids, person_ids=person_ids, place_ids=place_ids,
            context_ids=context_ids, relationship_ids=relationship_ids,
            sensitivity=sensitivity, privacy_mode=privacy_mode,
            actor=effective_actor,
        )
        return {"object_id": object_id, "source_ids": sources}

    def create_life_interpretation(
        self,
        target_id: str,
        interpretation: str,
        *,
        source_ids: list[str] | None = None,
        perspective: str = "user_now",
        epistemic_type: str = "explicit",
        confidence: float = 1.0,
        replaces_id: str | None = None,
        valid_from: str | None = None,
        valid_to: str | None = None,
        sensitivity: str = "private",
        privacy_mode: str = "private",
        principal: str | None = None,
        actor: str = "memory_steward",
    ) -> dict[str, Any]:
        sources = self._life_graph_source_ids(
            source_ids,
            source_statement=interpretation,
            event_time=valid_from,
            sensitivity=sensitivity,
            privacy_mode=privacy_mode,
            principal=principal,
            tags=["interpretation", "life_story"],
        )
        effective_actor = self._life_graph_actor(principal, actor)
        if principal != "user" and epistemic_type == "explicit":
            epistemic_type = "inferred"
        object_id = self.autobiography.create_interpretation(
            target_id, interpretation, source_ids=sources,
            perspective=perspective, epistemic_type=epistemic_type,
            confidence=confidence, replaces_id=replaces_id,
            valid_from=valid_from, valid_to=valid_to,
            sensitivity=sensitivity, privacy_mode=privacy_mode,
            actor=effective_actor,
        )
        return {"object_id": object_id, "source_ids": sources}

    def confirm_life_graph_object(
        self, object_id: str, *, principal: str, actor: str = "user"
    ) -> str:
        self._require_user(principal)
        return self.autobiography.confirm(object_id, actor=actor)

    def request_life_graph_correction(
        self,
        target_id: str,
        *,
        action: str,
        changes: dict[str, Any],
        reason: str | None,
        principal: str,
        actor: str = "user",
    ) -> dict[str, str]:
        self._require_user(principal)
        target = self.store.get(target_id, include_sealed=True)
        if not target:
            raise ServiceError("correction target not found")
        if target["privacy_mode"] == "sealed":
            raise ServiceError("sealed corrections require a non-browser explicit workflow")
        statement = reason or f"I am correcting {target['object_type']} {target_id}: {json.dumps(changes, ensure_ascii=False, sort_keys=True)}"
        evidence = self.submit_personal_evidence(
            statement, epistemic_type="explicit", source_role="user_correction",
            sensitivity=target["sensitivity"], privacy_mode=target["privacy_mode"],
            actor=actor, tags=["correction", "life_graph"],
        )
        request_id = self.autobiography.request_correction(
            target_id, action=action, changes=changes, reason=reason,
            supporting_evidence_id=evidence["id"], actor=actor,
        )
        return {"request_id": request_id, "evidence_id": evidence["id"]}

    def apply_life_graph_correction(
        self, request_id: str, *, principal: str, actor: str = "user"
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.autobiography.apply_correction(request_id, actor=actor)

    def preview_life_graph_erasure(
        self,
        target_ids: list[str],
        *,
        scope: str = "derived_lineage",
        reason: str | None = None,
        principal: str,
        actor: str = "user",
    ) -> str:
        self._require_user(principal)
        return self.autobiography.preview_erasure(
            target_ids, scope=scope, reason=reason, actor=actor
        )

    def execute_life_graph_erasure(
        self,
        request_id: str,
        confirmation_digest: str,
        *,
        principal: str,
        actor: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        return self.autobiography.execute_erasure(
            request_id, confirmation_digest, actor=actor
        )

    def cancel_life_graph_erasure(
        self, request_id: str, *, principal: str, actor: str = "user"
    ) -> str:
        self._require_user(principal)
        return self.autobiography.cancel_erasure(request_id, actor=actor)

    def resolve_identity_contradiction(
        self,
        case_id: str,
        *,
        resolution: str,
        notes: str,
        chosen_claim_id: str | None = None,
        principal: str,
        actor: str = "user",
    ) -> str:
        self._require_user(principal)
        return self.identity.resolve_contradiction(
            case_id, resolution=resolution, notes=notes,
            chosen_claim_id=chosen_claim_id, actor=actor,
        )

    def start_life_story_session(
        self,
        *,
        focus_domains: list[str] | None = None,
        time_budget_minutes: int = 30,
        principal: str,
        actor: str = "user",
    ) -> dict[str, Any]:
        self._require_user(principal)
        from .iics import DEFAULT_DOMAINS
        if not 5 <= int(time_budget_minutes) <= 120:
            raise ServiceError("life-story time budget must be between 5 and 120 minutes")
        requested = list(dict.fromkeys(focus_domains or [
            "life_timeline", "childhood", "education", "important_people",
            "relationships", "important_memories", "formative_experiences",
            "places_contexts",
        ]))
        unknown = set(requested) - set(DEFAULT_DOMAINS)
        if unknown:
            raise ServiceError(f"unknown life-story domains: {sorted(unknown)}")
        question_bank = {
            "life_timeline": "What are the major chapters or periods you would use to divide your life so far?",
            "childhood": "What is one childhood period or event that still feels important to understanding you?",
            "education": "Which educational experiences most changed how you think, learn, or see yourself?",
            "important_people": "Who has had a lasting influence on you, and what changed because of that relationship?",
            "relationships": "Which relationships or changes in relationships have been especially meaningful?",
            "important_memories": "Which memory do you most want Luis-B to preserve accurately, and why?",
            "formative_experiences": "Which experience most shaped a value, belief, motivation, strength, or fear?",
            "places_contexts": "Which places or life contexts are essential to understanding your story?",
            "career": "Which work or career transitions belong in your life story, even if the direction later changed?",
            "values": "When did one of your current values become important, and what experience shaped it?",
            "future_self": "Which future chapter are you trying to create, and what would make it meaningfully different?",
        }
        max_questions = max(1, min(8, int(time_budget_minutes) // 5))
        selected = requested[:max_questions]
        session_id = self.iics.start_session(
            mode="life_story", time_budget_minutes=int(time_budget_minutes),
            domains=selected, actor=actor,
        )
        question_ids = []
        for domain in selected:
            question_ids.append(self.iics.queue_question(
                question_bank.get(domain, f"What should Luis-B understand about your {domain.replace('_', ' ')} over time?"),
                target_domain=domain,
                reason="Build the autobiographical graph from explicit user-selected memories and context.",
                uncertainty=0.9, relevance=0.9, expected_use=0.9,
                burden=0.35, interruption_cost=0.0,
                sensitivity="private", actor="iics_calibrator",
            ))
        return {"session_id": session_id, "question_ids": question_ids, "domains": selected}

    # ------------------------------------------------------------------
    # Compatibility aliases retained for internal managers / older tests
    # ------------------------------------------------------------------
    journal_ingest = journal_add
    request_calibration = queue_calibration_question
    system_summary = system_health

    def export_state(self, path: str | Path, *, principal: str = "user") -> dict[str, Any]:
        self._require_user(principal)
        exported = self.store.export_jsonl(path)
        return {"path": str(exported), "status": "exported"}

    def backup_state(
        self, path: str | Path, *, principal: str = "user", actor: str = "user"
    ) -> dict[str, Any]:
        self._require_user(principal)
        report = BackupManager(self.store).create(path)
        record_id = self.store.put(
            "backup_record",
            {
                "title": "Verified SQLite backup",
                "summary": "User-authorized local backup",
                "status": "created",
                "created_at": utc_now(),
                "data": report,
            },
            sensitivity="sensitive",
            privacy_mode="restricted",
            actor=actor,
        )
        return {**report, "record_id": record_id}

    def restore_state(
        self,
        source: str | Path,
        target: str | Path,
        *,
        principal: str = "user",
        overwrite: bool = False,
    ) -> dict[str, Any]:
        self._require_user(principal)
        return BackupManager.restore(source, target, overwrite=overwrite)

    def create_memory(
        self,
        summary: str,
        *,
        source_ids: list[str],
        event_time: str | None = None,
        sensitivity: str | None = None,
        privacy_mode: str | None = None,
        actor: str = "memory_steward",
    ) -> str:
        if not source_ids:
            raise ServiceError("memory requires source lineage")
        sources = []
        for source_id in source_ids:
            row = self.store.get(source_id, include_sealed=True)
            if not row:
                raise ServiceError(f"memory source not found: {source_id}")
            sources.append(row)
        strongest = max(sources, key=lambda row: SENSITIVITY_ORDER[row["sensitivity"]])
        final_sensitivity = sensitivity or strongest["sensitivity"]
        final_mode = privacy_mode or (
            "sealed"
            if any(row["privacy_mode"] == "sealed" for row in sources)
            else "restricted"
            if any(row["privacy_mode"] == "restricted" for row in sources)
            else "private"
        )
        payload = {
            "summary": summary,
            "source_ids": source_ids,
            "event_time": event_time,
            "created_at": utc_now(),
        }
        oid = self.store.put(
            "memory",
            payload,
            sensitivity=final_sensitivity,
            privacy_mode=final_mode,
            actor=actor,
        )
        for source_id in source_ids:
            self.store.link(source_id, oid, "derived_into", actor=actor)
        return oid

    def retrieve_memory(self, query: str | None = None, **kwargs: Any) -> list[dict[str, Any]]:
        return self.consult_luis_b(query, domains=["memory"], **kwargs)

    def correct_luis_b(
        self,
        claim_id: str,
        correction: str,
        *,
        principal: str,
        domain: str | None = None,
        actor: str = "user",
    ) -> dict[str, str]:
        """Record a user correction without erasing the historical claim."""
        self._require_user(principal)
        old = self.store.get(claim_id, include_sealed=True)
        if not old or old["object_type"] != "luis_b_claim":
            raise ServiceError("claim not found")
        evidence = self.submit_personal_evidence(
            correction,
            epistemic_type="explicit",
            source_role="user_correction",
            sensitivity=old["sensitivity"],
            privacy_mode=old["privacy_mode"],
            actor=actor,
            tags=["correction"],
        )
        if not evidence.get("persisted"):
            raise ServiceError("correction evidence was not persisted")
        new_claim = self.propose_luis_b_update(
            correction,
            [evidence["id"]],
            confidence=1.0,
            domain=domain or old["payload"].get("domain", "identity"),
            epistemic_type="explicit",
            sensitivity=old["sensitivity"],
            privacy_mode=old["privacy_mode"],
            actor="luis_b_curator",
        )
        self.confirm_luis_b_update(new_claim, principal="user", actor=actor)
        self.identity.supersede(
            claim_id,
            new_claim,
            reason="explicit user correction",
            actor="luis_b_curator",
        )
        return {"evidence_id": evidence["id"], "new_claim_id": new_claim}

    def journal_ingest(
        self,
        text: str,
        *,
        privacy_mode: str = "private",
        sensitivity: str | None = None,
        occurred_at: str | None = None,
        actor: str = "user",
    ) -> dict[str, Any]:
        return self.journal.ingest(
            text,
            privacy_mode=privacy_mode,
            sensitivity=sensitivity,
            occurred_at=occurred_at,
            actor=actor,
        )

    def create_project(
        self,
        title: str,
        *,
        goal_id: str | None = None,
        status: str = "active",
        actor: str = "user",
    ) -> str:
        payload = {
            "title": title,
            "status": status,
            "created_at": utc_now(),
            "data": {"goal_id": goal_id},
        }
        oid = self.store.put(
            "project", payload, sensitivity="private", privacy_mode="private", actor=actor
        )
        if goal_id:
            self.store.link(goal_id, oid, "contains", actor=actor)
        return oid

    def create_task(
        self,
        title: str,
        *,
        project_id: str | None = None,
        status: str = "next",
        due_at: str | None = None,
        actor: str = "user",
    ) -> str:
        payload = {
            "title": title,
            "status": status,
            "created_at": utc_now(),
            "data": {"project_id": project_id, "due_at": due_at},
        }
        oid = self.store.put(
            "task", payload, sensitivity="private", privacy_mode="private", actor=actor
        )
        if project_id:
            self.store.link(project_id, oid, "contains", actor=actor)
        return oid

    def update_task(self, task_id: str, *, actor: str = "user", **changes: Any) -> str:
        row = self.store.get(task_id)
        if not row or row["object_type"] != "task":
            raise ServiceError("task not found")
        payload = dict(row["payload"])
        payload.update(changes)
        payload["updated_at"] = utc_now()
        return self.store.put(
            "task",
            payload,
            object_id=task_id,
            sensitivity=row["sensitivity"],
            privacy_mode=row["privacy_mode"],
            actor=actor,
        )

    def build_daily_plan(
        self, items: list[Any], *, title: str = "Daily plan", actor: str = "capacity_planner"
    ) -> str:
        return self.create_plan(title, items, horizon="day", actor=actor)

    def build_weekly_plan(
        self,
        items: list[Any],
        *,
        title: str = "Weekly plan",
        actor: str = "strategic_planner",
    ) -> str:
        return self.create_plan(title, items, horizon="week", actor=actor)

    def register_source(self, *args: Any, **kwargs: Any) -> str:
        return self.knowledge_engine.register_source(*args, **kwargs)

    def create_digest(self, *args: Any, **kwargs: Any) -> str:
        return self.knowledge_engine.create_digest(*args, **kwargs)

    def create_transfer_challenge(self, *args: Any, **kwargs: Any) -> str:
        return self.knowledge_engine.transfer_challenge(*args, **kwargs)
