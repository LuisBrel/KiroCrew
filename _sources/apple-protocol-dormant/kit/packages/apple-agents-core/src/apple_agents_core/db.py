from __future__ import annotations

import json
import os
import shutil
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .errors import AgentSystemError, PolicyViolationError
from .models import ApprovalState, RunState, TaskSpec, TaskState
from .state_machine import validate_transition

SCHEMA_VERSION = 2

MIGRATION_001 = r"""
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    feature TEXT NOT NULL,
    state TEXT NOT NULL,
    iteration INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT NOT NULL,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    role TEXT NOT NULL,
    state TEXT NOT NULL,
    file_scopes_json TEXT NOT NULL,
    acceptance_json TEXT NOT NULL,
    tests_json TEXT NOT NULL,
    retry_count INTEGER NOT NULL DEFAULT 0,
    destructive INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (run_id, id)
);
CREATE TABLE IF NOT EXISTS task_dependencies (
    run_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    depends_on TEXT NOT NULL,
    PRIMARY KEY (run_id, task_id, depends_on),
    FOREIGN KEY (run_id, task_id) REFERENCES tasks(run_id, id) ON DELETE CASCADE,
    FOREIGN KEY (run_id, depends_on) REFERENCES tasks(run_id, id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    provider TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assignments (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    assigned_at TEXT NOT NULL,
    released_at TEXT,
    FOREIGN KEY (run_id, task_id) REFERENCES tasks(run_id, id),
    FOREIGN KEY (agent_id) REFERENCES agents(id)
);
CREATE TABLE IF NOT EXISTS worktrees (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT,
    path TEXT NOT NULL,
    branch TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS file_ownership (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    path_pattern TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS handoffs (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    implementer_agent_id TEXT NOT NULL,
    reviewer_agent_id TEXT NOT NULL,
    status TEXT NOT NULL,
    findings_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK (implementer_agent_id <> reviewer_agent_id)
);
CREATE TABLE IF NOT EXISTS test_runs (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT,
    command TEXT NOT NULL,
    status TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoints (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    iteration INTEGER NOT NULL,
    path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS risks (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    title TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    action TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    state TEXT NOT NULL,
    requested_by TEXT NOT NULL,
    decided_by TEXT,
    expires_at TEXT NOT NULL,
    consumed_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS budget_ledger_entries (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_amount REAL,
    cost_currency TEXT,
    wall_seconds REAL NOT NULL,
    tool_calls INTEGER NOT NULL,
    retry_count INTEGER NOT NULL,
    provider TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS context_summaries (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT,
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tool_invocations (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    task_id TEXT,
    tool_name TEXT NOT NULL,
    status TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    output_summary TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT
);
CREATE TABLE IF NOT EXISTS security_events (
    id TEXT PRIMARY KEY,
    run_id TEXT,
    severity TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_events (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    run_id TEXT,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_run_state ON tasks(run_id, state);
CREATE INDEX IF NOT EXISTS idx_audit_run_sequence ON audit_events(run_id, sequence);
CREATE INDEX IF NOT EXISTS idx_approvals_run_state ON approvals(run_id, state);
"""


def now_text() -> str:
    return datetime.now(UTC).isoformat()


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA synchronous = FULL")
        connection.execute("PRAGMA busy_timeout = 5000")
        connection.execute("PRAGMA trusted_schema = OFF")
        return connection

    @contextmanager
    def transaction(self, *, immediate: bool = True) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
            yield connection
            if connection.in_transaction:
                connection.execute("COMMIT")
        except Exception:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    def migrate(self) -> None:
        with self.transaction() as connection:
            for statement in MIGRATION_001.split(";"):
                if statement.strip():
                    connection.execute(statement)
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(runs)")}
            if "execution_mode" not in columns:
                connection.execute("ALTER TABLE runs ADD COLUMN execution_mode TEXT NOT NULL DEFAULT 'UNVERIFIED'")
            row = connection.execute("SELECT MAX(version) AS version FROM schema_migrations").fetchone()
            current = row["version"] if row and row["version"] is not None else 0
            if current < SCHEMA_VERSION:
                connection.execute(
                    "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                    (SCHEMA_VERSION, now_text()),
                )
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def audit(
        self,
        connection: sqlite3.Connection,
        *,
        run_id: str | None,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any] | None = None,
    ) -> str:
        event_id = str(uuid.uuid4())
        connection.execute(
            "INSERT INTO audit_events(id, run_id, actor, action, entity_type, entity_id, payload_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (event_id, run_id, actor, action, entity_type, entity_id, json.dumps(payload or {}, sort_keys=True), now_text()),
        )
        return event_id

    def create_project(self, name: str, root_path: Path) -> str:
        project_id = str(uuid.uuid4())
        with self.transaction() as connection:
            existing = connection.execute("SELECT id FROM projects WHERE root_path = ?", (str(root_path.resolve()),)).fetchone()
            if existing:
                return str(existing["id"])
            connection.execute(
                "INSERT INTO projects(id, name, root_path, created_at) VALUES (?, ?, ?, ?)",
                (project_id, name, str(root_path.resolve()), now_text()),
            )
            self.audit(connection, run_id=None, actor="system", action="project.create", entity_type="project", entity_id=project_id, payload={"name": name})
        return project_id

    def create_run(self, project_id: str, feature: str, execution_mode: str = "UNVERIFIED") -> str:
        run_id = str(uuid.uuid4())
        timestamp = now_text()
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO runs(id, project_id, feature, state, created_at, updated_at, execution_mode) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (run_id, project_id, feature, RunState.INITIALIZING.value, timestamp, timestamp, execution_mode),
            )
            self.audit(connection, run_id=run_id, actor="system", action="run.create", entity_type="run", entity_id=run_id, payload={"feature": feature})
        return run_id

    def get_run(self, run_id: str) -> dict[str, Any]:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise AgentSystemError("RUN_NOT_FOUND", f"Run {run_id} does not exist")
        return dict(row)

    def list_runs(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM runs ORDER BY created_at DESC LIMIT ? OFFSET ?", (limit, offset)
            ).fetchall()
        return [dict(row) for row in rows]

    def transition_run(self, run_id: str, requested: RunState, actor: str = "system") -> None:
        with self.transaction() as connection:
            row = connection.execute("SELECT state FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                raise AgentSystemError("RUN_NOT_FOUND", f"Run {run_id} does not exist")
            current = RunState(row["state"])
            validate_transition("run", current, requested)
            connection.execute("UPDATE runs SET state = ?, updated_at = ? WHERE id = ?", (requested.value, now_text(), run_id))
            self.audit(connection, run_id=run_id, actor=actor, action="run.transition", entity_type="run", entity_id=run_id, payload={"from": current.value, "to": requested.value})

    def set_iteration(self, run_id: str, iteration: int) -> None:
        with self.transaction() as connection:
            connection.execute("UPDATE runs SET iteration = ?, updated_at = ? WHERE id = ?", (iteration, now_text(), run_id))
            self.audit(connection, run_id=run_id, actor="scheduler", action="run.iteration", entity_type="run", entity_id=run_id, payload={"iteration": iteration})

    def add_task(self, run_id: str, task: TaskSpec, initial_state: TaskState) -> None:
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO tasks(id, run_id, title, role, state, file_scopes_json, acceptance_json, tests_json, destructive, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (task.id, run_id, task.title, task.role, initial_state.value, json.dumps(task.file_scopes), json.dumps(task.acceptance_criteria), json.dumps(task.required_tests), int(task.destructive), now_text()),
            )
            for dependency in task.dependencies:
                connection.execute(
                    "INSERT INTO task_dependencies(run_id, task_id, depends_on) VALUES (?, ?, ?)",
                    (run_id, task.id, dependency),
                )
            for pattern in task.file_scopes:
                connection.execute(
                    "INSERT INTO file_ownership(id, run_id, task_id, mode, path_pattern, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), run_id, task.id, "exclusive", pattern, now_text()),
                )
            self.audit(connection, run_id=run_id, actor="planner", action="task.create", entity_type="task", entity_id=task.id, payload=task.model_dump())

    def list_tasks(self, run_id: str) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM tasks WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()
        result: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            for field in ("file_scopes_json", "acceptance_json", "tests_json"):
                item[field.removesuffix("_json")] = json.loads(item.pop(field))
            result.append(item)
        return result

    def get_task(self, run_id: str, task_id: str) -> dict[str, Any]:
        tasks = [task for task in self.list_tasks(run_id) if task["id"] == task_id]
        if not tasks:
            raise AgentSystemError("TASK_NOT_FOUND", f"Task {task_id} does not exist in run {run_id}")
        return tasks[0]

    def dependencies(self, run_id: str) -> dict[str, list[str]]:
        with self.connect() as connection:
            rows = connection.execute("SELECT task_id, depends_on FROM task_dependencies WHERE run_id = ?", (run_id,)).fetchall()
        result: dict[str, list[str]] = {}
        for row in rows:
            result.setdefault(row["task_id"], []).append(row["depends_on"])
        return result

    def transition_task(self, run_id: str, task_id: str, requested: TaskState, actor: str) -> None:
        with self.transaction() as connection:
            row = connection.execute("SELECT state FROM tasks WHERE run_id = ? AND id = ?", (run_id, task_id)).fetchone()
            if row is None:
                raise AgentSystemError("TASK_NOT_FOUND", f"Task {task_id} does not exist")
            current = TaskState(row["state"])
            validate_transition("task", current, requested)
            connection.execute("UPDATE tasks SET state = ?, updated_at = ? WHERE run_id = ? AND id = ?", (requested.value, now_text(), run_id, task_id))
            self.audit(connection, run_id=run_id, actor=actor, action="task.transition", entity_type="task", entity_id=task_id, payload={"from": current.value, "to": requested.value})

    def increment_retry(self, run_id: str, task_id: str) -> int:
        with self.transaction() as connection:
            connection.execute("UPDATE tasks SET retry_count = retry_count + 1, updated_at = ? WHERE run_id = ? AND id = ?", (now_text(), run_id, task_id))
            row = connection.execute("SELECT retry_count FROM tasks WHERE run_id = ? AND id = ?", (run_id, task_id)).fetchone()
            assert row is not None
            retries = int(row["retry_count"])
            self.audit(connection, run_id=run_id, actor="scheduler", action="task.retry", entity_type="task", entity_id=task_id, payload={"retry_count": retries})
        return retries

    def register_agent(self, agent_id: str, role: str, provider: str) -> None:
        with self.transaction() as connection:
            connection.execute(
                "INSERT OR IGNORE INTO agents(id, role, provider, created_at) VALUES (?, ?, ?, ?)",
                (agent_id, role, provider, now_text()),
            )

    def assign(self, run_id: str, task_id: str, agent_id: str) -> str:
        assignment_id = str(uuid.uuid4())
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO assignments(id, run_id, task_id, agent_id, assigned_at) VALUES (?, ?, ?, ?, ?)",
                (assignment_id, run_id, task_id, agent_id, now_text()),
            )
            self.audit(connection, run_id=run_id, actor="scheduler", action="task.assign", entity_type="task", entity_id=task_id, payload={"agent_id": agent_id})
        return assignment_id

    def record_handoff(self, run_id: str, task_id: str, agent_id: str, payload: dict[str, Any]) -> str:
        handoff_id = str(uuid.uuid4())
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO handoffs(id, run_id, task_id, agent_id, payload_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (handoff_id, run_id, task_id, agent_id, json.dumps(payload, sort_keys=True), now_text()),
            )
            self.audit(connection, run_id=run_id, actor=agent_id, action="handoff.create", entity_type="handoff", entity_id=handoff_id, payload={"task_id": task_id})
        return handoff_id

    def list_handoffs(self, run_id: str) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM handoffs WHERE run_id = ? ORDER BY created_at", (run_id,)).fetchall()
        return [{**dict(row), "payload": json.loads(row["payload_json"])} for row in rows]

    def record_review(
        self, run_id: str, task_id: str, implementer: str, reviewer: str,
        status: str, findings: list[dict[str, Any]],
    ) -> str:
        if implementer == reviewer:
            raise PolicyViolationError("SELF_APPROVAL_FORBIDDEN", "Implementer and reviewer must be different agents")
        review_id = str(uuid.uuid4())
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO reviews(id, run_id, task_id, implementer_agent_id, reviewer_agent_id, status, findings_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (review_id, run_id, task_id, implementer, reviewer, status, json.dumps(findings, sort_keys=True), now_text()),
            )
            self.audit(connection, run_id=run_id, actor=reviewer, action="review.record", entity_type="review", entity_id=review_id, payload={"task_id": task_id, "status": status})
        return review_id

    def list_reviews(self, run_id: str) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM reviews WHERE run_id = ? ORDER BY created_at", (run_id,)).fetchall()
        return [{**dict(row), "findings": json.loads(row["findings_json"])} for row in rows]

    def request_approval(
        self, run_id: str, action: str, scope: dict[str, Any], requested_by: str,
        ttl_minutes: int = 60,
    ) -> str:
        approval_id = str(uuid.uuid4())
        expires = (datetime.now(UTC) + timedelta(minutes=ttl_minutes)).isoformat()
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO approvals(id, run_id, action, scope_json, state, requested_by, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (approval_id, run_id, action, json.dumps(scope, sort_keys=True), ApprovalState.PENDING.value, requested_by, expires, now_text()),
            )
            self.audit(connection, run_id=run_id, actor=requested_by, action="approval.request", entity_type="approval", entity_id=approval_id, payload={"action": action, "scope": scope})
        return approval_id

    def list_approvals(self, run_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM approvals"
        params: tuple[Any, ...] = ()
        if run_id:
            query += " WHERE run_id = ?"
            params = (run_id,)
        query += " ORDER BY created_at DESC"
        with self.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [{**dict(row), "scope": json.loads(row["scope_json"])} for row in rows]

    def decide_approval(self, approval_id: str, approve: bool, actor: str) -> None:
        with self.transaction() as connection:
            row = connection.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
            if row is None:
                raise AgentSystemError("APPROVAL_NOT_FOUND", f"Approval {approval_id} does not exist")
            if row["state"] != ApprovalState.PENDING.value:
                raise PolicyViolationError("APPROVAL_NOT_PENDING", "Approval has already been decided or consumed")
            if datetime.fromisoformat(row["expires_at"]) <= datetime.now(UTC):
                connection.execute("UPDATE approvals SET state = ? WHERE id = ?", (ApprovalState.EXPIRED.value, approval_id))
                raise PolicyViolationError("APPROVAL_EXPIRED", "Approval has expired")
            state = ApprovalState.APPROVED if approve else ApprovalState.REJECTED
            connection.execute("UPDATE approvals SET state = ?, decided_by = ? WHERE id = ?", (state.value, actor, approval_id))
            self.audit(connection, run_id=row["run_id"], actor=actor, action="approval.decide", entity_type="approval", entity_id=approval_id, payload={"state": state.value})

    def consume_approval(self, approval_id: str, action: str, scope: dict[str, Any]) -> None:
        with self.transaction() as connection:
            row = connection.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone()
            if row is None or row["state"] != ApprovalState.APPROVED.value:
                raise PolicyViolationError("APPROVAL_REQUIRED", "A valid approved action is required")
            if datetime.fromisoformat(row["expires_at"]) <= datetime.now(UTC):
                raise PolicyViolationError("APPROVAL_EXPIRED", "Approval expired before execution")
            if row["action"] != action or json.loads(row["scope_json"]) != scope:
                raise PolicyViolationError("APPROVAL_SCOPE_MISMATCH", "Approval does not match the requested action and scope")
            connection.execute("UPDATE approvals SET state = ?, consumed_at = ? WHERE id = ?", (ApprovalState.CONSUMED.value, now_text(), approval_id))
            self.audit(connection, run_id=row["run_id"], actor="system", action="approval.consume", entity_type="approval", entity_id=approval_id, payload={"action": action})

    def record_usage(self, run_id: str, task_id: str | None, provider: str, usage: dict[str, Any]) -> None:
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO budget_ledger_entries(id, run_id, task_id, input_tokens, output_tokens, cost_amount, cost_currency, wall_seconds, tool_calls, retry_count, provider, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), run_id, task_id, usage.get("input_tokens"), usage.get("output_tokens"), usage.get("cost_amount"), usage.get("cost_currency"), usage.get("wall_seconds", 0), usage.get("tool_calls", 0), usage.get("retries", 0), provider, now_text()),
            )

    def budget_totals(self, run_id: str) -> dict[str, Any]:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT SUM(input_tokens) input_tokens, SUM(output_tokens) output_tokens, SUM(cost_amount) cost_amount, SUM(wall_seconds) wall_seconds, SUM(tool_calls) tool_calls, SUM(retry_count) retries FROM budget_ledger_entries WHERE run_id = ?",
                (run_id,),
            ).fetchone()
        return dict(row) if row else {}

    def add_checkpoint(self, run_id: str, iteration: int, path: Path, digest: str) -> str:
        checkpoint_id = str(uuid.uuid4())
        with self.transaction() as connection:
            connection.execute(
                "INSERT INTO checkpoints(id, run_id, iteration, path, sha256, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (checkpoint_id, run_id, iteration, str(path), digest, now_text()),
            )
            self.audit(connection, run_id=run_id, actor="scheduler", action="checkpoint.create", entity_type="checkpoint", entity_id=checkpoint_id, payload={"iteration": iteration, "sha256": digest})
        return checkpoint_id

    def list_checkpoints(self, run_id: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT * FROM checkpoints"
        params: tuple[Any, ...] = ()
        if run_id:
            query += " WHERE run_id = ?"
            params = (run_id,)
        query += " ORDER BY created_at DESC"
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]

    def authorize_plan_run(self, run_id: str, scope: dict[str, Any]) -> None:
        """A plan grant covers a bounded run, including resume, only until expiry.

        Recheck the immutable plan, policy and workspace binding at every cycle.
        Generic consume_approval remains strictly single-use.
        """
        with self.transaction() as connection:
            rows = connection.execute(
                "SELECT * FROM approvals WHERE run_id = ? AND action = 'plan.execute' "
                "AND state IN ('APPROVED','CONSUMED') ORDER BY created_at DESC", (run_id,)
            ).fetchall()
            for row in rows:
                if json.loads(row["scope_json"]) != scope:
                    continue
                if datetime.fromisoformat(row["expires_at"]) <= datetime.now(UTC):
                    continue
                if row["state"] == "APPROVED":
                    connection.execute("UPDATE approvals SET state = 'CONSUMED', consumed_at = ? WHERE id = ?", (now_text(), row["id"]))
                    self.audit(connection, run_id=run_id, actor="system", action="approval.consume", entity_type="approval", entity_id=row["id"], payload={"action": "plan.execute"})
                return
        raise PolicyViolationError("PLAN_APPROVAL_REQUIRED", "A current approval for this exact plan, workspace and policy is required")

    def restore_database_snapshot(self, snapshot: Path) -> None:
        if not snapshot.is_file() or snapshot.resolve() == self.path.resolve():
            raise AgentSystemError("SNAPSHOT_NOT_FOUND", "A separate database snapshot is required")
        # SQLite backup handles WAL correctly; replacing the main file does not.
        with sqlite3.connect(f"{snapshot.resolve().as_uri()}?mode=ro", uri=True) as source:
            check = source.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise AgentSystemError("INVALID_SNAPSHOT", "Snapshot failed SQLite integrity check")
            target = self.connect()
            try:
                source.backup(target)
            finally:
                target.close()
        self.migrate()
        with self.transaction() as connection:
            # Restoring data never restores authority to execute an old action.
            connection.execute("UPDATE approvals SET state = 'EXPIRED' WHERE state IN ('PENDING','APPROVED','CONSUMED')")
            self.audit(connection, run_id=None, actor="recovery", action="snapshot.restore", entity_type="database", entity_id="local", payload={"approvals_invalidated": True})

    def dashboard_snapshot(self, run_id: str | None) -> dict[str, Any]:
        """One read transaction, one wire contract for the GUI and CLI."""
        result: dict[str, Any] = {
            "schema_version": 1, "project": None, "run": None, "tasks": [],
            "approvals": [], "risks": [], "decisions": [], "checkpoints": [],
            "audit": [], "handoffs": [], "reviews": [], "tests": [], "budgets": {},
            "readiness": {"ready": False, "reason": "NO_RUN"},
        }
        if not self.path.is_file() or not run_id:
            return result
        with self.transaction(immediate=False) as connection:
            run = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if run is None:
                raise AgentSystemError("RUN_NOT_FOUND", "Selected run does not exist")
            result["run"] = {"execution_mode": "UNVERIFIED", **dict(run)}
            project = connection.execute("SELECT name FROM projects WHERE id = ?", (run["project_id"],)).fetchone()
            result["project"] = dict(project) if project else None
            for table, key in (("tasks", "tasks"), ("approvals", "approvals"), ("risks", "risks"), ("decisions", "decisions"), ("checkpoints", "checkpoints"), ("handoffs", "handoffs"), ("reviews", "reviews"), ("test_runs", "tests")):
                # Table identifiers are from this closed, literal list.
                rows = connection.execute(f"SELECT * FROM {table} WHERE run_id = ?", (run_id,)).fetchall()
                records = []
                for row in rows:
                    item = dict(row)
                    for field in list(item):
                        if field.endswith("_json"):
                            item[field.removesuffix("_json")] = json.loads(item.pop(field))
                    if table == "approvals" and item["state"] in ("PENDING", "APPROVED", "CONSUMED") and datetime.fromisoformat(item["expires_at"]) <= datetime.now(UTC):
                        item["state"] = "EXPIRED"
                    records.append(item)
                result[key] = sorted(records, key=lambda x: str(x.get("created_at", x.get("id", ""))), reverse=table != "tasks")
            result["audit"] = [dict(row) for row in connection.execute("SELECT sequence, actor, action, entity_type, entity_id, created_at FROM audit_events WHERE run_id = ? ORDER BY sequence DESC LIMIT 100", (run_id,))]
            totals = connection.execute("SELECT SUM(input_tokens) input_tokens, SUM(output_tokens) output_tokens, SUM(cost_amount) cost_amount, SUM(wall_seconds) wall_seconds, SUM(tool_calls) tool_calls, SUM(retry_count) retries FROM budget_ledger_entries WHERE run_id = ?", (run_id,)).fetchone()
            result["budgets"] = dict(totals)
            result["readiness"] = {"ready": False, "reason": "SIMULATION_NOT_RELEASE_EVIDENCE" if result["run"]["execution_mode"] == "SIMULATION" else "UNVERIFIED_RUN"}
        return result

    def list_audit(self, run_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        query = "SELECT * FROM audit_events"
        params: tuple[Any, ...]
        if run_id:
            query += " WHERE run_id = ? ORDER BY sequence DESC LIMIT ?"
            params = (run_id, limit)
        else:
            query += " ORDER BY sequence DESC LIMIT ?"
            params = (limit,)
        with self.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [{**dict(row), "payload": json.loads(row["payload_json"])} for row in rows]

    def list_simple(self, table: str, run_id: str | None = None) -> list[dict[str, Any]]:
        allowed = {"agents", "decisions", "risks", "test_runs", "security_events", "tool_invocations"}
        if table not in allowed:
            raise ValueError("table is not allowlisted")
        query = f"SELECT * FROM {table}"  # nosec B608 -- table is selected from a closed allowlist
        params: tuple[Any, ...] = ()
        if run_id and table != "agents":
            query += " WHERE run_id = ?"
            params = (run_id,)
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(query, params).fetchall()]
