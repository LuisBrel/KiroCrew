#!/usr/bin/env python3
"""Bridge external AI tutoring sessions into governed Learning Protocol state."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from _common import atomic_write_json, load_json, require_workspace, utc_now
from teaching_asset_policy import asset_teaching_guidance

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = {
    "german-a1-b2": ROOT / "knowledge/german-a1-b2/program.json",
    "python-zero-to-ai": ROOT / "knowledge/python-zero-to-ai/program.json",
}
STAGES = ["recognition", "recall", "explanation", "guided-execution", "independent-execution", "transfer", "delayed-retention"]
RESULTS = {"pass", "partial", "fail", "not-scored"}


def program(program_id: str) -> dict:
    path = PROGRAMS.get(program_id)
    if not path or not path.is_file(): raise SystemExit(f"Unknown or unbuilt program: {program_id}")
    return load_json(path)


def known_topic_ids(data: dict) -> set[str]:
    return {x["id"] for x in data.get("topics", [])}


def validate_report(report: dict, ws: Path) -> None:
    required = {"schema_version", "report_id", "session_id", "learner_id", "program_id", "started_at", "ended_at", "objective", "topic_evidence", "misconceptions", "project_updates", "blockers", "exact_next_action"}
    missing = sorted(required - set(report))
    if missing: raise SystemExit(f"Session report missing fields: {missing}")
    if report["schema_version"] != "1.0": raise SystemExit("Unsupported session report schema_version")
    # The importer reads these as lists of objects with named fields; validating only
    # the top level let a schema-violating report reach them and raise a raw
    # KeyError/TypeError traceback instead of the module's usual refused-by-name exit.
    for field in ("topic_evidence", "misconceptions", "project_updates", "blockers"):
        if not isinstance(report[field], list): raise SystemExit(f"Session report {field} must be a list")
    for item in report["misconceptions"]:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip()
                                                 for k in ("topic_id", "classification", "evidence", "hypothesis")):
            raise SystemExit("Each misconception needs topic_id, classification, evidence and hypothesis text")
    for item in report["project_updates"]:
        if not isinstance(item, dict) or not isinstance(item.get("project_id"), str) or not item["project_id"].strip():
            raise SystemExit("Each project update needs a project_id")
    profile = load_json(ws / "profile/learner-profile.json")
    if report["learner_id"] != profile.get("learner_id"): raise SystemExit("Session report learner_id does not match workspace")
    data = program(report["program_id"]); known = known_topic_ids(data)
    unknown = sorted({x.get("topic_id") for x in report["topic_evidence"] + report["misconceptions"] if x.get("topic_id") not in known})
    if unknown: raise SystemExit(f"Unknown topic IDs: {unknown}")
    if not report["exact_next_action"].strip(): raise SystemExit("exact_next_action must not be empty")
    for item in report["topic_evidence"]:
        if item.get("stage") not in STAGES or item.get("result") not in RESULTS: raise SystemExit(f"Invalid evidence stage/result for {item.get('topic_id')}")
        score = item.get("score")
        if score is not None and not 0 <= score <= 1: raise SystemExit("Evidence score must be in [0,1]")


def hash_report(report: dict) -> str:
    raw = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def seed(ws: Path) -> dict:
    progress_path = ws / "progress/progress.json"; progress = load_json(progress_path)
    roadmaps = []
    for program_id in PROGRAMS:
        data = program(program_id)
        for topic in data.get("topics", []):
            progress.setdefault("topics", {}).setdefault(topic["id"], {"status": "not-started", "highest_evidence_stage": "none", "evidence_ids": [], "confidence": None, "last_practiced_at": None, "next_review_at": None, "review_required": False, "active_misconception_ids": [], "notes": topic.get("title", "")})
        roadmap = {"schema_version": "1.0", "roadmap_id": f"roadmap-{program_id}", "curriculum_id": program_id, "version": data.get("version", "1.0"), "learner_id": progress.get("learner_id"), "goal_ids": [], "active_topic_id": None, "sequence": [x["id"] for x in data.get("topics", [])], "milestones": [{"id": phase["id"], "title": phase["title"], "topic_ids": phase["topic_ids"], "exit_evidence": [phase.get("exit_gate", "Independent evidence")], "effort_hours": {"optimistic": 0, "expected": 0, "conservative": 0}, "target_date": None, "status": "not-started"} for phase in data.get("phases", [])], "assumptions": ["Initial status is not-started until evidence is imported and confirmed."], "risks": [], "recalibration": {}, "updated_at": utc_now()}
        atomic_write_json(ws / "roadmaps" / f"{program_id}.json", roadmap)
        roadmaps.append(roadmap["roadmap_id"])
    progress["exact_next_action"] = "Choose German or Python and complete the first diagnostic session."
    progress["updated_at"] = utc_now(); atomic_write_json(progress_path, progress)
    return {"topics_seeded": len(progress.get("topics", {})), "roadmaps": roadmaps}


def status_context(ws: Path, program_id: str) -> dict:
    data = program(program_id); progress = load_json(ws / "progress/progress.json"); reviews = load_json(ws / "reviews/review-queue.json"); misconceptions = load_json(ws / "misconceptions/misconception-log.json")
    ids = known_topic_ids(data); active = []
    for tid, state in progress.get("topics", {}).items():
        if tid in ids and state.get("status") not in {"not-started", "mastered"}: active.append({"topic_id": tid, "status": state.get("status"), "highest_evidence_stage": state.get("highest_evidence_stage")})
    return {"program_id": program_id, "roadmap_version": data.get("version"), "exact_next_action": progress.get("exact_next_action"), "active_topics": active[:20], "due_reviews": [x for x in reviews.get("items", []) if x.get("topic_id") in ids and x.get("status") == "due"][:20], "active_misconceptions": [x for x in misconceptions.get("items", []) if x.get("topic_id") in ids and x.get("status") != "resolved"][:20]}


def start_prompt(ws: Path, program_id: str) -> str:
    profile = load_json(ws / "profile/learner-profile.json"); context = status_context(ws, program_id)
    return f"""You are the external tutor for Learning Protocol program `{program_id}`.

Learner ID: `{profile.get('learner_id')}`
Roadmap version: `{context['roadmap_version']}`
Exact next action: {context['exact_next_action']}
Active topics: {json.dumps(context['active_topics'], ensure_ascii=False)}
Due reviews: {json.dumps(context['due_reviews'], ensure_ascii=False)}
Active misconceptions: {json.dumps(context['active_misconceptions'], ensure_ascii=False)}

{asset_teaching_guidance()}

Teach one bounded objective. Require prediction or retrieval before explanation, learner production before correction, and a changed-context check. Track all assistance used. Do not call confidence or an assisted answer mastery. At session close, return JSON only and conform exactly to `schemas/tutor-session-report.schema.json`. Use only topic IDs from `knowledge/{program_id}/program.json`. Set a specific exact_next_action. The repo-connected steward will treat your evaluation as a proposal until the learner confirms it.
"""


def report_template(ws: Path, program_id: str, objective: str, topic_id: str | None) -> dict:
    profile = load_json(ws / "profile/learner-profile.json"); data = program(program_id)
    if topic_id and topic_id not in known_topic_ids(data): raise SystemExit(f"Unknown topic ID: {topic_id}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    next_action = f"Review the {topic_id or program_id} session report and choose one independent follow-up task."
    return {"schema_version": "1.0", "report_id": f"ext-{stamp}-{uuid.uuid4().hex[:8]}", "session_id": f"external-{stamp}", "learner_id": profile.get("learner_id"), "program_id": program_id, "roadmap_version": data.get("version"), "started_at": utc_now(), "ended_at": utc_now(), "objective": objective, "topic_evidence": ([{"topic_id": topic_id, "activity": "", "stage": "recognition", "result": "not-scored", "score": None, "confidence": None, "support_used": [], "learner_output": "", "artifact_path": None, "feedback": "", "recommended_review_days": None}] if topic_id else []), "misconceptions": [], "project_updates": [], "blockers": [], "exact_next_action": next_action, "next_session_objective": next_action, "tutor_identity": "external-ai", "learner_confirmation_note": ""}


def status_for(stage: str, result: str) -> str:
    if result == "fail": return "remediation"
    if result in {"partial", "not-scored"}: return "learning"
    if stage in {"recognition", "recall", "explanation"}: return "learning"
    if stage == "guided-execution": return "guided-practice"
    return "independent-practice"


def import_report(ws: Path, report_path: Path, confirm: bool) -> dict:
    report = load_json(report_path); validate_report(report, ws); digest = hash_report(report)
    lock = ws / ".tutor-handoff.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    except FileExistsError as exc:
        raise SystemExit(f"Another tutor import holds {lock}") from exc
    try:
        ledger_path = ws / "sessions/external-import-ledger.json"
        ledger = load_json(ledger_path) if ledger_path.exists() else {"schema_version": "1.0", "imports": []}
        same_id = next((x for x in ledger["imports"] if x["report_id"] == report["report_id"]), None)
        if same_id and same_id["sha256"] != digest:
            raise SystemExit("report_id already exists with a different SHA-256 digest")
        previous = same_id or next((x for x in ledger["imports"] if x["sha256"] == digest), None)
        if previous and (not confirm or previous.get("confirmed")):
            return {"status": "already-imported", "entry": previous}
        external = ws / "sessions/external"; external.mkdir(parents=True, exist_ok=True)
        if previous:
            entry = previous
        else:
            stored = external / f"{report['report_id']}.json"; shutil.copy2(report_path, stored)
            entry = {"report_id": report["report_id"], "sha256": digest, "stored_path": str(stored.relative_to(ws)), "confirmed": False, "imported_at": utc_now()}
        if not confirm:
            ledger["imports"].append(entry); ledger["updated_at"] = utc_now(); atomic_write_json(ledger_path, ledger)
            return {"status": "stored-as-proposal", "report_id": report["report_id"], "next": "Review the report, then rerun with --confirm."}

        progress_path = ws / "progress/progress.json"; progress = load_json(progress_path)
        reviews_path = ws / "reviews/review-queue.json"; reviews = load_json(reviews_path)
        misconception_path = ws / "misconceptions/misconception-log.json"; misconceptions = load_json(misconception_path)
        projects_path = ws / "projects/project-status.json"; projects = load_json(projects_path) if projects_path.exists() else {"schema_version": "1.0", "learner_id": progress.get("learner_id"), "items": [], "updated_at": utc_now()}
        evidence_ids = []
        for index, item in enumerate(report["topic_evidence"]):
            eid = f"ev-ext-{digest[:10]}-{index:03d}"; evidence_ids.append(eid)
            if not any(x.get("id") == eid for x in progress.get("evidence", [])):
                progress.setdefault("evidence", []).append({"id": eid, "topic_id": item["topic_id"], "stage": item["stage"], "created_at": report["ended_at"], "result": item["result"], "score": item.get("score"), "confidence": item.get("confidence"), "support_used": item.get("support_used", []), "artifact_path": item.get("artifact_path"), "notes": item.get("feedback", ""), "confirmed": True, "source_version": report.get("roadmap_version")})
            topic = progress["topics"][item["topic_id"]]
            if eid not in topic.setdefault("evidence_ids", []): topic["evidence_ids"].append(eid)
            topic["last_practiced_at"] = report["ended_at"]
            if item.get("confidence") is not None: topic["confidence"] = item["confidence"]
            if item["result"] == "pass" and (topic.get("highest_evidence_stage", "none") == "none" or STAGES.index(item["stage"]) > STAGES.index(topic["highest_evidence_stage"])): topic["highest_evidence_stage"] = item["stage"]
            topic["status"] = status_for(item["stage"], item["result"])
            days = item.get("recommended_review_days")
            if days is None: days = 2 if item["result"] == "fail" else 3 if item["result"] == "partial" else 7
            due = (datetime.now(timezone.utc) + timedelta(days=days)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            topic["next_review_at"] = due; topic["review_required"] = True
            rid = f"rev-ext-{digest[:10]}-{index:03d}"
            if not any(x.get("id") == rid for x in reviews.get("items", [])):
                reviews.setdefault("items", []).append({"id": rid, "topic_id": item["topic_id"], "outcome_id": None, "prompt_type": "changed-context retrieval", "cue": item.get("activity", "Review the session objective"), "answer_reference": item.get("artifact_path"), "due_at": due, "interval_days": days, "ease": 2.5, "repetitions": 0, "last_quality": None, "status": "scheduled", "tags": ["external-tutor", report["program_id"]]})
        for index, item in enumerate(report["misconceptions"]):
            mid = f"mis-ext-{digest[:10]}-{index:03d}"
            if not any(x.get("id") == mid for x in misconceptions.get("items", [])):
                misconceptions.setdefault("items", []).append({"id": mid, "topic_id": item["topic_id"], "classification": item["classification"], "evidence": item["evidence"], "hypothesis": item["hypothesis"], "remediation_used": item.get("remediation", []), "follow_up_item_ids": [], "status": "active", "created_at": utc_now(), "resolved_at": None, "next_review_at": None})
                progress["topics"][item["topic_id"]].setdefault("active_misconception_ids", []).append(mid)
        by_id = {x.get("project_id"): x for x in projects.get("items", [])}
        for item in report["project_updates"]: by_id[item["project_id"]] = {**by_id.get(item["project_id"], {}), **item, "updated_at": utc_now(), "source_report_id": report["report_id"]}
        projects["items"] = list(by_id.values()); projects["updated_at"] = utc_now()
        progress["active_track_id"] = report["program_id"]; progress["exact_next_action"] = report["exact_next_action"]; progress["updated_at"] = utc_now()
        reviews["updated_at"] = utc_now(); misconceptions["updated_at"] = utc_now()
        receipt = {"schema_version": "1.0", "session_id": report["session_id"], "learner_id": report["learner_id"], "track_id": report["program_id"], "topic_ids": [x["topic_id"] for x in report["topic_evidence"]], "started_at": report["started_at"], "ended_at": report["ended_at"], "objective": report["objective"], "evidence_ids": evidence_ids, "status_changes": [], "misconception_changes": report["misconceptions"], "review_changes": [], "artifacts": [x.get("artifact_path") for x in report["topic_evidence"] if x.get("artifact_path")], "blockers": report["blockers"], "exact_next_action": report["exact_next_action"], "source_report_id": report["report_id"]}
        atomic_write_json(progress_path, progress); atomic_write_json(reviews_path, reviews); atomic_write_json(misconception_path, misconceptions); atomic_write_json(projects_path, projects); atomic_write_json(ws / "sessions" / f"{report['session_id']}.json", receipt)
        entry["confirmed"] = True; entry["confirmed_at"] = utc_now()
        if not previous: ledger["imports"].append(entry)
        ledger["updated_at"] = utc_now(); atomic_write_json(ledger_path, ledger)
        return {"status": "confirmed-and-applied", "report_id": report["report_id"], "evidence_ids": evidence_ids, "exact_next_action": report["exact_next_action"]}
    finally:
        try: lock.unlink()
        except FileNotFoundError: pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--workspace", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed-programs")
    p = sub.add_parser("start-prompt"); p.add_argument("--program", required=True, choices=PROGRAMS); p.add_argument("--output", type=Path)
    p = sub.add_parser("report-template"); p.add_argument("--program", required=True, choices=PROGRAMS); p.add_argument("--objective", required=True); p.add_argument("--topic-id"); p.add_argument("--output", type=Path, required=True)
    p = sub.add_parser("import-report"); p.add_argument("--report", type=Path, required=True); p.add_argument("--confirm", action="store_true")
    args = parser.parse_args(); ws = require_workspace(args.workspace)
    if args.command == "seed-programs": result = seed(ws)
    elif args.command == "start-prompt":
        text = start_prompt(ws, args.program)
        if args.output: args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(text, encoding="utf-8"); result = {"output": str(args.output)}
        else: print(text, end=""); return 0
    elif args.command == "report-template":
        result = report_template(ws, args.program, args.objective, args.topic_id); args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"); result = {"output": str(args.output)}
    else: result = import_report(ws, args.report, args.confirm)
    print(json.dumps(result, ensure_ascii=False, indent=2)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
