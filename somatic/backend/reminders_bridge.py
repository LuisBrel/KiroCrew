"""Safe macOS Apple Reminders bridge via osascript argv (zero shell interpolation)."""

from __future__ import annotations

import platform
import subprocess


def _normalize_reminder_key(text: str) -> str:
    """Normalize reminder title by stripping quantity/cost suffix after ' — ' or ' ('."""
    head = text.split(" — ", 1)[0].split(" (", 1)[0]
    return " ".join(head.strip().lower().split())


def filter_duplicate_reminders(existing_titles: list[str], candidate_lines: list[str]) -> tuple[list[str], list[str]]:
    """Return (to_create, skipped) by comparing normalized food-item prefixes."""
    existing_keys = {_normalize_reminder_key(t) for t in existing_titles if t.strip()}
    to_create: list[str] = []
    skipped: list[str] = []
    for line in candidate_lines:
        clean = line.strip()
        if not clean:
            continue
        key = _normalize_reminder_key(clean)
        if key in existing_keys:
            skipped.append(clean)
        else:
            existing_keys.add(key)
            to_create.append(clean)
    return to_create, skipped


def list_reminder_lists() -> dict:
    """List available Apple Reminders lists on macOS."""
    if platform.system() != "Darwin":
        return {"available": False, "lists": [], "default_list": "Family Shopping", "reason": "non_macos"}
    try:
        proc = subprocess.run(
            ["/usr/bin/osascript", "-e", 'tell application "Reminders" to get name of every list'],
            capture_output=True,
            text=True,
            timeout=10,
            shell=False,
        )
        if proc.returncode != 0:
            return {
                "available": False,
                "lists": [],
                "default_list": "Family Shopping",
                "reason": proc.stderr.strip() or f"osascript_exit_{proc.returncode}",
            }
        raw = proc.stdout.strip()
        lists = [item.strip() for item in raw.split(",") if item.strip()] if raw else []
        default_list = "Family Shopping" if "Family Shopping" in lists else (lists[0] if lists else "Family Shopping")
        return {"available": True, "lists": lists, "default_list": default_list}
    except Exception as exc:  # noqa: BLE001
        return {"available": False, "lists": [], "default_list": "Family Shopping", "reason": str(exc)}


def export_shopping_to_reminders(list_name: str, candidate_lines: list[str]) -> dict:
    """Create non-duplicate reminders in the specified Apple Reminders list."""
    target_list = (list_name or "Family Shopping").strip() or "Family Shopping"
    fallback_text = "\n".join(candidate_lines)
    if platform.system() != "Darwin":
        return {
            "exported": False,
            "list_name": target_list,
            "error": "Apple Reminders is only available on macOS.",
            "fallback_text": fallback_text,
        }

    fetch_script = """
on run argv
    set targetList to item 1 of argv
    tell application "Reminders"
        if not (exists list targetList) then
            error "LIST_NOT_FOUND:" & targetList
        end if
        set outLines to {}
        repeat with r in (reminders of list targetList whose completed is false)
            set end of outLines to (name of r)
        end repeat
        set AppleScript's text item delimiters to linefeed
        return outLines as text
    end tell
end run
"""
    try:
        fetch_proc = subprocess.run(
            ["/usr/bin/osascript", "-e", fetch_script, target_list],
            capture_output=True,
            text=True,
            timeout=15,
            shell=False,
        )
        if fetch_proc.returncode != 0:
            err_msg = fetch_proc.stderr.strip()
            if "-1743" in err_msg:
                err_msg = "macOS Automation permission denied (-1743). Allow Terminal/Python to control Reminders in System Settings -> Privacy & Security -> Automation."
            return {
                "exported": False,
                "list_name": target_list,
                "error": err_msg or "Failed to read Reminders list",
                "fallback_text": fallback_text,
            }

        existing = [ln for ln in fetch_proc.stdout.splitlines() if ln.strip()]
        to_create, skipped = filter_duplicate_reminders(existing, candidate_lines)
        if not to_create:
            return {
                "exported": True,
                "list_name": target_list,
                "created_count": 0,
                "skipped_count": len(skipped),
                "created_items": [],
            }

        add_script = """
on run argv
    set targetList to item 1 of argv
    set addedCount to 0
    tell application "Reminders"
        repeat with i from 2 to count of argv
            set itemText to item i of argv
            make new reminder at end of reminders of list targetList with properties {name:itemText}
            set addedCount to addedCount + 1
        end repeat
    end tell
    return addedCount as text
end run
"""
        add_proc = subprocess.run(
            ["/usr/bin/osascript", "-e", add_script, target_list, *to_create],
            capture_output=True,
            text=True,
            timeout=20,
            shell=False,
        )
        if add_proc.returncode != 0:
            return {
                "exported": False,
                "list_name": target_list,
                "error": add_proc.stderr.strip() or "Failed to write reminders",
                "fallback_text": fallback_text,
            }
        return {
            "exported": True,
            "list_name": target_list,
            "created_count": len(to_create),
            "skipped_count": len(skipped),
            "created_items": to_create,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "exported": False,
            "list_name": target_list,
            "error": str(exc),
            "fallback_text": fallback_text,
        }
