#!/usr/bin/env python3
"""mailctl - one mail write path across iCloud (apple) and Gmail (google).

The conductor and the assistant call THIS instead of memorising two CLIs. It
picks the provider, runs the provider's own gated script, normalises the JSON,
and - when the native path cannot do the job - prints the exact browser handoff
(the Ego Lite site pack and action id) instead of failing silently.

Verbs (writes need --confirm; every provider write also keeps its own --confirm):
  search   --provider apple|google --query ... [--limit N]
  trash    <ids>            -> recoverable trash (apple: Deleted Messages)
  untrash  <ids>            -> out of trash (alias: restore)
  archive  <ids>            -> apple: move to Archive | google: remove INBOX
  move     <ids> --to M     -> apple: IMAP move | google: needs --label
  label    <ids> [--add L] [--remove L]   -> google only
  mark-read / mark-unread   <ids>

Ids: pass positionally or with --ids. Apple UIDs are decimal, Gmail message ids
are 16 hex characters; --provider auto infers from the shape and refuses a mix.

Exit codes: 0 done, 1 provider failure (partial results still printed), 2 usage,
3 native path unusable and a browser handoff is printed.

There is no permanent delete anywhere: trash is recoverable, archive is a move,
and emptying a provider's trash stays a human action.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[3]
APPLE = APP_ROOT / "skills" / "apple" / "scripts"
GOOGLE = APP_ROOT / "skills" / "google-workspace" / "scripts"
EGO = APP_ROOT / "vendor-skills" / "ego-browser"
RUN_EGO = EGO / "tools" / "run_ego.py"
PREFLIGHT = EGO / "tools" / "preflight_ego_browser.py"
URLS = EGO / "tools" / "sites" / "urls.py"

APPLE_MAX_BULK = 25
GOOGLE_MAX_TRASH = 100
GOOGLE_MAX_BATCH = 1000

APPLE_UID = re.compile(r"^[0-9]{1,20}$")
GMAIL_ID = re.compile(r"^[0-9a-f]{16}$")

WRITE_VERBS = {"trash", "untrash", "restore", "archive", "move", "label",
               "mark-read", "mark-unread"}

# Native verb -> Ego Lite site-pack action, or None when the browser cannot do it.
BROWSER_ACTIONS = {
    ("google", "trash"): "gmail.trash",
    ("google", "untrash"): "gmail.move-to-inbox",
    ("google", "archive"): "gmail.archive",
    ("google", "move"): "gmail.label",
    ("google", "label"): "gmail.label",
    ("google", "mark-read"): "gmail.mark-read",
    ("google", "mark-unread"): "gmail.mark-read",
    ("apple", "trash"): "generic-site.delete",
    ("apple", "untrash"): None,
    ("apple", "archive"): None,
    ("apple", "move"): None,
    ("apple", "label"): None,
    ("apple", "mark-read"): None,
    ("apple", "mark-unread"): None,
}

PACKS = {
    "google": "vendor-skills/ego-browser/references/sites/gmail.md",
    "apple": "vendor-skills/ego-browser/references/sites/generic-site.md",
}

# Provider errors that mean "the native route is not usable now" -> handoff.
HANDOFF_ERRORS = {
    "gapi_missing", "gapi_auth_error", "gapi_unavailable", "gapi_timeout",
    "imap_auth_error", "imap_error", "mail_credentials_missing",
    "provider_unavailable", "google_dependency_missing",
}


class UsageError(RuntimeError):
    pass


def emit(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def _ids_from(args) -> list[str]:
    raw = list(args.ids or [])
    if args.ids_flag:
        raw.extend(args.ids_flag)
    out: list[str] = []
    for chunk in raw:
        for part in str(chunk).replace(",", " ").split():
            if part and part not in out:
                out.append(part)
    return out


def _provider_for(provider: str, ids: list[str]) -> str:
    if provider != "auto":
        return provider
    shapes = set()
    for mid in ids:
        if APPLE_UID.match(mid):
            shapes.add("apple")
        elif GMAIL_ID.match(mid):
            shapes.add("google")
        else:
            raise UsageError(
                "cannot infer the provider from id %r; pass --provider apple|google" % mid
            )
    if len(shapes) != 1:
        raise UsageError("mixed apple and google ids in one call; split the call per provider")
    return shapes.pop()


def _run(argv: list[str], timeout: float = 120.0):
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", "not found: %s" % argv[0]
    except subprocess.TimeoutExpired:
        return 124, "", "timeout after %ss" % timeout
    return proc.returncode, proc.stdout, proc.stderr


def _tail_json(stdout: str):
    """Parse a provider's JSON: the whole stdout first, then the last JSON line."""
    text = (stdout or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        pass
    for line in reversed([l for l in text.splitlines() if l.strip()]):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# providers
# ---------------------------------------------------------------------------
def _gapi_argv() -> list[str]:
    override = os.environ.get("MAILCTL_GAPI", "").strip()
    if override:
        return [override]
    # Prefer THIS app's gapi.py so the CLI and its mail verbs ship together; the
    # OAuth venv supplies the Google libraries, the host shim is the last resort.
    venv = Path.home() / ".local" / "share" / "kiro-google-auth" / ".venv" / "bin" / "python"
    if venv.exists():
        return [str(venv), str(GOOGLE / "gapi.py")]
    found = shutil.which("gapi")
    if found:
        return [found]
    return []


def _google(args, verb: str, ids: list[str]) -> dict:
    gapi = _gapi_argv()
    if not gapi:
        return {"ok": False, "error": "gapi_missing"}
    if verb == "search":
        argv = gapi + ["gmail", "list", "--max", str(args.limit)]
        if args.query:
            argv += ["--query", args.query]
    elif verb in ("trash", "untrash", "archive"):
        if len(ids) > (GOOGLE_MAX_TRASH if verb in ("trash", "untrash") else GOOGLE_MAX_BATCH):
            return {"ok": False, "error": "too_many_ids",
                    "hint": "the provider caps one call; split the list"}
        argv = gapi + ["gmail", verb] + ids
        if args.confirm:
            argv.append("--confirm")
    elif verb in ("label", "move", "mark-read", "mark-unread"):
        add = args.add or ""
        remove = args.remove or ""
        if verb == "move":
            add = args.label or args.add or ""
            remove = "INBOX"
            if not add:
                return {"ok": False, "error": "unsupported_verb",
                        "hint": "Gmail has no mailbox move; pass --label (Gmail 'move' is a label change)"}
        if verb == "mark-read":
            remove = "UNREAD"
        if verb == "mark-unread":
            add = "UNREAD"
        if not (add or remove):
            return {"ok": False, "error": "usage",
                    "hint": "label/move needs --add and/or --remove"}
        if len(ids) > GOOGLE_MAX_BATCH:
            return {"ok": False, "error": "too_many_ids"}
        argv = gapi + ["gmail", "batch"] + ids
        if add:
            argv += ["--add", add]
        if remove:
            argv += ["--remove", remove]
        if args.confirm:
            argv.append("--confirm")
    else:
        return {"ok": False, "error": "unsupported_verb"}

    code, out, err = _run(argv)
    payload = _tail_json(out)
    if payload is None:
        payload = {"ok": False, "error": "gapi_error", "detail": (err or out or "").strip()[:400]}
    text = ((err or "") + " " + json.dumps(payload)).lower()
    if "google-api-python-client is missing" in text:
        payload = {"ok": False, "error": "google_dependency_missing"}
    elif "token refresh failed" in text or "invalid_scope" in text:
        payload = {"ok": False, "error": "gapi_auth_error", "detail": (err or "").strip()[:300]}
    elif "no authorized credentials" in text or "keychain" in text and code == 1:
        payload = {"ok": False, "error": "gapi_auth_error", "detail": (err or "").strip()[:300]}
    payload.setdefault("provider", "google")
    payload.setdefault("verb", verb)
    if code not in (0,) and payload.get("ok") is True:
        payload["ok"] = False
    return payload


def _apple(args, verb: str, ids: list[str]) -> dict:
    py = sys.executable
    if verb == "search":
        argv = [py, str(APPLE / "mail_search.py"), "--mailbox", args.mailbox, "--limit", str(args.limit)]
        query = (args.query or "").strip()
        try:
            tokens = shlex.split(query, posix=True)
        except ValueError:
            return {"ok": False, "error": "unsupported_query", "hint": "unbalanced quote in --query"}
        for token in tokens:
            key, _, value = token.partition(":")
            if not value:
                return {"ok": False, "error": "unsupported_query",
                        "hint": "apple search takes from:x, subject:y, to:z - quote a phrase: subject:\"Premium Club\""}
            flag = {"from": "--sender", "sender": "--sender", "subject": "--subject",
                    "to": "--to"}.get(key.lower())
            if not flag:
                return {"ok": False, "error": "unsupported_query",
                        "hint": "apple search takes from:x, subject:y, to:z - quote a phrase: subject:\"Premium Club\""}
            argv += [flag, value]
    elif verb in ("trash", "untrash", "restore"):
        if len(ids) > APPLE_MAX_BULK:
            return {"ok": False, "error": "too_many_ids",
                    "hint": "apple mail takes at most %d UIDs per call" % APPLE_MAX_BULK}
        mode = "trash" if verb == "trash" else "restore"
        argv = [py, str(APPLE / "mail_manage.py"), mode, "--uids", ",".join(ids)]
        if args.mailbox and args.mailbox != "INBOX":
            argv += ["--mailbox", args.mailbox]
        if args.confirm:
            argv.append("--confirm")
    elif verb == "archive":
        if len(ids) > APPLE_MAX_BULK:
            return {"ok": False, "error": "too_many_ids"}
        argv = [py, str(APPLE / "mail_manage.py"), "move", "--uids", ",".join(ids),
                "--to", "Archive"]
        if args.confirm:
            argv.append("--confirm")
    elif verb == "move":
        if not args.to:
            raise UsageError("move needs --to <mailbox>")
        argv = [py, str(APPLE / "mail_manage.py"), "move", "--uids", ",".join(ids),
                "--to", args.to]
        if args.confirm:
            argv.append("--confirm")
    elif verb in ("mark-read", "mark-unread"):
        argv = [py, str(APPLE / "mail_manage.py"), verb, "--uids", ",".join(ids)]
        if args.confirm:
            argv.append("--confirm")
    else:
        return {"ok": False, "error": "unsupported_verb"}

    code, out, err = _run(argv, timeout=180.0)
    payload = _tail_json(out)
    if payload is None:
        payload = {"ok": False, "error": "apple_error", "detail": (err or out or "").strip()[:400]}
    payload.setdefault("provider", "apple")
    payload.setdefault("verb", verb)
    return payload



# ---------------------------------------------------------------------------
# browser fallback (Ego Lite)
# ---------------------------------------------------------------------------
# The pack documents the click targets; this builder only transcribes them. It is
# gated three times: the Ego Lite preflight must pass, `--execute` must be asked
# for, and the base verb still needs `--confirm`. Without that, it prints the
# exact recipe so the agent can run it through the ego-browser skill.
BROWSER_STEPS = {
    "trash": ("<ref: Delete button>", "move to trash"),
    "archive": ("<ref: Archive button>", "archive conversation"),
    "move-to-inbox": ("<ref: Move to Inbox button>", "move to inbox"),
    "mark-read": ("<ref: Mark as read (or Mark as unread) button>", "mark as read"),
    "label": ("<ref: Labels button>", "open labels menu"),
}


def _preflight() -> dict:
    try:
        proc = subprocess.run([sys.executable, str(PREFLIGHT)], cwd=str(EGO), text=True,
                              capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "detail": "%s: %s" % (type(exc).__name__, exc)}
    return {"ok": proc.returncode == 0,
            "detail": (proc.stdout + proc.stderr).strip()[:2000]}


def _search_url(query: str) -> str:
    spec = importlib.util.spec_from_file_location("ego_site_urls_mail", URLS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.gmail_search(query)


def browser_script(action: str, query: str) -> str:
    """A recipe the agent runs, not a blind script: it opens, dumps, then stops.

    Checked live 2026-11-11: opening the conversation works by snapshot ref
    (`page.click("@55")`), but the pack's `<ref: Archive button>` shorthand is not
    a selector and Gmail's toolbar is not in the snapshot for this account's
    layout. So the recipe stops after the snapshot: the agent reads it, confirms
    the control's ref against the pack, and clicks that ref itself.
    """
    _ref, label = BROWSER_STEPS[action]
    return f"""
const task = await taskSpace({json.dumps("mail-" + action)});
const pages = await task.pages();
const page = pages[0] || task.page("p1");
await reuseOrGoto(page, {json.dumps(_search_url(query))}, {{ timeout: 30_000, waitUntil: "domcontentloaded" }});
await page.waitForTimeout(4500);
const snap = String(await page.snapshot());
const row = snap.match(/^\\s*row .*\\[ref=(\\d+)\\]/m);
if (!row) throw new Error("no conversation row in the snapshot; nothing was clicked");
console.log("ROW=" + JSON.stringify(snap.split("\\n").find((l) => l.includes("[ref=" + row[1] + "]"))));
await page.click("@" + row[1], {{ label: "open conversation" }});
await page.waitForTimeout(4000);
console.log(await page.snapshot({{ scope: "full_page" }}));
// STOP HERE. Confirm the conversation opened and that it is the intended one.
// Find the {label} control in the snapshot above, then:
//   await page.click("@<that ref>", {{ label: {json.dumps(label)} }});
// Do not guess a ref: a wrong one acts on the wrong mail.
await task.finish({{ keep: [] }});
"""


def run_browser(args) -> int:
    """Return the exact Ego recipe; do not drive the browser from here.

    Checked live on 2026-11-11: the site packs describe click targets as
    `"<ref: Archive button>"`, which is agent-facing shorthand for a snapshot ref,
    not a selector. A scripted `page.click` on it fails with
    `Invalid selector`, and Gmail's thread toolbar is absent from the snapshot in
    this account's layout, so no CSS selector resolved either. Driving it from a
    CLI would therefore be a blind click on someone's mail. The recipe is the
    supported path: the agent runs it through the ego-browser skill, where a
    snapshot ref can be read and confirmed before the click.
    """
    if args.provider != "google":
        emit({"ok": False, "error": "browser_only_for_gmail",
              "hint": "iCloud Mail has no curated pack; use the apple native path, or the "
                      "generic-site pack with Luis's yes on the exact page and action"})
        return 1
    action = args.browser_action
    if action not in BROWSER_STEPS:
        emit({"ok": False, "error": "unsupported_browser_action", "known": sorted(BROWSER_STEPS)})
        return 2
    if not args.query:
        emit({"ok": False, "error": "usage", "hint": "browser needs --query (Gmail search syntax)"})
        return 2

    script = browser_script(action, args.query)
    if args.execute:
        emit({"ok": False, "error": "browser_action_unverified",
              "hint": "this CLI returns the recipe, it does not click through mail. Run the "
                      "recipe with the ego-browser skill, read a snapshot, confirm the target "
                      "ref, and only then act.",
              "site_pack": PACKS["google"], "script": script.strip()})
        return 3

    emit({"mode": "recipe", "provider": "google", "action": action, "query": args.query,
          "site_pack": PACKS["google"],
          "next": "run this with the ego-browser skill: snapshot, confirm the ref, then click",
          "script": script.strip()})
    return 0


# ---------------------------------------------------------------------------
# verify
# ---------------------------------------------------------------------------
EXPECTED_STATES = ("inbox", "trash", "archived")


def verify_state(args) -> int:
    """Read where one message actually is, after any path (native or browser).

    A browser action cannot be trusted on its own: on 2026-11-11 the Gmail
    toolbar clicks reported success and changed nothing. This checks the real
    state so an agent can say "archived, verified" instead of "I clicked it".
    """
    ids = _ids_from(args)
    if len(ids) != 1:
        emit({"ok": False, "error": "usage", "hint": "verify takes exactly one id"})
        return 2
    if args.expect not in EXPECTED_STATES:
        emit({"ok": False, "error": "usage", "hint": "use --expect inbox|trash|archived"})
        return 2
    provider = _provider_for(args.provider, ids)

    if provider == "google":
        gapi = _gapi_argv()
        if not gapi:
            emit({"ok": False, "error": "gapi_missing"})
            return 1
        code, out, err = _run(gapi + ["gmail", "get", ids[0]])
        payload = _tail_json(out) or {}
        labels = payload.get("labelIds") or []
        if not labels and not payload:
            emit({"ok": False, "error": "read_failed", "detail": (err or out).strip()[:300]})
            return 1
        state = ("trash" if "TRASH" in labels
                 else "inbox" if "INBOX" in labels
                 else "archived")
    else:
        def in_mailbox(mailbox: str) -> bool:
            _code, out, _err = _run([sys.executable, str(APPLE / "mail_search.py"),
                                     "--mailbox", mailbox, "--limit", "200"])
            payload = _tail_json(out) or {}
            return any(str(m.get("uid")) == ids[0] for m in (payload.get("messages") or []))

        if in_mailbox("INBOX"):
            state = "inbox"
        elif in_mailbox(_apple_trash_name()):
            state = "trash"
        else:
            state = "archived"

    ok = state == args.expect
    emit({"ok": ok, "provider": provider, "id": ids[0], "expect": args.expect,
          "actual": state,
          "detail": "" if ok else "the message is not where the action claimed"})
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# handoff
# ---------------------------------------------------------------------------
def handoff(provider: str, verb: str, reason: str, detail: str = "") -> dict:
    action = BROWSER_ACTIONS.get((provider, verb))
    base = {
        "native": {"provider": provider, "verb": verb, "error": reason},
        "browser": {
            "available": bool(action),
            "site_pack": PACKS.get(provider),
            "action_id": action,
            "app": "Ego Lite",
        },
    }
    if detail:
        base["native"]["detail"] = detail[:400]
    if not action:
        base["browser"]["why"] = (
            "no documented browser action for this verb on this provider; "
            "report the gap and ask before doing anything else"
        )
    else:
        base["browser"]["requires"] = "preflight + Luis's yes on the exact site, action and payload"
    return base


def _apple_trash_name() -> str:
    code, out, _err = _run([sys.executable, str(APPLE / "mail_manage.py"), "trash-name"], timeout=60.0)
    payload = _tail_json(out)
    if code == 0 and isinstance(payload, dict) and payload.get("trash"):
        return str(payload["trash"])
    return "Deleted Messages"


def _resolve_query(args, provider: str) -> tuple[list[str], dict]:
    """Run the provider search and return (ids, payload), so 'trash these emails' is one call.

    A failed search is returned to the caller instead of being flattened into
    "nothing matched": an unsupported query must not look like an empty mailbox.
    """
    payload = _google(args, "search", []) if provider == "google" else _apple(args, "search", [])
    if not payload.get("ok"):
        return [], payload
    out = []
    for msg in payload.get("messages") or []:
        mid = msg.get("id") or msg.get("uid")
        if mid:
            out.append(str(mid))
    return out[: max(1, int(args.limit or 25))], payload


def capabilities() -> dict:
    return {
        "providers": {
            "apple": {
                "transport": "IMAP (imap.mail.me.com), macOS Keychain credentials",
                "verbs": ["search", "trash", "untrash", "archive", "move", "mark-read", "mark-unread"],
                "max_bulk": APPLE_MAX_BULK,
                "no": ["label", "permanent delete", "empty trash"],
            },
            "google": {
                "transport": "Gmail API through the gapi CLI (OAuth in the Keychain)",
                "verbs": ["search", "trash", "untrash", "archive", "move", "label",
                          "mark-read", "mark-unread"],
                "max_bulk": GOOGLE_MAX_BATCH,
                "max_trash": GOOGLE_MAX_TRASH,
                "no": ["permanent delete", "empty trash"],
            },
        },
        "browser_handoff": {
            "%s.%s" % key: value for key, value in sorted(BROWSER_ACTIONS.items(), key=lambda kv: str(kv[0]))
        },
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("verb", choices=sorted(WRITE_VERBS | {"search", "capabilities", "browser", "verify"}))
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--ids", dest="ids_flag", action="append", default=[])
    parser.add_argument("--provider", choices=["auto", "apple", "google"], default="auto")
    parser.add_argument("--query", default="", help="search: Gmail syntax, or from:/subject:/to: for apple")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--mailbox", default="INBOX")
    parser.add_argument("--to", default="", help="apple move destination mailbox")
    parser.add_argument("--label", default="", help="gmail move target label")
    parser.add_argument("--add", default="")
    parser.add_argument("--remove", default="")
    parser.add_argument("--confirm", action="store_true", help="actually execute; without it the provider previews")
    parser.add_argument("--no-browser", action="store_true", help="never print a browser handoff")
    parser.add_argument("--browser-action", default="trash",
                        choices=sorted(BROWSER_STEPS), help="browser verb to perform")
    parser.add_argument("--execute", action="store_true",
                        help="browser: actually drive Ego Lite (needs the preflight and --confirm)")
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--expect", default="inbox", help="verify: inbox|trash|archived")
    args = parser.parse_args(argv)

    if args.verb == "browser":
        return run_browser(args)

    if args.verb == "verify":
        return verify_state(args)

    if args.verb == "capabilities":
        emit(capabilities())
        return 0

    if args.verb == "search":
        if args.provider == "auto":
            raise UsageError("search needs --provider apple|google")
        payload = (_google if args.provider == "google" else _apple)(args, "search", [])
        emit(payload)
        return 0 if payload.get("ok") else 1

    ids = _ids_from(args)
    provider = _provider_for(args.provider, ids) if ids else args.provider

    if not ids and not args.query:
        raise UsageError("pass at least one id (or --query to select them by search)")

    if args.query and not ids:
        if provider not in ("apple", "google"):
            raise UsageError("--query needs --provider apple|google")
        # Restoring by search must look in Trash, not the inbox it is no longer in.
        if args.verb in ("untrash", "restore"):
            if provider == "apple" and args.mailbox == "INBOX":
                args.mailbox = _apple_trash_name()
            elif provider == "google" and "in:trash" not in args.query.lower():
                args.query = args.query + " in:trash"
        ids, search = _resolve_query(args, provider)
        if not ids and not search.get("ok"):
            emit(search)
            return 1
        if not ids:
            emit({"ok": True, "count": 0, "message": "nothing matched; no write attempted"})
            return 0

    provider = provider if provider in ("apple", "google") else _provider_for(provider, ids)
    if not args.confirm:
        emit({
            "mode": "preview",
            "note": "nothing sent; add --confirm to execute through the provider",
            "provider": provider,
            "verb": args.verb,
            "count": len(ids),
            "ids": ids,
            "to": args.to or None,
            "add": args.add or None,
            "remove": args.remove or None,
        })
        return 0
    runner = _google if provider == "google" else _apple
    payload = runner(args, args.verb, ids)

    if payload.get("ok"):
        payload.setdefault("ids", ids)
        emit(payload)
        return 0

    error = str(payload.get("error") or "")
    if error in HANDOFF_ERRORS or BROWSER_ACTIONS.get((provider, args.verb)):
        if not args.no_browser and error in HANDOFF_ERRORS:
            payload["handoff"] = handoff(provider, args.verb, error, payload.get("detail", ""))
            emit(payload)
            return 3
    emit(payload)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except UsageError as exc:
        print(json.dumps({"ok": False, "error": "usage", "hint": str(exc)}, ensure_ascii=False))
        sys.exit(2)
