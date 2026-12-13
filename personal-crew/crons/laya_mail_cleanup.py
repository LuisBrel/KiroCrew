#!/usr/bin/env python3
"""Cron: daily Laya mail cleanup (script conversion of agent job 7c4e9a12).

Runs mailctl auto-triage (blocklist trash + archive), then reports counts.
Deterministic: no LLM tool-loop. Notify via ctx when available.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
MAILCTL = HOME / ".kiro/crew/apps/personal-crew/skills/personal-crew/scripts/mailctl.py"
REPORT_MD = HOME / ".kiro/crew/apps/personal-crew/data/mail-triage-trash-report.md"
LATEST_JSON = HOME / ".kiro/crew/apps/personal-crew/data/mail-triage-latest.json"
TIMEOUT = 1200


LAYA_PYTHON = Path.home() / "runtime/mtplx/.venv/bin/python"


def _run_triage() -> dict:
    # Laya encoder (laya_mlx) only exists in the mtplx venv; KiroCrew's python
    # silently falls back to rules+dead-LLM. Prefer the Laya interpreter.
    interp = str(LAYA_PYTHON) if LAYA_PYTHON.is_file() else sys.executable
    proc = subprocess.run(
        [interp, str(MAILCTL), "auto-triage", "--provider", "auto",
         "--limit", "0", "--confirm"],
        capture_output=True, text=True, timeout=TIMEOUT, check=False,
    )
    out = (proc.stdout or "").strip()
    try:
        start = out.find("{")
        return {"returncode": proc.returncode, "result": json.loads(out[start:]) if start >= 0 else {}}
    except (ValueError, IndexError):
        return {"returncode": proc.returncode, "result": {}, "raw_tail": out[-500:]}


def _counts(result: dict) -> dict:
    def dig(*keys):
        cur = result
        for k in keys:
            cur = (cur or {}).get(k) if isinstance(cur, dict) else None
        return cur
    buckets = dig("bucket_counts") or {}
    return {
        "trashed": dig("trash_matched") or buckets.get("trash") or 0,
        "archived": (dig("executed") or 0) - (dig("trash_matched") or 0),
        "moved": buckets.get("move") or 0,
        "important_remaining": dig("important_remaining") or 0,
    }


def main(ctx=None) -> None:
    res = _run_triage()
    result = res.get("result") or {}
    counts = _counts(result)
    # Per-provider processed (prove both Apple + Gmail ran; Gmail empty is ok)
    src_note = ""
    try:
        import json as _json
        _plan_path = LATEST_JSON
        if _plan_path.is_file():
            _plan = _json.loads(_plan_path.read_text(encoding="utf-8"))
            _items = _plan.get("items") or []
            _apple = sum(1 for i in _items if i.get("provider") == "apple")
            _google = sum(1 for i in _items if i.get("provider") == "google")
            src_note = f"apple={_apple} gmail={_google}"
    except Exception:
        pass
    lines = [
        "**Laya mail cleanup**",
        f"- Trashed (blocklist): {counts['trashed']}",
        f"- Archived/moved: {counts['archived']}",
        f"- Important still in inbox: {counts['important_remaining']}",
        f"- Triaged this run: {src_note or 'see latest.json'}",
    ]
    if REPORT_MD.is_file():
        lines.append(f"- Report: {REPORT_MD}")
    if LATEST_JSON.is_file():
        lines.append(f"- Latest: {LATEST_JSON}")
    if res["returncode"] != 0 and not res.get("result"):
        lines.append(f"- mailctl exit {res['returncode']}: {(res.get('raw_tail') or '')[-300:]}")
    text = "\n".join(lines)
    print(text)
    if ctx is not None:
        try:
            ctx.notify(text)
        except Exception:
            pass


if __name__ == "__main__":
    main()
