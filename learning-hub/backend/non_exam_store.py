"""Persistence for non-exam assessment workspaces and practice sessions."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

import metrics_store


_DDL = """
CREATE TABLE IF NOT EXISTS non_exam_projects (
 module_code TEXT PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 data_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS non_exam_milestones (
 id INTEGER PRIMARY KEY AUTOINCREMENT, module_code TEXT NOT NULL,
 milestone_id TEXT NOT NULL, step_id TEXT NOT NULL DEFAULT '', title TEXT NOT NULL,
 position INTEGER NOT NULL DEFAULT 0, completed INTEGER NOT NULL DEFAULT 0,
 updated_at TEXT NOT NULL, UNIQUE(module_code,milestone_id,step_id),
 FOREIGN KEY(module_code) REFERENCES non_exam_projects(module_code) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS non_exam_checklist_items (
 id INTEGER PRIMARY KEY AUTOINCREMENT, module_code TEXT NOT NULL, item_id TEXT NOT NULL,
 title TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0, evidence_note TEXT NOT NULL DEFAULT '',
 updated_at TEXT NOT NULL, UNIQUE(module_code,item_id),
 FOREIGN KEY(module_code) REFERENCES non_exam_projects(module_code) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS non_exam_rubric_evaluations (
 id TEXT PRIMARY KEY, module_code TEXT NOT NULL, evaluator TEXT NOT NULL,
 criterion_scores_json TEXT NOT NULL, feedback_md TEXT NOT NULL DEFAULT '',
 weighted_score REAL NOT NULL, pass_floor REAL NOT NULL, passed INTEGER NOT NULL,
 created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_non_exam_rubric_module ON non_exam_rubric_evaluations(module_code,created_at);
CREATE TABLE IF NOT EXISTS oral_rehearsal_sessions (
 id TEXT PRIMARY KEY, module_code TEXT NOT NULL, started_at TEXT NOT NULL,
 duration_seconds INTEGER NOT NULL, target_seconds INTEGER NOT NULL,
 notes TEXT NOT NULL DEFAULT '', prompts_json TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_oral_rehearsal_module ON oral_rehearsal_sessions(module_code,started_at);
"""

_DDL_LOCK = threading.RLock()
_DDL_PATHS: set[str] = set()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _connect(db_path=None) -> sqlite3.Connection:
    conn = metrics_store.connect(db_path)
    try:
        path = str(conn.execute("PRAGMA database_list").fetchone()[2])
        key = path or str(db_path or "<default>")
        with _DDL_LOCK:
            if key not in _DDL_PATHS:
                conn.executescript(_DDL)
                conn.commit()
                _DDL_PATHS.add(key)
    except Exception:
        conn.close()
        raise
    return conn


def ensure_project_initialized(module_code: str, *, db_path=None) -> dict[str, Any]:
    code = str(module_code).strip().upper()
    if not code:
        raise ValueError("module_code is required")
    now = _now()
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT OR IGNORE INTO non_exam_projects(module_code,created_at,updated_at,data_json) VALUES(?,?,?,'{}')", (code, now, now))
        # Seed a usable default workflow once. Portfolio order is an explicit gate.
        existing = conn.execute("SELECT COUNT(*) FROM non_exam_milestones WHERE module_code=?", (code,)).fetchone()[0]
        if not existing:
            try:
                from non_exam_engine import NON_EXAM_MODULES
                assessment = NON_EXAM_MODULES.get(code, {}).get("assessment_type", "")
            except ImportError:
                assessment = ""
            if assessment == "Portfolio":
                milestones = [("phase_1", "Conception phase", 1), ("phase_2", "Development/reflection phase", 2), ("phase_3", "Finalization phase", 3)]
            else:
                milestones = [("plan", "Plan and requirements", 1), ("draft", "Create and review draft", 2), ("final", "Finalize and submit", 3)]
            conn.executemany("INSERT OR IGNORE INTO non_exam_milestones(module_code,milestone_id,title,position,updated_at) VALUES(?,?,?,?,?)", [(code, mid, title, pos, now) for mid, title, pos in milestones])
        checklist_count = conn.execute("SELECT COUNT(*) FROM non_exam_checklist_items WHERE module_code=?", (code,)).fetchone()[0]
        if not checklist_count:
            checklist = [("assignment_reviewed", "Confirm module assignment-specific requirements"), ("citations_checked", "Check citations and reference list"), ("affidavit_ready", "Complete IU electronic Affidavit in myCampus before submission")]
            conn.executemany("INSERT OR IGNORE INTO non_exam_checklist_items(module_code,item_id,title,updated_at) VALUES(?,?,?,?)", [(code, iid, title, now) for iid, title in checklist])
        conn.commit()
    finally:
        conn.close()
    return get_workspace(code, db_path=db_path)


def get_workspace(module_code: str, *, db_path=None) -> dict[str, Any]:
    code = str(module_code).strip().upper()
    conn = _connect(db_path)
    try:
        project = conn.execute("SELECT * FROM non_exam_projects WHERE module_code=?", (code,)).fetchone()
        if project is None:
            conn.close()
            ensure_project_initialized(code, db_path=db_path)
            return get_workspace(code, db_path=db_path)
        data = json.loads(project["data_json"] or "{}")
        milestones = [dict(r) for r in conn.execute("SELECT milestone_id,step_id,title,position,completed,updated_at FROM non_exam_milestones WHERE module_code=? ORDER BY position,id", (code,))]
        checklist = [dict(r) for r in conn.execute("SELECT item_id,title,completed,evidence_note,updated_at FROM non_exam_checklist_items WHERE module_code=? ORDER BY id", (code,))]
        rubric_count = conn.execute("SELECT COUNT(*) FROM non_exam_rubric_evaluations WHERE module_code=?", (code,)).fetchone()[0]
        oral_count = conn.execute("SELECT COUNT(*) FROM oral_rehearsal_sessions WHERE module_code=?", (code,)).fetchone()[0]
        parents = [row for row in milestones if not row["step_id"]]
        return {**data, "module_code": code, "created_at": project["created_at"], "updated_at": project["updated_at"], "milestones": milestones, "checklist_items": checklist, "stats": {"milestone_count": len(parents), "completed_milestones": sum(r["completed"] for r in parents), "checklist_count": len(checklist), "completed_checklist_items": sum(r["completed"] for r in checklist), "rubric_evaluations": rubric_count, "oral_rehearsal_sessions": oral_count}}
    finally:
        try: conn.close()
        except Exception: pass


def ensure_milestone_steps(module_code: str, steps: dict, *, db_path=None) -> None:
    code = str(module_code).strip().upper()
    workspace = get_workspace(code, db_path=db_path)
    existing = {(row["milestone_id"], row["step_id"]) for row in workspace["milestones"]}
    pending = [(code, parent["milestone_id"], step_id, title, parent["position"], _now())
               for parent in workspace["milestones"] if not parent["step_id"]
               for step_id, title in steps.get(parent["milestone_id"], ())
               if (parent["milestone_id"], step_id) not in existing]
    if pending:
        conn = _connect(db_path)
        try:
            with conn:
                conn.executemany("""INSERT OR IGNORE INTO non_exam_milestones
                    (module_code,milestone_id,step_id,title,position,updated_at) VALUES(?,?,?,?,?,?)""", pending)
        finally:
            conn.close()


def update_project(module_code: str, patch: dict[str, Any], *, db_path=None) -> dict[str, Any]:
    if not isinstance(patch, dict):
        raise ValueError("patch must be a mapping")
    code = str(module_code).strip().upper()
    ensure_project_initialized(code, db_path=db_path)
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT data_json FROM non_exam_projects WHERE module_code=?", (code,)).fetchone()
        data = json.loads(row[0] or "{}")
        data.update(patch)
        conn.execute("UPDATE non_exam_projects SET data_json=?,updated_at=? WHERE module_code=?", (json.dumps(data, ensure_ascii=False), _now(), code))
        conn.commit()
    finally: conn.close()
    return get_workspace(code, db_path=db_path)


def toggle_milestone(module_code: str, milestone_id: str, *, step_id=None, db_path=None) -> dict[str, Any]:
    code, mid, sid = str(module_code).strip().upper(), str(milestone_id).strip(), str(step_id or "")
    ensure_project_initialized(code, db_path=db_path)
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT completed FROM non_exam_milestones WHERE module_code=? AND milestone_id=? AND step_id=?", (code, mid, sid)).fetchone()
        if row is None:
            raise KeyError(f"Unknown milestone: {mid}")
        if mid in {"phase_2", "phase_3"} and not row[0]:
            prior = "phase_1" if mid == "phase_2" else "phase_2"
            completed = conn.execute("SELECT completed FROM non_exam_milestones WHERE module_code=? AND milestone_id=? AND step_id=''", (code, prior)).fetchone()
            if completed is not None and not completed[0]:
                raise ValueError("PebblePad portfolio phases must be completed in order")
        if mid in {"phase_1", "phase_2"} and row[0]:
            later = "phase_2" if mid == "phase_1" else "phase_3"
            completed = conn.execute("SELECT completed FROM non_exam_milestones WHERE module_code=? AND milestone_id=? AND step_id=''", (code, later)).fetchone()
            if completed is not None and completed[0]:
                raise ValueError("Complete PebblePad phases must be reopened in reverse order")
        conn.execute("UPDATE non_exam_milestones SET completed=?,updated_at=? WHERE module_code=? AND milestone_id=? AND step_id=?", (0 if row[0] else 1, _now(), code, mid, sid))
        conn.commit()
    finally: conn.close()
    return get_workspace(code, db_path=db_path)


def toggle_checklist_item(module_code: str, item_id: str, *, evidence_note=None, db_path=None) -> dict[str, Any]:
    code, iid = str(module_code).strip().upper(), str(item_id).strip()
    ensure_project_initialized(code, db_path=db_path)
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT completed,evidence_note FROM non_exam_checklist_items WHERE module_code=? AND item_id=?", (code, iid)).fetchone()
        if row is None:
            raise KeyError(f"Unknown checklist item: {iid}")
        note = row["evidence_note"] if evidence_note is None else str(evidence_note)
        conn.execute("UPDATE non_exam_checklist_items SET completed=?,evidence_note=?,updated_at=? WHERE module_code=? AND item_id=?", (0 if row["completed"] else 1, note, _now(), code, iid))
        conn.commit()
    finally: conn.close()
    return get_workspace(code, db_path=db_path)


def save_rubric_evaluation(module_code: str, evaluator: str, criterion_scores: dict[str, Any], feedback_md: str, weighted_score: float, pass_floor: float, *, db_path=None) -> dict[str, Any]:
    import uuid
    code = str(module_code).strip().upper(); now = _now(); ident = uuid.uuid4().hex
    conn = _connect(db_path)
    try:
        conn.execute("INSERT INTO non_exam_rubric_evaluations(id,module_code,evaluator,criterion_scores_json,feedback_md,weighted_score,pass_floor,passed,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (ident, code, str(evaluator), json.dumps(criterion_scores, ensure_ascii=False), str(feedback_md), float(weighted_score), float(pass_floor), int(float(weighted_score) >= float(pass_floor)), now))
        conn.commit()
    finally: conn.close()
    return {"id": ident, "module_code": code, "evaluator": str(evaluator), "criterion_scores": criterion_scores, "feedback_md": str(feedback_md), "weighted_score": float(weighted_score), "pass_floor": float(pass_floor), "passed": float(weighted_score) >= float(pass_floor), "created_at": now}


def save_oral_rehearsal(module_code: str, duration_seconds: int, *, target_seconds: int = 900, notes: str = "", prompts=None, started_at: str | None = None, db_path=None) -> dict[str, Any]:
    import uuid
    code = str(module_code).strip().upper()
    if int(duration_seconds) < 0 or int(target_seconds) <= 0:
        raise ValueError("duration_seconds must be non-negative and target_seconds positive")
    started = started_at or _now(); ident = uuid.uuid4().hex; prompt_list = list(prompts or [])
    conn = _connect(db_path)
    try:
        conn.execute("INSERT INTO oral_rehearsal_sessions(id,module_code,started_at,duration_seconds,target_seconds,notes,prompts_json) VALUES(?,?,?,?,?,?,?)", (ident, code, started, int(duration_seconds), int(target_seconds), str(notes), json.dumps(prompt_list, ensure_ascii=False)))
        conn.commit()
    finally: conn.close()
    return {"id": ident, "module_code": code, "started_at": started, "duration_seconds": int(duration_seconds), "target_seconds": int(target_seconds), "notes": str(notes), "prompts": prompt_list}
