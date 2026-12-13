#!/usr/bin/env python3
"""Cron: report upstream updates for our vendored external skills.

Thin scheduler wrapper around scripts/agents/upstream-skill-check.py. It never
downloads or installs anything -- it reports, in bulletpoints, which vendored
third-party skills/runtimes have a newer upstream, and points at the on-demand
`report <id>` command that diffs and SkillSpector-vets the candidate before any
human decides to refresh.

Registers as: crons/skill_upstream_check.py:main
Suggested schedule: weekly (e.g. Sun 09:15). Silent when everything is current.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path.home() / "Desktop" / "agents"
CHECKER = REPO / "scripts" / "agents" / "upstream-skill-check.py"
VENV_PY = REPO / ".venv" / "bin" / "python"


def _fmt():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(
        "imessage_format", Path(__file__).resolve().with_name("imessage_format.py"))
    _m = _ilu.module_from_spec(_spec)
    sys.modules[_spec.name] = _m
    _spec.loader.exec_module(_m)
    return _m


def _alert(ctx, title: str, raw: str) -> None:
    """ALERT bubble with sanitized cause; falls back to plain text."""
    try:
        f = _fmt()
        cause = f.sanitize_error(raw)
        for b in f.format_message("ALERT", title, [f.Section(items=[
            f.Item(lead=cause, bullet=False)])]):
            ctx.notify(b)
    except Exception:
        ctx.notify(f"{title}: {str(raw)[:300]}")


def main(ctx):
    python = str(VENV_PY) if VENV_PY.exists() else sys.executable
    if not CHECKER.exists():
        ctx.notify(f"⚠️ Upstream skill check: checker not found at {CHECKER}")
        return

    try:
        res = subprocess.run(
            [python, str(CHECKER), "check", "--json"],
            capture_output=True, text=True, timeout=180, cwd=str(REPO),
        )
    except subprocess.TimeoutExpired:
        ctx.notify("⚠️ Upstream skill check timed out after 3 minutes.")
        return

    if res.returncode not in (0, 1):
        _alert(ctx, "Upstream skill check failed", res.stderr)
        return

    try:
        rows = json.loads(res.stdout)
    except json.JSONDecodeError:
        _alert(ctx, "Upstream skill check unreadable output", res.stdout)
        return

    behind = [r for r in rows if r.get("update")]
    errors = [r for r in rows if r.get("error")]

    if not behind and not errors:
        return  # up to date -- stay quiet, do not spam

    try:
        f = _fmt()
        _items = [f.Item(lead=f"{r['title']} — {r['pinned']} → {r['latest']}",
                         details=[f"Vet first: upstream-skill-check.py report {r['id']}"])
                  for r in behind]
        _secs = [f.Section(heading="UPDATES AVAILABLE", items=_items)] if _items else []
        if errors:
            _secs.append(f.Section(heading="COULD NOT CHECK", items=[
                f.Item(lead=f"{r['id']}: {f.sanitize_error(str(r.get('error')), max_len=80)}")
                for r in errors]))
        for _b in f.format_message("WATCH", "Upstream skills", _secs,
                                   footer="Nothing downloads automatically. Review, then refresh by hand."):
            ctx.notify(_b)
        return
    except Exception:
        pass
    lines = ["Upstream skill updates"]
    for r in behind:
        lines.append(f"  • {r['title']} — {r['pinned']} → {r['latest']}")
    ctx.notify("\n".join(lines))


if __name__ == "__main__":  # manual run outside cron
    class _Mock:
        def notify(self, msg):
            print(msg)

    main(_Mock())
