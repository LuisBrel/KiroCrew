#!/usr/bin/env python3
"""Cron: weekly Student Deals Radar (script conversion of agent job df25a68d).

Runs student_deals_weekly.py directly (no agent Bash gate), summarises its
JSON fields (version, total, new, removed, changed, artifact_ok).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path.home() / ".kiro/crew/crons/student_deals_weekly.py"
TIMEOUT = 1200


def main(ctx=None) -> None:
    proc = subprocess.run([sys.executable, str(SCRIPT)],
                          capture_output=True, text=True, timeout=TIMEOUT, check=False)
    out = (proc.stdout or "").strip()
    data = {}
    try:
        # weekly script prints pretty JSON (indent=1); take the LAST {...} object
        start = out.rfind("{")
        data = json.loads(out[start:]) if start >= 0 else {}
    except (ValueError, IndexError):
        data = {}
    if data.get("total") is not None or data.get("artifact_ok") is not None:
        text = (
            "**Student Deals Radar**\n"
            f"- version: {data.get('version')} · total: {data.get('total')}\n"
            f"- new: {data.get('new')} · removed: {data.get('removed')} · changed: {data.get('changed')}\n"
            f"- artifact_ok: {data.get('artifact_ok')}"
        )
    else:
        text = f"**Student Deals Radar failed** (exit {proc.returncode}): {(proc.stderr or out)[-400:]}"
    print(text)
    if ctx is not None:
        try:
            ctx.notify(text)
        except Exception:
            pass


if __name__ == "__main__":
    main()
