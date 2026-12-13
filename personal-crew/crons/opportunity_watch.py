#!/usr/bin/env python3
"""Host runner for Personal Crew opportunity alerts.

The job is zero-LLM and source-only in the app package. When installed at
``~/.kiro/crew/crons/opportunity_watch.py``, one run checks every due public
watch under the installed app's ``data/alerts/``. It delivers through the
gateway's iMessage owner DM and records the actual destination. Dashboard
notification is the fallback, not a claimed iMessage success.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
import pathlib
from typing import Any

DEFAULT_APP_ROOT = pathlib.Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"


def _app_root() -> pathlib.Path:
    configured = os.environ.get("PERSONAL_CREW_APP_ROOT", "").strip()
    return pathlib.Path(configured).expanduser() if configured else DEFAULT_APP_ROOT


def _load_alerts(app_root: pathlib.Path):
    path = app_root / "skills" / "opportunity-alerts" / "scripts" / "opportunity_alerts.py"
    if not path.is_file():
        raise RuntimeError("Personal Crew opportunity-alerts engine is not installed")
    spec = importlib.util.spec_from_file_location("personal_crew_opportunity_alerts", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("opportunity-alerts engine cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _short_error(exc: Exception) -> str:
    text = " ".join(str(exc).split())
    return text[:180] or type(exc).__name__


def _config_path() -> pathlib.Path:
    home = os.environ.get("KIROCREW_HOME", "").strip()
    root = pathlib.Path(home).expanduser() if home else pathlib.Path.home() / ".kiro" / "crew"
    return root / "config.json"


def _applescript_text(value: str) -> str:
    parts = []
    for line in str(value).splitlines():
        encoded = line.replace("\\", "\\\\").replace('"', '\\"')
        parts.append(f'"{encoded}"')
    return " & linefeed & ".join(parts) if parts else '""'


def _send_via_bridge(text: str, *, app_root: pathlib.Path | None = None) -> tuple[bool, str]:
    """Send one owner DM through the signed AppleScript Shortcuts bridge.

    This is the resilience path for a Mac where the native KiroCrew iMessage
    transport cannot read Messages' database because Full Disk Access is absent.
    It reads the owner handle from KiroCrew's own config and requires exactly one
    allowed handle; it never names a person in source or logs.
    """
    try:
        config = json.loads(_config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, "bridge_config_unavailable"
    imessage = config.get("imessage") if isinstance(config, dict) else None
    handles = imessage.get("allowed_handles") if isinstance(imessage, dict) else None
    handles = [str(value).strip() for value in handles or [] if str(value).strip()]
    if not isinstance(imessage, dict) or not imessage.get("enabled") or len(handles) != 1:
        return False, "bridge_owner_ambiguous_or_disabled"
    root = app_root or _app_root()
    lib_path = root / "skills" / "apple" / "scripts" / "apple_lib.py"
    if not lib_path.is_file():
        return False, "bridge_apple_lib_missing"
    spec = importlib.util.spec_from_file_location("personal_crew_apple_lib", lib_path)
    if spec is None or spec.loader is None:
        return False, "bridge_apple_lib_unloadable"
    apple_lib = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(apple_lib)
    except Exception as exc:
        return False, f"bridge_apple_lib_error:{_short_error(exc)}"
    handle = handles[0].replace("\\", "\\\\").replace('"', '\\"')
    body = _applescript_text(text)
    script = (
        'set res to ""\n'
        'try\n'
        '\ttell application "Messages"\n'
        '\t\tset s to 1st account whose service type = iMessage\n'
        f'\t\tset b to participant "{handle}" of s\n'
        f'\t\tsend ({body}) to b\n'
        '\tend tell\n'
        '\tset res to "TEXT_OK"\n'
        'on error errMsg number errNum\n'
        '\tset res to "TEXT_ERR " & errNum\n'
        'end try\n'
        'return res'
    )
    try:
        result = apple_lib.run_bridge(script, budget_secs=60, retries=0)
    except Exception as exc:
        return False, f"bridge_error:{_short_error(exc)}"
    if "TEXT_OK" in str(result):
        return True, "imessage-bridge-accepted"
    return False, f"bridge_refused:{str(result).strip()[:80]}"


def deliver(
    ctx: Any,
    text: str,
    *,
    app_root: pathlib.Path | None = None,
    bridge_sender=None,
) -> tuple[bool, str]:
    """Try native iMessage, then the signed bridge, then the dashboard bell."""
    try:
        result = ctx.notify(text, session="imessage")
        destination = ""
        if isinstance(result, dict):
            destination = str(result.get("delivered_to") or "")
        if not destination or destination == "imessage":
            return True, "imessage"
        native_detail = f"native-{destination}"
    except Exception as first:
        native_detail = f"native-error:{_short_error(first)}"
    bridge_sender = bridge_sender or _send_via_bridge
    try:
        bridge_ok, bridge_detail = bridge_sender(text, app_root=app_root)
    except TypeError:
        bridge_ok, bridge_detail = bridge_sender(text)
    except Exception as exc:
        bridge_ok, bridge_detail = False, f"bridge_error:{_short_error(exc)}"
    if bridge_ok:
        return True, bridge_detail
    try:
        result = ctx.notify(text)
        destination = ""
        if isinstance(result, dict):
            destination = str(result.get("delivered_to") or "")
        return True, (
            f"dashboard-fallback:{destination or 'notification'}:"
            f"{native_detail}:{bridge_detail}"
        )
    except Exception as second:
        return False, f"{native_detail};{bridge_detail};dashboard:{_short_error(second)}"


def _error_notice_due(errors: list[dict[str, str]], state_root: pathlib.Path,
                      *, now: dt.datetime | None = None) -> bool:
    """Notify once for a stable error set, with a 24-hour reminder floor."""
    if not errors:
        return False
    now = now or dt.datetime.now(dt.timezone.utc)
    canonical = sorted(
        (str(item.get("slug") or ""), str(item.get("error") or ""))
        for item in errors
    )
    signature = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode("utf-8")).hexdigest()
    state_root.mkdir(parents=True, exist_ok=True)
    path = state_root / "_runner.json"
    try:
        prior = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(prior, dict):
            prior = {}
    except (OSError, ValueError):
        prior = {}
    if prior.get("error_signature") == signature:
        try:
            at = dt.datetime.fromisoformat(str(prior.get("notified_at")))
        except ValueError:
            at = None
        if at and (now - at).total_seconds() < 86_400:
            return False
    value = {
        "error_signature": signature,
        "notified_at": now.astimezone(dt.timezone.utc).isoformat(timespec="seconds"),
        "errors": canonical[:8],
    }
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(path)
    return True


def _alert(ctx: Any, title: str, raw: str) -> None:
    """ALERT bubble via shared formatter; plain fallback."""
    try:
        import importlib.util as _ilu
        import sys as _sys
        _spec = _ilu.spec_from_file_location(
            "imessage_format", pathlib.Path(__file__).resolve().with_name("imessage_format.py"))
        _f = _ilu.module_from_spec(_spec)
        _sys.modules[_spec.name] = _f
        _spec.loader.exec_module(_f)
        for _b in _f.format_message("ALERT", title, [_f.Section(items=[
            _f.Item(lead=_f.sanitize_error(raw), bullet=False)])]):
            ctx.notify(_b)
    except Exception:
        ctx.notify(f"{title}: {str(raw)[:300]}")


def main(ctx: Any) -> None:
    app_root = _app_root()
    try:
        alerts = _load_alerts(app_root)
        state_root = alerts.default_state_root(app_root)
        summary = alerts.run_due(
            app_root=app_root,
            state_root=state_root,
            deliver=lambda text: deliver(ctx, text, app_root=app_root),
        )
    except Exception as exc:
        try:
            _alert(ctx, "Opportunity alerts engine failed", str(exc))
        except Exception:
            pass
        print(json.dumps({"ok": False, "error": _short_error(exc)}))
        return

    if summary.get("errors") and _error_notice_due(summary["errors"], state_root):
        names = ", ".join(item.get("slug") or "unknown" for item in summary["errors"][:4])
        try:
            _alert(ctx, "Opportunity alerts need attention",
                   f"{len(summary['errors'])} watch config(s) could not run: {names}.")
        except Exception:
            pass
    if summary.get("results") or summary.get("errors"):
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    print("Register as crons/opportunity_watch.py:main; direct execution has no gateway context.")
