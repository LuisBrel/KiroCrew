#!/usr/bin/env python3
"""Cron: KiroCrew app seal watch -- alerts only when the code signature breaks.

Zero-LLM, zero-noise: runs `codesign --verify --strict` against the installed
KiroCrew.app and stays completely silent while the seal is healthy. When the
seal breaks (app update, bundle hotfix installs, asset re-extraction) macOS
can no longer bind permission decisions to the app -- so this notifies with
the one-line fix.

Registers as: crons/app_seal_watch.py:main
Suggested schedule: daily.
"""

from __future__ import annotations

import subprocess

APP = "/Applications/KiroCrew.app"


def _fmt():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location(
        "imessage_format", Path(__file__).resolve().with_name("imessage_format.py"))
    _m = _ilu.module_from_spec(_spec)
    sys.modules[_spec.name] = _m
    _spec.loader.exec_module(_m)
    return _m


def _alert(ctx, title: str, raw: str) -> None:
    """ALERT bubble with sanitized cause; falls back to plain text."""
    try:
        f = _fmt()
        cause = f.sanitize_error(raw)
        for b in f.format_message("ALERT", title, [f.Section(items=[
            f.Item(lead=cause, bullet=False)])]):
            ctx.notify(b)
    except Exception:
        ctx.notify(f"{title}: {str(raw)[:300]}")


def main(ctx) -> None:
    try:
        res = subprocess.run(
            ["/usr/bin/codesign", "--verify", "--strict", APP],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except Exception as exc:  # never crash the scheduler
        _alert(ctx, "App seal watch failed", str(exc))
        return

    if res.returncode == 0:
        return  # healthy: silent

    detail = ""
    raw = ((res.stderr or "") + (res.stdout or "")).strip()
    if raw:
        detail = raw.splitlines()[-1]

    parts = [
        "⚠️ **KiroCrew app seal is BROKEN** -- permission ticks cannot bind until it is re-signed.",
        "",
    ]
    if detail:
        parts.append(f"> {detail}")
    parts.append("")
    parts.append(
        "Fix in one line: "
        "`codesign --force --deep --sign - --identifier com.amazon.kiro.crew "
        "/Applications/KiroCrew.app` (tell Kiro -- it runs it and re-verifies)."
    )
    ctx.notify("\n".join(parts))
