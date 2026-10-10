from __future__ import annotations

import hashlib
import json
import os
import secrets
import tempfile
import uuid
from functools import wraps
from pathlib import Path
from typing import Any

import yaml

from .checkpoints import create_checkpoint, validate_checkpoint, exclusive_lock
from .db import Database
from .errors import AgentSystemError, PolicyViolationError
from .graph import ready_task_ids
from .models import CyclePolicy, Handoff, ProgressSnapshot, RunState, TaskGraph, TaskState
from .planning import deterministic_plan, parse_feature
from .progress import calculate_progress
from .providers import AgentProvider, AgentRequest, MockAgentProvider


def _workspace_mutation(method):
    """Serialize state mutations and bind GUI actions to the run actually selected."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        self._check_state_paths()
        if kwargs.get("dry_run", False):
            return method(self, *args, **kwargs)
        with exclusive_lock(self.state_dir / "locks" / "workspace-mutation.lock"):
            expected = kwargs.get("expected_run_id")
            if expected is not None and self.current_run_id() != expected:
                raise PolicyViolationError("STALE_RUN", "The selected run changed; refresh before mutating")
            try:
                return method(self, *args, **kwargs)
            except AgentSystemError as error:
                if self.current_run_path.is_file() and self.db.path.is_file():
                    run_id = self.current_run_id()
                    with self.db.transaction() as connection:
                        self.db.audit(connection, run_id=run_id, actor="control-plane", action="operation.blocked", entity_type="run", entity_id=run_id, payload={"operation": method.__name__, "error": error.as_dict()["error"]["code"]})
                    if self.db.get_run(run_id)["state"] == "RUNNING":
                        self.db.transition_run(run_id, RunState.PAUSING, actor="safety-stop")
                        self.db.transition_run(run_id, RunState.PAUSED, actor="safety-stop")
                raise
    return wrapped


class AgentEngine:
    def __init__(self, workspace: Path, provider: AgentProvider | None = None, policy: CyclePolicy | None = None) -> None:
        if provider is not None and type(provider) is not MockAgentProvider:
            raise PolicyViolationError("LIVE_EXECUTION_DISABLED", "The control-plane engine is a simulator. Use the supervised coding-client workflow for real work; providers cannot auto-approve it.")
        self.workspace = workspace.resolve()
        self.state_dir = self.workspace / ".apple-agents"
        self.db = Database(self.state_dir / "state.sqlite3")
        self.provider = provider or MockAgentProvider()
        self.policy = policy or CyclePolicy()
        self._check_state_paths()

    def _check_state_paths(self) -> None:
        if self.state_dir.is_symlink() or not self.state_dir.resolve().is_relative_to(self.workspace):
            raise PolicyViolationError("STATE_PATH_ESCAPE", "State directory must remain within the workspace")
        if self.state_dir.is_dir():
            for entry in self.state_dir.rglob("*"):
                if entry.is_symlink():
                    raise PolicyViolationError("STATE_SYMLINK", "Runtime state may not contain symlink paths")

    @property
    def current_run_path(self) -> Path:
        return self.state_dir / "current_run"

    def initialize(self, project_name: str | None = None, *, dry_run: bool = False) -> dict[str, Any]:
        plan = {
            "workspace": str(self.workspace),
            "state_directory": str(self.state_dir),
            "database": str(self.db.path),
            "project_name": project_name or self.workspace.name,
        }
        if dry_run:
            return {"dry_run": True, "plan": plan}
        self._check_state_paths()
        self.state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db.migrate()
        project_id = self.db.create_project(project_name or self.workspace.name, self.workspace)
        token_file = self.state_dir / "local-api-token"
        if not token_file.exists():
            token_file.write_text(secrets.token_urlsafe(32) + "\n", encoding="utf-8")
            try:
                os.chmod(token_file, 0o600)
            except OSError:
                pass
        return {**plan, "project_id": project_id, "token_file": str(token_file)}

    def _project_id(self) -> str:
        self.initialize()
        with self.db.connect() as connection:
            row = connection.execute("SELECT id FROM projects WHERE root_path = ?", (str(self.workspace),)).fetchone()
        assert row is not None
        return str(row["id"])

    def current_run_id(self) -> str:
        if not self.current_run_path.exists():
            raise AgentSystemError("NO_CURRENT_RUN", "No current run is selected")
        selected = self.current_run_path.read_text(encoding="utf-8").strip()
        try:
            return str(uuid.UUID(selected))
        except ValueError as exc:
            raise PolicyViolationError("INVALID_RUN_REFERENCE", "Current run reference must be a UUID") from exc

    @_workspace_mutation
    def plan(self, feature_path: Path, *, auto_approve: bool = False, dry_run: bool = False) -> dict[str, Any]:
        feature_path = feature_path.resolve()
        if not feature_path.is_relative_to(self.workspace):
            raise PolicyViolationError("FEATURE_OUTSIDE_WORKSPACE", "Feature must be inside the selected workspace")
        sections = parse_feature(feature_path)
        preview_graph = deterministic_plan(feature_path.stem, "DRY-RUN")
        if dry_run:
            return {"dry_run": True, "feature": sections, "task_graph": preview_graph.model_dump()}
        run_id = self.db.create_run(self._project_id(), feature_path.stem, execution_mode="SIMULATION")
        self.db.transition_run(run_id, RunState.PLANNING, actor="planner")
        graph = deterministic_plan(feature_path.stem, run_id)
        task_ids = {task.id for task in graph.tasks}
        for task in graph.tasks:
            initial = TaskState.BLOCKED if task.dependencies else TaskState.READY
            self.db.add_task(run_id, task, initial)
        if len(task_ids) != len(graph.tasks):
            raise AgentSystemError("DUPLICATE_TASK", "Planner generated duplicate task identifiers")
        plan_dir = self.state_dir / "plans" / run_id
        plan_dir.mkdir(parents=True, exist_ok=True)
        (plan_dir / "task-graph.json").write_text(graph.model_dump_json(indent=2) + "\n", encoding="utf-8")
        (plan_dir / "task-graph.yaml").write_text(yaml.safe_dump(graph.model_dump(mode="json"), sort_keys=False), encoding="utf-8")
        markdown = [f"# Plan: {feature_path.stem}", "", f"Run: `{run_id}`", "", "## Tasks", ""]
        for task in graph.tasks:
            markdown.extend([f"### {task.id} — {task.title}", f"Role: {task.role}", f"Depends on: {', '.join(task.dependencies) or 'none'}", "", "Acceptance:", *[f"- {item}" for item in task.acceptance_criteria], ""])
        (plan_dir / "feature-path.json").write_text(json.dumps(str(feature_path.relative_to(self.workspace))), encoding="utf-8")
        (plan_dir / "PLAN.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
        self.current_run_path.write_text(run_id + "\n", encoding="utf-8")
        self.db.transition_run(run_id, RunState.AWAITING_APPROVAL, actor="planner")
        approval_id = self.db.request_approval(run_id, "plan.execute", self._approval_scope(run_id), "planner", ttl_minutes=1440)
        if auto_approve:
            self.db.decide_approval(approval_id, True, "demo-human")
            self.db.consume_approval(approval_id, "plan.execute", self._approval_scope(run_id))
        return {"run_id": run_id, "approval_id": approval_id, "plan_directory": str(plan_dir), "task_graph": graph.model_dump()}

    def _approval_scope(self, run_id: str) -> dict[str, Any]:
        plan_dir = self.state_dir / "plans" / run_id
        relative = json.loads((plan_dir / "feature-path.json").read_text(encoding="utf-8"))
        feature = (self.workspace / relative).resolve()
        if not feature.is_relative_to(self.workspace) or not feature.is_file():
            raise PolicyViolationError("FEATURE_OUTSIDE_WORKSPACE", "Approved feature is missing or outside the workspace")
        tasks = [{key: task[key] for key in ("id", "title", "role", "file_scopes", "acceptance", "tests", "destructive")} for task in self.db.list_tasks(run_id)]
        material = {"tasks": tasks, "dependencies": self.db.dependencies(run_id), "policy": self.policy.model_dump(), "feature_sha256": hashlib.sha256(feature.read_bytes()).hexdigest()}
        return {"run_id": run_id, "workspace": str(self.workspace), "plan_sha256": hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest(), "execution_mode": "SIMULATION"}

    def _approval_ready(self, run_id: str) -> bool:
        self.db.authorize_plan_run(run_id, self._approval_scope(run_id))
        return True

    def _snapshot(self, run_id: str) -> ProgressSnapshot:
        tasks = self.db.list_tasks(run_id)
        tests = self.db.list_simple("test_runs", run_id)
        reviews = self.db.list_reviews(run_id)
        return ProgressSnapshot(
            task_states={task["id"]: task["state"] for task in tasks},
            accepted_changes=[review["task_id"] for review in reviews if review["status"] == "APPROVED"],
            test_results={test["id"]: test["status"] for test in tests},
            resolved_findings=[review["id"] for review in reviews if review["status"] == "APPROVED"],
            blockers=[task["id"] for task in tasks if task["state"] == TaskState.BLOCKED.value],
        )

    def _refresh_ready(self, run_id: str) -> None:
        tasks = self.db.list_tasks(run_id)
        states = {task["id"]: TaskState(task["state"]) for task in tasks}
        dependencies = self.db.dependencies(run_id)
        for task_id in ready_task_ids(states, dependencies):
            current = states[task_id]
            if current in {TaskState.DRAFT, TaskState.BLOCKED}:
                self.db.transition_task(run_id, task_id, TaskState.READY, actor="scheduler")

    def _execute_task(self, run_id: str, task: dict[str, Any]) -> None:
        if type(self.provider) is not MockAgentProvider:
            raise PolicyViolationError("LIVE_EXECUTION_DISABLED", "A live provider cannot enter the simulation executor")
        self._approval_ready(run_id)
        totals = self.db.budget_totals(run_id)
        if (totals.get("tool_calls") or 0) >= self.policy.maximum_tool_calls:
            raise PolicyViolationError("BUDGET_EXHAUSTED", "The simulated tool-call budget is exhausted")
        task_id = task["id"]
        implementer = f"impl:{task_id.lower()}"
        reviewer = f"review:{task_id.lower()}"
        self.db.register_agent(implementer, task["role"], self.provider.name)
        self.db.register_agent(reviewer, "Simulated Reviewer", "mock")
        self.db.transition_task(run_id, task_id, TaskState.ASSIGNED, actor="scheduler")
        self.db.assign(run_id, task_id, implementer)
        self.db.transition_task(run_id, task_id, TaskState.RUNNING, actor=implementer)
        response = self.provider.execute(AgentRequest(
            task_id=task_id,
            role=task["role"],
            prompt=f"Implement {task['title']} and address: {'; '.join(task['acceptance'])}",
            workspace=self.workspace,
            allowed_paths=task["file_scopes"],
        ))
        self.db.record_usage(run_id, task_id, self.provider.name, response.usage.model_dump())
        self.db.transition_task(run_id, task_id, TaskState.AWAITING_HANDOFF, actor=implementer)
        start_commit = "NOT_APPLICABLE_SIMULATION"
        end_commit = "NOT_APPLICABLE_SIMULATION"
        handoff = Handoff(
            task_id=task_id,
            agent_id=implementer,
            role=task["role"],
            starting_commit=start_commit,
            ending_commit=end_commit,
            files_changed=[],
            acceptance_criteria_addressed=[],
            commands_executed=[],
            tests_executed=[],
            tests_not_executed=[{"command": test, "reason": "SIMULATION_ONLY"} for test in task["tests"]],
            decisions=["Use bounded deterministic mock behavior for the credential-free demo"],
            risks=["External platform compilation remains a separate environment-gated check"],
            remaining_work=["All real implementation, acceptance tests and independent review remain outside this simulation."],
            suggested_reviewer=reviewer,
        )
        self.db.record_handoff(run_id, task_id, implementer, handoff.model_dump())
        self.db.transition_task(run_id, task_id, TaskState.AWAITING_REVIEW, actor=implementer)
        findings: list[dict[str, Any]] = []
        self.db.record_review(run_id, task_id, implementer, reviewer, "SIMULATED", findings)
        self.db.transition_task(run_id, task_id, TaskState.COMPLETED, actor=reviewer)

    @_workspace_mutation
    def run(self, *, dry_run: bool = False, expected_run_id: str | None = None) -> dict[str, Any]:
        run_id = self.current_run_id()
        run = self.db.get_run(run_id)
        if dry_run:
            return {"dry_run": True, "run": run, "ready_tasks": [task["id"] for task in self.db.list_tasks(run_id) if task["state"] == "READY"]}
        if type(self.provider) is not MockAgentProvider:
            raise PolicyViolationError("LIVE_EXECUTION_DISABLED", "Live providers cannot enter the simulation executor")
        if run.get("execution_mode") != "SIMULATION":
            raise PolicyViolationError("UNVERIFIED_RUN", "Legacy records cannot execute as simulations")
        self._approval_ready(run_id)
        if RunState(run["state"]) == RunState.AWAITING_APPROVAL:
            if not self._approval_ready(run_id):
                raise PolicyViolationError("PLAN_APPROVAL_REQUIRED", "Approve the plan before running", {"run_id": run_id})
            self.db.transition_run(run_id, RunState.RUNNING, actor="operator")
        elif RunState(run["state"]) == RunState.PAUSED:
            self.db.transition_run(run_id, RunState.RUNNING, actor="operator")
        elif RunState(run["state"]) != RunState.RUNNING:
            raise AgentSystemError("RUN_NOT_EXECUTABLE", f"Run state {run['state']} cannot execute")
        if run.get("execution_mode") != "SIMULATION":
            raise PolicyViolationError("UNVERIFIED_RUN", "Legacy or live records cannot execute as simulations")
        self._approval_ready(run_id)
        previous = self._snapshot(run_id)
        checkpoints: list[dict[str, Any]] = []
        for iteration in range(int(run["iteration"]) + 1, self.policy.maximum_iterations + 1):
            self._approval_ready(run_id)
            self.db.set_iteration(run_id, iteration)
            self._refresh_ready(run_id)
            tasks = self.db.list_tasks(run_id)
            ready = [task for task in tasks if task["state"] == TaskState.READY.value]
            for task in ready[: self.policy.maximum_parallel_agents]:
                self._execute_task(run_id, task)
            current = self._snapshot(run_id)
            delta = calculate_progress(previous, current)
            metadata = {
                "run": self.db.get_run(run_id),
                "tasks": self.db.list_tasks(run_id),
                "handoffs": self.db.list_handoffs(run_id),
                "reviews": self.db.list_reviews(run_id),
                "approvals": self.db.list_approvals(run_id),
                "budgets": self.db.budget_totals(run_id),
                "progress_delta": delta.model_dump(),
                "interrupted_tasks": [task["id"] for task in self.db.list_tasks(run_id) if task["state"] in {"RUNNING", "ASSIGNED", "AWAITING_HANDOFF"}],
            }
            if self.policy.checkpoint_after_each_cycle:
                checkpoints.append(create_checkpoint(self.db, self.state_dir, run_id, iteration, metadata))
            tasks_after = self.db.list_tasks(run_id)
            if all(task["state"] == TaskState.COMPLETED.value for task in tasks_after):
                self.db.transition_run(run_id, RunState.VALIDATING, actor="validator")
                self.db.transition_run(run_id, RunState.RELEASE_CHECK, actor="release-check")
                self.db.transition_run(run_id, RunState.COMPLETED, actor="final-verifier")
                report = self.export_run(run_id)
                return {"run_id": run_id, "state": "COMPLETED", "execution_mode": "SIMULATION", "release_ready": False, "iterations": iteration, "checkpoints": checkpoints, "report": report}
            if self.policy.require_progress_delta and not delta.meaningful:
                raise AgentSystemError("NO_PROGRESS", "Cycle produced no meaningful progress", {"iteration": iteration})
            previous = current
        raise AgentSystemError("ITERATION_LIMIT", "Run reached maximum iterations without completion")

    @_workspace_mutation
    def pause(self, *, dry_run: bool = False, expected_run_id: str | None = None) -> dict[str, Any]:
        run_id = self.current_run_id()
        if dry_run:
            return {"dry_run": True, "run_id": run_id, "requested_state": "PAUSED"}
        self.db.transition_run(run_id, RunState.PAUSING, actor="operator")
        self.db.transition_run(run_id, RunState.PAUSED, actor="scheduler")
        return {"run_id": run_id, "state": "PAUSED"}

    @_workspace_mutation
    def resume(self, *, dry_run: bool = False, expected_run_id: str | None = None) -> dict[str, Any]:
        run_id = self.current_run_id()
        run = self.db.get_run(run_id)
        interrupted = [task for task in self.db.list_tasks(run_id) if task["state"] in {"RUNNING", "ASSIGNED", "AWAITING_HANDOFF"}]
        if dry_run:
            return {"dry_run": True, "run": run, "interrupted_tasks": interrupted}
        if run["state"] not in {RunState.PAUSED.value, RunState.RUNNING.value}:
            raise AgentSystemError("RUN_NOT_RESUMABLE", "Only paused or interrupted running simulations may resume")
        if run.get("execution_mode") != "SIMULATION":
            raise PolicyViolationError("UNVERIFIED_RUN", "Legacy records cannot resume as simulations")
        self._approval_ready(run_id)
        for task in interrupted:
            state = TaskState(task["state"])
            if state == TaskState.ASSIGNED:
                self.db.transition_task(run_id, task["id"], TaskState.READY, actor="recovery")
            elif state == TaskState.RUNNING:
                self.db.transition_task(run_id, task["id"], TaskState.FAILED_RETRYABLE, actor="recovery")
                self.db.transition_task(run_id, task["id"], TaskState.READY, actor="recovery")
            else:
                self.db.transition_task(run_id, task["id"], TaskState.FAILED_TERMINAL, actor="recovery")
        if run["state"] == RunState.PAUSED.value:
            self.db.transition_run(run_id, RunState.RUNNING, actor="operator")
        return {"run_id": run_id, "state": self.db.get_run(run_id)["state"], "reconciled": [task["id"] for task in interrupted]}

    def dashboard_snapshot(self) -> dict[str, Any]:
        run_id = self.current_run_id() if self.current_run_path.is_file() else None
        return self.db.dashboard_snapshot(run_id)

    def status(self) -> dict[str, Any]:
        result = self.db.dashboard_snapshot(self.current_run_id())
        result["last_checkpoint"] = (result["checkpoints"] or [None])[0]
        return result

    def review(self) -> dict[str, Any]:
        run_id = self.current_run_id()
        return {"run_id": run_id, "reviews": self.db.list_reviews(run_id), "handoffs": self.db.list_handoffs(run_id)}

    def validate(self) -> dict[str, Any]:
        run_id = self.current_run_id()
        tasks = self.db.list_tasks(run_id)
        failures = [task["id"] for task in tasks if task["state"] in {"FAILED_RETRYABLE", "FAILED_TERMINAL"}]
        missing_handoffs = [task["id"] for task in tasks if task["state"] == "COMPLETED" and task["id"] not in {item["task_id"] for item in self.db.list_handoffs(run_id)}]
        complete = bool(tasks) and all(task["state"] == "COMPLETED" for task in tasks)
        return {"run_id": run_id, "ok": complete and not failures and not missing_handoffs, "scope": "simulation_record_consistency_only", "release_ready": False, "failures": failures, "missing_handoffs": missing_handoffs}

    def release_check(self) -> dict[str, Any]:
        status = self.status()
        return {"run_id": status["run"]["id"], **status["readiness"], "execution_mode": status["run"]["execution_mode"], "checks": {"production_evidence": "NOT_RUN", "external_submission": "NOT_RUN"}}

    def export_run(self, run_id: str | None = None) -> str:
        selected = run_id or self.current_run_id()
        export = {
            "run": self.db.get_run(selected),
            "tasks": self.db.list_tasks(selected),
            "handoffs": self.db.list_handoffs(selected),
            "reviews": self.db.list_reviews(selected),
            "approvals": self.db.list_approvals(selected),
            "checkpoints": self.db.list_checkpoints(selected),
            "budgets": self.db.budget_totals(selected),
            "audit": list(reversed(self.db.list_audit(selected, limit=10000))),
        }
        output = self.state_dir / "reports" / f"run-{selected}.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        temp = output.with_suffix(".tmp")
        temp.write_text(json.dumps(export, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(temp, output)
        return str(output)

    @_workspace_mutation
    def restore_checkpoint(self, checkpoint_id: str, *, dry_run: bool = False) -> dict[str, Any]:
        checkpoints = [item for item in self.db.list_checkpoints() if item["id"] == checkpoint_id]
        if not checkpoints:
            raise AgentSystemError("CHECKPOINT_NOT_FOUND", f"Checkpoint {checkpoint_id} does not exist")
        selected = checkpoints[0]
        path = Path(selected["path"]).resolve()
        if not path.is_relative_to(self.state_dir.resolve()):
            raise PolicyViolationError("CHECKPOINT_OUTSIDE_STATE", "Checkpoint is outside this workspace state directory")
        metadata = validate_checkpoint(path, selected["sha256"])
        if dry_run:
            return {"dry_run": True, "checkpoint": selected, "metadata": metadata}
        self.db.restore_database_snapshot(path / "state.sqlite3")
        self.current_run_path.write_text(selected["run_id"] + "\n", encoding="utf-8")
        return {"restored": checkpoint_id, "run_id": selected["run_id"]}


def run_demo(output_root: Path | None = None) -> dict[str, Any]:
    workspace = Path(tempfile.mkdtemp(prefix="apple-agents-demo-", dir=output_root))
    feature = workspace / "FEATURE.md"
    feature.write_text(
        """# Add task due dates and reminders\n\n## Problem\nTasks lack time-bound intent.\n\n## User outcome\nA user can set, change, and clear a due date and receive a local reminder.\n\n## In scope\nDue dates, reminder preference, offline queue, accessibility labels, and API contract.\n\n## Out of scope\nCalendar synchronization and production push delivery.\n\n## Acceptance criteria\n- Due dates survive offline restart.\n- Reminder controls are keyboard and VoiceOver accessible.\n- API writes are idempotent.\n""",
        encoding="utf-8",
    )
    engine = AgentEngine(workspace)
    initialized = engine.initialize("Atlas Demo")
    planned = engine.plan(feature, auto_approve=True)
    completed = engine.run()
    completed["workspace"] = str(workspace)
    completed["initialized"] = initialized
    completed["planned"] = {"run_id": planned["run_id"], "approval_id": planned["approval_id"]}
    completed["artifact_retention"] = "Caller may remove this generated demo directory when no longer needed."
    return completed
