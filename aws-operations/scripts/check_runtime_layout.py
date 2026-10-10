#!/usr/bin/env python3
"""Host layout check for the AWS Operations runtime (Windows, macOS and Linux).

Read-only: it inspects skill links and ``kirocrew`` registration state and makes
no AWS call. Python port of check-runtime-layout.sh, which now only calls this.
"""

from __future__ import annotations

import filecmp
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Callable

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
Runner = Callable[[list[str]], tuple[int, str]]


def _run(command: list[str]) -> tuple[int, str]:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return done.returncode, done.stdout


def _is_link(path: Path) -> bool:
    isjunction = getattr(os.path, "isjunction", None)
    return path.is_symlink() or bool(isjunction and isjunction(path))


def _differs(left: Path, right: Path) -> bool:
    if not right.is_dir():
        return True
    compare = filecmp.dircmp(left, right, ignore=["__pycache__", ".pytest_cache"])

    def walk(node: filecmp.dircmp) -> bool:
        if node.left_only or node.right_only or node.diff_files or node.funny_files:
            return True
        return any(walk(child) for child in node.subdirs.values())

    return walk(compare)


def check(home: Path, runner: Runner = _run, kirocrew: str | None = None) -> list[str]:
    failures: list[str] = []
    skill = PACKAGE_ROOT / "skills/aws-cli"
    agent = PACKAGE_ROOT / "agents/aws-agent.json"
    conductor = PACKAGE_ROOT / "agents/aws-operations-conductor.json"
    if not (skill / "SKILL.md").is_file():
        failures.append("canonical AWS skill is missing")
    if not agent.is_file():
        failures.append("canonical AWS agent is missing")
    if not conductor.is_file():
        failures.append("AWS Operations conductor is missing")
    for label, link in (("Codex AWS skill", home / ".codex/skills/aws-cli"),
                        ("Claude Code AWS skill", home / ".claude/skills/aws-cli")):
        if not _is_link(link):
            failures.append(f"{label} is not a link: {link}")
        elif not link.exists() or link.resolve() != skill.resolve():
            failures.append(f"{label} does not target this package's aws-cli skill")
    shared = home / ".agents/skills/aws-cli"
    if shared.exists() or _is_link(shared):
        failures.append("shared AWS skill root would create duplicate discovery")

    binary = kirocrew if kirocrew is not None else shutil.which("kirocrew")
    if not binary:
        failures.append("kirocrew command is unavailable")
        return failures
    rc, listing = runner([binary, "agent", "list"])
    names = [line.split()[0] for line in listing.splitlines() if line.split()] if rc == 0 else []
    for name in ("aws-agent", "aws-operations-conductor"):
        if names.count(name) != 1:
            failures.append(f"KiroCrew must register exactly one {name}; found {names.count(name)}")
    rc, info_text = runner([binary, "app", "info", "aws-operations"])
    try:
        info = json.loads(info_text) if rc == 0 else None
    except json.JSONDecodeError:
        info = None
    if not isinstance(info, dict):
        failures.append("aws-operations app is unavailable")
        return failures
    manifest = info.get("manifest") or {}
    shape = (
        int(bool(info.get("enabled"))),
        len(manifest.get("agents", [])),
        len([item for item in manifest.get("skills", []) if item != "setup/session-folders"]),
        int(any(cron.get("enabled", False) for cron in manifest.get("crons", []))),
    )
    if shape != (1, 2, 1, 0):
        failures.append("aws-operations must be enabled with aws-agent and its conductor, one AWS skill "
                        "(plus setup/session-folders), and no enabled cron")
    source = Path(str(info.get("source", "")))
    for relative in ("skills/aws-cli", "agents/aws-agent.json", "agents/aws-operations-conductor.json"):
        if not (source / relative).exists():
            failures.append(f"installed {relative} is missing")
    if source.is_dir() and source.resolve() != PACKAGE_ROOT.resolve():
        # The installed package is a copy of this source: any difference means a stale install.
        for part in ("skills/aws-cli", "backend", "sops", "ui/dist"):
            if _differs(PACKAGE_ROOT / part, source / part):
                failures.append(f"installed {part} differs from this source; reinstall the app")
        for relative in ("agents/aws-agent.json", "agents/aws-operations-conductor.json"):
            target = source / relative
            if not target.is_file() or not filecmp.cmp(PACKAGE_ROOT / relative, target, shallow=False):
                failures.append(f"installed {relative} differs from this source; reinstall the app")
    version = json.loads((PACKAGE_ROOT / "app.json").read_text(encoding="utf-8"))["version"]
    if manifest.get("version", "") != version:
        failures.append(f"installed aws-operations {manifest.get('version') or '?'} is not this source's {version}; reinstall the app")
    return failures


def main() -> int:
    failures = check(Path.home())
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    if failures:
        print(f"AWS_RUNTIME_LAYOUT=FAIL failures={len(failures)}", file=sys.stderr)
        return 1
    print("AWS_RUNTIME_LAYOUT=PASS")
    print(f"CANONICAL_SKILL={PACKAGE_ROOT / 'skills/aws-cli'}")
    print(f"CANONICAL_AGENT={PACKAGE_ROOT / 'agents/aws-agent.json'}")
    print(f"CANONICAL_CONDUCTOR={PACKAGE_ROOT / 'agents/aws-operations-conductor.json'}")
    print("KIROCREW_DAILY_SCAN=DISABLED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
