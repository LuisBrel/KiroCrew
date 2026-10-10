"""Governed agent-to-skill execution boundary.

Only registry entries marked ``implemented`` and carrying a concrete handler may
reach the deterministic service layer.  Registered-but-unavailable skills remain
visible to planners but fail closed at execution time.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .store import utc_now


class DispatchError(PermissionError):
    pass


@dataclass
class DispatchResult:
    result: Any
    trace_id: str
    agent_id: str
    skill_id: str


class SkillDispatcher:
    def __init__(self, services, root: str | Path, adapters=None) -> None:
        self.services = services
        self.root = Path(root).resolve()
        self.adapters = adapters or {}
        self.agents = {
            item["id"]: item
            for item in json.loads(
                (self.root / "config/agents.json").read_text(encoding="utf-8")
            )["agents"]
        }
        self.skills = {
            item["id"]: item
            for item in json.loads(
                (self.root / "config/skills.json").read_text(encoding="utf-8")
            )["skills"]
        }
        self.grants = json.loads(
            (self.root / "config/agent_grants.json").read_text(encoding="utf-8")
        )["grants"]
        release_scope = json.loads(
            (self.root / "config/release_scope.json").read_text(encoding="utf-8")
        )
        self.retired_contracts = {
            item["id"]: item
            for item in release_scope.get("retired_engine_contracts", [])
        }
        boundary_config = json.loads(
            (self.root / "config/agent_execution_boundaries.json").read_text(encoding="utf-8")
        )
        self.execution_boundaries = boundary_config.get("agent_bindings", {})
        self.execution_profiles = boundary_config.get("profiles", {})
        self.local = self._local_map()

    def execution_boundary(self, agent_id: str) -> dict[str, Any]:
        """Return the immutable tool boundary that a harness must enforce."""
        binding = self.execution_boundaries.get(agent_id)
        if not binding:
            return {
                "profile": "default_runtime",
                "allowed_capabilities": [],
                "shell_access": False,
                "filesystem_access": False,
                "browser_access": False,
                "arbitrary_tool_access": False,
                "connector_execution": False,
            }
        profile = dict(self.execution_profiles.get(binding.get("profile"), {}))
        profile["profile"] = binding.get("profile")
        profile["allowed_operations"] = list(binding.get("allowed_operations", []))
        return profile

    def authorize_external_capability(self, agent_id: str, capability: str) -> None:
        """Fail closed for shell, filesystem, browser, connector, or arbitrary tools."""
        boundary = self.execution_boundary(agent_id)
        if capability not in set(boundary.get("allowed_capabilities", [])):
            raise DispatchError(
                f"capability is outside the agent execution boundary: {agent_id} -> {capability}"
            )

    def _authorize_bounded_skill(self, agent_id: str, skill_id: str) -> None:
        """Enforce the paper-agent data-plane boundary before local handlers run.

        A hostile abstract must not be able to turn a research role into a
        knowledge, export, scheduling, or publication writer by asking the
        model to call another registered skill.  The mapping is intentionally
        allowlist-only: an unmapped skill is denied for the tainted profile.
        """
        boundary = self.execution_boundary(agent_id)
        if boundary.get("profile") != "tainted_research_reader":
            return
        operation = boundary.get("operation_by_skill", {}).get(skill_id)
        allowed = set(boundary.get("allowed_operations", []))
        if operation is None or operation not in allowed:
            raise DispatchError(
                "skill is outside the tainted research data plane: "
                f"{agent_id} -> {skill_id}"
            )

    def _local_map(self) -> dict[str, Callable[..., Any]]:
        handlers: dict[str, Callable[..., Any]] = {}
        for skill_id, record in self.skills.items():
            if record.get("status") != "implemented":
                continue
            handler_name = record.get("handler")
            if not handler_name:
                raise DispatchError(f"implemented skill lacks a handler: {skill_id}")
            handler = getattr(self.services, handler_name, None)
            if not callable(handler):
                raise DispatchError(
                    f"implemented skill handler is unavailable: {skill_id} -> {handler_name}"
                )
            handlers[skill_id] = handler
        return handlers

    def _trace(
        self,
        agent_id: str,
        skill_id: str,
        status: str,
        result_type: str,
        argument_keys: list[str],
    ) -> str:
        payload = {
            "agent_id": agent_id,
            "skill_id": skill_id,
            "argument_keys": sorted(set(argument_keys)),
            "status": status,
            "result_type": result_type,
            "at": utc_now(),
        }
        try:
            return self.services.store.put(
                "trace_record",
                payload,
                sensitivity="ordinary",
                privacy_mode="normal",
                actor="dispatcher",
            )
        except Exception:
            # A trace failure must not widen permissions or leak raw arguments.
            return "trace-unavailable"

    @staticmethod
    def _level(value: str) -> int:
        try:
            return int(value[1:])
        except Exception as exc:
            raise DispatchError(f"invalid action level: {value}") from exc

    def dispatch(self, caller_agent_id: str, skill_id: str, **kwargs: Any) -> DispatchResult:
        agent = self.agents.get(caller_agent_id)
        if not agent:
            raise DispatchError("unknown agent")
        if agent.get("status") != "active":
            raise DispatchError("agent is not active")
        skill = self.skills.get(skill_id)
        if not skill:
            retired = self.retired_contracts.get(skill_id)
            if retired:
                raise DispatchError(
                    "retired engine learning contract: "
                    f"{skill_id}; use {retired['replacement_path']}"
                )
            raise DispatchError("unknown skill")
        grant = self.grants.get(caller_agent_id)
        if not grant or grant.get("status") != "active":
            raise DispatchError("agent has no active execution grant")
        if skill_id not in set(grant.get("skills", [])):
            raise DispatchError("skill not granted to agent")
        if skill.get("status") != "implemented":
            raise DispatchError("skill is registered but unavailable")
        if self._level(skill.get("action_level", "A6")) > self._level(
            grant.get("action_ceiling", "A0")
        ):
            raise DispatchError("agent action ceiling exceeded")
        if skill.get("explicit_user_required") and kwargs.get("principal") != "user":
            raise DispatchError("explicit user authorization required")

        self._authorize_bounded_skill(caller_agent_id, skill_id)

        if skill_id == "propose_luis_b_update" and caller_agent_id not in {
            "luis_b_curator",
            "life_orchestrator",
        }:
            raise DispatchError("agent may submit evidence but not mutate Luis-B claims")
        if skill_id == "submit_personal_evidence" and caller_agent_id in {
            "deep_researcher",
            "knowledge_scout",
            "source_verifier",
        }:
            raise DispatchError("untrusted research agent cannot write personal evidence")

        if skill_id == "review_scholarly_status" and caller_agent_id != "source_verifier":
            raise DispatchError("only Source Verifier may apply scholarly status observations")
        if skill_id in {"discover_scholarly_updates", "refresh_scholarly_watchlist"} and caller_agent_id != "source_verifier":
            raise DispatchError("only Source Verifier may run scholarly discovery or watchlist refresh")
        if skill_id in {"confirm_luis_b_update", "correct_luis_b"} and caller_agent_id not in {
            "luis_b_curator", "life_orchestrator"
        }:
            raise DispatchError("only Luis-B Curator or Life Orchestrator may apply identity confirmation or correction")
        if skill_id == "create_memory" and caller_agent_id not in {
            "memory_steward", "luis_b_curator", "life_orchestrator"
        }:
            raise DispatchError("only governed memory roles may create autobiographical memory")
        if skill_id in {"create_calendar_grant", "revoke_calendar_grant", "calendar_grants"} and caller_agent_id != "permission_controller":
            raise DispatchError("only Permission Controller may administer calendar grants")
        if skill_id in {"create_personal_connector_grant", "revoke_personal_connector_grant", "personal_connector_grants"} and caller_agent_id != "permission_controller":
            raise DispatchError("only Permission Controller may administer personal-service grants")

        handler = self.local.get(skill_id)
        if handler is None:
            # Provider adapters are deliberately disabled unless a future catalog
            # marks the skill implemented and binds a reviewed adapter handler.
            raise DispatchError("implemented skill has no governed local handler")
        call_kwargs = dict(kwargs)
        actor_bound_skills = {
            "research_fetch", "research_register_source", "search_sources",
            "register_source", "verify_sources", "extract_supported_claims",
            "verify_claim_support", "detect_source_conflict",
            "create_knowledge_unit", "create_digest",
            "create_transfer_challenge", "record_transfer",
            "schedule_capability_review", "refresh_stale_knowledge",
            "assess_capability", "create_knowledge_curriculum",
            "refresh_knowledge_curriculum", "refresh_scholarly_status",
            "review_scholarly_status", "discover_scholarly_updates",
            "refresh_scholarly_watchlist",
            "create_life_epoch", "create_person_record",
            "create_place_record", "create_context_record",
            "create_relationship_record", "create_relationship_event_record",
            "create_autobiographical_event",
            "create_life_interpretation", "run_life_story_session",
            "create_memory", "create_project", "create_task", "update_task",
            "build_daily_plan", "build_weekly_plan", "record_outcome",
            "calendar_list_calendars", "calendar_list_events", "calendar_agenda",
            "email_list_metadata", "email_get_metadata",
            "contacts_list", "contacts_get",
        }
        model_actor_bound_skills = {
            "model_detect_contradiction",
            "model_extract_autobiographical_candidates",
            "model_extract_knowledge_claims",
            "model_generate_calibration_question",
            "model_interpret_journal",
            "model_propose_luis_b_update",
            "model_reflect",
            "model_synthesize_knowledge",
            "reflect_on_journal",
        }
        if skill_id in actor_bound_skills:
            # The caller may not impersonate another research/KCE principal.
            call_kwargs["actor"] = caller_agent_id
        if skill_id in model_actor_bound_skills:
            # A caller may choose a grant identifier, but may never impersonate
            # the grantee bound into that authorization.
            call_kwargs["agent_id"] = caller_agent_id
        if skill_id in {"consult_luis_b", "retrieve_memory"}:
            # Agent-facing retrieval never inherits explicit-user sealed access.
            call_kwargs["agent_id"] = caller_agent_id
            call_kwargs["principal"] = "agent"
        if skill_id in {"create_calendar_grant", "revoke_calendar_grant",
                        "create_personal_connector_grant", "revoke_personal_connector_grant"}:
            call_kwargs["actor"] = "user"
        try:
            result = handler(**call_kwargs)
        except Exception as exc:
            self._trace(
                caller_agent_id,
                skill_id,
                "error",
                type(exc).__name__,
                list(kwargs),
            )
            raise
        trace_id = self._trace(
            caller_agent_id,
            skill_id,
            "success",
            type(result).__name__,
            list(kwargs),
        )
        return DispatchResult(result, trace_id, caller_agent_id, skill_id)
