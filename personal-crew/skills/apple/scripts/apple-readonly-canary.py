#!/usr/bin/env python3
"""Run a bounded Apple read canary and print only sanitized results.

Read-only. Runs the current self-contained Apple CLI surface and prints counts
and status flags only -- never note titles, snippets, event titles or reminder
titles.

History: this canary previously drove the `mcps/apple` MCP server over JSON-RPC.
That server was retired on 2026-09-15 in favour of the self-contained scripts in
`skills/apple/scripts/`, so the MCP form could no longer run. It now calls those
scripts directly. On 2026-10-01 it moved from the agents repository's
`scripts/agents/` into this folder, beside the scripts it runs, and resolves them
from its own location (the kirocrew_apps checkout or the installed app):

  day_snapshot.py --days 1   -> Calendar + Reminders (Reminders via the app bridge)
  notes.py search --limit 1  -> one bounded Notes metadata result

No `--mail` is passed: the canary must not require mail credentials. A payload
that cannot be parsed, or that reports a failed section, makes the canary fail
closed rather than report a false OK.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


APPLE_SCRIPTS = Path(__file__).resolve().parent
DAY_SNAPSHOT = APPLE_SCRIPTS / "day_snapshot.py"
NOTES = APPLE_SCRIPTS / "notes.py"


def _run(script: Path, args: list[str], timeout: int = 75) -> tuple[int, dict[str, object] | None, str | None]:
    """Run one read-only script and parse a single JSON object from stdout."""
    if not script.is_file():
        return 1, None, "script_missing:" + script.name
    try:
        completed = subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 1, None, "canary_timeout"
    text = completed.stdout.strip()
    if not text:
        return completed.returncode, None, "empty_output"
    try:
        payload = json.loads(text.splitlines()[-1])
    except json.JSONDecodeError:
        return completed.returncode, None, "invalid_json_output"
    if not isinstance(payload, dict):
        return completed.returncode, None, "invalid_output_shape"
    return completed.returncode, payload, None


def _sanitize_snapshot(payload: dict[str, object] | None, error: str | None) -> dict[str, object]:
    if payload is None:
        return {"ok": False, "error": error or "snapshot_unavailable"}
    events = payload.get("calendar_events")
    due = payload.get("reminders_due")
    return {
        "ok": payload.get("calendar_ok") is True and payload.get("reminders_ok") is True,
        "calendar_ok": payload.get("calendar_ok") is True,
        "calendar_event_count": len(events) if isinstance(events, list) else 0,
        "calendar_error": payload.get("calendar_error") if isinstance(payload.get("calendar_error"), str) else None,
        "reminders_ok": payload.get("reminders_ok") is True,
        "reminders_source": payload.get("reminders_source") if isinstance(payload.get("reminders_source"), str) else None,
        "reminders_due_count": len(due) if isinstance(due, list) else 0,
        "reminders_error": payload.get("reminders_error") if isinstance(payload.get("reminders_error"), str) else None,
    }


def _sanitize_notes(payload: dict[str, object] | None, error: str | None) -> dict[str, object]:
    if payload is None:
        return {"ok": False, "error": error or "notes_unavailable"}
    notes = payload.get("notes")
    return {
        "ok": payload.get("ok") is True and isinstance(notes, list),
        "count": len(notes) if isinstance(notes, list) else 0,
        "error": None,
    }


def main() -> int:
    snapshot_code, snapshot_payload, snapshot_error = _run(DAY_SNAPSHOT, ["--days", "1"])
    notes_code, notes_payload, notes_error = _run(NOTES, ["search", "--limit", "1"])

    snapshot = _sanitize_snapshot(snapshot_payload, snapshot_error)
    notes = _sanitize_notes(notes_payload, notes_error)
    output = {
        "ok": snapshot_code == 0 and notes_code == 0 and snapshot.get("ok") is True and notes.get("ok") is True,
        "snapshot": snapshot,
        "notes": notes,
    }
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
