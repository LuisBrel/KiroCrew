#!/usr/bin/env python3
"""Reminders via the Reminders APP (Shortcuts bridge) -- the path that
actually reaches the modern iCloud Reminders store and every device.

WHY THIS EXISTS (diagnosed 2026-09-17): iCloud Reminders were "upgraded"
(2023-04-19) to Apple's current store. The CalDAV VTODO home for this account
still exposes only a frozen legacy shadow list ("Reminders <warning>") with
Apple's two upgrade notes -- writing there succeeds server-side but NOTHING
ever appears in the Reminders app and no notification fires. The app's real
lists (Daily To-Do's, Kroko's Weekly To-Do's, ... in account "iCloud") are not
exposed over CalDAV at all.

The working route is the signed Shortcuts bridge (same one used for Notes):
Shortcuts runs /usr/bin/osascript OUTSIDE KiroCrew's sandbox, so AppleEvents
reach Reminders.app, which syncs the real store.

Reads:  reminders_app.py lists
        reminders_app.py list --list NAME [--limit N]   (open items + due dates)
        reminders_app.py find --query TEXT [--limit N] [--list NAME]
Writes: reminders_app.py add --title T [--notes N] [--list NAME]
            [--due-at "2026-09-17T21:10"] [--due 2026-09-20] --confirm
        reminders_app.py complete --title-match TEXT [--list NAME] --confirm
        reminders_app.py due --title-match TEXT --list NAME
            [--due-at "2026-09-23T21:00" | --due 2026-09-24] --confirm

Safety: no permanent deletion (the app's delete is not exposed). `complete` is
reversible in the app. Writes are gated by --confirm.

2026-09-23 root-cause fix (bridge stalls reported as permission errors):
  - Measured AppleEvent cost to Reminders: ~0.2-0.4 s per property read. The
    original find fetched 2 properties for EVERY reminder in EVERY list
    (thousands of events) -> blew the 30 s budget on match-all queries and
    wedged the Shortcuts service so every following bridge call failed.
  - find/list now scan SERVER-SIDE with the single fast predicate
    (`whose name contains q` / `whose completed is false` -- single-term
    whose measured ~1 s) and then read properties ONLY for matched/open
    items, index-based, capped at --limit. Do NOT compound whose predicates
    (`completed is false and name contains q` is pathologically slow, >30 s).
  - Do NOT bulk-read properties through a whose-specifier in Reminders
    (`name of hits` / `name of (items 1 thru take of hits)`): compiles fine,
    fails INSTANTLY at runtime (zero output -> misleading bridge_failed).
    Index-iteration with per-item reads is the only runtime-safe pattern.
  - complete completes AT MOST ONE OPEN item (first open match in the first
    matching list). The old loop completed the first match in EVERY list -- a
    latent over-completion bug. Pass --list to scope it.
  - Every generated AppleScript is syntax-checked with `osacompile` BEFORE it
    is sent through the bridge, so a bad script fails immediately with the
    real compiler error instead of a zero-output exit. (Caught on 2026-09-23:
    `st` is a reserved spelling locally and made the whole script fail with
    -2741; avoid 2-letter variable names like `st`.)
  - bridge_failed/bridge_timeout messages no longer claim a permissions
    problem: the Shortcuts -> Reminders automation permission was verified
    working on 2026-09-23; a zero-output exit means a runtime script error or
    a stalled service. Wait ~60 s and retry before suspecting permissions.
"""

from __future__ import annotations

import argparse
try:
    import fcntl  # the bridge's advisory lock (POSIX only)
except ImportError:  # Windows: run_bridge() stops with macos_required
    fcntl = None
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

BRIDGE_SCRIPT = Path(
    os.environ.get(
        "KIRO_APPLESCRIPT_BRIDGE_SCRIPT",
        str(Path.home() / ".kiro/crew/workspace/notes-bridge/current.applescript"),
    )
)
SHORTCUT = os.environ.get("KIRO_APPLESCRIPT_BRIDGE_SHORTCUT", "AppleScript Bridge")
DEFAULT_LIST = "Reminders"


class BridgeError(Exception):
    pass


def _as_str(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _compile_check(script: str) -> None:
    """Syntax-check an AppleScript with osacompile BEFORE using the bridge.

    osacompile only parses (loads terminology from disk, sends no AppleEvents,
    sandbox-safe). A broken script used to reach Shortcuts, exit without
    output, and surface as a misleading bridge_failed. Fail fast with the
    real compiler error instead.
    """
    with tempfile.TemporaryDirectory(prefix="bridge-syntax-") as tmp:
        src = Path(tmp) / "bridge.applescript"
        src.write_text(script)
        try:
            proc = subprocess.run(
                ["osacompile", "-o", str(Path(tmp) / "bridge.scpt"), str(src)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
                text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            raise BridgeError("applescript_syntax_check_timeout: osacompile did not finish in 30 s. "
                              "Nothing was sent.") from None
        if proc.returncode != 0:
            err = (proc.stderr or "").strip().splitlines()
            detail = err[-1] if err else "osacompile failed"
            raise BridgeError(f"applescript_syntax_error: {detail}")


def run_bridge(script: str, budget_secs: float = 30.0, retries: int = 1) -> str:
    """Write the AppleScript to the bridge slot and run the shortcut.

    The script is syntax-checked with osacompile first (fail fast on compile
    errors, without clobbering the shared slot). A permission prompt or a slow
    app can hold the shortcut open, so this polls for output with a hard
    wall-clock budget instead of blocking forever. Never runs two bridge calls
    at once (single fixed slot), and retries once after a pause because the
    Shortcuts service stalls on back-to-back runs.
    """
    if sys.platform != "darwin" or fcntl is None:
        raise BridgeError("macos_required: Reminders runs only on macOS (Shortcuts bridge, "
                          "osacompile). Nothing was read or changed.")
    _compile_check(script)
    # Serialize against other bridge users (this slot is shared with Notes,
    # other sessions and diagnostics): an advisory lock around the call.
    lock_path = BRIDGE_SCRIPT.with_suffix(".lock")
    lock = open(lock_path, "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    BRIDGE_SCRIPT.write_text(script + "\n")
    # NOTE: -o must NOT target the notes-bridge folder itself (a run whose
    # output lands there hangs); use the process temp dir.
    out = Path(tempfile.gettempdir()) / f"kiro-bridge-out-{os.getpid()}.txt"
    out.unlink(missing_ok=True)
    # NOTE: do NOT detach the session (start_new_session=True): the Shortcuts
    # CLI needs the launching (GUI) session's bootstrap context, otherwise the
    # run hangs until the budget expires.
    proc = subprocess.Popen(
        ["shortcuts", "run", SHORTCUT, "-o", str(out)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )
    deadline = time.time() + budget_secs
    while time.time() < deadline:
        if out.exists() and out.stat().st_size > 0:
            text = out.read_text(errors="replace")
            out.unlink(missing_ok=True)
            if proc.poll() is None:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()  # the output is in; a lingering client must not fail it
            lock.close()
            return text
        if proc.poll() is not None and not out.exists():
            lock.close()
            raise BridgeError(
                "bridge_failed: shortcut exited without output. Compile errors are "
                "caught before sending (osacompile pre-check), so this is usually a "
                "runtime script error inside the shortcut or the Shortcuts service "
                "stalling after back-to-back runs. Wait ~60 s and retry; NOT a "
                "permissions problem in most cases."
            )
        time.sleep(0.5)
    proc.kill()
    lock.close()
    if retries > 0:
        time.sleep(8.0)   # the Shortcuts service dislikes back-to-back runs
        return run_bridge(script, budget_secs=budget_secs, retries=retries - 1)
    raise BridgeError(
        "bridge_timeout after %.0fs. The Shortcuts service is likely wedged from "
        "back-to-back runs, or another session is using the shared bridge slot. "
        "Wait ~60 s and retry." % budget_secs
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="reminders_app.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lists", help="lists with open-reminder counts")
    x = sub.add_parser("list", help="open items of one list, with due dates")
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--limit", type=int, default=100)
    x = sub.add_parser("find", help="search reminders by text")
    x.add_argument("--query", "-q", required=True)
    x.add_argument("--limit", type=int, default=30)
    x.add_argument("--list", dest="list_name", default=None,
                   help="restrict search to one list (exact name; errors if unknown)")
    x = sub.add_parser("add", help="create a reminder in the app")
    x.add_argument("--title", required=True)
    x.add_argument("--notes", default="")
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--due-at", dest="due_at", default=None,
                   help="local ISO datetime, e.g. 2026-09-17T21:10")
    x.add_argument("--due", default=None, help="local date YYYY-MM-DD (09:00 alert)")
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("complete", help="mark a reminder completed by text match")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", default=None)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("due", help="set a due date on an existing OPEN reminder")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--due-at", dest="due_at", default=None,
                   help="local ISO datetime, e.g. 2026-09-23T21:00")
    x.add_argument("--due", default=None, help="local date YYYY-MM-DD (09:00 alert)")
    x.add_argument("--confirm", action="store_true")
    return p.parse_args()


def _target_delta(args) -> "int | None":
    now = datetime.now()
    if args.due_at:
        target = datetime.fromisoformat(args.due_at)
    elif args.due:
        d = datetime.strptime(args.due, "%Y-%m-%d")
        target = d.replace(hour=9, minute=0)
    else:
        return None
    delta = int((target - now).total_seconds())
    if delta < -60:
        raise BridgeError("target time is in the past: %s" % target)
    return max(delta, 5)


def cmd_lists(_args) -> None:
    # 2026-09-23: the bare `count of (reminders in l)` counts TOTAL items
    # (completed included) -- the old "open:" label was wrong and inflated
    # every count (Daily To-Do's "open: 30" is really 2 open + 28 done).
    # Report BOTH: open via the single-predicate whose (fast, proven), plus
    # total for the completed-item clutter picture.
    out = run_bridge(
        'set out to ""\n'
        'tell application "Reminders"\n'
        "  repeat with l in lists\n"
        '    set out to out & (name of l) & " | open: " & (count of (reminders of l whose completed is false)) & " | total: " & (count of (reminders of l)) & linefeed\n'
        "  end repeat\n"
        "end tell\n"
        "return out\n"
    )
    lists = [ln for ln in out.splitlines() if ln.strip()]
    print(json.dumps({"ok": True, "count": len(lists), "lists": lists}))


def cmd_list_items(args) -> None:
    """Open items of ONE list with due dates -- the organizing/consolidation view."""
    list_arg = _as_str(args.list_name)
    # Proven primitives only (2026-09-23 E2E): the exact-list lookup loop from
    # cmd_add, a single-predicate whose on one list, index-iteration with
    # per-item reads. Three reads per open item (name, due date, output cap).
    out = run_bridge(
        f'set listName to "{list_arg}"\n'
        f'set limit to {max(1, min(args.limit, 100))}\n'
        'set out to ""\n'
        'set n to 0\n'
        'tell application "Reminders"\n'
        "  set targetList to missing value\n"
        "  repeat with l in lists\n"
        '    if (name of l) is listName then set targetList to l\n'
        "  end repeat\n"
        "  if targetList is missing value then\n"
        '    return "ERROR: list not found: " & listName\n'
        "  end if\n"
        "  set hits to (reminders of targetList whose completed is false)\n"
        "  set hCount to count of hits\n"
        "  repeat with i from 1 to hCount\n"
        "    if n is greater than or equal to limit then exit repeat\n"
        "    set r to item i of hits\n"
        "    try\n"
        "      set nm to name of r\n"
        '      set dd to "-"\n'
        "      try\n"
        "        set d to due date of r\n"
        "        if d is not missing value then set dd to (d as string)\n"
        "      end try\n"
        '      set out to out & nm & " | due: " & dd & linefeed\n'
        "      set n to n + 1\n"
        "    end try\n"
        "  end repeat\n"
        "end tell\n"
        "return out\n"
    , budget_secs=60.0  # open items x 3 reads; a 50-item list needs ~30-45 s
    )
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if lines and lines[0].startswith("ERROR:"):
        raise BridgeError(lines[0])
    print(json.dumps({"ok": True, "list": args.list_name, "count": len(lines), "items": lines}))


def cmd_find(args) -> None:
    q = _as_str(args.query.lower())
    list_arg = _as_str(args.list_name or "")
    # Design (all primitives runtime-proven 2026-09-23): the SINGLE-predicate
    # whose filter is fast natively (~1 s across all lists); COMPOUND whose
    # predicates (`completed is false and name contains q`) are pathologically
    # slow in Reminders' AppleScript bridge (>30 s), and bulk property reads
    # through a whose-specifier fail instantly. So: single-predicate filter,
    # then per-item name/completed reads on MATCHED items only, capped at
    # --limit => at most 2 x limit AppleEvents per query.
    out = run_bridge(
        f'set q to "{q}"\n'
        f'set limit to {max(1, min(args.limit, 100))}\n'
        f'set listName to "{list_arg}"\n'
        'set out to ""\n'
        'set n to 0\n'
        'tell application "Reminders"\n'
        "  set matchingLists to lists\n"
        '  if listName is not "" then\n'
        "    set matchingLists to (lists whose name is listName)\n"
        '    if (count of matchingLists) is 0 then return "ERROR: list not found: " & listName\n'
        "  end if\n"
        "  repeat with l in matchingLists\n"
        "    if n is greater than or equal to limit then exit repeat\n"
        "    set hits to (reminders of l whose name contains q)\n"
        "    set hCount to count of hits\n"
        "    if hCount is greater than 0 then\n"
        "      set lname to (name of l)\n"
        "      repeat with i from 1 to hCount\n"
        "        if n is greater than or equal to limit then exit repeat\n"
        "        set r to item i of hits\n"
        "        try\n"
        "          set nm to name of r\n"
        '          set stat to "open"\n'
        '          if (completed of r) is true then set stat to "done"\n'
        '          set out to out & nm & " | list: " & lname & " | " & stat & linefeed\n'
        "          set n to n + 1\n"
        "        end try\n"
        "      end repeat\n"
        "    end if\n"
        "  end repeat\n"
        "end tell\n"
        "return out\n"
    , budget_secs=60.0  # heavy scans (match-all queries) can need ~0.3 s per matched item
    )
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if lines and lines[0].startswith("ERROR:"):
        raise BridgeError(lines[0])
    print(json.dumps({"ok": True, "query": args.query, "count": len(lines), "hits": lines}))


def cmd_add(args) -> None:
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing created - add --confirm",
                          "title": args.title, "list": args.list_name,
                          "due_at": args.due_at, "due": args.due}))
        return
    delta = _target_delta(args)
    script = [
        'set out to ""',
        'tell application "Reminders"',
        "  set targetList to missing value",
        "  repeat with l in lists",
        f'    if (name of l) is "{_as_str(args.list_name)}" then set targetList to l',
        "  end repeat",
        "  if targetList is missing value then",
        f'    return "ERROR: list not found: {_as_str(args.list_name)}"',
        "  end if",
    ]
    props = f'{{name:"{_as_str(args.title)}"'
    if args.notes:
        props += f', body:"{_as_str(args.notes)}"'
    if delta is not None:
        script.append(f"  set d to (current date) + {delta}")
        props += ", due date:d, remind me date:d"
    props += "}"
    script.append(f"  make new reminder at end of targetList with properties {props}")
    script.append('  return "OK: added to " & (name of targetList)')
    script.append("end tell")
    out = run_bridge("\n".join(script) + "\n", retries=0)  # a write: never run it twice
    line = out.strip().splitlines()[0] if out.strip() else ""
    if not line.startswith("OK"):
        raise BridgeError(line or "bridge_no_output")
    print(json.dumps({"ok": True, "added": args.title, "list": args.list_name, "at": line}))


def cmd_complete(args) -> None:
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "title_match": args.title_match, "list": args.list_name}))
        return
    match = _as_str(args.title_match)
    list_arg = _as_str(args.list_name or "")
    # NOTE: completes AT MOST ONE open item -- the first open match in the first
    # list that has one. The 2026-09-17 version completed the first match in EVERY
    # list (inner `exit repeat` only), silently over-completing.
    script = [
        'set out to ""',
        f'set match to "{match}"',
        f'set listName to "{list_arg}"',
        'tell application "Reminders"',
        "  set matchingLists to lists",
        '  if listName is not "" then',
        "    set matchingLists to (lists whose name is listName)",
        '    if (count of matchingLists) is 0 then return "ERROR: list not found: " & listName',
        "  end if",
        "  repeat with l in matchingLists",
        "    set hits to (reminders of l whose name contains match)",
        "    repeat with i from 1 to (count of hits)",
        "      set r to item i of hits",
        "      if (completed of r) is false then",
        "        set completed of r to true",
        '        set out to out & "OK: completed " & (name of r) & " in " & (name of l) & linefeed',
        "        exit repeat",
        "      end if",
        "    end repeat",
        '    if out is not "" then exit repeat',
        "  end repeat",
        "end tell",
        "return out",
    ]
    out = run_bridge("\n".join(script) + "\n", retries=0)  # a rerun would complete a SECOND item
    done = [ln for ln in out.splitlines() if ln.strip()]
    if done and done[0].startswith("ERROR:"):
        raise BridgeError(done[0])
    if not done:
        raise BridgeError("reminder_not_found: no open reminder matched; nothing changed")
    print(json.dumps({"ok": True, "completed": done}))


def cmd_due(args) -> None:
    """Set due date + alert on an existing OPEN reminder (non-destructive,
    reversible in the app). Scoped to ONE list; matches by text; touches at
    most the first OPEN match -- same at-most-one semantics as complete."""
    if not args.due_at and not args.due:
        raise BridgeError("due_date_required: pass --due or --due-at")
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "title_match": args.title_match, "list": args.list_name,
                          "due_at": args.due_at, "due": args.due}))
        return
    delta = _target_delta(args)
    match = _as_str(args.title_match)
    script = [
        'set out to ""',
        f'      set match to "{match}"',
        'tell application "Reminders"',
        "  set targetList to missing value",
        "  repeat with l in lists",
        f'    if (name of l) is "{_as_str(args.list_name)}" then set targetList to l',
        "  end repeat",
        "  if targetList is missing value then",
        f'    return "ERROR: list not found: {_as_str(args.list_name)}"',
        "  end if",
        "  set hits to (reminders of targetList whose name contains match)",
        "  set hCount to count of hits",
        "  repeat with i from 1 to hCount",
        "    set r to item i of hits",
        "    if (completed of r) is false then",
        f"      set d to (current date) + {delta}",
        '      set stat to ""',
        "      set dueSet to false",
        "      set remindSet to false",
        "      try",
        "        set due date of r to d",
        "        set dueSet to true",
        '        set stat to stat & "due-set"',
        "      on error errMsg",
        '        set stat to stat & "due-FAILED(" & errMsg & ")"',
        "      end try",
        "      try",
        "        set remind me date of r to d",
        "        set remindSet to true",
        '        set stat to stat & " remind-set"',
        "      on error errMsg",
        '        set stat to stat & " remind-FAILED(" & errMsg & ")"',
        "      end try",
        '      if dueSet and remindSet then',
        '        set out to out & "OK: " & stat & " -> " & (name of r) & linefeed',
        '      else if dueSet or remindSet then',
        '        set out to out & "PARTIAL: " & stat & " -> " & (name of r) & linefeed',
        '      else',
        '        set out to out & "ERROR: " & stat & " -> " & (name of r) & linefeed',
        '      end if',
        "      exit repeat",
        "    end if",
        "  end repeat",
        "end tell",
        "return out",
    ]
    out = run_bridge("\n".join(script) + "\n", retries=0)  # a write: never run it twice
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if lines and lines[0].startswith(("ERROR:", "PARTIAL:")):
        raise BridgeError(lines[0])
    if not lines:
        raise BridgeError("reminder_not_found: no open reminder matched; nothing changed")
    print(json.dumps({"ok": True, "scheduled": lines}))


HANDLERS = {"lists": cmd_lists, "list": cmd_list_items, "find": cmd_find,
            "add": cmd_add, "complete": cmd_complete, "due": cmd_due}


def main() -> None:
    args = parse_args()
    try:
        HANDLERS[args.cmd](args)
    except BridgeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
