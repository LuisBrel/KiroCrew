#!/usr/bin/env python3
"""Run the live Briefings pipeline and retain only new or changed stories.

    python3 scripts/run_brief.py [SLOT] [--no-curate] [--curate-budget SECONDS]

Dedupe is against every run in the last ``history.WINDOW_DAYS`` days, not only
the previous run (see engine/brief/history.py for why that mattered).

After the dedupe, in order (round 13):

1. source health: a source that failed 3 runs in a row adds a
   ``source_unavailable:`` warning (engine/brief/source_health.py); it is still
   fetched, never silently dropped;
2. curation (G15): each item gets a "why it matters" line from the local model
   when it is reachable, else the consequence sentence picked from the source's
   own summary (compose_brief.curate_news);
3. the JSON is written to ``data/briefs/<date>-<slot>.json``;
4. composition (G14): ``data/briefs/<date>-<slot>.md`` per references/formatting.md
   (scripts/compose_brief.py), linted before it is written.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from app_paths import (  # noqa: E402
    BRIEFS_DIR,
    INTERESTS_PATH,
    SOURCE_HEALTH_PATH,
    SOURCE_OVERRIDES_PATH,
    YOUTUBE_CHANNELS_PATH,
    use_agent_core,
)

try:
    APP_ROOT = use_agent_core()
except RuntimeError as exc:
    raise SystemExit(f"briefing FAILED: {exc}")

from core.config import get_settings  # noqa: E402
from engine.brief.engine import run_brief_payload  # noqa: E402
from engine.brief.history import compare_with_history, load_history  # noqa: E402
from engine.brief.source_health import update_health  # noqa: E402

import compose_brief  # noqa: E402

# This brief's own dashboard artifact. The renderer refuses any artifact whose
# meta.json lacks the "news-brief" tag, so another job's artifact is never overwritten.
ARTIFACT_DIR = Path.home() / ".kiro" / "crew" / "artifacts" / "news-brief"


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-") or "brief"


def _publish_artifact() -> None:
    """Best-effort: refresh the dashboard artifact from the latest brief.

    Runs the renderer in --publish mode, which bumps the artifact version. A
    dashboard-side failure is swallowed on purpose: the brief JSON is already on
    disk, and its delivery must not depend on the widget store.
    """
    import subprocess

    renderer = SCRIPTS_DIR / "render_brief_artifact.py"
    if not ARTIFACT_DIR.exists() or not renderer.exists():
        return
    try:
        # Budget + slack: the renderer caps curation itself at 1500 s.
        subprocess.run(
            [sys.executable, str(renderer), "--publish", str(ARTIFACT_DIR),
             "--briefs-dir", str(APP_ROOT / "data" / "briefs"),
             "--time-budget", "1500"],
            capture_output=True, text=True, timeout=1600,
        )
    except (OSError, subprocess.SubprocessError):
        return


def _curator(settings, budget: float):
    """A reachable local model for "why it matters", or None. One probe per run."""
    try:
        from engine.brief.curate import LocalCurator

        candidate = LocalCurator.from_settings(settings)
        candidate.set_budget(budget)  # bounds the probe too
        if candidate.available():
            return candidate, "ready"
        candidate.close()
        return None, "unreachable"
    except Exception:  # noqa: BLE001 - curation is optional; the picker covers it
        return None, "unavailable"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slot", nargs="?", default="Briefing",
                    help="morning | afternoon | night (any other name is slugged; the markdown slot then follows the hour)")
    ap.add_argument("--no-curate", action="store_true", help="skip the local model; use the source-sentence picker")
    ap.add_argument("--curate-budget", type=float, default=300.0,
                    help="wall-clock cap in seconds on model curation; the rest uses the picker")
    args = ap.parse_args(argv)
    slot = args.slot
    settings = get_settings()
    interests_path = INTERESTS_PATH
    try:
        payload = run_brief_payload(settings, interests_path, youtube_channels_path=YOUTUBE_CHANNELS_PATH,
                                source_overrides_path=SOURCE_OVERRIDES_PATH)
    except Exception as exc:
        print(f"briefing FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    out_dir = BRIEFS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()
    out_file = out_dir / f"{now.strftime('%Y-%m-%d')}-{_slug(slot)}.json"
    history = load_history(out_dir, now=now)
    brief_payload = payload.get("brief", {})
    current_news = brief_payload.get("news", []) if isinstance(brief_payload, dict) else []
    visible_news, changes = compare_with_history(current_news, history)
    if isinstance(brief_payload, dict):
        brief_payload["news"] = visible_news
        brief_payload["change_tracking"] = changes
        brief_payload["freshness"] = {"policy": "only new or changed items", "stale_warnings": [warning for warning in brief_payload.get("warnings", []) if str(warning).startswith("stale_items_dropped:")]}
        # 3 failed runs in a row -> source_unavailable warning (never a silent drop)
        brief_payload.setdefault("warnings", []).extend(
            update_health(SOURCE_HEALTH_PATH, payload.get("source_outcomes") or {}, now=now))
        curator, model_state = (None, "disabled") if args.no_curate else _curator(settings, args.curate_budget)
        try:
            counts = compose_brief.curate_news(visible_news, curator)
        finally:
            if curator is not None:
                curator.close()
        brief_payload["curation"] = {"model_state": model_state, **counts}

    result = {
        "generated_at": now.isoformat(),
        "slot": slot,
        "errors": payload.get("errors", []),
        "news_count": len(visible_news),
        "brief": brief_payload,
    }
    compose_brief.write_atomic(out_file, json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"briefing OK: {result['news_count']} new/updated items -> {out_file.relative_to(APP_ROOT)}")
    try:
        md_path, stats = compose_brief.compose_file(out_file, tz=str(getattr(settings, "tz", "") or ""))
        print(f"  markdown: {md_path.relative_to(APP_ROOT)} ({stats['slot']}, {stats['items']} items, "
              f"{stats['errors']} ERROR, {stats['warnings']} WARN)")
    except Exception as exc:  # the JSON is already written; say why the markdown is not
        print(f"  markdown NOT written: {type(exc).__name__}: {exc}", file=sys.stderr)
    if result["errors"]:
        print(f"  partial errors: {result['errors']}", file=sys.stderr)
    _publish_artifact()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
