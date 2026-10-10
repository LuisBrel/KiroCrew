"""Machine-readable unavailable-skill portfolio governance."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class SkillPortfolioError(ValueError):
    pass


@dataclass(frozen=True)
class SkillPortfolioSummary:
    audited: int
    implement: int
    merge: int
    retire: int
    defer: int
    actionable_backlog: int

    def as_dict(self) -> dict[str, int]:
        return {
            "audited": self.audited,
            "implement": self.implement,
            "merge": self.merge,
            "retire": self.retire,
            "defer": self.defer,
            "actionable_backlog": self.actionable_backlog,
        }


class SkillPortfolio:
    DECISIONS = {"implement", "merge", "retire", "defer"}
    PRIORITIES = {"P0", "P1", "P2", "P3", "none"}

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root).resolve()
        self.skills = {
            item["id"]: item
            for item in json.loads(
                (self.root / "config" / "skills.json").read_text(encoding="utf-8")
            )["skills"]
        }
        payload = json.loads(
            (self.root / "config" / "skill_portfolio.json").read_text(encoding="utf-8")
        )
        self.payload = payload
        self.entries = {item["skill_id"]: item for item in payload["entries"]}
        self.validate()

    def validate(self) -> None:
        if self.payload.get("version") != 1:
            raise SkillPortfolioError("unsupported skill portfolio version")
        if len(self.entries) != len(self.payload.get("entries", [])):
            raise SkillPortfolioError("duplicate skill portfolio entry")
        audited_source = {
            item["id"] for item in self.skills.values()
            if item.get("status") == "unavailable"
        }
        implemented_from_audit = {
            item["skill_id"] for item in self.payload["entries"]
            if item.get("decision") == "implement"
        }
        expected = audited_source | implemented_from_audit
        # Phase 2 learning externalization: contracts whose learner-side
        # capability moved to agents/learning-protocol keep their original
        # audit rows for historical accounting, declared explicitly.
        externalized = set(
            (self.payload.get("externalized") or {}).get("skill_ids") or []
        )
        contracts = set(
            (self.payload.get("externalized") or {}).get("contracts") or []
        )
        if set(self.entries) != expected:
            missing = expected - set(self.entries)
            extra = set(self.entries) - expected
            unexplained_extra = extra - externalized
            undeclared = externalized - extra
            if missing or unexplained_extra or undeclared:
                raise SkillPortfolioError(
                    "skill portfolio coverage mismatch; "
                    f"missing={sorted(missing)} "
                    f"extra={sorted(unexplained_extra)} "
                    f"externalized_undeclared={sorted(undeclared)}"
                )
        for skill_id, item in self.entries.items():
            if item.get("decision") not in self.DECISIONS:
                raise SkillPortfolioError(f"invalid portfolio decision: {skill_id}")
            if item.get("priority") not in self.PRIORITIES:
                raise SkillPortfolioError(f"invalid portfolio priority: {skill_id}")
            if not str(item.get("rationale", "")).strip():
                raise SkillPortfolioError(f"missing portfolio rationale: {skill_id}")
            if item["decision"] in {"merge", "retire"} and item["priority"] != "none":
                raise SkillPortfolioError(f"non-actionable skill has a priority: {skill_id}")
            if item["decision"] == "defer" and item["priority"] == "none":
                raise SkillPortfolioError(f"deferred skill lacks priority: {skill_id}")
            if item["decision"] == "implement" and skill_id not in (externalized | contracts):
                record = self.skills.get(skill_id)
                if not record or record.get("status") != "implemented" or not record.get("handler"):
                    raise SkillPortfolioError(f"implemented portfolio skill is not active: {skill_id}")
            for replacement in item.get("replacement_skills", []):
                record = self.skills.get(replacement)
                if (not record or record.get("status") != "implemented") and replacement not in (externalized | contracts):
                    raise SkillPortfolioError(
                        f"portfolio replacement is not an implemented skill: {skill_id}->{replacement}"
                    )

    def summary(self) -> SkillPortfolioSummary:
        counts = {decision: 0 for decision in self.DECISIONS}
        for item in self.entries.values():
            counts[item["decision"]] += 1
        return SkillPortfolioSummary(
            audited=len(self.entries), implement=counts["implement"],
            merge=counts["merge"], retire=counts["retire"], defer=counts["defer"],
            actionable_backlog=counts["defer"],
        )

    def ranked_backlog(self) -> list[dict[str, Any]]:
        rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
        return sorted(
            (dict(item) for item in self.entries.values() if item["decision"] == "defer"),
            key=lambda item: (rank[item["priority"]], item["category"], item["skill_id"]),
        )
