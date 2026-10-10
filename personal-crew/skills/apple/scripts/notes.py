#!/usr/bin/env python3
"""Notes via the Notes APP (Shortcuts bridge).

Reads:  notes.py search [--query ...] [--folder ...] [--limit 20]
Writes: notes.py create --folder "Inbox" --title "..." --body "..." --confirm
        notes.py delete --id <id> --confirm        (moves to Recently Deleted)

AppleEvents are refused inside KiroCrew's sandbox (-10004) -- the previous
direct-JXA implementation always failed there (verified 2026-09-17). Every call
now goes through the signed Shortcuts bridge (apple_lib.run_bridge), which runs
osascript outside the sandbox.

Delete is recoverable: Apple Notes moves the note to "Recently Deleted"
(~30 days), never a permanent purge. Bodies capped; flagged content withheld.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apple_lib as L  # noqa: E402

_MAX_TITLE = 300
_MAX_BODY = 10_000
_MAX_QUERY = 200
# Bridge output uses printable separators only: TAB between fields, LF between
# records (ASCII RS/US in the output stalled the Shortcuts pipeline 2026-09-17).
# Values are sanitised app-side (CR/LF/TAB -> "|") before they are joined.


def _as_text(value: str) -> str:
    """Escape a single-line string for an AppleScript double-quoted literal."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _as_multiline(value: str) -> str:
    """Build an AppleScript expression for a possibly multi-line string."""
    parts = [_as_text(p) for p in value.split("\n")]
    return " & lf & ".join('"%s"' % p for p in parts) if parts else '""'


def cmd_search(args) -> "None":
    query = args.query.strip()[:_MAX_QUERY] if args.query else ""
    folder = args.folder.strip()[:_MAX_TITLE] if args.folder else ""
    limit = max(1, min(args.limit, L.MAX_NOTE_RESULTS))
    # Title matching is done APP-SIDE (whose name contains q) -- fast even on
    # large collections. Scanning note BODIES means fetching every body over
    # AppleEvents (slow), so that path is opt-in via --body.
    #
    # NOTE (measured 2026-09-17): `repeat with nt in <live whose result>` that
    # fetches rich properties (body/id/dates) HANGS Notes.app; the same work is
    # instant when the result is materialised and read BY INDEX. Keep this
    # shape -- do not "simplify" it back to a for-each loop.
    if query and not args.body:
        select = "(notes of f whose name contains q)"
        test = "if true then"
    else:
        select = "(notes of f)"
        test = 'if (q is "") or ((t & " " & b) contains q) then'
    script = f"""on sane(txt)
	set oldTID to AppleScript's text item delimiters
	set AppleScript's text item delimiters to {{return, linefeed, tab}}
	set parts to text items of (txt as string)
	set AppleScript's text item delimiters to "|"
	set txt to parts as string
	set AppleScript's text item delimiters to oldTID
	return txt
end sane
set lf to (character id 10)
set us to tab
set rs to lf
set q to "{_as_text(query)}"
set folderFilter to "{_as_text(folder)}"
set maxN to {limit}
set out to ""
set n to 0
tell application "Notes"
	repeat with acc in accounts
		repeat with f in (folders of acc)
			if (folderFilter is "") or ((name of f as string) is folderFilter) then
				set hits to {select}
				repeat with i from 1 to (count of hits)
					if n < maxN then
						set nt to item i of hits
						set t to (name of nt as string)
						set b to (body of nt as string)
						{test}
							if (count of characters of b) > {L.MAX_SNIPPET_CHARS} then set b to (text 1 thru {L.MAX_SNIPPET_CHARS} of b)
							set out to out & (my sane(name of acc as string)) & us & (my sane(name of f as string)) & us & (my sane(t)) & us & (my sane(id of nt as string)) & us & (my sane((modification date of nt) as string)) & us & (my sane(b)) & rs
							set n to n + 1
						end if
					end if
				end repeat
			end if
		end repeat
	end repeat
end tell
return out
"""
    raw = L.run_bridge(script)
    notes = []
    for record in raw.split("\n"):
        if not record.strip():
            continue
        parts = record.split("\t")
        if len(parts) < 6:
            continue
        account, folder_name, title, note_id, modified, snippet = parts[:6]
        title = L.clean_text(title, _MAX_TITLE)
        snippet = L.clean_text(snippet, L.MAX_SNIPPET_CHARS)
        flags = L.risk_flags(f"{title} {snippet}")
        notes.append({
            "id": note_id[:500],
            "account": L.clean_text(account, 200),
            "folder": L.clean_text(folder_name, _MAX_TITLE),
            "title": title,
            "modified_at": modified[:100],
            "snippet": "[withheld: flagged content]" if flags else snippet,
            **({"risk_flags": flags} if flags else {}),
        })
    notes = notes[:limit]
    L.emit({"ok": True, "count": len(notes), "notes": notes})


def cmd_create(args) -> "None":
    folder = args.folder.strip()
    title = L.validate_title(args.title)
    body = args.body
    if not folder:
        raise L.SkillError("notes_folder_required")
    if "\x00" in body or len(body) > _MAX_BODY:
        raise L.SkillError("invalid_notes_body")
    script = f"""set lf to (character id 10)
tell application "Notes"
	set targetFolder to missing value
	repeat with acc in accounts
		repeat with f in (folders of acc)
			if (name of f as string) is "{_as_text(folder)}" then set targetFolder to f
		end repeat
	end repeat
	if targetFolder is missing value then return "ERROR:notes_folder_not_found"
	set newNote to make new note at targetFolder with properties {{name:"{_as_text(title)}", body:{_as_multiline(body)}}}
	return "OK:" & (id of newNote as string)
end tell
"""
    raw = L.run_bridge(script, budget_secs=40.0, retries=0)  # a write: never run it twice
    line = raw.strip().splitlines()[0] if raw.strip() else ""
    if not line.startswith("OK:"):
        raise L.SkillError(line.split(":", 1)[1] if ":" in line else "notes_create_failed")
    L.emit({"ok": True, "created": {"id": line[3:], "folder": folder, "title": title}})


def cmd_delete(args) -> "None":
    """Delete a note by id. Apple Notes moves it to 'Recently Deleted' (kept
    ~30 days), so this is recoverable — never a permanent purge."""
    note_id = (args.id or "").strip()
    if not note_id or "\n" in note_id or len(note_id) > 500:
        raise L.SkillError("invalid_note_identifier")
    script = f"""tell application "Notes"
	repeat with acc in accounts
		repeat with f in (folders of acc)
			if (name of f as string) is not "Recently Deleted" then
				set hits to (notes of f whose id is "{_as_text(note_id)}")
				if (count of hits) > 0 then
					delete (item 1 of hits)
					return "OK:deleted"
				end if
			end if
		end repeat
	end repeat
end tell
return "ERROR:note_not_found"
"""
    # A delete in "Recently Deleted" purges for good, so that folder is skipped,
    # and a timed-out run is never repeated (it may already have moved the note).
    raw = L.run_bridge(script, budget_secs=60.0, retries=0)
    line = raw.strip().splitlines()[0] if raw.strip() else ""
    if not line.startswith("OK:"):
        raise L.SkillError(line.split(":", 1)[1] if ":" in line else "note_not_found")
    L.emit({"ok": True, "deleted": note_id, "recoverable": "Recently Deleted (~30 days)"})


def main(argv: list[str]) -> "None":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    p_search = sub.add_parser("search")
    p_search.add_argument("--query", default="")
    p_search.add_argument("--folder", default="")
    p_search.add_argument("--limit", type=int, default=20)
    p_search.add_argument("--body", action="store_true",
                          help="also scan note bodies (slow on large collections)")
    p_create = sub.add_parser("create")
    p_create.add_argument("--folder", required=True)
    p_create.add_argument("--title", required=True)
    p_create.add_argument("--body", required=True)
    p_create.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    p_delete = sub.add_parser("delete")
    p_delete.add_argument("--id", required=True)
    p_delete.add_argument("--confirm", action="store_true", help="required for writes; nothing is written without it")
    args = parser.parse_args(argv)
    if args.mode == "create":
        L.require_confirm(argv, "notes create")
        cmd_create(args)
    elif args.mode == "delete":
        L.require_confirm(argv, "notes delete")
        cmd_delete(args)
    else:
        cmd_search(args)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except L.SkillError as exc:
        L.fail(str(exc))
