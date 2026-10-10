from __future__ import annotations

from collections.abc import Mapping
from enum import StrEnum

from .errors import InvalidTransitionError
from .models import RunState, TaskState

TASK_TRANSITIONS: Mapping[TaskState, frozenset[TaskState]] = {
    TaskState.DRAFT: frozenset({TaskState.BLOCKED, TaskState.READY, TaskState.CANCELED}),
    TaskState.BLOCKED: frozenset({TaskState.READY, TaskState.CANCELED, TaskState.FAILED_TERMINAL}),
    TaskState.READY: frozenset({TaskState.ASSIGNED, TaskState.CANCELED, TaskState.BLOCKED}),
    TaskState.ASSIGNED: frozenset({TaskState.RUNNING, TaskState.READY, TaskState.CANCELED}),
    TaskState.RUNNING: frozenset({TaskState.AWAITING_HANDOFF, TaskState.FAILED_RETRYABLE, TaskState.FAILED_TERMINAL, TaskState.CANCELED}),
    TaskState.AWAITING_HANDOFF: frozenset({TaskState.AWAITING_REVIEW, TaskState.CHANGES_REQUESTED, TaskState.FAILED_TERMINAL}),
    TaskState.AWAITING_REVIEW: frozenset({TaskState.COMPLETED, TaskState.CHANGES_REQUESTED, TaskState.FAILED_TERMINAL}),
    TaskState.CHANGES_REQUESTED: frozenset({TaskState.READY, TaskState.FAILED_TERMINAL, TaskState.CANCELED}),
    TaskState.FAILED_RETRYABLE: frozenset({TaskState.READY, TaskState.FAILED_TERMINAL, TaskState.CANCELED}),
    TaskState.FAILED_TERMINAL: frozenset(),
    TaskState.CANCELED: frozenset(),
    TaskState.COMPLETED: frozenset(),
}

RUN_TRANSITIONS: Mapping[RunState, frozenset[RunState]] = {
    RunState.INITIALIZING: frozenset({RunState.PLANNING, RunState.FAILED, RunState.CANCELED}),
    RunState.PLANNING: frozenset({RunState.AWAITING_APPROVAL, RunState.RUNNING, RunState.FAILED, RunState.CANCELED}),
    RunState.AWAITING_APPROVAL: frozenset({RunState.RUNNING, RunState.FAILED, RunState.CANCELED}),
    RunState.RUNNING: frozenset({RunState.PAUSING, RunState.VALIDATING, RunState.FAILED, RunState.CANCELED}),
    RunState.PAUSING: frozenset({RunState.PAUSED, RunState.FAILED}),
    RunState.PAUSED: frozenset({RunState.RUNNING, RunState.CANCELED, RunState.FAILED}),
    RunState.VALIDATING: frozenset({RunState.RELEASE_CHECK, RunState.FAILED}),
    RunState.RELEASE_CHECK: frozenset({RunState.COMPLETED, RunState.FAILED}),
    RunState.COMPLETED: frozenset(),
    RunState.FAILED: frozenset(),
    RunState.CANCELED: frozenset(),
}


def validate_transition(entity: str, current: StrEnum, requested: StrEnum) -> None:
    table: Mapping[StrEnum, frozenset[StrEnum]]
    if isinstance(current, TaskState) and isinstance(requested, TaskState):
        table = TASK_TRANSITIONS
    elif isinstance(current, RunState) and isinstance(requested, RunState):
        table = RUN_TRANSITIONS
    else:
        raise TypeError("transition states must have the same entity type")
    if requested not in table[current]:
        raise InvalidTransitionError(entity, current.value, requested.value)
