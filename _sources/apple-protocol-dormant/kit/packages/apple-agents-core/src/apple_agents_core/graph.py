from __future__ import annotations

from collections import defaultdict, deque

from .errors import AgentSystemError
from .models import TaskGraph, TaskState


def validate_acyclic(graph: TaskGraph) -> list[str]:
    ids = {task.id for task in graph.tasks}
    if len(ids) != len(graph.tasks):
        raise AgentSystemError("DUPLICATE_TASK", "Task identifiers must be unique")
    indegree = {task.id: 0 for task in graph.tasks}
    outgoing: dict[str, list[str]] = defaultdict(list)
    for task in graph.tasks:
        for dependency in task.dependencies:
            if dependency not in ids:
                raise AgentSystemError(
                    "UNKNOWN_DEPENDENCY",
                    f"Task {task.id} references unknown dependency {dependency}",
                )
            indegree[task.id] += 1
            outgoing[dependency].append(task.id)
    queue = deque(sorted(task_id for task_id, degree in indegree.items() if degree == 0))
    order: list[str] = []
    while queue:
        task_id = queue.popleft()
        order.append(task_id)
        for target in sorted(outgoing[task_id]):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if len(order) != len(graph.tasks):
        cycle_nodes = sorted(task_id for task_id, degree in indegree.items() if degree > 0)
        raise AgentSystemError("CYCLIC_TASK_GRAPH", "Task graph contains a cycle", {"nodes": cycle_nodes})
    return order


def ready_task_ids(
    states: dict[str, TaskState], dependencies: dict[str, list[str]]
) -> list[str]:
    return sorted(
        task_id
        for task_id, state in states.items()
        if state in {TaskState.DRAFT, TaskState.BLOCKED, TaskState.READY}
        and all(states.get(dep) == TaskState.COMPLETED for dep in dependencies.get(task_id, []))
    )
