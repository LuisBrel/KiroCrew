"""Deterministic first-run onboarding for the encrypted LifeOS runtime.

Onboarding initializes operating preferences and the IICS domain/question map. It
never infers biography or identity from setup metadata.  Re-running the same
operation is an idempotent profile update: existing evidence and answers are not
deleted, and duplicate seed questions are not created.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .iics import DEFAULT_DOMAINS
from .store import utc_now


class OnboardingError(RuntimeError):
    pass


_LOCALE_RE = re.compile(r"^[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")
_PRIVACY = {"temporary", "private", "restricted", "sealed"}
_MODES = {"minimal", "balanced", "deep"}


class OnboardingManager:
    """Own the canonical onboarding state and seed the IICS queue."""

    def __init__(self, store: Any, iics: Any, root: str | Path) -> None:
        self.store = store
        self.iics = iics
        self.root = Path(root).resolve()
        config_path = self.root / "config" / "onboarding.json"
        self.config = json.loads(config_path.read_text(encoding="utf-8"))
        if set(self.config) != {"version", "default_domains", "seed_questions"}:
            raise OnboardingError("onboarding configuration contract violation")
        if self.config.get("version") != 1:
            raise OnboardingError("unsupported onboarding configuration version")
        self.default_domains = tuple(dict.fromkeys(self.config["default_domains"]))
        self.seed_questions = tuple(self.config["seed_questions"])
        if self.default_domains != tuple(DEFAULT_DOMAINS):
            raise OnboardingError(
                "onboarding and IICS default-domain catalogs are out of sync"
            )
        if not self.default_domains or len(self.default_domains) != len(self.config["default_domains"]):
            raise OnboardingError("onboarding domain catalog is empty or contains duplicates")
        if len(self.default_domains) > 100 or any(
            not isinstance(domain, str) or not domain or len(domain) > 100
            for domain in self.default_domains
        ):
            raise OnboardingError("onboarding domain catalog is invalid")
        seen_questions: set[str] = set()
        allowed_question_fields = {
            "domain", "question", "reason", "relevance", "uncertainty",
            "sensitivity", "burden", "interruption_cost", "expected_use",
        }
        for item in self.seed_questions:
            if not isinstance(item, dict) or not {"domain", "question", "reason"} <= set(item):
                raise OnboardingError("onboarding seed-question contract violation")
            if set(item) - allowed_question_fields:
                raise OnboardingError("onboarding seed-question contains unknown fields")
            if item["domain"] not in self.default_domains:
                raise OnboardingError("onboarding seed question references an unknown domain")
            question = str(item["question"]).strip()
            if not question or question in seen_questions:
                raise OnboardingError("onboarding seed questions are empty or duplicated")
            seen_questions.add(question)
            for field in ("relevance", "uncertainty", "burden", "interruption_cost", "expected_use"):
                if field in item and not 0 <= float(item[field]) <= 1:
                    raise OnboardingError(f"onboarding seed-question {field} is outside [0,1]")
            if item.get("sensitivity", "private") not in {
                "public", "ordinary", "private", "sensitive", "restricted"
            }:
                raise OnboardingError("onboarding seed-question sensitivity is invalid")

    def _state_row(self) -> dict[str, Any] | None:
        rows = self.store.query(
            ["onboarding_state"],
            max_sensitivity="private",
            privacy_modes=("private",),
            limit=10,
        )
        return rows[0] if rows else None

    @staticmethod
    def _validate_timezone(value: str) -> str:
        timezone = str(value).strip()
        try:
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise OnboardingError("unknown IANA timezone") from exc
        return timezone

    @staticmethod
    def _validate_locale(value: str) -> str:
        locale = str(value).strip()
        if not _LOCALE_RE.fullmatch(locale):
            raise OnboardingError("invalid locale identifier")
        return locale.replace("_", "-")

    def _normalize_domains(self, selected_domains: list[str] | None) -> list[str]:
        values = list(selected_domains or self.default_domains)
        if not values:
            raise OnboardingError("at least one onboarding domain is required")
        allowed = set(self.default_domains)
        normalized: list[str] = []
        for value in values:
            domain = str(value).strip()
            if domain not in allowed:
                raise OnboardingError(f"unknown onboarding domain: {domain}")
            if domain not in normalized:
                normalized.append(domain)
        return normalized

    @staticmethod
    def _seed_limit(mode: str) -> int | None:
        # This is an interruption budget, not an information cap. More questions
        # remain available through dedicated calibration sessions later.
        return {"minimal": 3, "balanced": 8, "deep": None}[mode]

    def initialize(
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
        actor: str = "user",
    ) -> dict[str, Any]:
        if privacy_acknowledged is not True:
            raise OnboardingError("privacy acknowledgement is required")
        name = str(preferred_name).strip()
        if not name or len(name) > 200:
            raise OnboardingError("preferred name is required")
        timezone = self._validate_timezone(timezone)
        locale = self._validate_locale(locale)
        privacy = str(journal_default_privacy)
        if privacy not in _PRIVACY:
            raise OnboardingError("unknown journal privacy mode")
        mode = str(calibration_mode)
        if mode not in _MODES:
            raise OnboardingError("unknown calibration mode")
        domains = self._normalize_domains(selected_domains)

        existing = self._state_row()
        now = utc_now()
        created_at = existing["payload"].get("created_at", now) if existing else now
        payload = {
            "profile_id": "default",
            "version": 2,
            "status": "complete",
            "preferred_name": name,
            "timezone": timezone,
            "locale": locale,
            "journal_default_privacy": privacy,
            "calibration_mode": mode,
            "selected_domains": domains,
            "privacy_acknowledged": True,
            "seed_questions_enabled": bool(seed_questions),
            "created_at": created_at,
            "updated_at": now,
            "completed_at": now,
            "luis_b_name": "Luis-B",
            "luis_b_expansion": "Luis-Brel",
        }
        state_id = self.store.put(
            "onboarding_state",
            payload,
            object_id=existing["id"] if existing else None,
            sensitivity="private",
            privacy_mode="private",
            actor=actor,
        )
        # Initialize the complete Luis-B coverage map. The selected domains
        # control first-session question priority, not whether LifeOS knows that
        # another identity/life domain exists. This preserves a comprehensive
        # long-term intake map while respecting the user's interruption budget.
        domain_ids = self.iics.initialize_domains(
            self.default_domains, actor="onboarding"
        )

        question_ids: list[str] = []
        if seed_questions:
            all_questions = self.store.query(
                ["calibration_question"],
                max_sensitivity="sensitive",
                privacy_modes=("private",),
                limit=5000,
                include_invalidated=True,
            )
            existing_questions = {
                str(row["payload"].get("question", "")) for row in all_questions
            }
            blocked_domains = {
                row["payload"]["domain"]
                for row in self.iics.coverage()
                if row["payload"].get("blocked")
            }
            candidates = [
                item
                for item in self.seed_questions
                if item["domain"] in domains
                and item["domain"] not in blocked_domains
                and item["question"] not in existing_questions
            ]
            candidates.sort(
                key=lambda item: (
                    -float(item.get("relevance", 0.8)),
                    -float(item.get("uncertainty", 1.0)),
                    item["domain"],
                )
            )
            limit = self._seed_limit(mode)
            if limit is not None:
                candidates = candidates[:limit]
            for item in candidates:
                question_ids.append(
                    self.iics.queue_question(
                        item["question"],
                        target_domain=item["domain"],
                        reason=item["reason"],
                        relevance=float(item.get("relevance", 0.8)),
                        uncertainty=float(item.get("uncertainty", 1.0)),
                        expected_use=float(item.get("expected_use", 0.9)),
                        burden=float(item.get("burden", 0.35)),
                        interruption_cost=float(item.get("interruption_cost", 0.1)),
                        sensitivity=str(item.get("sensitivity", "private")),
                        actor="onboarding",
                    )
                )

        return {
            "onboarding_id": state_id,
            "state_id": state_id,
            "calibration_domains_created": len(domain_ids),
            "domain_ids": domain_ids,
            "questions_created": len(question_ids),
            "question_ids": question_ids,
            "status": self.status(),
        }

    def status(self) -> dict[str, Any]:
        state = self._state_row()
        coverage = self.iics.coverage()
        questions = self.store.query(
            ["calibration_question"],
            max_sensitivity="sensitive",
            privacy_modes=("private",),
            limit=5000,
        )
        answered = sum(row["payload"].get("status") == "answered" for row in questions)
        queued = sum(
            row["payload"].get("status") in {"queued", "deferred"}
            for row in questions
        )
        goals = len(self.store.query(["goal"], max_sensitivity="private", limit=1000))
        journals = len(
            self.store.query(
                ["journal_entry"],
                max_sensitivity="sensitive",
                privacy_modes=("normal", "private", "restricted", "sealed"),
                limit=1000,
            )
        )
        capabilities = len(
            self.store.query(
                ["capability_assessment"], max_sensitivity="private", limit=1000
            )
        )
        encrypted = bool(
            getattr(self.store, "encrypted_at_rest", False)
            and getattr(self.store, "at_rest_encryption_verified", False)
        )
        if not state:
            base: dict[str, Any] = {
                "status": "pending",
                "profile_id": "default",
                "version": 2,
                "preferred_name": None,
                "timezone": None,
                "locale": None,
                "journal_default_privacy": "private",
                "calibration_mode": "balanced",
                "selected_domains": [],
                "privacy_acknowledged": False,
                "seed_questions_enabled": True,
                "created_at": None,
                "updated_at": None,
                "completed_at": None,
                "luis_b_name": "Luis-B",
                "luis_b_expansion": "Luis-Brel",
            }
        else:
            base = {"id": state["id"], **state["payload"]}
        steps = {
            "secure_store": encrypted,
            "privacy_acknowledged": bool(base["privacy_acknowledged"]),
            "calibration_initialized": bool(coverage),
            "first_calibration_answer": answered > 0,
            "first_goal": goals > 0,
            "first_journal_entry": journals > 0,
            "first_capability_evidence": capabilities > 0,
        }
        return {
            **base,
            "available_domains": list(self.default_domains),
            "steps": steps,
            "progress": round(sum(steps.values()) / len(steps), 4),
            "coverage_domains": len(coverage),
            "queued_questions": queued,
            "answered_questions": answered,
            "recommended_next": [key for key, complete in steps.items() if not complete][
                :3
            ],
        }


__all__ = ["OnboardingError", "OnboardingManager"]
