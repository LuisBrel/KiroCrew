"""Deterministic release-scope reconciliation for the governed skill catalog.

Release completeness is capability-based.  A legacy identifier that has a
narrower governed replacement is not unfinished work, and an intentionally
post-1.0 domain extension is not silently promoted into the initial release.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any


class ReleaseScopeError(ValueError):
    pass


LEARNING_PROTOCOL_PATH = "/Users/luisbrel/Desktop/agents/learning-protocol"

RETIRED_ENGINE_CONTRACTS = [
    {
        "id": "abandon_learning_session",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.abandon"],
    },
    {
        "id": "complete_learning_session",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.complete"],
    },
    {
        "id": "confirm_learning_evaluation",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.review"],
    },
    {
        "id": "evaluate_learning_attempt",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.evaluate"],
    },
    {
        "id": "learning_sessions",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": [],
    },
    {
        "id": "start_learning_session",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.start"],
    },
    {
        "id": "submit_learning_attempt",
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": "runtime/learning.py",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": ["kce.learning.submit"],
    },
]

# These legacy learning contracts had no active engine handler, but their
# registry entries and skill files must still have an explicit Phase 2
# retirement record rather than silently disappearing from the audit trail.
RETIRED_LEARNING_SKILLS = [
    "analyze_errors",
    "assess_learning",
    "compare_methods",
    "create_exam_plan",
    "create_study_plan",
    "create_worked_example",
    "explain_concept",
    "generate_practice",
    "record_error",
    "register_course",
    "register_learning_objective",
    "run_cumulative_review",
    "schedule_retrieval",
    "schedule_spaced_review",
    "track_confidence",
]
RETIRED_ENGINE_CONTRACTS.extend(
    {
        "id": skill_id,
        "kind": "skill",
        "status": "retired",
        "release_disposition": "retired",
        "source_path": f"skills/{skill_id}.md",
        "replacement": "learning-protocol",
        "replacement_path": LEARNING_PROTOCOL_PATH,
        "command_ids": [],
    }
    for skill_id in RETIRED_LEARNING_SKILLS
)


def build_release_scope(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    skills = json.loads((root / "config" / "skills.json").read_text(encoding="utf-8"))["skills"]
    portfolio_doc = json.loads((root / "config" / "skill_portfolio.json").read_text(encoding="utf-8"))
    portfolio = {item["skill_id"]: item for item in portfolio_doc["entries"]}
    records: list[dict[str, Any]] = []

    for skill in sorted(skills, key=lambda item: item["id"]):
        skill_id = skill["id"]
        status = skill.get("status")
        if status == "implemented":
            records.append({
                "id": skill_id,
                "registry_status": status,
                "release_disposition": "implemented",
                "release_blocking": False,
                "replacement_skills": [],
                "rationale": "A governed executable handler and role-specific grants are present.",
            })
            continue
        entry = portfolio.get(skill_id)
        if entry is None:
            raise ReleaseScopeError(f"unavailable skill lacks an audited disposition: {skill_id}")
        decision = entry.get("decision")
        if decision == "merge":
            disposition = "merged_alias"
        elif decision == "retire":
            disposition = "retired"
        elif decision == "defer":
            disposition = "post_1_0_optional"
        elif decision == "implement":
            raise ReleaseScopeError(f"audited implementation is not active in registry: {skill_id}")
        else:
            raise ReleaseScopeError(f"unknown portfolio decision for {skill_id}: {decision}")
        records.append({
            "id": skill_id,
            "registry_status": status,
            "release_disposition": disposition,
            "release_blocking": False,
            "priority": entry.get("priority", "none"),
            "replacement_skills": list(entry.get("replacement_skills", [])),
            "dependencies": list(entry.get("dependencies", [])),
            "rationale": entry.get("rationale", ""),
        })

    ids = [item["id"] for item in records]
    if len(ids) != len(set(ids)):
        raise ReleaseScopeError("duplicate skill in release scope")
    if set(ids) != {item["id"] for item in skills}:
        raise ReleaseScopeError("release scope does not exactly cover the skill registry")

    counts = Counter(item["release_disposition"] for item in records)
    blocking = [item["id"] for item in records if item["release_blocking"]]
    return {
        "version": "0.13.0.dev1-scope-audit-v2",
        "policy": (
            "Initial release completeness is capability-based: implemented skills are in scope; "
            "audited aliases and retirements are resolved; audited deferred domain extensions are "
            "explicitly post-1.0 and remain fail-closed."
        ),
        "counts": dict(sorted(counts.items())),
        "registry_counts": dict(sorted(counts.items())),
        "skills_total": len(records),
        "retired_engine_contracts_total": len(RETIRED_ENGINE_CONTRACTS),
        "known_contracts_total": len(records) + len(RETIRED_ENGINE_CONTRACTS),
        "release_blocking_skills": blocking,
        "internal_scope_resolved": not blocking,
        "skills": records,
        "retired_engine_contracts": [dict(item) for item in RETIRED_ENGINE_CONTRACTS],
        "redirect_boundary": {
            "status": "retired",
            "scope": "local_learning_session_engine",
            "replacement": "learning-protocol",
            "replacement_path": LEARNING_PROTOCOL_PATH,
            "message": (
                "The local learning-session and evaluation engine is retired and fail-closed. "
                "Use the external learning-protocol repository for curriculum, session, "
                "assessment and review operations."
            ),
            "retired_contract_ids": [item["id"] for item in RETIRED_ENGINE_CONTRACTS],
        },
        "principles": [
            "External consequential writes remain excluded unless separately reviewed.",
            "Merged aliases do not create a second execution path.",
            "Retired unsafe or obsolete identifiers remain fail-closed.",
            "Retired local learning-session contracts redirect to the external learning-protocol path.",
            "Post-1.0 optional extensions remain visible in the roadmap without blocking the safe core release.",
            "External real-user and independent-review gates are tracked separately and cannot be self-certified.",
        ],
    }


def write_release_scope(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    payload = build_release_scope(root)
    (root / "config" / "release_scope.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    reports = root / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    (reports / "RELEASE_SCOPE_AUDIT_CURRENT.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return payload
