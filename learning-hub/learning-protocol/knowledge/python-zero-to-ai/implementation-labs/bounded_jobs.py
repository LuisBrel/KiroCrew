"""Bounded asynchronous work with explicit cleanup and per-item deadlines.

Uses authored in-memory jobs only. Concurrency is overlapping waiting, not proof
of parallel CPU execution. Python 3.12; run: python bounded_jobs.py
"""

from __future__ import annotations
import asyncio
import json
import math
from collections.abc import Awaitable, Callable


async def run_jobs(
    values: list[int],
    operation: Callable[[int], Awaitable[int]],
    *,
    workers: int = 3,
    capacity: int = 4,
    deadline: float = 0.2,
):
    if (
        not isinstance(values, list)
        or len(values) > 128
        or any(type(x) is not int for x in values)
    ):
        raise ValueError("Use a list of at most 128 integer inputs")
    if (
        type(workers) is not int
        or not 1 <= workers <= 16
        or type(capacity) is not int
        or not 1 <= capacity <= 64
    ):
        raise ValueError("Invalid worker or queue bound")
    if not math.isfinite(deadline) or not 0 < deadline <= 60:
        raise ValueError("Invalid per-job timeout")
    queue = asyncio.Queue(maxsize=capacity)
    stop = object()
    results = [None] * len(values)
    active = peak = 0

    async def produce():
        for index, value in enumerate(values):
            await queue.put((index, value))
        for _ in range(workers):
            await queue.put(stop)

    async def consume():
        nonlocal active, peak
        while True:
            item = await queue.get()
            try:
                if item is stop:
                    return
                index, value = item
                active += 1
                peak = max(peak, active)
                try:
                    async with asyncio.timeout(deadline):
                        result = await operation(value)
                    results[index] = {"status": "ok", "value": result}
                except TimeoutError:
                    results[index] = {"status": "timeout", "value": None}
                finally:
                    active -= 1
            finally:
                queue.task_done()

    # An unexpected worker error cancels sibling tasks. Do not swallow cancellation.
    async with asyncio.TaskGroup() as group:
        group.create_task(produce())
        for _ in range(workers):
            group.create_task(consume())
    assert active == 0 and all(r is not None for r in results)
    return {
        "results": results,
        "peak_active": peak,
        "workers": workers,
        "queue_capacity": capacity,
    }


async def demo_async():
    async def square(value):
        await asyncio.sleep(0.001)
        return value * value

    normal = await run_jobs(list(range(8)), square)
    assert [x["value"] for x in normal["results"]] == [
        i * i for i in range(8)
    ]
    assert normal["peak_active"] <= 3

    async def slow(value):
        await asyncio.sleep(1)
        return value

    timed = await run_jobs([1], slow, deadline=0.005)
    assert timed["results"][0]["status"] == "timeout"
    before = set(asyncio.all_tasks())
    started = asyncio.Event()

    async def waiting(value):
        started.set()
        await asyncio.Event().wait()

    pending = asyncio.create_task(run_jobs([1, 2, 3], waiting))
    await started.wait()
    pending.cancel()
    try:
        await pending
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError("Cancellation was hidden")
    assert set(asyncio.all_tasks()) == before
    return {
        "ordered_results": True,
        "bounded_active_jobs": True,
        "timeout_visible": True,
        "cancelled_children_joined": True,
        "scope": "Cooperative in-memory async operations; no CPU parallelism or production scheduling claim.",
    }


def demo():
    return asyncio.run(demo_async())


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
