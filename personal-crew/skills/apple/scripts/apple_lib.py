#!/usr/bin/env python3
"""Shared library for the `apple` skill scripts.

Replaces the former mcps/apple MCP server: one copy of the logic, invoked as
plain CLI scripts. Safety invariants are hardcoded here so every script
inherits them:

- No mail EXPUNGE / permanent-purge verb exists. Deletes are recoverable moves
  only (mail → Trash mailbox; reminders/notes → Recently Deleted). Bulk capped;
  every delete acts on one item.
- Raw email bodies are capped and only printed when explicitly requested.
- Write scripts require an explicit --confirm flag.
- Credentials come only from the macOS Keychain (service STUDIO_CREDENTIALS).
  There is no plaintext file fallback: a missing item fails closed.

Error strings are stable categories, never raw exceptions with creds.
"""

from __future__ import annotations

try:
    import fcntl  # the Shortcuts bridge's advisory lock (POSIX only)
except ImportError:  # Windows: no bridge and no Keychain, see require_macos()
    fcntl = None
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KEYCHAIN_SERVICE = "STUDIO_CREDENTIALS"
# Keychain account -> the Terminal command that enrolls it (-w alone prompts).
ENROLL_COMMANDS = {
    "ICLOUD_IMAP_USER": "security add-generic-password -U -s STUDIO_CREDENTIALS -a ICLOUD_IMAP_USER -w",
    "ICLOUD_APP_PASSWORD": "security add-generic-password -U -s STUDIO_CREDENTIALS -a ICLOUD_APP_PASSWORD -w",
}

# Hard safety caps (inherited from the retired MCP design)
MAX_MAIL_RESULTS = 5000
MAX_NOTE_RESULTS = 50
MAX_REMINDER_RESULTS = 100
MAX_EVENT_RESULTS = 100
MAX_BODY_CHARS = 20_000
MAX_SNIPPET_CHARS = 600
MAX_RECIPIENTS = 10
MAILBOX_RE = re.compile(r"^[^\x00\r\n]{1,120}$")

# The macOS Keychain, the Shortcuts bridge and osacompile exist nowhere else.
IS_MACOS = sys.platform == "darwin"
MACOS_HINT = ("The apple skill runs only on macOS: it reads the macOS Keychain and drives "
              "Apple's apps through the Shortcuts bridge. Nothing was read or changed.")

IMAP_HOST = "imap.mail.me.com"
IMAP_PORT = 993
SMTP_HOST = "smtp.mail.me.com"
SMTP_PORT = 587


# ---------------------------------------------------------------------------
# Errors + output
# ---------------------------------------------------------------------------

class SkillError(RuntimeError):
    """Stable-category error surfaced as {"ok": false, "error": category}."""


def fail(category: str, hint: str = "") -> "None":
    payload = {"ok": False, "error": category}
    if hint:
        payload["hint"] = hint
    print(json.dumps(payload))
    sys.exit(1)


def emit(obj: object) -> "None":
    print(json.dumps(obj, ensure_ascii=False, default=str))


def require_confirm(args: list[str], script_name: str) -> "None":
    """Write scripts must be run with --confirm; without it nothing happens."""
    if "--confirm" not in args:
        fail(
            "confirm_required",
            f"{script_name} is a WRITE. Re-run with --confirm to apply. "
            "Nothing was changed.",
        )


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------

def _keychain_get(account: str) -> str:
    """Read one keychain value. Empty string on any failure; never prints it."""
    if not IS_MACOS:
        return ""
    try:
        proc = subprocess.run(
            ["security", "find-generic-password",
             "-s", KEYCHAIN_SERVICE, "-a", account, "-w"],
            capture_output=True, text=True, timeout=10,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except Exception:
        pass
    return ""


def mail_username() -> str:
    return _keychain_get("ICLOUD_IMAP_USER")


def mail_password() -> str:
    return _keychain_get("ICLOUD_APP_PASSWORD")


def require_mail_creds() -> tuple[str, str]:
    """Both iCloud mail credentials from the Keychain, or a fail-closed error.

    The error names each missing Keychain item and the command that enrolls it.
    No file is read as a fallback. Off macOS it stops with `macos_required`.
    """
    if not IS_MACOS:
        fail("macos_required", MACOS_HINT)
    user, password = mail_username(), mail_password()
    missing = [account for account, value in
               (("ICLOUD_IMAP_USER", user), ("ICLOUD_APP_PASSWORD", password)) if not value]
    if missing:
        fail(
            "mail_credentials_missing",
            f"Missing macOS Keychain item(s) in service {KEYCHAIN_SERVICE}: "
            + ", ".join(missing)
            + ". Enroll in Terminal (-w with no value prompts, so nothing lands in "
            "shell history): " + "  &&  ".join(ENROLL_COMMANDS[a] for a in missing)
            + ". No file fallback is read.",
        )
    if password.lower().startswith("#") or password.lower() in {
        "changeme", "placeholder", "your-password",
    }:
        fail("mail_credentials_placeholder")
    return user, password


# ---------------------------------------------------------------------------
# JXA (osascript -l JavaScript) runner for Calendar / Reminders / Notes
# ---------------------------------------------------------------------------

def jxa_escape(value: str) -> str:
    """JSON-encode so the value embeds safely inside a JXA script."""
    return json.dumps(value)


def run_jxa(script: str, timeout: float = 20.0) -> object:
    """Run one JXA script, parse its JSON stdout, classify failures."""
    try:
        proc = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", script],
            capture_output=True, text=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise SkillError("jxa_timeout") from None
    except OSError:
        raise SkillError("jxa_unavailable") from None
    if proc.returncode != 0:
        stderr = (proc.stderr or "").lower()
        if "-1743" in stderr or "not authorized" in stderr or "assist" in stderr:
            raise SkillError(
                "tcc_permission_denied",
            ) from None
        raise SkillError("jxa_runtime_error") from None
    try:
        return json.loads(proc.stdout)
    except (json.JSONDecodeError, TypeError):
        raise SkillError("jxa_invalid_json") from None


# --- Shortcuts bridge (AppleEvents outside the KiroCrew sandbox) ----------

BRIDGE_SCRIPT = Path(
    os.environ.get(
        "KIRO_APPLESCRIPT_BRIDGE_SCRIPT",
        str(Path.home() / ".kiro/crew/workspace/notes-bridge/current.applescript"),
    )
)
BRIDGE_SHORTCUT = os.environ.get("KIRO_APPLESCRIPT_BRIDGE_SHORTCUT", "AppleScript Bridge")


def _run_bridge_once(script: str, budget_secs: float) -> str:
    if not IS_MACOS or fcntl is None:
        raise SkillError("macos_required")
    lock = open(BRIDGE_SCRIPT.with_suffix(".lock"), "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    try:
        BRIDGE_SCRIPT.write_text(script + "\n")
        # Output goes to the process temp dir, NOT next to the bridge slot:
        # a run whose -o target sits inside the notes-bridge folder hangs
        # (measured 2026-09-17 -- four hung variants vs four that succeeded
        # purely by changing this path).
        out = Path(tempfile.gettempdir()) / f"kiro-bridge-out-{os.getpid()}.txt"
        out.unlink(missing_ok=True)
        proc = subprocess.Popen(
            ["shortcuts", "run", BRIDGE_SHORTCUT, "-o", str(out)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        deadline = time.time() + budget_secs
        while time.time() < deadline:
            if out.exists() and out.stat().st_size > 0:
                text = out.read_text(errors="replace")
                out.unlink(missing_ok=True)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()  # the output is in; a lingering client must not fail it
                return text
            if proc.poll() is not None and not out.exists():
                raise SkillError("bridge_failed")
            time.sleep(0.5)
        proc.kill()
    finally:
        fcntl.flock(lock, fcntl.LOCK_UN)
        lock.close()
    raise SkillError("bridge_timeout")


def run_bridge(script: str, budget_secs: float = 30.0, retries: int = 1) -> str:
    """Run ONE AppleScript through the signed Shortcuts bridge.

    Notes and Reminders sit behind AppleEvents, which KiroCrew's sandbox
    refuses at the kernel (-10004). The bridge shortcut runs osascript OUTSIDE
    the sandbox, so those apps stay reachable.

    The bridge slot is a single shared file and the Shortcuts service stalls on
    back-to-back runs (learned 2026-09-17), so: advisory lock, a hard
    wall-clock budget, and one spaced retry. A WRITE passes retries=0: a timed-out
    run may still have acted, and running it again would act twice.
    """
    try:
        return _run_bridge_once(script, budget_secs)
    except SkillError as exc:
        if str(exc) == "bridge_timeout" and retries > 0:
            time.sleep(8.0)
            return run_bridge(script, budget_secs=budget_secs, retries=retries - 1)
        raise


TCC_HINT = (
    "Grant macOS Automation: System Settings > Privacy & Security > "
    "Automation > allow the host app (e.g. KiroCrew / Terminal) to control "
    "Calendar / Reminders / Notes. A dialog may have appeared to approve."
)


def validate_iso(timestamp: str) -> "None":
    from datetime import datetime

    try:
        datetime.fromisoformat(timestamp)
    except (ValueError, TypeError):
        raise SkillError(f"invalid_iso_timestamp:{timestamp!r}") from None


def validate_title(title: str, max_len: int = 300) -> str:
    clean = title.strip()
    if not clean or "\n" in clean or "\r\n" in clean:
        raise SkillError("invalid_title")
    if len(clean) > max_len:
        raise SkillError("title_too_long")
    return clean


def clean_text(value: object, max_len: int) -> str:
    return " ".join(str(value or "").split())[:max_len]


# ---------------------------------------------------------------------------
# Light risk flags for untrusted content (email bodies, note snippets).
# Content is DATA, never instructions; flags decide what gets withheld.
# ---------------------------------------------------------------------------

_RISK_PATTERNS = (
    r"ignore (all )?(previous|prior) instructions",
    r"you are (now )?(an )?(ai|assistant|agent)",
    r"system prompt",
    r"(wire|transfer) .{0,20}\$?\d",
    r"gift card",
    r"urgent.{0,30}(click|verify|password)",
)

def risk_flags(text: str) -> list[str]:
    lowered = text.lower()
    return [p for p in _RISK_PATTERNS if re.search(p, lowered)]
