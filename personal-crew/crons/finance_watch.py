#!/usr/bin/env python3
"""Host runner for owner-configured Personal Crew finance thresholds.

Source only and unregistered by the app. It uses deterministic threshold checks,
attempts the owner's native iMessage DM route, then the dashboard bell. Logs carry
counts and fixed status labels, never financial values or account identifiers.
"""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
from types import ModuleType
from typing import Any

DEFAULT_APP_ROOT = pathlib.Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"


def _app_root() -> pathlib.Path:
    configured = os.environ.get("PERSONAL_CREW_APP_ROOT", "").strip()
    return pathlib.Path(configured).expanduser() if configured else DEFAULT_APP_ROOT


def _load(path: pathlib.Path, name: str) -> ModuleType:
    if not path.is_file():
        raise RuntimeError(f"{name} is not installed")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{name} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_finance(app_root: pathlib.Path):
    scripts = app_root / "skills" / "household-finance" / "scripts"
    if str(scripts) not in __import__("sys").path:
        __import__("sys").path.insert(0, str(scripts))
    from financebook import risk, watch  # noqa: F401, PLC0415

    return watch


def _deliver(ctx: Any, text: str, app_root: pathlib.Path) -> tuple[bool, str]:
    runner = pathlib.Path(__file__).with_name("opportunity_watch.py")
    if runner.is_file():
        try:
            module = _load(runner, "personal_crew_opportunity_watch_for_finance")
            return module.deliver(ctx, text, app_root=app_root)
        except Exception:
            pass
    try:
        ctx.notify(text)
        return True, "dashboard-fallback"
    except Exception:
        return False, "delivery-failed"


def main(ctx: Any) -> None:
    app_root = _app_root()
    try:
        watch = _load_finance(app_root)
        result = watch.check(app_root, preview=False)
    except Exception:
        try:
            watch = _load_finance(app_root)
            watch.mark_failure(app_root, "check-failed")
        except Exception:
            pass
        try:
            ctx.notify("⚠️ Finance checks need attention. See the private dashboard.")
        except Exception:
            pass
        print(json.dumps({"ok": False, "delivered": 0, "failed": 0}))
        return
    if not result.get("enabled"):
        return
    delivered = 0
    failed = 0
    for event in result.get("pending") or []:
        message = (
            "⚠️ Personal Crew finance check\n"
            f"{event.get('label') or 'A configured threshold changed.'}\n"
            "Open your private finance dashboard for details."
        )
        ok, _destination = _deliver(ctx, message, app_root)
        if not ok:
            failed += 1
            watch.release(app_root, [event])
            continue
        try:
            watch.acknowledge(app_root, [event])
            delivered += 1
        except Exception:
            failed += 1
            watch.release(app_root, [event])
    print(
        json.dumps(
            {
                "ok": failed == 0,
                "delivered": delivered,
                "failed": failed,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    print(
        "Register as crons/finance_watch.py:main only after exact owner approval; "
        "direct execution has no gateway context."
    )
