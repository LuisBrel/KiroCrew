"""A bounded subprocess contract with deadlines and owned-resource cleanup.
Run: python process_supervision.py
No shell, service, credentials, arbitrary command or remote endpoint is used.
"""

from __future__ import annotations
import json
import math
import multiprocessing as mp
import time


def worker(send, values, mode):
    try:
        if mode == "stall":
            time.sleep(30)
        if mode == "fail":
            raise ValueError("injected worker failure")
        result = {
            "ok": True,
            "sum_squares": math.fsum(x * x for x in values),
        }
    except Exception as exc:
        result = {"ok": False, "error": type(exc).__name__}
    try:
        send.send_bytes(json.dumps(result, allow_nan=False).encode())
    finally:
        send.close()


def supervised(values, *, mode="ok", timeout=5.0):
    if mode not in {"ok", "fail", "stall"}:
        raise ValueError("Unsupported mode")
    if not isinstance(values, list) or not 1 <= len(values) <= 4096:
        raise ValueError("Use 1–4096 numeric inputs")
    if any(
        isinstance(x, bool)
        or not isinstance(x, (int, float))
        or not math.isfinite(x)
        or abs(x) > 1e6
        for x in values
    ):
        raise ValueError("Inputs must be finite bounded numbers")
    if not 0.05 <= timeout <= 30:
        raise ValueError("Deadline outside supported range")
    ctx = mp.get_context("spawn")
    receive, send = ctx.Pipe(duplex=False)
    process = ctx.Process(target=worker, args=(send, values, mode))
    started = False
    try:
        process.start()
        started = True
        send.close()
        if not receive.poll(timeout):
            raise TimeoutError("Worker exceeded its deadline")
        try:
            result = json.loads(receive.recv_bytes(65536))
        except (EOFError, OSError, ValueError) as exc:
            raise RuntimeError("Invalid bounded worker response") from exc
        process.join(timeout=2)
        if process.is_alive() or process.exitcode != 0:
            raise RuntimeError("Worker did not exit cleanly")
        if (
            not isinstance(result, dict)
            or type(result.get("ok")) is not bool
        ):
            raise RuntimeError("Worker schema mismatch")
        if not result["ok"]:
            raise RuntimeError(
                "Worker reported: " + str(result.get("error"))
            )
        value = result.get("sum_squares")
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise RuntimeError("Invalid numerical output")
        return value
    finally:
        send.close()
        receive.close()
        if started:
            if process.is_alive():
                process.terminate()
                process.join(timeout=2)
            if process.is_alive():
                process.kill()
                process.join(timeout=2)
            if process.is_alive():
                raise RuntimeError("Owned child did not stop")
            process.close()


def demo():
    initial = {p.pid for p in mp.active_children()}
    assert supervised([1, 2, 3]) == 14
    failures = {}
    for mode, expected in [("fail", RuntimeError), ("stall", TimeoutError)]:
        try:
            supervised(
                [1], mode=mode, timeout=0.15 if mode == "stall" else 5
            )
        except expected:
            failures[mode] = True
        else:
            raise AssertionError("The failure was hidden: " + mode)
    assert {p.pid for p in mp.active_children()} == initial
    return {
        "sum_squares": 14,
        "failure_propagates": failures["fail"],
        "deadline_enforced": failures["stall"],
        "no_owned_child_leak": True,
        "boundary": "Spawned local process; not a security sandbox or distributed service.",
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
