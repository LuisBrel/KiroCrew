#!/usr/bin/env python3
"""Cron: ego-browser site packs -- weekly lint and index check.

Zero-LLM. Runs tools/sites/lint_pack.py --all in the ego-browser skill (that
lint covers the tier table, the recipes, the references/api.md calls, the index
rows, and that every pack covers its tiers.json entry action for action) and
notifies ONLY when it finds something; silent when clean.

Registers as: crons/ego_site_packs_health.py:main
Schedule used: 0 8 * * 1 (Europe/Madrid), registered 2026-10-12.

EGO_BROWSER_SKILL_DIR overrides the skill folder (for testing only).
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

SKILL = pathlib.Path(os.environ.get(
    "EGO_BROWSER_SKILL_DIR",
    "/Users/luisbrel/.kiro/crew/skills/ego-browser"))
LINT = SKILL / "tools" / "sites" / "lint_pack.py"
TIMEOUT = 120
NL = chr(10)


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


def main(ctx) -> None:
    try:
        res = subprocess.run([sys.executable, str(LINT), "--all"],
                             capture_output=True, text=True, cwd=str(SKILL),
                             timeout=TIMEOUT)
    except Exception as exc:  # never crash the scheduler
        message = "ego-browser site packs: health check could not run: " + repr(exc)
        if ctx is None:
            print(message)
        else:
            _alert(ctx, "ego-browser site packs", message)
        return
    if res.returncode == 0:
        if ctx is None:
            print("ego site packs: lint clean")
        return
    lines = ((res.stdout or "") + (res.stderr or "")).strip().splitlines()
    tail = NL.join(line for line in lines[-12:] if line.strip())
    message = (NL.join([
        "⚠️ **ego-browser site packs — lint findings**",
        "",
        "```",
        tail,
        "```",
        "Fix from the skill folder: `python3 tools/sites/lint_pack.py --all`",
    ]))
    if ctx is None:
        print(message)
    else:
        ctx.notify(message)


if __name__ == "__main__":
    main(None)
