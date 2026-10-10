#!/usr/bin/env python3
"""autopost.py - the "post for me" switch for ego-browser. Default OFF.

OFF (the default, and whenever the switch file is missing, malformed or expired):
nothing changes. Every T2 action needs a preview and Luis's yes, and Luis clicks
the final button (references/sites/common.md §4, references/linkedin/browser-ops.md §0).

ON removes only the hand-off (Luis, 2026-10-01 21:41). A post still happens only
when Luis asked for it in the current conversation, never from a cron job, a
monitor loop, a scheduled or unattended run, a subagent or the agent's own
initiative, and the agent still shows him the exact draft and its preview and asks.
`begin` refuses without his yes bound to that text: --approved-sha (the draft's
sha256, printed by `draft`) and --approval-quote (his words), both written to the
audit line. An edit after the yes changes the sha and needs a new yes, and a text
already autoposted is refused. Then, for the actions he switched on, for a window
he chose (at most 24 h) and up to a daily count, the agent clicks the button
itself, reads the result back, and a mismatch switches it OFF. `check` and `begin`
also refuse, and switch OFF, in a run KiroCrew marks as unattended (see
unattended_reason). The full rules: references/autopost.md.

  python3 tools/autopost.py status
  python3 tools/autopost.py off [--reason TEXT]                 # instant, no confirmation
  python3 tools/autopost.py on --actions linkedin.post,youtube.comment [--sites gmail]
                               [--for 2h] [--max 5]              # Luis only, in a terminal
  python3 tools/autopost.py draft  --text FILE                  # the exact text and its sha256
  python3 tools/autopost.py check  <site.action> [--count N] [--recipients N]
  python3 tools/autopost.py begin  <site.action> --text FILE --preview FILE --target URL
                               --approved-sha SHA256 --approval-quote "Luis's words"
                               [--readback FILE] [--count N] [--recipients N]
  python3 tools/autopost.py finish <ticket> --observed FILE [--url URL]

Files, all in the app's data/ego-browser/ (data/ is the folder an app update keeps):
autopost.json (the switch), autopost-audit.jsonl (one line per event), previews/.
There is deliberately no flag or variable that points this tool at another file.

Exit codes: 0 allowed or done; 1 refused (use the normal flow: preview, Luis's yes,
hand-off); 2 usage; 3 refused and switched OFF.

This guards against mistakes, not against an agent deliberately editing these files.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

TOOLS = Path(os.path.realpath(__file__)).parent
SKILL_ROOT = TOOLS.parent
STATE_NAME = "autopost.json"
AUDIT_NAME = "autopost-audit.jsonl"
PREVIEWS = "previews"
VERSION = 1
SET_BY = "autopost.py on"
PHRASE = "post for me {window}"
MIN_WINDOW, MAX_WINDOW = timedelta(minutes=5), timedelta(hours=24)
DEFAULT_WINDOW, DEFAULT_MAX, HARD_MAX = "2h", 5, 10
DAY = timedelta(hours=24)
MIN_GAP = timedelta(seconds=45)            # browser-ops §7: submissions at least 45 s apart
PER_ACTION_DAILY = {"linkedin.post": 1}    # browser-ops §7: one post a day
OPEN_LIMIT = timedelta(minutes=10)         # a click must be read back within this
# Kinds of action that are never eligible, whatever tiers.json says.
NEVER = re.compile(r"delete|trash|remove|share|access|permission|visibility|buy|pay|purchase|checkout"
                   r"|sign-?in|log-?in|password|setting|security|account|connect|invite|subscribe"
                   r"|block|spam|filter|upload|merge|follow|like|react|apply|message|\bdm\b")
NORMAL = "use the normal flow: preview, Luis's yes, hand-off"
QUOTE_MAX = 500                            # Luis's words of yes, as the audit line keeps them
SHA256 = re.compile(r"[0-9a-f]{64}")
# Session keys KiroCrew gives runs no one is typing into (KiroCrew 0.8.0.3: validation.py,
# cron_script.py, slack/gateway.py, dashboard/handlers/cron.py).
HEADLESS_KEY = re.compile(r"(?:cron|subagent|taskrunner)[:_]|hook:|wf[:-]|_bg$")
ON_DEMAND = "autopost works only when Luis asks for the post in the conversation and says yes to its draft"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(f"ego_autopost_{name}", TOOLS / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module.__name__] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


TIERS = _load("tiers", "sites/tiers.py")
READBACK = _load("readback", "sites/readback.py")
FORMAT = _load("format_post", "linkedin/format_post.py")
DESK = _load("desk_paths", "linkedin/desk_paths.py")
LINT = TOOLS / "linkedin" / "lint_post.py"


def default_data_dir(skill_root: Path = SKILL_ROOT):
    """<app>/data/ego-browser, or None when this skill is not inside the Personal Crew app."""
    app = DESK.app_root_for(skill_root)
    return None if DESK.app_problem(app) else app / "data" / "ego-browser"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"not a timestamp: {value!r}")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"timestamp without a time zone: {value!r}")
    return t


def local(t: datetime) -> str:
    return t.astimezone().strftime("%Y-%m-%d %H:%M %Z")


def eligible_actions(table: dict | None = None) -> dict[str, str]:
    """tiers.json's autopost_eligible, checked: T2 only, and never a NEVER kind of action."""
    table = table or TIERS.load()
    listed = table.get("autopost_eligible", {})
    if not isinstance(listed, dict):
        raise ValueError("autopost_eligible must be an object")
    for action in listed:
        site, _, name = action.partition(".")
        if not name:
            raise ValueError(f"autopost_eligible: {action!r} is not <site>.<action>")
        if NEVER.search(name):
            raise ValueError(f"autopost_eligible: {action!r} is a kind of action that is never eligible")
        if site == "linkedin":
            continue  # the LinkedIn desk has no row in the sites table; its outbound actions are all T2
        try:
            tier = TIERS.tier_of(action, table)
        except KeyError:
            raise ValueError(f"autopost_eligible: {action!r} is not in the tier table") from None
        if tier != "T2":
            raise ValueError(f"autopost_eligible: {action!r} is {tier}, not T2")
    return dict(listed)


@dataclass(frozen=True)
class State:
    on: bool
    note: str = ""
    actions: tuple = ()
    max_per_day: int = 0
    expires_at: datetime | None = None
    expired: bool = False
    malformed: bool = False


def read_state(data_dir, now: datetime, eligible: dict) -> State:
    """The switch as it stands. Anything but a complete, valid, unexpired ON record is OFF."""
    if data_dir is None:
        return State(False, "not inside the Personal Crew app")
    try:
        raw = (Path(data_dir) / STATE_NAME).read_text(encoding="utf-8")
    except FileNotFoundError:
        return State(False, "no switch file: default OFF")
    except (OSError, UnicodeDecodeError) as exc:
        return State(False, f"switch file unreadable: {exc}", malformed=True)
    try:
        data = json.loads(raw)
    except ValueError:
        return State(False, "switch file is not JSON", malformed=True)
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return State(False, "switch file has an unknown shape", malformed=True)
    if data.get("enabled") is not True:
        if data.get("enabled") is False:
            return State(False, f"switched off: {data.get('off_reason') or 'by hand'}")
        return State(False, "switch file 'enabled' is neither true nor false", malformed=True)
    try:
        actions = data["actions"]
        if not isinstance(actions, list) or not actions or not all(isinstance(a, str) for a in actions):
            raise ValueError("actions must be a non-empty list of action ids")
        unknown = [a for a in actions if a not in eligible]
        if unknown:
            raise ValueError("not eligible: " + ", ".join(unknown))
        cap = data["max_per_day"]
        if isinstance(cap, bool) or not isinstance(cap, int) or not 1 <= cap <= HARD_MAX:
            raise ValueError(f"max_per_day must be a whole number from 1 to {HARD_MAX}")
        on_at, expires_at = parse_iso(data["on_at"]), parse_iso(data["expires_at"])
        if not on_at < expires_at <= on_at + MAX_WINDOW:
            raise ValueError("the window must be longer than zero and at most 24 h")
        if on_at > now + timedelta(minutes=5):
            raise ValueError("switched on in the future")
        if data.get("set_by") != SET_BY:
            raise ValueError("not written by 'autopost.py on'")
    except (KeyError, TypeError, ValueError) as exc:
        return State(False, f"switch file rejected: {exc}", malformed=True)
    if now >= expires_at:
        return State(False, f"expired at {local(expires_at)}", expired=True)
    return State(True, "", tuple(actions), cap, expires_at)


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".autopost-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _append_audit(data_dir, entry: dict) -> None:
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    with open(Path(data_dir) / AUDIT_NAME, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def switch_off(data_dir, reason: str, now: datetime) -> bool:
    """Write OFF and log why. Never raises. True when no ON record is left on disk."""
    if data_dir is None:
        return True
    path = Path(data_dir) / STATE_NAME
    off = True
    try:
        _write_json(path, {"version": VERSION, "enabled": False, "off_at": iso(now), "off_reason": reason})
    except OSError:
        try:  # a missing file is OFF too
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            off = False
    try:
        _append_audit(data_dir, {"time": iso(now), "event": "off", "reason": reason})
    except OSError:
        pass
    return off


class AuditError(RuntimeError):
    """The audit log cannot be trusted, so the daily count cannot be either."""


def read_audit(data_dir) -> list[dict]:
    path = Path(data_dir) / AUDIT_NAME
    if not path.is_file():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            raise AuditError(f"audit line {n} is not JSON") from None
        if not isinstance(entry, dict) or "event" not in entry or "time" not in entry:
            raise AuditError(f"audit line {n} has no event or time")
        out.append(entry)
    return out


def begins_since(entries: list[dict], since: datetime) -> list[dict]:
    return [e for e in entries if e["event"] == "begin" and parse_iso(e["time"]) >= since]


def open_tickets(entries: list[dict]) -> list[dict]:
    """Clicks that were never read back."""
    finished = {e.get("ticket") for e in entries if e["event"] == "finish"}
    return [e for e in entries if e["event"] == "begin" and e.get("ticket") not in finished]


def text_sha(text: str) -> str:
    """The sha256 Luis's yes is bound to: the text as read from its file, in UTF-8."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def unattended_reason(markers=None) -> str | None:
    """KiroCrew's own sign that no one is at the keyboard; None when it gives none.

    KiroCrew sets KIROCREW_SESSION_KEY for a run with its own process (a script cron gets
    cron:<job>, a dedicated subagent subagent:<id>) and KIROCREW_HOOK_EVENT for a hook
    command (KiroCrew 0.8.0.3: acp/client.py, cron_script.py, hooks.py). A positive marker
    is reliable. None proves nothing: the shared runtime sets no session key and a monitor
    loop's turn runs in Luis's own chat, so the on-demand rule lives in references/autopost.md."""
    markers = os.environ if markers is None else markers
    if markers.get("KIROCREW_HOOK_EVENT"):
        return "a KiroCrew hook"
    marked = HEADLESS_KEY.match(markers.get("KIROCREW_SESSION_KEY") or "")
    if marked:
        return f"an unattended KiroCrew session ({marked.group(0).rstrip(':_-')})"
    return None


def approval_problem(digest: str, approved_sha, approval_quote) -> str | None:
    """None when Luis's yes is bound to this exact text; otherwise what is wrong with it."""
    if not isinstance(approved_sha, str) or not SHA256.fullmatch(approved_sha.strip().lower()):
        return ("no approval: show Luis the exact draft (autopost.py draft) and its preview, ask him, then pass "
                "--approved-sha with the sha256 it printed and --approval-quote with his words")
    if approved_sha.strip().lower() != digest:
        return ("the approval is for another text: the draft changed after Luis's yes, or the yes was for a "
                "different draft. Show him this exact text and ask again")
    quote = approval_quote.strip() if isinstance(approval_quote, str) else ""
    if not quote or len(quote) > QUOTE_MAX:
        return f"--approval-quote must carry Luis's own words of yes, 1 to {QUOTE_MAX} characters"
    return None


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    switched_off: bool = False

    @property
    def code(self) -> int:
        return 0 if self.allowed else (3 if self.switched_off else 1)


def _fail_closed(data_dir, exc: Exception, now: datetime) -> Decision:
    switch_off(data_dir, f"unexpected error: {type(exc).__name__}: {exc}", now)
    return Decision(False, f"unexpected error ({type(exc).__name__}: {exc}): autopost switched OFF; {NORMAL}", True)


def decide(action: str, *, data_dir, now: datetime, count: int = 1, recipients: int = 1,
           table: dict | None = None, markers=None) -> Decision:
    """May the agent click this one action itself, after Luis's yes? Refuses unless every rule holds."""
    try:
        eligible = eligible_actions(table)
        state = read_state(data_dir, now, eligible)
        if not state.on:
            if state.expired or state.malformed:
                switch_off(data_dir, state.note, now)
                return Decision(False, f"autopost is OFF ({state.note}); {NORMAL}", True)
            return Decision(False, f"autopost is OFF ({state.note}); {NORMAL}")
        unattended = unattended_reason(markers)
        if unattended:
            switch_off(data_dir, f"called from {unattended}", now)
            return Decision(False, f"this is {unattended}: {ON_DEMAND}; autopost switched OFF", True)
        if action not in eligible:
            return Decision(False, f"{action} is never eligible for autopost; {NORMAL}")
        if action not in state.actions:
            return Decision(False, f"autopost is ON, but not for {action}; {NORMAL}")
        if count != 1 or recipients != 1:
            return Decision(False, f"bulk ({count} targets, {recipients} recipients): autopost does exactly "
                                   f"one target and one recipient; {NORMAL}")
        entries = read_audit(data_dir)
        for entry in open_tickets(entries):
            if now - parse_iso(entry["time"]) > OPEN_LIMIT:
                reason = f"ticket {entry.get('ticket')} was clicked but never read back"
                switch_off(data_dir, reason, now)
                return Decision(False, f"{reason}: autopost switched OFF; {NORMAL}", True)
            return Decision(False, f"read back ticket {entry.get('ticket')} first (autopost.py finish)")
        recent = begins_since(entries, now - DAY)
        if len(recent) >= state.max_per_day:
            reason = f"daily cap of {state.max_per_day} reached"
            switch_off(data_dir, reason, now)
            return Decision(False, f"{reason}: autopost switched OFF; {NORMAL}", True)
        limit = PER_ACTION_DAILY.get(action)
        if limit is not None and sum(e.get("action") == action for e in recent) >= limit:
            return Decision(False, f"{action} is limited to {limit} in 24 h; {NORMAL}")
        if recent and now - max(parse_iso(e["time"]) for e in recent) < MIN_GAP:
            return Decision(False, f"less than {MIN_GAP.seconds} s since the last autopost: wait, then check again")
        return Decision(True, f"autopost ON for {action} until {local(state.expires_at)}; "
                              f"{len(recent)} of {state.max_per_day} used in the last 24 h")
    except Exception as exc:  # noqa: BLE001 - any surprise fails closed
        return _fail_closed(data_dir, exc, now)


def begin(action: str, *, text_path, preview_path, target: str, readback_path=None, count: int = 1,
          recipients: int = 1, data_dir, now: datetime, table: dict | None = None,
          approved_sha=None, approval_quote=None, markers=None):
    """Check Luis's yes on this exact text, save the preview and log the click about to happen.

    Returns (Decision, ticket or None)."""
    decision = decide(action, data_dir=data_dir, now=now, count=count, recipients=recipients, table=table,
                      markers=markers)
    if not decision.allowed:
        return decision, None
    try:
        if not re.fullmatch(r"https://\S+", target or ""):
            return Decision(False, f"--target must be the https URL of the post, thread or video; {NORMAL}"), None
        text = Path(text_path).read_text(encoding="utf-8")
        preview = Path(preview_path).read_text(encoding="utf-8")
        if not text.strip():
            return Decision(False, f"the text is empty; {NORMAL}"), None
        digest = text_sha(text)
        problem = approval_problem(digest, approved_sha, approval_quote)
        if problem:
            return Decision(False, f"{problem}; {NORMAL}"), None
        already = [e for e in read_audit(data_dir) if e["event"] == "begin" and e.get("sha256") == digest]
        if already:
            return Decision(False, f"this exact text was already autoposted (ticket {already[-1].get('ticket')}): "
                                   f"a yes covers one post; {NORMAL}"), None
        if READBACK.collapse(text) not in READBACK.collapse(preview):
            return Decision(False, f"the preview does not show the exact text; {NORMAL}"), None
        if action.startswith("linkedin."):
            if not readback_path:
                return Decision(False, "LinkedIn needs --readback: composer_readback.js output taken before "
                                       "the click (browser-ops §4.4)"), None
            raw = Path(readback_path).read_text(encoding="utf-8")
            try:
                data = json.loads(raw)
            except ValueError:
                data = raw
            ok, report = FORMAT.verify(text, data)
            if not ok:
                switch_off(data_dir, f"composer read-back mismatch before {action}", now)
                return Decision(False, "composer read-back MISMATCH: autopost switched OFF; clear the composer "
                                       "(browser-ops §4.5)\n" + "\n".join(report), True), None
            if action == "linkedin.post":
                lint = subprocess.run([sys.executable, "-B", str(LINT), str(text_path)],
                                      capture_output=True, text=True, timeout=60)
                if lint.returncode != 0:
                    return Decision(False, f"lint_post.py exit {lint.returncode}: fix the post first; {NORMAL}"), None
        ticket = f"{now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{digest[:8]}"
        folder = Path(data_dir) / PREVIEWS
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{ticket}.preview.txt").write_bytes(preview.encode("utf-8"))
        (folder / f"{ticket}.text.txt").write_bytes(text.encode("utf-8"))
        _append_audit(data_dir, {"time": iso(now), "event": "begin", "ticket": ticket, "site": action.split(".")[0],
                                 "action": action, "sha256": digest, "target": target, "result": "clicking",
                                 "approved_sha": approved_sha.strip().lower(), "approval_quote": approval_quote.strip()})
        return Decision(True, f"ticket {ticket}: click once now, read back, then run finish"), ticket
    except Exception as exc:  # noqa: BLE001
        return _fail_closed(data_dir, exc, now), None


def finish(ticket: str, *, observed_path, url: str | None = None, data_dir, now: datetime,
           table: dict | None = None) -> Decision:
    """Read-back after the click: the posted text must be on the page. A mismatch switches OFF."""
    try:
        if data_dir is None:
            raise RuntimeError("not inside the Personal Crew app")
        entries = read_audit(data_dir)
        begun = [e for e in entries if e["event"] == "begin" and e.get("ticket") == ticket]
        if len(begun) != 1 or any(e["event"] == "finish" and e.get("ticket") == ticket for e in entries):
            reason = f"finish for an unknown or already finished ticket {ticket}"
            switch_off(data_dir, reason, now)
            return Decision(False, f"{reason}: autopost switched OFF", True)
        start = begun[0]
        text = (Path(data_dir) / PREVIEWS / f"{ticket}.text.txt").read_text(encoding="utf-8")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != start["sha256"]:
            raise RuntimeError("the saved text no longer matches its sha256")
        result = READBACK.verify(Path(observed_path).read_text(encoding="utf-8"), expect=[text])
        _append_audit(data_dir, {"time": iso(now), "event": "finish", "ticket": ticket, "site": start["site"],
                                 "action": start["action"], "sha256": start["sha256"], "target": url or start["target"],
                                 "result": "match" if result.ok else "mismatch"})
        if not result.ok:
            switch_off(data_dir, f"read-back mismatch after {start['action']}", now)
            return Decision(False, "read-back MISMATCH: autopost switched OFF. Do not post again; run the "
                                   "duplicate check and tell Luis.\n" + result.report(), True)
        state = read_state(data_dir, now, eligible_actions(table))
        if state.on and len(begins_since(read_audit(data_dir), now - DAY)) >= state.max_per_day:
            switch_off(data_dir, f"daily cap of {state.max_per_day} reached", now)
            return Decision(True, "read-back MATCH; daily cap reached, autopost switched OFF", True)
        return Decision(True, "read-back MATCH")
    except Exception as exc:  # noqa: BLE001
        return _fail_closed(data_dir, exc, now)


def draft(text_path, stdout) -> int:
    """Print the exact text and the sha256 Luis's yes is bound to. Writes nothing."""
    text = Path(text_path).read_text(encoding="utf-8")
    if not text.strip():
        print("autopost: the text is empty", file=stdout)
        return 1
    print(f"----- exact text (sha256 {text_sha(text)}) -----", file=stdout)
    print(text, end="" if text.endswith("\n") else "\n", file=stdout)
    print("----- end -----", file=stdout)
    return 0


def parse_window(value: str) -> timedelta:
    match = re.fullmatch(r"(\d{1,4})([mh])", value.strip())
    if not match:
        raise ValueError("--for takes minutes or hours, for example 90m or 2h")
    span = timedelta(minutes=int(match.group(1))) if match.group(2) == "m" else timedelta(hours=int(match.group(1)))
    if not MIN_WINDOW <= span <= MAX_WINDOW:
        raise ValueError("--for must be from 5m to 24h")
    return span


def turn_on(actions: list[str], sites: list[str], window: str, cap: int, *, data_dir, now: datetime,
            stdin, stdout, table: dict | None = None) -> int:
    """The only path that writes ON: Luis at a terminal, typing the phrase."""
    def refuse(message: str) -> int:
        print(f"autopost: refused: {message}. Still OFF.", file=stdout)
        return 1

    if not (stdin.isatty() and stdout.isatty()):
        return refuse("'on' needs Luis at an interactive terminal (stdin and stdout must be a TTY); "
                      "an agent's shell is not one")
    if data_dir is None:
        return refuse("this skill is not inside the Personal Crew app")
    eligible = eligible_actions(table)
    chosen = set()
    for site in sites:
        found = [a for a in eligible if a.split(".")[0] == site]
        if not found:
            return refuse(f"no eligible action on {site!r}; eligible: {', '.join(eligible)}")
        chosen.update(found)
    for action in actions:
        if action not in eligible:
            return refuse(f"{action!r} is not eligible; eligible: {', '.join(eligible)}")
        chosen.add(action)
    if not chosen:
        return refuse("name at least one action with --actions or --sites")
    try:
        span = parse_window(window)
    except ValueError as exc:
        return refuse(str(exc))
    if not 1 <= cap <= HARD_MAX:
        return refuse(f"--max must be from 1 to {HARD_MAX}")
    try:
        used = len(begins_since(read_audit(data_dir), now - DAY))
    except (OSError, UnicodeDecodeError, AuditError, ValueError) as exc:
        return refuse(f"the audit log cannot be read ({exc}); fix or move {AUDIT_NAME} first")
    if used >= cap:
        return refuse(f"{used} autoposts in the last 24 h already reach --max {cap}")
    chosen = sorted(chosen)
    phrase = PHRASE.format(window=window.strip())
    print("autopost: about to switch ON. Until it ends, after you say yes to each exact draft, the agent clicks "
          "the final button itself (no hand-off) for:", file=stdout)
    for action in chosen:
        print(f"  {action}: {eligible[action]}", file=stdout)
    print(f"  for {window.strip()} (until {local(now + span)}), at most {cap} in any 24 h "
          f"({used} used); every mismatch, sign-in, CAPTCHA or error switches it OFF.", file=stdout)
    print("  It still posts only when you ask for it in the conversation, never on a schedule or on its own.",
          file=stdout)
    if any(a.startswith("linkedin.") for a in chosen):
        print("  LinkedIn's User Agreement 8.2 bars bots that create or comment on posts: "
              "your account carries that risk.", file=stdout)
    print(f'Type exactly "{phrase}" and press Enter (anything else keeps it OFF): ', end="", file=stdout)
    stdout.flush()
    if stdin.readline().strip() != phrase:
        return refuse("the phrase did not match")
    expires = now + span
    _write_json(Path(data_dir) / STATE_NAME, {"version": VERSION, "enabled": True, "actions": chosen,
                                               "max_per_day": cap, "on_at": iso(now), "expires_at": iso(expires),
                                               "set_by": SET_BY})
    _append_audit(data_dir, {"time": iso(now), "event": "on", "actions": chosen, "max_per_day": cap,
                             "expires_at": iso(expires)})
    print(f"autopost: ON until {local(expires)}. Switch it off any time: python3 tools/autopost.py off",
          file=stdout)
    return 0


def turn_off(data_dir, reason: str, now: datetime, stdout) -> int:
    if switch_off(data_dir, reason or "switched off by hand", now):
        print("autopost: OFF", file=stdout)
        return 0
    print(f"autopost: could not write OFF; delete {Path(data_dir) / STATE_NAME} by hand", file=stdout)
    return 3


def status(data_dir, now: datetime, stdout, table: dict | None = None) -> int:
    try:
        state = read_state(data_dir, now, eligible_actions(table))
        if state.expired or state.malformed:
            switch_off(data_dir, state.note, now)
        if not state.on:
            print(f"autopost: OFF ({state.note})", file=stdout)
            return 0
        used = len(begins_since(read_audit(data_dir), now - DAY))
        left = int((state.expires_at - now).total_seconds() // 60)
        print(f"autopost: ON for {', '.join(state.actions)} until {local(state.expires_at)} "
              f"({left // 60}h{left % 60:02d}m left); {used} of {state.max_per_day} used in the last 24 h. "
              "Off: python3 tools/autopost.py off", file=stdout)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(f"autopost: OFF ({_fail_closed(data_dir, exc, now).reason})", file=stdout)
        return 3


_DEFAULT = object()


def main(argv=None, *, data_dir=_DEFAULT, now: datetime | None = None, stdin=None, stdout=None,
         table: dict | None = None) -> int:
    parser = argparse.ArgumentParser(description="The ego-browser 'post for me' switch (default OFF).")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="say whether autopost is ON, for what and until when")
    p_off = sub.add_parser("off", help="switch OFF now; no confirmation")
    p_off.add_argument("--reason", default="", help="why (logged)")
    p_on = sub.add_parser("on", help="Luis only: switch ON, in a terminal, with a typed phrase")
    p_on.add_argument("--actions", default="", help="comma-separated <site>.<action> ids")
    p_on.add_argument("--sites", default="", help="comma-separated sites: every eligible action of each")
    p_on.add_argument("--for", dest="window", default=DEFAULT_WINDOW, help="window, 5m to 24h (default 2h)")
    p_on.add_argument("--max", type=int, default=DEFAULT_MAX, help=f"autoposts in any 24 h, 1 to {HARD_MAX} (default 5)")
    p_draft = sub.add_parser("draft", help="print the exact text and its sha256, to show Luis before his yes")
    p_draft.add_argument("--text", required=True, help="the exact text to post")
    for name in ("check", "begin"):
        p = sub.add_parser(name)
        p.add_argument("action", help="<site>.<action>, for example youtube.comment")
        p.add_argument("--count", type=int, default=1, help="targets this action reaches")
        p.add_argument("--recipients", type=int, default=1, help="recipients (To, Cc and Bcc together)")
        if name == "begin":
            p.add_argument("--text", required=True, help="the exact text to post")
            p.add_argument("--preview", required=True, help="the preview shown for it (must contain the text)")
            p.add_argument("--target", required=True, help="https URL of the post, thread or video")
            p.add_argument("--readback", help="LinkedIn: composer_readback.js output before the click")
            p.add_argument("--approved-sha", required=True, help="sha256 of the text Luis said yes to (from draft)")
            p.add_argument("--approval-quote", required=True, help="Luis's words of yes, verbatim")
    p_fin = sub.add_parser("finish")
    p_fin.add_argument("ticket")
    p_fin.add_argument("--observed", required=True, help="snapshot of the page after the click")
    p_fin.add_argument("--url", help="URL of the new post or comment, when known")
    args = parser.parse_args(argv)

    data_dir = default_data_dir() if data_dir is _DEFAULT else data_dir
    now = now or utcnow()
    stdin = stdin or sys.stdin
    stdout = stdout or sys.stdout
    if args.command == "status":
        return status(data_dir, now, stdout, table)
    if args.command == "off":
        return turn_off(data_dir, args.reason, now, stdout)
    if args.command == "draft":
        return draft(args.text, stdout)
    if args.command == "on":
        split = lambda value: [v.strip() for v in value.split(",") if v.strip()]  # noqa: E731
        return turn_on(split(args.actions), split(args.sites), args.window, args.max,
                       data_dir=data_dir, now=now, stdin=stdin, stdout=stdout, table=table)
    if args.command == "check":
        decision = decide(args.action, data_dir=data_dir, now=now, count=args.count, recipients=args.recipients,
                          table=table)
    elif args.command == "begin":
        decision, _ticket = begin(args.action, text_path=args.text, preview_path=args.preview, target=args.target,
                                  readback_path=args.readback, count=args.count, recipients=args.recipients,
                                  data_dir=data_dir, now=now, table=table, approved_sha=args.approved_sha,
                                  approval_quote=args.approval_quote)
    else:
        decision = finish(args.ticket, observed_path=args.observed, url=args.url, data_dir=data_dir, now=now,
                          table=table)
    print(("ALLOW: " if decision.allowed else "REFUSE: ") + decision.reason, file=stdout)
    return decision.code


if __name__ == "__main__":
    sys.exit(main())
