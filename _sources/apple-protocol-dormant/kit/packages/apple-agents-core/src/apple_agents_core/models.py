from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def utc_now() -> datetime:
    return datetime.now(UTC)


class TaskState(StrEnum):
    DRAFT = "DRAFT"
    BLOCKED = "BLOCKED"
    READY = "READY"
    ASSIGNED = "ASSIGNED"
    RUNNING = "RUNNING"
    AWAITING_HANDOFF = "AWAITING_HANDOFF"
    AWAITING_REVIEW = "AWAITING_REVIEW"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    FAILED_RETRYABLE = "FAILED_RETRYABLE"
    FAILED_TERMINAL = "FAILED_TERMINAL"
    CANCELED = "CANCELED"
    COMPLETED = "COMPLETED"


class RunState(StrEnum):
    INITIALIZING = "INITIALIZING"
    PLANNING = "PLANNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    RUNNING = "RUNNING"
    PAUSING = "PAUSING"
    PAUSED = "PAUSED"
    VALIDATING = "VALIDATING"
    RELEASE_CHECK = "RELEASE_CHECK"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


class ApprovalState(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    CONSUMED = "CONSUMED"


class FindingSeverity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class OwnershipMode(StrEnum):
    EXCLUSIVE = "exclusive"
    SHARED_READ = "shared_read"


class TaskSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[A-Z][A-Z0-9]+-[0-9]{3}$")
    title: str = Field(min_length=3, max_length=160)
    role: str = Field(min_length=2)
    dependencies: list[str] = Field(default_factory=list)
    file_scopes: list[str] = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    required_tests: list[str] = Field(min_length=1)
    destructive: bool = False

    @field_validator("dependencies")
    @classmethod
    def no_self_dependency(cls, value: list[str], info: Any) -> list[str]:
        task_id = info.data.get("id")
        if task_id and task_id in value:
            raise ValueError("task cannot depend on itself")
        if len(value) != len(set(value)):
            raise ValueError("dependencies must be unique")
        return value


class TaskGraph(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feature: str
    run_id: str
    tasks: list[TaskSpec] = Field(min_length=1)
    unresolved_decisions: list[str] = Field(default_factory=list)


class Handoff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    agent_id: str
    role: str
    starting_commit: str
    ending_commit: str
    files_changed: list[str]
    acceptance_criteria_addressed: list[str]
    commands_executed: list[str]
    tests_executed: list[dict[str, str]]
    tests_not_executed: list[dict[str, str]]
    decisions: list[str]
    risks: list[str]
    remaining_work: list[str]
    suggested_reviewer: str


class ProgressSnapshot(BaseModel):
    task_states: dict[str, str] = Field(default_factory=dict)
    accepted_changes: list[str] = Field(default_factory=list)
    test_results: dict[str, str] = Field(default_factory=dict)
    resolved_findings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class ProgressDelta(BaseModel):
    changed_task_states: int
    accepted_change_delta: int
    changed_test_results: int
    resolved_finding_delta: int
    blocker_delta: int
    meaningful: bool


class CyclePolicy(BaseModel):
    maximum_iterations: int = Field(default=20, ge=1, le=100)
    maximum_retries_per_task: int = Field(default=3, ge=0, le=10)
    maximum_parallel_agents: int = Field(default=4, ge=1, le=32, description="Compatibility name: sequential task batch size, not actual concurrency")
    maximum_tool_calls: int = Field(default=100, ge=1, le=10000)
    checkpoint_after_each_cycle: bool = True
    require_progress_delta: bool = True
    implementer_may_self_approve: bool = False
    stop_on_repeated_failure: bool = True
    stop_on_unapproved_destructive_action: bool = True
    stop_on_security_violation: bool = True
    stop_on_budget_exhaustion: bool = True
    stop_when_no_ready_tasks_and_blockers_exist: bool = True


class ToolUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_amount: float | None = None
    cost_currency: str | None = None
    wall_seconds: float = 0
    tool_calls: int = 0
    retries: int = 0


class StructuredResult(BaseModel):
    ok: bool
    data: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
