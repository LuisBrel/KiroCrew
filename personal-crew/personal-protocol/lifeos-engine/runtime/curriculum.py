"""Deterministic curriculum and personalized KCE dashboard services.

The curriculum layer sequences reviewed knowledge and demonstrated learning
without turning learning into a score, streak, leaderboard, or completion game.
It distinguishes source confidence, published knowledge, exposure, and
user-produced capability evidence.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable
from uuid import uuid4

from .knowledge import CAPABILITY_LEVELS
from .store import utc_now


class CurriculumError(RuntimeError):
    pass


_LEVEL_INDEX = {value: index for index, value in enumerate(CAPABILITY_LEVELS)}


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception as exc:
        raise CurriculumError("invalid curriculum timestamp") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _current_level(states: Iterable[dict[str, Any]], topic: str) -> tuple[str, list[str]]:
    key = topic.strip().casefold()
    candidates = [
        row for row in states
        if row["payload"].get("topic", "").strip().casefold() == key
    ]
    if not candidates:
        return "unseen", []
    row = max(
        candidates,
        key=lambda item: _LEVEL_INDEX.get(
            item["payload"].get("highest_confirmed_level", item["payload"].get("level", "unseen")),
            0,
        ),
    )
    payload = row["payload"]
    level = payload.get("highest_confirmed_level", payload.get("level", "unseen"))
    return level if level in _LEVEL_INDEX else "unseen", list(payload.get("evidence", []))


class CurriculumManager:
    """Create prerequisite-aware curricula and derive a non-gamified dashboard."""

    def __init__(self, store) -> None:
        self.store = store

    @staticmethod
    def _validate_acyclic(nodes: list[dict[str, Any]]) -> None:
        keys = {str(item["key"]) for item in nodes}
        dependencies = {
            str(item["key"]): set(str(value) for value in item.get("prerequisite_keys", []))
            for item in nodes
        }
        for key, values in dependencies.items():
            if key in values:
                raise CurriculumError("curriculum node cannot depend on itself")
            missing = values - keys
            if missing:
                raise CurriculumError(
                    "curriculum prerequisite key is unknown: " + ", ".join(sorted(missing))
                )
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(key: str) -> None:
            if key in visiting:
                raise CurriculumError("curriculum prerequisites contain a cycle")
            if key in visited:
                return
            visiting.add(key)
            for dependency in dependencies[key]:
                visit(dependency)
            visiting.remove(key)
            visited.add(key)

        for key in sorted(keys):
            visit(key)

    def _require_references(self, node: dict[str, Any]) -> None:
        digest_ids = sorted(set(str(value) for value in node.get("digest_ids", [])))
        objective_ids = sorted(set(str(value) for value in node.get("objective_ids", [])))
        if not digest_ids and not objective_ids:
            raise CurriculumError("curriculum node requires a digest or learning objective")
        for oid in digest_ids:
            row = self.store.get(oid)
            if not row or row["object_type"] != "knowledge_digest":
                raise CurriculumError("curriculum references an unknown knowledge digest")
            if row["payload"].get("status") != "active":
                raise CurriculumError("curriculum requires an active knowledge digest")
        for oid in objective_ids:
            row = self.store.get(oid)
            if not row or row["object_type"] != "learning_objective":
                raise CurriculumError("curriculum references an unknown learning objective")
            if row["payload"].get("status") != "active":
                raise CurriculumError("curriculum requires an active learning objective")

    def create(
        self,
        title: str,
        purpose: str,
        domains: list[str],
        nodes: list[dict[str, Any]],
        *,
        daily_minutes: int = 45,
        max_queue_items: int = 5,
        strategy: str = "prerequisite_then_due",
        goal_ids: list[str] | None = None,
        preference_evidence_ids: list[str] | None = None,
        origin: str = "agent_proposal",
        status: str = "active",
        actor: str = "knowledge_capability_director",
    ) -> str:
        if not str(title).strip() or not str(purpose).strip():
            raise CurriculumError("curriculum requires title and purpose")
        normalized_domains = sorted(set(str(item).strip() for item in domains if str(item).strip()))
        if not normalized_domains:
            raise CurriculumError("curriculum requires at least one domain")
        if not nodes:
            raise CurriculumError("curriculum requires at least one node")
        if not 5 <= int(daily_minutes) <= 480:
            raise CurriculumError("curriculum daily-minute budget is out of range")
        if not 1 <= int(max_queue_items) <= 20:
            raise CurriculumError("curriculum queue limit is out of range")
        if strategy not in {"prerequisite_then_due", "prerequisite_then_priority", "manual"}:
            raise CurriculumError("unknown curriculum sequencing strategy")
        if origin not in {"explicit_user", "agent_proposal", "deterministic"}:
            raise CurriculumError("unknown curriculum origin")
        if status not in {"draft", "active", "paused", "completed", "retired"}:
            raise CurriculumError("unknown curriculum status")

        normalized_nodes: list[dict[str, Any]] = []
        keys: set[str] = set()
        for raw in nodes:
            key = str(raw.get("key", "")).strip().lower()
            if not key or key in keys:
                raise CurriculumError("curriculum node keys must be non-empty and unique")
            keys.add(key)
            target_level = str(raw.get("target_level", "explains"))
            if target_level not in _LEVEL_INDEX or target_level in {"unseen", "exposed"}:
                raise CurriculumError("curriculum target level must require demonstrated learning")
            priority = float(raw.get("priority", 0.5))
            minutes = int(raw.get("estimated_minutes", 25))
            if not 0 <= priority <= 1 or not 1 <= minutes <= 480:
                raise CurriculumError("invalid curriculum priority or estimated duration")
            item = {
                "key": key,
                "title": str(raw.get("title") or raw.get("topic") or key).strip(),
                "topic": str(raw.get("topic") or raw.get("title") or key).strip(),
                "target_level": target_level,
                "digest_ids": sorted(set(str(value) for value in raw.get("digest_ids", []))),
                "objective_ids": sorted(set(str(value) for value in raw.get("objective_ids", []))),
                "prerequisite_keys": sorted(set(str(value).strip().lower() for value in raw.get("prerequisite_keys", []))),
                "priority": priority,
                "estimated_minutes": minutes,
                "rationale": str(raw.get("rationale") or "Sequenced from reviewed knowledge and the learner's current demonstrated capability.").strip(),
            }
            if not item["title"] or not item["topic"] or not item["rationale"]:
                raise CurriculumError("curriculum node text fields cannot be empty")
            self._require_references(item)
            normalized_nodes.append(item)
        self._validate_acyclic(normalized_nodes)

        for oid in sorted(set(goal_ids or [])):
            row = self.store.get(oid)
            if not row or row["object_type"] != "goal":
                raise CurriculumError("curriculum references an unknown goal")
        for oid in sorted(set(preference_evidence_ids or [])):
            row = self.store.get(oid)
            if not row or row["object_type"] != "personal_evidence":
                raise CurriculumError("curriculum references unknown preference evidence")

        curriculum_id = str(uuid4())
        node_ids = {item["key"]: str(uuid4()) for item in normalized_nodes}
        now = utc_now()
        curriculum_payload = {
            "title": str(title).strip(),
            "purpose": str(purpose).strip(),
            "domains": normalized_domains,
            "status": status,
            "created_at": now,
            "updated_at": now,
            "data": {
                "node_ids": [node_ids[item["key"]] for item in normalized_nodes],
                "sequencing": {
                    "strategy": strategy,
                    "daily_minutes": int(daily_minutes),
                    "max_queue_items": int(max_queue_items),
                    "anti_metric_gaming": True,
                },
                "personalization": {
                    "capability_aware": True,
                    "goal_ids": sorted(set(goal_ids or [])),
                    "preference_evidence_ids": sorted(set(preference_evidence_ids or [])),
                    "origin": origin,
                },
            },
        }
        records = [{
            "object_type": "knowledge_curriculum",
            "payload": curriculum_payload,
            "object_id": curriculum_id,
            "sensitivity": "private",
            "privacy_mode": "private",
        }]
        edges: list[dict[str, Any]] = []
        for item in normalized_nodes:
            node_id = node_ids[item["key"]]
            prerequisite_ids = [node_ids[key] for key in item["prerequisite_keys"]]
            payload = {
                "title": item["title"],
                "curriculum_id": curriculum_id,
                "key": item["key"],
                "topic": item["topic"],
                "target_level": item["target_level"],
                "digest_ids": item["digest_ids"],
                "objective_ids": item["objective_ids"],
                "prerequisite_node_ids": prerequisite_ids,
                "priority": item["priority"],
                "estimated_minutes": item["estimated_minutes"],
                "status": "blocked" if prerequisite_ids else "available",
                "completion_evidence_ids": [],
                "rationale": item["rationale"],
                "created_at": now,
                "updated_at": now,
            }
            records.append({
                "object_type": "curriculum_node",
                "payload": payload,
                "object_id": node_id,
                "sensitivity": "private",
                "privacy_mode": "private",
            })
            edges.append({"source": curriculum_id, "target": node_id, "relation": "contains"})
            for dependency_id in prerequisite_ids:
                edges.append({"source": node_id, "target": dependency_id, "relation": "depends_on"})
            for digest_id in item["digest_ids"]:
                edges.append({"source": digest_id, "target": node_id, "relation": "supports"})
            for objective_id in item["objective_ids"]:
                edges.append({"source": objective_id, "target": node_id, "relation": "supports"})
        self.store.put_graph(records, edges, actor=actor)
        return curriculum_id

    def _nodes_for(self, curriculum_id: str) -> list[dict[str, Any]]:
        return [
            row for row in self.store.query(
                ["curriculum_node"], max_sensitivity="private", limit=5000
            )
            if row["payload"].get("curriculum_id") == curriculum_id
        ]

    def _derived_node_states(
        self,
        nodes: list[dict[str, Any]],
        capability_states: list[dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        completed: set[str] = set()
        evidence_by_node: dict[str, list[str]] = {}
        for row in nodes:
            payload = row["payload"]
            level, evidence = _current_level(capability_states, payload["topic"])
            if _LEVEL_INDEX[level] >= _LEVEL_INDEX[payload["target_level"]] and evidence:
                completed.add(row["id"])
                evidence_by_node[row["id"]] = evidence
        states: dict[str, dict[str, Any]] = {}
        for row in nodes:
            oid = row["id"]
            payload = row["payload"]
            if payload["status"] in {"paused", "retired"}:
                state = payload["status"]
            elif oid in completed:
                state = "completed"
            elif all(value in completed for value in payload["prerequisite_node_ids"]):
                state = "in_progress" if payload["status"] == "in_progress" else "available"
            else:
                state = "blocked"
            states[oid] = {
                "status": state,
                "completion_evidence_ids": evidence_by_node.get(oid, []),
                "missing_prerequisite_ids": [
                    value for value in payload["prerequisite_node_ids"] if value not in completed
                ],
            }
        return states

    def refresh(self, curriculum_id: str, *, actor: str = "knowledge_capability_director") -> dict[str, Any]:
        curriculum = self.store.get(curriculum_id)
        if not curriculum or curriculum["object_type"] != "knowledge_curriculum":
            raise CurriculumError("knowledge curriculum not found")
        nodes = self._nodes_for(curriculum_id)
        capability_states = self.store.query(
            ["capability_state"], max_sensitivity="private", limit=5000
        )
        derived = self._derived_node_states(nodes, capability_states)
        updated: list[str] = []
        for row in nodes:
            payload = dict(row["payload"])
            state = derived[row["id"]]
            if (
                payload["status"] != state["status"]
                or payload.get("completion_evidence_ids", []) != state["completion_evidence_ids"]
            ):
                payload["status"] = state["status"]
                payload["completion_evidence_ids"] = state["completion_evidence_ids"]
                payload["updated_at"] = utc_now()
                self.store.put(
                    "curriculum_node", payload, object_id=row["id"],
                    sensitivity=row["sensitivity"], privacy_mode=row["privacy_mode"],
                    actor=actor,
                )
                updated.append(row["id"])
        final_nodes = self._nodes_for(curriculum_id)
        payload = dict(curriculum["payload"])
        if final_nodes and all(row["payload"]["status"] == "completed" for row in final_nodes):
            payload["status"] = "completed"
        elif payload["status"] == "completed":
            payload["status"] = "active"
        payload["updated_at"] = utc_now()
        self.store.put(
            "knowledge_curriculum", payload, object_id=curriculum_id,
            sensitivity=curriculum["sensitivity"], privacy_mode=curriculum["privacy_mode"],
            actor=actor,
        )
        return {"curriculum_id": curriculum_id, "updated_node_ids": updated, "status": payload["status"]}

    @staticmethod
    def _target_title(row: dict[str, Any] | None) -> str:
        if not row:
            return "Unavailable target"
        payload = row["payload"]
        return str(
            payload.get("title")
            or payload.get("topic")
            or payload.get("prompt")
            or row["object_type"].replace("_", " ")
        )

    def _domain_map(
        self,
        units: list[dict[str, Any]],
        conflicts: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        domains: dict[str, dict[str, Any]] = defaultdict(lambda: {
            "reviewed_units": 0,
            "draft_units": 0,
            "stale_units": 0,
            "confidence_values": [],
            "limitations": set(),
            "conflict_ids": set(),
        })
        for row in units:
            payload = row["payload"]
            for domain in payload.get("domains", []):
                target = domains[str(domain)]
                status = payload.get("status")
                if status in {"reviewed", "published"}:
                    target["reviewed_units"] += 1
                elif status == "stale" or payload.get("freshness_status") == "stale":
                    target["stale_units"] += 1
                else:
                    target["draft_units"] += 1
                target["confidence_values"].append(float(payload.get("confidence", 0.0)))
                target["limitations"].update(str(x) for x in payload.get("limitations", []))
                target["conflict_ids"].update(
                    oid for oid in payload.get("conflict_ids", []) if oid in conflicts
                )
        result = []
        for domain, data in sorted(domains.items()):
            values = data.pop("confidence_values")
            result.append({
                "domain": domain,
                "reviewed_units": data["reviewed_units"],
                "draft_units": data["draft_units"],
                "stale_units": data["stale_units"],
                "confidence_band": (
                    "high" if values and min(values) >= .85
                    else "moderate" if values and min(values) >= .65
                    else "low" if values and min(values) >= .40
                    else "very_low"
                ),
                "limitations": sorted(data["limitations"]),
                "conflict_ids": sorted(data["conflict_ids"]),
            })
        return result

    def _personalized_digests(
        self,
        digests: list[dict[str, Any]],
        units_by_id: dict[str, dict[str, Any]],
        states: list[dict[str, Any]],
        conflicts: dict[str, dict[str, Any]],
    ) -> list[dict[str, Any]]:
        output = []
        for row in digests:
            payload = row["payload"]
            data = payload["data"]
            unit_rows = [units_by_id.get(oid) for oid in data.get("unit_ids", [])]
            unit_rows = [item for item in unit_rows if item]
            stale = payload.get("status") == "stale" or any(
                item["payload"].get("status") == "stale"
                or item["payload"].get("freshness_status") == "stale"
                for item in unit_rows
            )
            objective_rows = [self.store.get(oid) for oid in data.get("learning_objective_ids", [])]
            objective_rows = [item for item in objective_rows if item]
            topic = objective_rows[0]["payload"].get("topic", payload["title"]) if objective_rows else payload["title"]
            current_level, evidence = _current_level(states, topic)
            rank = _LEVEL_INDEX[current_level]
            if rank <= _LEVEL_INDEX["exposed"]:
                mode, candidates = "foundation", data.get("retrieval_prompt_ids", [])
            elif rank <= _LEVEL_INDEX["recalls"]:
                mode, candidates = "retrieval", data.get("retrieval_prompt_ids", [])
            elif rank <= _LEVEL_INDEX["applies_guided"]:
                mode, candidates = "application", data.get("application_exercise_ids", [])
            elif rank <= _LEVEL_INDEX["applies_independently"]:
                mode, candidates = "transfer", data.get("transfer_challenge_ids", [])
            else:
                mode, candidates = "teach_or_build", data.get("transfer_challenge_ids", [])
            limitation_set = set(str(x) for x in data.get("limitations", []))
            conflict_ids: set[str] = set()
            confidence_values: list[float] = []
            for unit in unit_rows:
                limitation_set.update(str(x) for x in unit["payload"].get("limitations", []))
                conflict_ids.update(unit["payload"].get("conflict_ids", []))
                confidence_values.append(float(unit["payload"].get("confidence", 0.0)))
            output.append({
                "digest_id": row["id"],
                "title": payload["title"],
                "status": "stale" if stale else payload.get("status"),
                "topic": topic,
                "current_demonstrated_level": current_level,
                "has_demonstrated_evidence": bool(evidence),
                "recommended_mode": "refresh_source_status" if stale else mode,
                "next_activity_id": None if stale or not candidates else candidates[0],
                "why_now": (
                    "Underlying knowledge is stale and must be reverified before study."
                    if stale else
                    f"The next activity follows the highest demonstrated level: {current_level}."
                ),
                "confidence_band": (
                    "high" if confidence_values and min(confidence_values) >= .85
                    else "moderate" if confidence_values and min(confidence_values) >= .65
                    else "low" if confidence_values and min(confidence_values) >= .40
                    else "very_low"
                ),
                "limitations": sorted(limitation_set),
                "uncertainty": list(data.get("uncertainty", [])),
                "conflicts": [
                    {
                        "id": oid,
                        "status": conflicts[oid]["payload"].get("status"),
                        "severity": conflicts[oid]["payload"].get("severity"),
                        "summary": conflicts[oid]["payload"].get("summary"),
                    }
                    for oid in sorted(conflict_ids) if oid in conflicts
                ],
            })
        return sorted(output, key=lambda item: (item["status"] == "stale", item["title"].casefold()))

    def dashboard(self, *, as_of: str | None = None, limit: int = 5000) -> dict[str, Any]:
        now = _parse_time(as_of) or datetime.now(timezone.utc)
        curricula = self.store.query(
            ["knowledge_curriculum"], max_sensitivity="private", limit=limit
        )
        nodes = self.store.query(
            ["curriculum_node"], max_sensitivity="private", limit=limit
        )
        states = self.store.query(
            ["capability_state"], max_sensitivity="private", limit=limit
        )
        units = self.store.query(
            ["knowledge_unit"], max_sensitivity="ordinary", limit=limit
        )
        digests = self.store.query(
            ["knowledge_digest"], max_sensitivity="ordinary", limit=limit
        )
        reviews = self.store.query(
            ["review_schedule"], max_sensitivity="private", limit=limit
        )
        conflict_rows = self.store.query(
            ["knowledge_conflict"], max_sensitivity="ordinary", limit=limit
        )
        conflicts = {row["id"]: row for row in conflict_rows}
        units_by_id = {row["id"]: row for row in units}
        nodes_by_curriculum: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for node in nodes:
            nodes_by_curriculum[node["payload"].get("curriculum_id")].append(node)

        curriculum_views = []
        queue_candidates: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        active_queue_limits: list[int] = []
        active_time_budgets: list[int] = []
        for curriculum in curricula:
            cp = curriculum["payload"]
            current_nodes = nodes_by_curriculum.get(curriculum["id"], [])
            derived = self._derived_node_states(current_nodes, states)
            node_views = []
            for row in sorted(current_nodes, key=lambda item: (-float(item["payload"]["priority"]), item["payload"]["key"])):
                payload = row["payload"]
                state = derived[row["id"]]
                level, evidence = _current_level(states, payload["topic"])
                view = {
                    "id": row["id"],
                    "key": payload["key"],
                    "title": payload["title"],
                    "topic": payload["topic"],
                    "target_level": payload["target_level"],
                    "current_demonstrated_level": level,
                    "has_demonstrated_evidence": bool(evidence),
                    "status": state["status"],
                    "missing_prerequisite_ids": state["missing_prerequisite_ids"],
                    "estimated_minutes": payload["estimated_minutes"],
                    "rationale": payload["rationale"],
                }
                node_views.append(view)
                if cp["status"] == "active" and state["status"] in {"available", "in_progress"}:
                    queue_candidates.append((
                        (1, -float(payload["priority"]), payload["estimated_minutes"], payload["title"].casefold()),
                        {
                            "kind": "curriculum_step",
                            "target_id": row["id"],
                            "title": payload["title"],
                            "reason": "Prerequisites are satisfied; capability evidence has not yet reached the target level.",
                            "due_at": None,
                            "estimated_minutes": payload["estimated_minutes"],
                            "curriculum_id": curriculum["id"],
                        },
                    ))
            counts = {name: sum(1 for item in node_views if item["status"] == name) for name in ("completed", "available", "in_progress", "blocked", "paused", "retired")}
            curriculum_views.append({
                "id": curriculum["id"],
                "title": cp["title"],
                "purpose": cp["purpose"],
                "domains": cp["domains"],
                "status": cp["status"],
                "state_counts": counts,
                "nodes": node_views,
                "sequencing": cp["data"]["sequencing"],
                "progress_statement": (
                    "All nodes have demonstrated completion evidence."
                    if node_views and counts["completed"] == len(node_views)
                    else "Progress is shown as evidence-backed states, not a percentage or streak."
                ),
            })
            if cp["status"] == "active":
                sequencing = cp["data"]["sequencing"]
                active_queue_limits.append(int(sequencing["max_queue_items"]))
                active_time_budgets.append(int(sequencing["daily_minutes"]))

        # The user's configured curriculum budgets are authoritative. Defaults
        # apply only when there is no active curriculum. Multiple active
        # curricula share the largest explicitly selected budget rather than a
        # hidden hard-coded floor.
        max_queue_items = min(20, max(active_queue_limits)) if active_queue_limits else 7
        time_budget = min(480, max(active_time_budgets)) if active_time_budgets else 60

        for row in reviews:
            payload = row["payload"]
            if payload.get("status") not in {"scheduled", "due"}:
                continue
            due = _parse_time(payload.get("due_at"))
            if not due:
                continue
            overdue = due <= now
            target = self.store.get(payload["target_id"])
            minutes = {
                "retrieval": 10,
                "application": 25,
                "transfer": 40,
                "capability": 20,
                "knowledge_freshness": 10,
            }.get(payload.get("review_type"), 15)
            queue_candidates.append((
                (0 if overdue else 2, due, minutes, self._target_title(target).casefold()),
                {
                    "kind": "scheduled_review",
                    "target_id": payload["target_id"],
                    "review_id": row["id"],
                    "title": self._target_title(target),
                    "reason": "Review is overdue." if overdue else "Review is scheduled to preserve retrieval or application strength.",
                    "due_at": payload.get("due_at"),
                    "estimated_minutes": minutes,
                    "review_type": payload.get("review_type"),
                },
            ))
        selected = []
        used_minutes = 0
        for _rank, item in sorted(queue_candidates, key=lambda value: value[0]):
            if len(selected) >= max_queue_items:
                break
            minutes = int(item["estimated_minutes"])
            if used_minutes + minutes > time_budget:
                continue
            selected.append(item)
            used_minutes += minutes

        observations = self.store.query(
            ["scholarly_status_observation"], max_sensitivity="ordinary", limit=limit
        )
        pending_observations = [
            {
                "id": row["id"],
                "source_id": row["payload"]["source_id"],
                "doi": row["payload"]["doi"],
                "proposed_integrity_status": row["payload"]["proposed_integrity_status"],
                "confidence": row["payload"]["confidence"],
                "status": row["payload"]["status"],
                "observed_at": row["payload"]["observed_at"],
                "update_count": len(row["payload"]["update_records"]),
            }
            for row in observations if row["payload"].get("status") == "pending_review"
        ]
        return {
            "generated_at": now.isoformat(),
            "curricula": sorted(curriculum_views, key=lambda item: item["title"].casefold()),
            "domain_map": self._domain_map(units, conflicts),
            "review_queue": {
                "items": selected,
                "time_budget_minutes": time_budget,
                "scheduled_minutes": used_minutes,
                "item_limit": max_queue_items,
                "policy": "prerequisites, overdue review, source freshness, then explicit priority",
            },
            "personalized_digests": self._personalized_digests(
                digests, units_by_id, states, conflicts
            ),
            "open_conflicts": [
                {
                    "id": row["id"],
                    "status": row["payload"].get("status"),
                    "severity": row["payload"].get("severity"),
                    "summary": row["payload"].get("summary"),
                    "claim_ids": row["payload"].get("claim_ids", []),
                }
                for row in conflict_rows
                if row["payload"].get("status") in {"open", "unresolved", "contextualized"}
            ],
            "pending_scholarly_status_observations": sorted(
                pending_observations, key=lambda item: item["observed_at"], reverse=True
            ),
            "anti_metric_gaming": {
                "overall_score": None,
                "streaks": False,
                "leaderboards": False,
                "completion_percentage_exposed": False,
                "principle": "Use evidence-backed states and the next meaningful action; do not optimize behavior for cosmetic metrics.",
            },
        }
