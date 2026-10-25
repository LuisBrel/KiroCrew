"""Register this app's agents as KiroCrew crews and give each one its routing words.

    python tools/host_setup.py           make the changes, then print what it did
    python tools/host_setup.py --check   print what it would do; change nothing
    python tools/host_setup.py --help    print usage; change nothing

Run once after the app is installed and enabled (the conductor's playbook says so),
and again after an update; a second run changes nothing. It drives the ``kirocrew``
CLI only, needs no credential, and never overwrites routing words the host already
set: hosts may tighten routing, the app only fills it in.
Exit codes: 0 done or nothing to do, 1 ``--check`` found work to do, 2 a step failed.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Callable

APP = Path(__file__).resolve().parents[1]
Runner = Callable[[list[str]], "tuple[int, str]"]
USAGE = """Usage:
  python tools/host_setup.py           make the changes, then print what it did
  python tools/host_setup.py --check   print what it would do; change nothing
  python tools/host_setup.py --help    print this help; change nothing"""


def kirocrew(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(["kirocrew", *args], capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout.strip()


def load(app: Path = APP) -> tuple[list[str], dict[str, str]]:
    manifest = json.loads((app / "app.json").read_text(encoding="utf-8"))
    agents = [Path(rel).stem for rel in manifest["agents"]]
    routing = json.loads((app / "setup" / "routing.json").read_text(encoding="utf-8"))
    return agents, routing["triggers"]


def plan(agents: list[str], triggers: dict[str, str], run: Runner = kirocrew) -> list[dict]:
    """One step per agent: create the crew, set its words, or nothing."""
    steps = []
    for name in agents:
        code, kiro_agent = run(["config", "get", f"agents.{name}.kiro_agent"])
        exists = code == 0 and bool(kiro_agent)
        current = run(["config", "get", f"agents.{name}.triggers"])[1] if exists else ""
        wanted = triggers.get(name, "")
        step = {"agent": name, "create": not exists, "set_triggers": "", "kept_triggers": ""}
        if wanted and not current:
            step["set_triggers"] = wanted
        elif current and current != wanted:
            step["kept_triggers"] = current
        steps.append(step)
    return steps


def apply(steps: list[dict], run: Runner = kirocrew) -> list[str]:
    errors = []
    for step in steps:
        name = step["agent"]
        if step["create"]:
            code, out = run(["agent", "create", "--name", name, "--kiro-agent", name])
            if code != 0:
                errors.append(f"{name}: agent create failed: {out[-200:]}")
                continue
        if step["set_triggers"]:
            code, out = run(["config", "set", f"agents.{name}.triggers", step["set_triggers"]])
            if code != 0:
                errors.append(f"{name}: triggers not set: {out[-200:]}")
    return errors


def main(argv: list[str], run: Runner = kirocrew, app: Path = APP) -> int:
    if any(arg in ("-h", "--help") for arg in argv):
        print(USAGE)
        return 0
    if argv not in ([], ["--check"]):
        print(f"error: unknown host_setup argument: {' '.join(argv)}", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    agents, triggers = load(app)
    steps = plan(agents, triggers, run)
    todo = [s for s in steps if s["create"] or s["set_triggers"]]
    report = {"agents": len(agents), "to_create": [s["agent"] for s in steps if s["create"]],
              "to_route": [s["agent"] for s in steps if s["set_triggers"]],
              "host_kept": [s["agent"] for s in steps if s["kept_triggers"]]}
    if "--check" in argv:
        print(json.dumps(report, indent=1))
        return 1 if todo else 0
    errors = apply(todo, run)
    after = plan(agents, triggers, run)
    report["still_missing"] = [s["agent"] for s in after if s["create"] or s["set_triggers"]]
    report["errors"] = errors
    print(json.dumps(report, indent=1))
    return 2 if errors or report["still_missing"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
