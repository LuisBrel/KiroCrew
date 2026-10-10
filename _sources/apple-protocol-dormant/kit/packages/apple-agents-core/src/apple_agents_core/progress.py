from __future__ import annotations

from .models import ProgressDelta, ProgressSnapshot


def calculate_progress(previous: ProgressSnapshot, current: ProgressSnapshot) -> ProgressDelta:
    changed_states = sum(
        1 for key in set(previous.task_states) | set(current.task_states)
        if previous.task_states.get(key) != current.task_states.get(key)
    )
    accepted_delta = len(set(current.accepted_changes) - set(previous.accepted_changes))
    changed_tests = sum(
        1 for key in set(previous.test_results) | set(current.test_results)
        if previous.test_results.get(key) != current.test_results.get(key)
    )
    resolved_delta = len(set(current.resolved_findings) - set(previous.resolved_findings))
    blocker_delta = len(set(previous.blockers) - set(current.blockers))
    meaningful = any((changed_states, accepted_delta, changed_tests, resolved_delta, blocker_delta))
    return ProgressDelta(
        changed_task_states=changed_states,
        accepted_change_delta=accepted_delta,
        changed_test_results=changed_tests,
        resolved_finding_delta=resolved_delta,
        blocker_delta=blocker_delta,
        meaningful=meaningful,
    )
