import pytest
from apple_agents_core.errors import AgentSystemError, InvalidTransitionError
from apple_agents_core.graph import validate_acyclic
from apple_agents_core.models import ProgressSnapshot, RunState, TaskGraph, TaskSpec, TaskState
from apple_agents_core.progress import calculate_progress
from apple_agents_core.state_machine import validate_transition

def task(id,deps=None): return TaskSpec(id=id,title="A real task",role="Engineer",dependencies=deps or [],file_scopes=["src/**"],acceptance_criteria=["Observable outcome"],required_tests=["unit"])
def test_state_transition_rejects_invalid():
    validate_transition("task",TaskState.READY,TaskState.ASSIGNED)
    with pytest.raises(InvalidTransitionError): validate_transition("task",TaskState.READY,TaskState.COMPLETED)
def test_graph_cycle_and_unknown_dependency():
    with pytest.raises(AgentSystemError): validate_acyclic(TaskGraph(feature="x",run_id="r",tasks=[task("AA-001",["BB-002"]),task("BB-002",["AA-001"])]))
    with pytest.raises(AgentSystemError): validate_acyclic(TaskGraph(feature="x",run_id="r",tasks=[task("AA-001",["ZZ-999"])]))
def test_progress_requires_state_code_test_finding_or_blocker_delta():
    before=ProgressSnapshot(task_states={"A":"READY"},blockers=["B"])
    prose_only=ProgressSnapshot(task_states={"A":"READY"},blockers=["B"])
    assert not calculate_progress(before,prose_only).meaningful
    after=ProgressSnapshot(task_states={"A":"COMPLETED"},accepted_changes=["c1"],test_results={"t":"PASS"},resolved_findings=["f"],blockers=[])
    delta=calculate_progress(before,after); assert delta.meaningful and delta.blocker_delta==1 and delta.accepted_change_delta==1
