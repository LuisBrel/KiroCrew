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
        reminders_app.py list --list NAME [--limit N] [--completed]
        reminders_app.py find --query TEXT [--limit N] [--list NAME]
Writes: reminders_app.py add --title T [--notes N] [--list NAME] [--priority 0-9]
            [--flag] [--due-at "2026-09-17T21:10"] [--due 2026-09-20] --confirm
        reminders_app.py update --title-match TEXT [--list NAME] [--name NEW]
            [--notes N] [--priority P] [--flag|--unflag] [--all] --confirm
        reminders_app.py complete --title-match TEXT [--list NAME] [--all] --confirm
        reminders_app.py reopen --title-match TEXT [--list NAME] [--all]
            | reopen --completed --list NAME [--all] --confirm
        reminders_app.py delete --title-match TEXT --list NAME [--all]
            | delete --completed --list NAME --confirm
        reminders_app.py move --title-match TEXT --from LIST --to LIST
            [--all] --confirm
        reminders_app.py order --title-match TEXT --list NAME --to top|bottom --confirm
        reminders_app.py due --title-match TEXT --list NAME
            [--due-at "2026-09-23T21:00" | --due 2026-09-24] --confirm
        reminders_app.py create-list --name NAME [--color "#FF0000"] --confirm
        reminders_app.py update-list --list NAME [--name NEW] [--color "#FF0000"] --confirm
        reminders_app.py delete-list --list NAME [--force] --confirm

Safety (2026-11-14): deletion IS now exposed and it is PERMANENT -- Reminders
has no Recently Deleted and this script has no undo. `delete` and `delete-list`
act only on an explicit target, require --confirm, and preview their match count
on a dry run. `delete-list` refuses a non-empty list unless --force is also
given. `complete` stays the reversible option; `reopen` undoes it.
Every write is gated by --confirm and every write call sets retries=0 and
write=True: a write is never resent, and a no-output send is reported as
write_outcome_unknown rather than as a read failure.

Apple-scripting limits (probed 2026-11-14, not fixable here): tags, url,
recurrence, sections/columns, attachments, sub-tasks and independent
early-alert offsets are NOT exposed by Reminders' AppleScript dictionary
(Reminders.sdef). `remind me date` mirrors `due date`, so a due time and its
alert cannot be set apart. reorder applies to reminders, not to lists (lists
have no order property).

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
import re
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
        except OSError as exc:
            # osacompile is the pre-flight gate itself; without it nothing can be sent.
            raise BridgeError(
                "osacompile_missing: could not run osacompile (%s). Nothing was sent; "
                "install the Xcode command line tools." % exc
            ) from None
        if proc.returncode != 0:
            err = (proc.stderr or "").strip().splitlines()
            detail = err[-1] if err else "osacompile failed"
            raise BridgeError(f"applescript_syntax_error: {detail}")


def run_bridge(script: str, budget_secs: float = 30.0, retries: int = 1,
               write: bool = False) -> str:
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
    if write and retries:
        # A write must never be sent twice: the first send may already have applied.
        retries = 0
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
    try:
        proc = subprocess.Popen(
            ["shortcuts", "run", SHORTCUT, "-o", str(out)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
    except OSError as exc:
        # The CLI never started: nothing was sent, so this is safe to retry.
        lock.close()
        raise BridgeError(
            "shortcut_launch_failed: could not start the Shortcuts CLI (%s). "
            "Nothing was sent and nothing changed." % exc
        ) from None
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
                "write_outcome_unknown: the shortcut produced no output after a "
                "single write send, so the change may or may not have applied. "
                "Re-read the list (list/find) before retrying, and never blind-"
                "repeat a delete, move or complete."
                if write else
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
        return run_bridge(script, budget_secs=budget_secs, retries=retries - 1,
                          write=write)
    raise BridgeError(
        ("write_outcome_unknown: no output within %.0fs. The write may or may not "
         "have applied -- re-read before retrying." % budget_secs)
        if write else
        "bridge_timeout after %.0fs. The Shortcuts service is likely wedged from "
        "back-to-back runs, or another session is using the shared bridge slot. "
        "Wait ~60 s and retry." % budget_secs
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="reminders_app.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lists", help="lists with open-reminder counts")
    x = sub.add_parser("list", help="items of one list, with due dates")
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--limit", type=int, default=100)
    x.add_argument("--completed", action="store_true",
                   help="show COMPLETED items instead of open ones")
    x = sub.add_parser("find", help="search reminders by text")
    x.add_argument("--query", "-q", required=True)
    x.add_argument("--limit", type=int, default=30)
    x.add_argument("--list", dest="list_name", default=None,
                   help="restrict search to one list (exact name; errors if unknown)")
    x = sub.add_parser("add", help="create a reminder in the app")
    x.add_argument("--title", required=True)
    x.add_argument("--notes", default="")
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--priority", type=int, default=None,
                   help="0 none, 1-4 high, 5 medium, 6-9 low")
    x.add_argument("--flag", action="store_true", help="mark the reminder flagged")
    x.add_argument("--due-at", dest="due_at", default=None,
                   help="local ISO datetime, e.g. 2026-09-17T21:10")
    x.add_argument("--due", default=None, help="local date YYYY-MM-DD (09:00 alert)")
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("update", help="edit name/notes/priority/flag of reminders")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--name", default=None, help="new title")
    x.add_argument("--notes", default=None, help="replace the notes/body")
    x.add_argument("--priority", type=int, default=None)
    x.add_argument("--flag", dest="set_flag", action="store_true")
    x.add_argument("--unflag", dest="clear_flag", action="store_true")
    x.add_argument("--all", action="store_true",
                   help="apply to every match (--name refused in bulk)")
    x.add_argument("--limit", type=int, default=25)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("complete", help="mark a reminder completed by text match")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", default=None)
    x.add_argument("--all", action="store_true",
                   help="complete every open match in one list (needs --list)")
    x.add_argument("--limit", type=int, default=25)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("reopen", help="set completed back to false")
    x.add_argument("--title-match", dest="title_match", default=None)
    x.add_argument("--list", dest="list_name", default=None)
    x.add_argument("--completed", action="store_true",
                   help="reopen ALL completed items in --list (no title match)")
    x.add_argument("--all", action="store_true")
    x.add_argument("--limit", type=int, default=25)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("delete", help="DELETE reminders permanently (no undo)")
    x.add_argument("--title-match", dest="title_match", default=None)
    x.add_argument("--list", dest="list_name", required=True)
    x.add_argument("--completed", action="store_true",
                   help="delete ALL completed items in the list")
    x.add_argument("--all", action="store_true")
    x.add_argument("--limit", type=int, default=25)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("move", help="move reminders to another list")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--from", dest="from_list", required=True)
    x.add_argument("--to", dest="to_list", required=True)
    x.add_argument("--all", action="store_true")
    x.add_argument("--limit", type=int, default=25)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("order", help="move a reminder to the top or bottom of its list")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", required=True)
    x.add_argument("--to", dest="position", choices=("top", "bottom"), required=True)
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("due", help="set a due date on an existing OPEN reminder")
    x.add_argument("--title-match", dest="title_match", required=True)
    x.add_argument("--list", dest="list_name", default=DEFAULT_LIST)
    x.add_argument("--due-at", dest="due_at", default=None,
                   help="local ISO datetime, e.g. 2026-09-23T21:00")
    x.add_argument("--due", default=None, help="local date YYYY-MM-DD (09:00 alert)")
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("create-list", help="create a new reminder list")
    x.add_argument("--name", required=True)
    x.add_argument("--color", default=None, help='hex like "#FF0000"')
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("update-list", help="rename or recolor a reminder list")
    x.add_argument("--list", dest="list_name", required=True)
    x.add_argument("--name", default=None, help="new list name")
    x.add_argument("--color", default=None, help='hex like "#FF0000"')
    x.add_argument("--confirm", action="store_true")
    x = sub.add_parser("delete-list", help="DELETE a reminder list and all its items")
    x.add_argument("--list", dest="list_name", required=True)
    x.add_argument("--force", action="store_true",
                   help="required when the list still holds reminders")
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
    """Items of ONE list with due dates -- open by default, --completed for done."""
    list_arg = _as_str(args.list_name)
    done = bool(getattr(args, "completed", False))
    done_flag = "true" if done else "false"
    done_read = (
        '      set dc to "-"\n'
        "      try\n"
        "        set cdte to completion date of r\n"
        "        if cdte is not missing value then set dc to (cdte as string)\n"
        "      end try\n"
        if done else ""
    )
    done_out = (
        '      set out to out & nm & " | due: " & dd & " | done: " & dc & linefeed\n'
        if done else
        '      set out to out & nm & " | due: " & dd & linefeed\n'
    )
    # Proven primitives only (2026-09-23 E2E): the exact-list lookup loop from
    # cmd_add, a single-predicate whose on one list, index-iteration with
    # per-item reads. Three reads per item (name, due date, output cap).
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
        f"  set hits to (reminders of targetList whose completed is {done_flag})\n"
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
        + done_read +
        done_out +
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
    print(json.dumps({"ok": True, "list": args.list_name,
                      "completed": done, "count": len(lines), "items": lines}))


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
    priority = getattr(args, "priority", None)
    if priority is not None and not 0 <= priority <= 9:
        raise BridgeError("priority_out_of_range: 0-9 (0 none, 1-4 high, 5 medium, 6-9 low)")
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing created - add --confirm",
                          "title": args.title, "list": args.list_name,
                          "priority": priority, "flagged": getattr(args, "flag", False),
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
    if priority is not None:
        props += f", priority:{priority}"
    if getattr(args, "flag", False):
        props += ", flagged:true"
    if delta is not None:
        script.append(f"  set d to (current date) + {delta}")
        props += ", due date:d, remind me date:d"
    props += "}"
    script.append(f"  make new reminder at end of targetList with properties {props}")
    script.append('  return "OK: added to " & (name of targetList)')
    script.append("end tell")
    out = run_bridge("\n".join(script) + "\n", retries=0, write=True)  # a write: never run it twice
    line = out.strip().splitlines()[0] if out.strip() else ""
    if not line.startswith("OK"):
        raise BridgeError(line or "bridge_no_output")
    print(json.dumps({"ok": True, "added": args.title, "list": args.list_name, "at": line}))


def cmd_complete(args) -> None:
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "title_match": args.title_match, "list": args.list_name,
                          "all": getattr(args, "all", False)}))
        return
    match = _as_str(args.title_match)
    list_arg = _as_str(args.list_name or "")
    if getattr(args, "all", False):
        if not list_arg:
            raise BridgeError("list_required: --all completes inside one list; pass --list")
        limit = max(1, min(args.limit, 100))
        script = [
            'set out to ""',
            f'set limit to {limit}',
            'tell application "Reminders"',
            *_lookup(list_arg),
            f'  set hCount to count of (reminders of targetList whose name contains "{match}")',
            '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched"',
            '  if hCount > limit then return "ERROR: too_many_matches: " & hCount & " > " & limit',
            f'  set completed of (every reminder of targetList whose name contains "{match}") to true',
            '  return "OK: completed " & hCount & " in " & (name of targetList)',
            'end tell',
        ]
        out = run_bridge("\n".join(script) + "\n", retries=0, write=True)
        line = out.strip().splitlines()[0] if out.strip() else ""
        if line.startswith("ERROR"):
            raise BridgeError(line)
        if not line.startswith("OK"):
            raise BridgeError(line or "bridge_no_output")
        print(json.dumps({"ok": True, "completed": line}))
        return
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
    out = run_bridge("\n".join(script) + "\n", retries=0, write=True)  # a rerun would complete a SECOND item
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
    out = run_bridge("\n".join(script) + "\n", retries=0, write=True)  # a write: never run it twice
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if lines and lines[0].startswith(("ERROR:", "PARTIAL:")):
        raise BridgeError(lines[0])
    if not lines:
        raise BridgeError("reminder_not_found: no open reminder matched; nothing changed")
    print(json.dumps({"ok": True, "scheduled": lines}))


def _lookup(list_arg: str) -> "list[str]":
    """AppleScript lines that resolve `targetList` by EXACT name, or return ERROR.

    A name-based specifier (`first list whose name is ...`) is used, NOT a
    reference captured from `repeat with l in lists`: that reference is an
    index specifier ("item 11 of every list") and `delete` on it dies with
    -1728 once anything shifts. Probed 2026-11-14 -- the loop form silently
    broke list deletion while still working for property sets.
    """
    return [
        "  try",
        f'    set targetList to first list whose name is "{list_arg}"',
        "  on error",
        f'    return "ERROR: list not found: {list_arg}"',
        "  end try",
    ]


def _match_exprs(match: str, use_text: bool, done_state: str = "true"):
    """(read expr, mutate expr) built from ONE whose predicate.

    Text matching and state filtering are never combined: a compound whose
    (`completed is false and name contains q`) is pathologically slow in
    Reminders' bridge, and bulk property reads through a whose-specifier fail
    at runtime. Single-predicate only, per the 2026-09-23 findings.
    """
    if use_text:
        return (f'(reminders of targetList whose name contains "{match}")',
                f'(every reminder of targetList whose name contains "{match}")')
    return (f'(reminders of targetList whose completed is {done_state})',
            f'(every reminder of targetList whose completed is {done_state})')


def _first_line(out: str) -> str:
    lines = [ln for ln in out.splitlines() if ln.strip()]
    if not lines:
        raise BridgeError("bridge_no_output: the shortcut returned nothing")
    if lines[0].startswith(("ERROR:", "PARTIAL:")):
        raise BridgeError(lines[0])
    return lines[0]


def _color(value):
    if value is None:
        return None
    if not re.match(r"^#[0-9A-Fa-f]{6}$", value):
        raise BridgeError("color_invalid: use a hex colour like #FF0000")
    return value.upper()


def cmd_reopen(args) -> None:
    """Completed -> false (undo a completion). --list is required: reopening is
    never allowed to sweep every list by accident."""
    match = _as_str(args.title_match or "")
    use_text = bool(match)
    if not use_text and not args.completed:
        raise BridgeError("target_required: pass --title-match TEXT or --completed")
    list_arg = _as_str(args.list_name or "")
    if not list_arg:
        raise BridgeError("list_required: reopen needs --list")
    bulk = bool(args.all or args.completed)
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "title_match": args.title_match, "list": args.list_name,
                          "completed": args.completed, "all": bulk}))
        return
    limit = max(1, min(args.limit, 100))
    reads, every = _match_exprs(match, use_text, done_state="true")
    script = ['set out to ""', f'set limit to {limit}', 'tell application "Reminders"',
              *_lookup(list_arg)]
    if bulk:
        script += [
            f'  set hCount to count of {reads}',
            '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched"',
            '  if hCount > limit then return "ERROR: too_many_matches: " & hCount & " > " & limit',
            f'  set completed of {every} to false',
            '  return "OK: reopened " & hCount & " in " & (name of targetList)',
        ]
    else:
        script += [
            f'  set hits to {reads}',
            '  set hCount to count of hits',
            '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched"',
            '  repeat with i from 1 to hCount',
            '    set r to item i of hits',
            '    if (completed of r) is true then',
            '      set completed of r to false',
            '      return "OK: reopened " & (name of r)',
            '    end if',
            '  end repeat',
            '  return "ERROR: reminder_not_found: no completed reminder matched"',
        ]
    script.append('end tell')
    print(json.dumps({"ok": True, "reopened": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_delete(args) -> None:
    """Delete reminders PERMANENTLY. Dry run reports the match count; the real
    run re-counts, refuses above --limit, then deletes. --list is required."""
    match = _as_str(args.title_match or "")
    use_text = bool(match)
    if not use_text and not args.completed:
        raise BridgeError("target_required: pass --title-match TEXT or --completed")
    list_arg = _as_str(args.list_name)
    reads, every = _match_exprs(match, use_text, done_state="true")
    bulk = bool(args.all or args.completed)
    if not args.confirm:
        out = run_bridge("\n".join([
            'tell application "Reminders"',
            *_lookup(list_arg),
            f'  return "COUNT: " & (count of {reads})',
            'end tell',
        ]) + "\n", retries=0, write=True)
        line = _first_line(out)
        n = line.split(":", 1)[1].strip() if line.startswith("COUNT:") else "?"
        print(json.dumps({"mode": "preview",
                          "note": "nothing deleted - add --confirm to DELETE PERMANENTLY",
                          "matches": int(n) if n.isdigit() else n,
                          "title_match": args.title_match, "list": args.list_name,
                          "all": bulk}))
        return
    limit = max(1, min(args.limit, 100))
    script = ['set out to ""', f'set limit to {limit}', 'tell application "Reminders"',
              *_lookup(list_arg)]
    if bulk:
        script += [
            f'  set hCount to count of {reads}',
            '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched"',
            '  if hCount > limit then return "ERROR: too_many_matches: " & hCount & " > " & limit',
            f'  delete {every}',
            '  return "OK: deleted " & hCount & " from " & (name of targetList)',
        ]
    else:
        script += [
            f'  set hits to {reads}',
            '  if (count of hits) is 0 then return "ERROR: reminder_not_found: nothing matched"',
            '  set r to item 1 of hits',
            '  set nm to name of r',
            '  delete r',
            '  return "OK: deleted " & nm',
        ]
    script.append('end tell')
    print(json.dumps({"ok": True, "deleted": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_move(args) -> None:
    """Move matching reminders from --from to --to. One item, or every match."""
    match = _as_str(args.title_match)
    src = _as_str(args.from_list)
    dst = _as_str(args.to_list)
    if src == dst:
        raise BridgeError("same_list: --from and --to are the same list")
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing moved - add --confirm",
                          "title_match": args.title_match, "from": args.from_list,
                          "to": args.to_list, "all": args.all}))
        return
    limit = max(1, min(args.limit, 100))
    script = ['set out to ""', f'set limit to {limit}', 'tell application "Reminders"',
              *_lookup(src), '  set srcList to targetList', *_lookup(dst),
              '  set dstList to targetList',
              f'  set hits to (reminders of srcList whose name contains "{match}")',
              '  set hCount to count of hits',
              '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched in source list"']
    if args.all:
        script += [
            '  if hCount > limit then return "ERROR: too_many_matches: " & hCount & " > " & limit',
            '  repeat with i from hCount to 1 by -1',
            '    set r to item i of hits',
            '    move r to dstList',
            '  end repeat',
            '  return "OK: moved " & hCount & " to " & (name of dstList)',
        ]
    else:
        script += [
            '  set r to item 1 of hits',
            '  set nm to name of r',
            '  move r to dstList',
            '  return "OK: moved " & nm & " to " & (name of dstList)',
        ]
    script.append('end tell')
    print(json.dumps({"ok": True, "moved": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_update(args) -> None:
    """Edit name/notes/priority/flag. Bulk mode refuses --name (same-title sweep)."""
    if args.set_flag and args.clear_flag:
        raise BridgeError("flag_conflict: pass --flag or --unflag, not both")
    priority = args.priority
    if priority is not None and not 0 <= priority <= 9:
        raise BridgeError("priority_out_of_range: 0-9 (0 none, 1-4 high, 5 medium, 6-9 low)")
    sets = []
    assigns = []
    if args.name is not None:
        sets.append({"name": args.name})
        assigns.append(f'      set name of r to "{_as_str(args.name)}"')
    if args.notes is not None:
        sets.append({"body": args.notes})
        assigns.append(f'      set body of r to "{_as_str(args.notes)}"')
    if priority is not None:
        sets.append({"priority": priority})
        assigns.append(f"      set priority of r to {priority}")
    if args.set_flag:
        sets.append({"flagged": True})
        assigns.append("      set flagged of r to true")
    if args.clear_flag:
        sets.append({"flagged": False})
        assigns.append("      set flagged of r to false")
    if not sets:
        raise BridgeError("no_changes: pass --name/--notes/--priority/--flag/--unflag")
    if args.all and args.name is not None:
        raise BridgeError("bulk_rename_refused: --name needs one match (drop --all)")
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "title_match": args.title_match, "list": args.list_name,
                          "changes": sets, "all": args.all}))
        return
    match = _as_str(args.title_match)
    list_arg = _as_str(args.list_name)
    limit = max(1, min(args.limit, 100))
    reads, every = _match_exprs(match, True)
    assign = "\n".join(assigns)
    script = ['set out to ""', f'set limit to {limit}', 'tell application "Reminders"',
              *_lookup(list_arg),
              f'  set hits to {reads}',
              '  set hCount to count of hits',
              '  if hCount is 0 then return "ERROR: reminder_not_found: nothing matched"']
    if args.all:
        script += [
            '  if hCount > limit then return "ERROR: too_many_matches: " & hCount & " > " & limit',
            '  repeat with i from 1 to hCount',
            '    set r to item i of hits',
            assign,
            '  end repeat',
            '  return "OK: updated " & hCount & " in " & (name of targetList)',
        ]
    else:
        script += [
            '  set r to item 1 of hits',
            assign,
            '  return "OK: updated " & (name of r)',
        ]
    script.append('end tell')
    print(json.dumps({"ok": True, "updated": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_order(args) -> None:
    """Move one reminder to the top or bottom of its own list."""
    match = _as_str(args.title_match)
    list_arg = _as_str(args.list_name)
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing moved - add --confirm",
                          "title_match": args.title_match, "list": args.list_name,
                          "to": args.position}))
        return
    target = "beginning of targetList" if args.position == "top" else "end of targetList"
    script = [
        'set out to ""',
        'tell application "Reminders"',
        *_lookup(list_arg),
        f'  set hits to (reminders of targetList whose name contains "{match}")',
        '  if (count of hits) is 0 then return "ERROR: reminder_not_found: nothing matched"',
        '  set r to item 1 of hits',
        '  set nm to name of r',
        f'  move r to {target}',
        '  return "OK: moved " & nm & " to ' + args.position + ' of " & (name of targetList)',
        'end tell',
    ]
    print(json.dumps({"ok": True, "ordered": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_create_list(args) -> None:
    """Create a list, optionally with a colour."""
    list_name = _as_str(args.name)
    if not args.name.strip():
        raise BridgeError("name_required: pass a non-empty --name")
    color = _color(args.color)
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing created - add --confirm",
                          "name": args.name, "color": color}))
        return
    script = [
        'set out to ""',
        'tell application "Reminders"',
        f'  if (count of (lists whose name is "{list_name}")) > 0 then return "ERROR: list_exists: {list_name}"',
        f'  set newList to make new list with properties {{name:"{list_name}"}}',
    ]
    if color:
        script.append(f'  set color of newList to "{color}"')
    script += [
        '  return "OK: created " & (name of newList) & " (" & (id of newList) & ")"',
        'end tell',
    ]
    print(json.dumps({"ok": True, "created": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_update_list(args) -> None:
    """Rename a list and/or set its colour."""
    old = _as_str(args.list_name)
    new = _as_str(args.name) if args.name is not None else None
    color = _color(args.color)
    if new is None and color is None:
        raise BridgeError("no_changes: pass --name and/or --color")
    if new is not None and not args.name.strip():
        raise BridgeError("name_required: pass a non-empty --name")
    if not args.confirm:
        print(json.dumps({"mode": "preview", "note": "nothing changed - add --confirm",
                          "list": args.list_name, "name": args.name, "color": color}))
        return
    script = ['set out to ""', 'tell application "Reminders"', *_lookup(old)]
    if new is not None:
        script += [
            f'  if (count of (lists whose name is "{new}")) > 0 then return "ERROR: list_exists: {new}"',
            f'  set name of targetList to "{new}"',
        ]
    if color:
        script.append(f'  set color of targetList to "{color}"')
    script += ['  return "OK: " & (name of targetList)', 'end tell']
    print(json.dumps({"ok": True, "updated": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


def cmd_delete_list(args) -> None:
    """Delete a list and everything in it PERMANENTLY. Non-empty lists need --force."""
    list_arg = _as_str(args.list_name)
    if not args.confirm:
        out = run_bridge("\n".join([
            'tell application "Reminders"',
            *_lookup(list_arg),
            '  set totalCount to count of reminders of targetList',
            '  set openCount to count of (reminders of targetList whose completed is false)',
            '  return "COUNT: " & openCount & " " & totalCount',
            'end tell',
        ]) + "\n", retries=0, write=True)
        line = _first_line(out)
        parts = line.split(":", 1)[1].split() if line.startswith("COUNT:") else []
        print(json.dumps({"mode": "preview",
                          "note": "nothing deleted - add --confirm (and --force if non-empty)",
                          "list": args.list_name,
                          "open": int(parts[0]) if parts else "?",
                          "total": int(parts[1]) if len(parts) > 1 else "?"}))
        return
    force = "true" if args.force else "false"
    script = [
        'set out to ""',
        'tell application "Reminders"',
        *_lookup(list_arg),
        '  set totalCount to count of reminders of targetList',
    ]
    if not args.force:
        script += [
            '  if totalCount > 0 then return "ERROR: list_not_empty: " & totalCount & " items; pass --force"',
        ]
    script += [
        f'  set forceFlag to {force}',
        '  if totalCount > 0 and forceFlag is false then return "ERROR: list_not_empty: " & totalCount & " items; pass --force"',
        '  delete targetList',
        '  return "OK: deleted list with " & totalCount & " items"',
        'end tell',
    ]
    print(json.dumps({"ok": True, "deleted_list": _first_line(run_bridge("\n".join(script) + "\n", retries=0, write=True))}))


HANDLERS = {"lists": cmd_lists, "list": cmd_list_items, "find": cmd_find,
            "add": cmd_add, "update": cmd_update, "complete": cmd_complete,
            "reopen": cmd_reopen, "delete": cmd_delete, "move": cmd_move,
            "order": cmd_order, "due": cmd_due, "create-list": cmd_create_list,
            "update-list": cmd_update_list, "delete-list": cmd_delete_list}


def main() -> None:
    args = parse_args()
    try:
        HANDLERS[args.cmd](args)
    except BridgeError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
