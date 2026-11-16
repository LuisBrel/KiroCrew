#!/usr/bin/env python3
"""doctor - one command that says what actually works right now.

Every capability this app ships has its own failure mode that shows up as a
generic error: an expired Google refresh token, a missing iCloud app password,
an unmanaged ego-browser copy, an unbootstrapped briefing runtime, a local model
route that is not advertised. This checks each one, names the reason, and gives
the exact next step.

    doctor.py            # human-readable, exit 1 if anything is missing
    doctor.py --json     # one object per capability
    doctor.py --offline  # skip the checks that open a connection

Nothing here writes, sends or changes anything: every check is a read.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[3]
EGO = APP_ROOT / "vendor-skills" / "ego-browser"
PREFLIGHT = EGO / "tools" / "preflight_ego_browser.py"
GAPI_VENV = Path.home() / ".local" / "share" / "kiro-google-auth" / ".venv" / "bin" / "python"

OK, DEGRADED, MISSING, UNKNOWN = "ok", "degraded", "missing", "unknown"


def _run(argv: list[str], timeout: float = 30.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", "not found: %s" % argv[0]
    except subprocess.TimeoutExpired:
        return 124, "", "timeout after %ss" % timeout
    return proc.returncode, proc.stdout, proc.stderr


def check_python() -> dict:
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 11)
    return {
        "capability": "python",
        "status": OK if ok else MISSING,
        "detail": "Python %d.%d" % (major, minor),
        "remedy": "" if ok else 'run with "${KIROCREW_RUNTIME_PYTHON:-python3}" (3.11+ required)',
    }


def check_apple_mail() -> list[dict]:
    sys.path.insert(0, str(APP_ROOT / "skills" / "apple" / "scripts"))
    try:
        import apple_lib as L  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        return [{"capability": "apple-mail", "status": MISSING,
                 "detail": "cannot import apple_lib: %s" % exc, "remedy": "reinstall the app"}]
    finally:
        sys.path.pop(0)
    try:
        username = L.mail_username()
        password = L.mail_password()
    except Exception as exc:  # noqa: BLE001
        return [{"capability": "apple-mail", "status": MISSING,
                 "detail": "Keychain read failed: %s" % exc,
                 "remedy": "enroll the iCloud items in skills/apple/references/setup.md"}]
    if not username or not password:
        return [{"capability": "apple-mail", "status": MISSING,
                 "detail": "iCloud IMAP credentials are not in the Keychain",
                 "remedy": "enroll ICLOUD_IMAP_USER + ICLOUD_APP_PASSWORD (skills/apple/references/setup.md)"}]
    mail = {"capability": "apple-mail", "status": OK,
            "detail": "IMAP credentials in the Keychain (host %s)" % L.IMAP_HOST, "remedy": ""}
    cal = APP_ROOT / "skills" / "apple" / "scripts" / "calendars.py"
    code, out, err = _run([sys.executable, str(cal), "calendars"], timeout=60)
    if code != 0:
        return [mail, {"capability": "apple-calendar", "status": DEGRADED,
                       "detail": (err or out).strip()[:300],
                       "remedy": "check the CalDAV credentials in the same Keychain service"}]
    payload = _tail_json(out) or {}
    return [mail, {"capability": "apple-calendar", "status": OK,
                   "detail": "%s calendar(s)" % payload.get("count", "?"), "remedy": ""}]


def check_apple_reminders() -> dict:
    """Read-only probe of the REAL Reminders store (Shortcuts bridge).

    Reminders is the one Apple surface with a second, misleading path: the
    legacy CalDAV list answers but never reaches the app. This check runs the
    app bridge itself so a stalled Shortcuts service, a missing bridge shortcut
    or a lost automation permission is named here instead of surfacing as a
    mysterious empty list later.
    """
    ra = APP_ROOT / "skills" / "apple" / "scripts" / "reminders_app.py"
    if not ra.is_file():
        return {"capability": "apple-reminders", "status": MISSING,
                "detail": "reminders_app.py is not installed", "remedy": "reinstall the app"}
    code, out, err = _run([sys.executable, str(ra), "lists"], timeout=120)
    if code != 0:
        payload = _tail_json(err) or _tail_json(out) or {}
        detail = payload.get("error") or (err or out).strip()[:300] or "no output"
        return {"capability": "apple-reminders", "status": DEGRADED, "detail": detail,
                "remedy": ("accept the Shortcuts -> Reminders prompt; if the bridge is "
                           "wedged wait ~60 s and retry (skills/apple/references/reminders.md)")}
    payload = _tail_json(out) or {}
    return {"capability": "apple-reminders", "status": OK,
            "detail": "%s list(s) through the app bridge" % payload.get("count", "?"),
            "remedy": ""}


def _gapi_argv() -> list[str]:
    found = shutil.which("gapi")
    if found:
        return [found]
    if GAPI_VENV.exists():
        return [str(GAPI_VENV), str(APP_ROOT / "skills" / "google-workspace" / "scripts" / "gapi.py")]
    return []


def check_google(offline: bool) -> dict:
    argv = _gapi_argv()
    if not argv:
        return {"capability": "google", "status": MISSING,
                "detail": "no gapi CLI and no OAuth venv",
                "remedy": "run skills/google-workspace/scripts/google-connect.sh"}
    if offline:
        return {"capability": "google", "status": UNKNOWN,
                "detail": "skipped (--offline)", "remedy": ""}
    code, out, err = _run(argv + ["status"], timeout=90)
    text = out + err
    if "invalid_scope" in text or "token refresh failed" in text:
        return {"capability": "google", "status": MISSING,
                "detail": "the stored OAuth token cannot refresh",
                "remedy": "re-run the auth setup; if the OAuth app is in Testing mode, publish it"}
    if "google-api-python-client is missing" in text:
        return {"capability": "google", "status": MISSING,
                "detail": "the OAuth venv has no Google libraries",
                "remedy": "run skills/google-workspace/scripts/google-connect.sh"}
    if code != 0:
        return {"capability": "google", "status": DEGRADED,
                "detail": text.strip()[:300],
                "remedy": "run: gapi status"}
    failed = [line.split()[0] for line in out.splitlines()
              if line.strip() and not line.strip().startswith(("result", "account")) and "OK" not in line and "--" not in line]
    return {"capability": "google", "status": OK if not failed else DEGRADED,
            "detail": "every probed service answered" if not failed else "not OK: " + ", ".join(failed[:6]),
            "remedy": "" if not failed else "run: gapi status for the line detail"}


def check_browser() -> dict:
    if not PREFLIGHT.is_file():
        return {"capability": "browser", "status": MISSING,
                "detail": "the ego-browser skill is not installed in this app",
                "remedy": "reinstall the app"}
    # Check the real thing, connection included: 0 is usable ("ready"), 75 is
    # installed but not connected, 78 is not usable.
    code, out, err = _run([sys.executable, str(PREFLIGHT), "--json"], timeout=90)
    payload = _tail_json(out) or {}
    status = payload.get("status", "")
    if code == 0:
        return {"capability": "browser", "status": OK,
                "detail": "Ego Lite %s, vendor %s (%s)" % (payload.get("app_version", "?"),
                                                          payload.get("vendor_version", "?"),
                                                          status or "ready"),
                "remedy": ""}
    if "unmanaged ego-browser copy" in (payload.get("message", "") + " ".join(payload.get("warnings", []))):
        return {"capability": "browser", "status": DEGRADED,
                "detail": payload.get("message", "unmanaged ego-browser copy"),
                "remedy": "move the other copies aside (owner's yes), then tools/refresh_ego_browser.py"}
    if code == 75:
        return {"capability": "browser", "status": DEGRADED,
                "detail": payload.get("message") or "Ego Lite is installed but not connected",
                "remedy": "start Ego Lite (and finish its onboarding), then rerun the preflight"}
    return {"capability": "browser", "status": MISSING,
            "detail": payload.get("message") or (err or out).strip()[:300],
            "remedy": "install Ego Lite, then run the preflight"}


def check_briefing() -> dict:
    root = APP_ROOT / "data" / ".deps" / "briefing"
    current = root / "current"
    if not root.exists():
        return {"capability": "briefing", "status": MISSING,
                "detail": "the app-owned briefing runtime is not installed under %s" % root,
                "remedy": 'run: "${KIROCREW_RUNTIME_PYTHON:-python3}" scripts/bootstrap_runtime.py install'}
    if not current.exists():
        return {"capability": "briefing", "status": DEGRADED,
                "detail": "runtime present but no current profile under %s" % root,
                "remedy": 'run: scripts/bootstrap_runtime.py check'}
    return {"capability": "briefing", "status": OK,
            "detail": "runtime present at %s" % current, "remedy": ""}


def check_travel_model() -> dict:
    """The travel agent is pinned to one local route; is it still advertised?

    Loadability is NOT tested here - a 74B load is a deliberate owner decision.
    This catches the cheap failure: the pin drifting away from models.yaml.
    """
    try:
        agent = json.loads((APP_ROOT / "agents" / "travel-agent.json").read_text())
    except Exception as exc:  # noqa: BLE001
        return {"capability": "travel-model", "status": UNKNOWN,
                "detail": "cannot read agents/travel-agent.json: %s" % exc, "remedy": ""}
    pinned = str(agent.get("model") or "")
    target = pinned.split("/", 1)[-1]
    routes = Path.home() / ".kiro" / "crew" / "apps" / "local-models" / "models.yaml"
    if not routes.is_file():
        return {"capability": "travel-model", "status": UNKNOWN,
                "detail": "pinned %s; %s not found on this host" % (target, routes),
                "remedy": "install or configure the local-models app"}
    try:
        text = routes.read_text()
    except OSError as exc:
        return {"capability": "travel-model", "status": UNKNOWN,
                "detail": "cannot read %s: %s" % (routes, exc), "remedy": ""}
    if target not in text:
        return {"capability": "travel-model", "status": MISSING,
                "detail": "the pin %s is not advertised in %s" % (target, routes),
                "remedy": "add the route in local-models or repoint the travel agent"}
    return {"capability": "travel-model", "status": OK,
            "detail": "%s is advertised; loading it is not tested here" % target,
            "remedy": ""}


def check_finance() -> dict:
    ledger = APP_ROOT / "data" / "finance" / "ledger.json"
    if not ledger.exists():
        return {"capability": "finance", "status": OK,
                "detail": "no ledger yet (nothing to protect)", "remedy": ""}
    mode = oct(ledger.stat().st_mode & 0o777)
    if mode != "0o600":
        return {"capability": "finance", "status": DEGRADED,
                "detail": "ledger mode is %s, expected 0600" % mode,
                "remedy": "chmod 600 the file; check data/finance ownership"}
    return {"capability": "finance", "status": OK,
            "detail": "ledger present, mode 0600", "remedy": ""}


def _tail_json(text: str):
    text = (text or "").strip()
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


CHECKS = ("python", "apple-mail", "apple-calendar", "apple-reminders", "google", "browser", "briefing", "finance")


def run_checks(offline: bool = False) -> list[dict]:
    results = [check_python(), *check_apple_mail(), check_apple_reminders()]
    results.append(check_google(offline))
    results.extend([check_browser(), check_briefing(), check_travel_model(), check_finance()])
    return results


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)

    results = run_checks(args.offline)
    worst = 0 if all(r["status"] == OK for r in results) else 1
    if args.json:
        print(json.dumps({"ok": worst == 0, "checks": results}, indent=2, ensure_ascii=False))
        return worst

    width = max(len(r["capability"]) for r in results)
    for r in results:
        print("%-*s  %-8s  %s" % (width, r["capability"], r["status"].upper(), r["detail"]))
        if r.get("remedy"):
            print("%-*s  %-8s  → %s" % (width, "", "", r["remedy"]))
    missing = [r["capability"] for r in results if r["status"] == MISSING]
    degraded = [r["capability"] for r in results if r["status"] == DEGRADED]
    print()
    print("missing: %s | degraded: %s" % (", ".join(missing) or "none", ", ".join(degraded) or "none"))
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
