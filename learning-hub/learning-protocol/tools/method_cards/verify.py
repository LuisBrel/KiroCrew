"""Build-time execution of method-card checks and contract execution labs.

``policy(code, mode)`` refuses code before it runs: a check may import only maths modules and may
not touch files, the process or dunder attributes; a lab (the contract's own reviewed program)
may not import process, network or file-deletion modules.  ``run(items)`` executes a batch in one
child process (``python -I -B runner.py``, cwd a fresh temp folder) under a hard timeout and falls
back to one process per item if the batch times out.  Nothing is executed in the browser.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = Path(__file__).resolve().parent / "runner.py"
CHECK_IMPORTS = {"math", "cmath", "fractions", "decimal", "statistics", "itertools", "functools",
                 "operator", "collections", "random", "sympy", "numpy"}
LAB_BLOCKED = {"subprocess", "socket", "ctypes", "multiprocessing", "urllib", "http", "ftplib", "smtplib",
               "telnetlib", "requests", "shutil", "webbrowser", "asyncio", "signal", "winreg", "_winapi"}
BLOCKED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "breakpoint", "globals", "locals",
                 "vars", "getattr", "setattr", "delattr", "exit", "quit", "help"}
OS_BLOCKED = {"system", "popen", "remove", "unlink", "rmdir", "removedirs", "rename", "replace", "kill",
              "fork", "startfile", "chmod", "chown", "truncate"}
BATCH_TIMEOUT = float(os.environ.get("METHOD_CARDS_TIMEOUT", "180"))
ITEM_TIMEOUT = 60.0


def policy(code: str, mode: str = "check") -> str | None:
    """None when the code may run, else the reason it is refused."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"syntax error: {exc.msg} (line {exc.lineno})"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for n in names:
                root = n.split(".")[0]
                if mode == "check" and root not in CHECK_IMPORTS:
                    return f"import {n} is not allowed in a check"
                if mode == "lab" and root in LAB_BLOCKED:
                    return f"import {n} is not run at build time"
        elif isinstance(node, ast.Attribute):
            if mode == "check" and node.attr.startswith("__"):
                return f"dunder attribute {node.attr} is not allowed"
            if mode == "lab" and isinstance(node.value, ast.Name) and node.value.id == "os" and (
                    node.attr in OS_BLOCKED or node.attr.startswith(("exec", "spawn"))):
                return f"os.{node.attr} is not run at build time"
        elif isinstance(node, ast.Name) and mode == "check" and node.id in BLOCKED_NAMES:
            return f"{node.id} is not allowed in a check"
    return None


def _spawn(items: list[dict], timeout: float) -> list[dict] | None:
    cwd = tempfile.mkdtemp(prefix="method_cards_")
    env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    try:
        r = subprocess.run([sys.executable, "-E", "-B", str(RUNNER)], input=json.dumps({"items": items, "cwd": cwd}),
                           capture_output=True, text=True, encoding="utf-8", timeout=timeout, cwd=cwd, env=env)
        return json.loads(r.stdout)["results"]
    except subprocess.TimeoutExpired:
        return None
    except (ValueError, KeyError):
        return [{"id": it["id"], "ok": False, "stdout": "", "claims": [],
                 "error": "runner reply unreadable"} for it in items]
    finally:
        shutil.rmtree(cwd, ignore_errors=True)


def run(items: list[dict]) -> dict:
    """{id: result} for every item; refused items get ``refused`` and are not executed."""
    out, todo = {}, []
    for it in items:
        why = policy(it["code"], it.get("mode", "check"))
        if why:
            out[it["id"]] = {"id": it["id"], "ok": False, "refused": why, "stdout": "", "claims": [], "error": why}
        else:
            todo.append(it)
    if not todo:
        return out
    res = _spawn(todo, BATCH_TIMEOUT)
    if res is None:                                   # batch timed out: isolate the slow item
        res = []
        for it in todo:
            one = _spawn([it], ITEM_TIMEOUT)
            res += one or [{"id": it["id"], "ok": False, "stdout": "", "claims": [],
                            "error": f"timed out after {ITEM_TIMEOUT:.0f} s"}]
    for r in res:
        out[r["id"]] = r
    return out


def skipped(result: dict) -> str | None:
    """A lab that could not run on this host (a module that is not installed): not a failure."""
    err = result.get("error") or ""
    if result.get("refused") and result.get("mode") == "lab":
        return result["refused"]
    if err.startswith(("ModuleNotFoundError", "ImportError")):
        return err
    return None
