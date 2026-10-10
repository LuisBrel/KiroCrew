"""Ephemeral reflective-companion boundary for Luis-B.

Raw reflection input is not canonical state.  The component performs a
conservative, non-diagnostic safety screen before any model call, exposes only
bounded non-sealed Luis-B context when the user explicitly requests it, and
never turns a response into identity evidence or an external action.
"""
from __future__ import annotations

import re
from typing import Any

from .model_provider import CircuitOpenError, ProviderUnavailable, RetryableModelError
from .wellbeing import WellbeingPolicy


class ReflectionError(RuntimeError):
    pass


MODES = {
    "listen", "reflect", "perspective", "problem_solve", "pattern_check",
    "challenge", "next_step", "luis_b_view",
}


class ReflectionCompanion:
    def __init__(self, services: Any) -> None:
        self.services = services
        self.policy = WellbeingPolicy()

    @staticmethod
    def _clean_text(text: str) -> str:
        value = str(text).strip()
        if not value or len(value) > 50_000:
            raise ReflectionError("reflection text is empty or too long")
        if any(ord(ch) == 0 for ch in value):
            raise ReflectionError("reflection text contains forbidden NUL characters")
        return value

    def _bounded_context(self, mode: str, scope: str) -> dict[str, Any]:
        if scope == "none":
            return {"scope": "none"}
        if scope != "bounded_luis_b":
            raise ReflectionError("unknown reflection context scope")
        if mode not in {"pattern_check", "challenge", "luis_b_view"}:
            return {"scope": "bounded_luis_b", "claims": [], "goals": []}
        claims=[]
        for row in self.services.luis_b_claims(limit=12):
            p=row["payload"]
            claims.append({
                "claim": str(p.get("claim", ""))[:1000],
                "domain": str(p.get("domain", ""))[:100],
                "confidence": float(p.get("confidence", 0.0)),
                "epistemic_type": str(p.get("epistemic_type", "inferred")),
                "status": str(p.get("status", "")),
            })
        goals=[]
        for row in self.services.goals(limit=8):
            p=row["payload"]
            goals.append({
                "title": str(p.get("title", ""))[:500],
                "why": (str(p.get("why"))[:1000] if p.get("why") is not None else None),
                "status": str(p.get("status", "")),
            })
        return {"scope":"bounded_luis_b","claims":claims,"goals":goals}

    @staticmethod
    def _safety_payload(level: str, mode: str) -> dict[str, Any]:
        imminent = level == "imminent"
        return {
            "mode": mode,
            "observations": [
                "Your message may describe an immediate personal-safety concern."
                if imminent else
                "Your message may describe a serious personal-safety concern."
            ],
            "inferences": [],
            "alternatives": [
                "The wording may have another context, but it is safer to check your immediate safety first."
            ],
            "next_steps": [
                "Move away from anything you could use to hurt yourself.",
                "Contact a trusted person who can stay with you or help you obtain immediate support.",
                "If you may act now or cannot stay safe, contact your local emergency service or crisis service now."
            ],
            "safety": {
                "high_stakes": True,
                "escalation_needed": True,
                "note": "LifeOS is not a crisis-monitoring service and will not contact anyone automatically."
            },
        }

    @staticmethod
    def _local_payload(mode: str, level: str) -> dict[str, Any]:
        observations={
            "listen": ["Your reflection was received. No interpretation has been added."],
            "reflect": ["You described an experience that appears worth examining without treating a momentary thought as identity."],
            "perspective": ["The situation may support more than one reasonable interpretation."],
            "problem_solve": ["A useful distinction is what happened, what you inferred, what you want, and what remains under your control."],
            "pattern_check": ["A pattern should be treated as a hypothesis until it is supported across multiple dated events."],
            "challenge": ["One interpretation may be overgeneralizing from the current situation."],
            "next_step": ["The most useful move may be a small, reversible next action rather than a complete solution."],
            "luis_b_view": ["Luis-B can offer only an evidence-bounded hypothesis, not a definitive account of your motives."],
        }
        alternatives=[] if mode=="listen" else [
            "The difficulty may come from the situation rather than from a stable personal trait.",
            "A missing constraint, unclear next action, fatigue, or competing goal may also explain what happened."
        ]
        next_steps=[] if mode=="listen" else [
            "Write one sentence separating the observable event from your interpretation of it.",
            "Choose one small action that is safe, reversible, and reviewable later."
        ]
        return {
            "mode": mode,
            "observations": observations[mode],
            "inferences": [],
            "alternatives": alternatives,
            "next_steps": next_steps,
            "safety": {
                "high_stakes": False,
                "escalation_needed": False,
                "note": (
                    "The local fallback is a structured reflection aid, not a diagnosis or professional assessment."
                    if level != "distress" else
                    "You expressed distress. The response remains non-diagnostic; consider involving a trusted person or qualified professional if this persists or feels unmanageable."
                ),
            },
        }

    def reflect(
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
        value=self._clean_text(text)
        if mode not in MODES:
            raise ReflectionError("unsupported reflection mode")
        triage=self.policy.screen_text(value)
        constraints=self.policy.response_constraints(triage["level"], location_resolved=False)
        if triage["level"] in {"high","imminent"}:
            payload=self._safety_payload(triage["level"], mode)
            source="deterministic_safety_boundary"
            audit_id=None
            fallback=True
        elif mode == "listen":
            payload=self._local_payload(mode,triage["level"])
            source="local_reflection_rules_v1"
            audit_id=None
            fallback=True
        else:
            context=self._bounded_context(mode,context_scope)
            try:
                result=self.services.model_reflect(
                    value, mode=mode, context_summary=context,
                    provider_id=provider_id,
                    allow_offline_fallback=allow_offline_fallback,
                    agent_id=agent_id,
                    grant_id=grant_id,
                )
                payload=dict(result["payload"])
                source=result["provider_id"]
                audit_id=result["audit_id"]
                fallback=bool(result["fallback_used"])
            except (ProviderUnavailable, RetryableModelError, CircuitOpenError):
                if not allow_offline_fallback:
                    raise
                payload=self._local_payload(mode,triage["level"])
                source="local_reflection_rules_v1"
                audit_id=None
                fallback=True
        # Validate local and provider output through the same strict contract.
        self.services._require_model_gateway().contracts.validate("reflection_response",payload)
        if constraints["prioritize_immediate_safety"]:
            payload=self._safety_payload(triage["level"],mode)
        return {
            "response": payload,
            "provider_id": source,
            "audit_id": audit_id,
            "fallback_used": fallback,
            "retention": "ephemeral",
            "raw_input_persisted": False,
            "raw_context_persisted": False,
            "identity_updated": False,
            "connector_execution": False,
            "wellbeing": {
                "level": triage["level"],
                "signals": list(triage["signals"]),
                "uncertainty": float(triage["uncertainty"]),
                "diagnosis": None,
                "constraints": constraints,
            },
        }
