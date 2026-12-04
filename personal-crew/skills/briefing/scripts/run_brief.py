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
import time
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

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


def _reconcile_radar_recommendations(brief: dict, original_news: list, visible_news: list) -> None:
    """Keep planner recommendations aligned with the final published cards."""
    if not isinstance(brief.get("recommendations"), list) or original_news == visible_news:
        return
    if brief.get("planner_source") != "offline-fake-orch":
        # A free-form model recommendation cannot be reliably mapped back to
        # the cards it used. Withhold it if any of those cards were removed.
        brief["recommendations"] = []
        brief.setdefault("warnings", []).append("planner_recommendations_withheld:news_filtered")
        return
    from engine.planner.day import DayPlanInput, OfflineDayPlanner, PlannerNewsItem
    weather = brief.get("weather") if isinstance(brief.get("weather"), dict) else {}
    rain = weather.get("rain_windows") if isinstance(weather.get("rain_windows"), list) else []
    news = tuple(PlannerNewsItem(card_id=str(item.get("card_id") or ""),
                                 title=str(item.get("title") or ""),
                                 summary=str(item.get("summary") or ""), score=0.0)
                 for item in visible_news if isinstance(item, dict))
    snapshot = DayPlanInput(weather=weather.get("one_liner"),
                            rain_windows=tuple("rain" for _ in rain), news=news)
    brief["recommendations"] = [{"title": item.title, "rationale": item.rationale}
                                for item in OfflineDayPlanner().plan(snapshot)]


def _research_content_complete(result: dict) -> bool:
    brief = result.get("brief") if isinstance(result.get("brief"), dict) else {}
    curation = brief.get("curation") if isinstance(brief.get("curation"), dict) else {}
    news = brief.get("news") if isinstance(brief.get("news"), list) else []
    warnings = brief.get("warnings") if isinstance(brief.get("warnings"), list) else []
    extractive_ok = (curation.get("policy") != "source-extractive-v1"
                     or all(item.get("why_source") != "model" or (
                         item.get("why_kind") == "source_excerpt"
                         and compose_brief.verified_source_excerpt(
                             item.get("why"), str(item.get("curation_context") or item.get("summary") or ""))
                         == item.get("why")) for item in news if isinstance(item, dict)))
    return (not result.get("errors") and extractive_ok and curation.get("model_state") == "ready"
            and (not news or (isinstance(curation.get("model"), int)
                              and not isinstance(curation.get("model"), bool)
                              and curation["model"] > 0
                              and all(isinstance(item, dict)
                                      and item.get("why_source") in {"model", "summary"}
                                      and bool(str(item.get("why") or "").strip())
                                      and (item.get("why_source") != "model" or
                                           bool(re.search(r"[.!?][\"']?$", str(item.get("why") or "").strip())))
                                      for item in news)))
            and not any(str(w).startswith("manual_correction:") for w in warnings))


def _research_complete(result: dict) -> bool:
    publication = result.get("publication") if isinstance(result.get("publication"), dict) else {}
    return _research_content_complete(result) and publication.get("status") == "published"


def _enrich_research_context(news: list[dict], *, limit: int = 5) -> None:
    """Read short-summary stories from their public page, then quarantine the excerpt.

    Keep the original feed summary intact for history comparison. Fetch failures,
    title mismatches and flagged content leave the normal quality gate in force.
    """
    if str(APP_ROOT) not in sys.path:
        sys.path.insert(0, str(APP_ROOT))
    from backend.article_reader import _fetch_once, _ReaderParser, MAX_REDIRECTS
    from engine.brief.digest import build_digest
    from engine.brief.engine import HeuristicQuarClient
    from engine.brief.fetchers.base import FetchedItem
    from engine.brief.pipeline import _quarantine_item
    from engine.brief.verification import title_match_score

    attempted = 0
    for item in news:
        summary = str(item.get("summary") or "").strip()
        if compose_brief.sufficient_source_summary(summary) and not summary.endswith(("…", "...")):
            continue
        url = str(item.get("source_ref") or "")
        title = str(item.get("title") or "")
        try:
            parsed_url = urlsplit(url)
            host = (parsed_url.hostname or "").casefold().rstrip(".")
        except ValueError:
            continue
        if (parsed_url.scheme != "https" or not host or not title
                or host == "youtu.be" or host.endswith(".youtu.be")
                or host == "youtube.com" or host.endswith(".youtube.com")):
            continue
        if attempted >= limit:
            break
        attempted += 1
        try:
            current = url
            for _ in range(MAX_REDIRECTS + 1):
                target = urlsplit(current)
                if target.scheme != "https" or (target.hostname or "").casefold().rstrip(".") != host:
                    raise ValueError("cross-origin research redirect")
                page, final_url, _, redirect = _fetch_once(current)
                if redirect is None:
                    break
                current = redirect
            else:
                raise ValueError("too many research redirects")
            parser = _ReaderParser()
            parser.feed(page)
            parsed = parser.result()
            if title_match_score(title, parsed["title"]) < 0.5:
                continue
            body = " ".join(block["text"] for block in parsed["blocks"]
                            if block["type"] == "paragraph")[:6000]
            if (len(body) < 160 or len(body.split()) < 25
                    or re.search(r"\b(?:there was an error while loading|please reload this page)\b", body, re.I)):
                continue
            candidate = FetchedItem(source_type="web", source_ref=final_url,
                                    title=title, text=body, links=[(title, final_url)])
            card = _quarantine_item(candidate, HeuristicQuarClient())
            if card.is_flagged:
                continue
            context = build_digest(title, body)
            if compose_brief.sufficient_source_summary(context):
                item["curation_context"] = context
                item["curation_context_url"] = final_url
        except Exception:  # A failed enrichment must not bypass the curation gate.
            continue


def _publish_artifact(*, no_curate: bool = False, exclude_youtube: bool = False,
                      brief_file: Path | None = None) -> bool:
    """Publish and verify that the current and versioned artifact match this run."""
    import subprocess

    renderer = SCRIPTS_DIR / "render_brief_artifact.py"
    if not ARTIFACT_DIR.exists() or not renderer.exists():
        return False
    try:
        # Budget + slack: the renderer caps curation itself at 1500 s.
        command = [sys.executable, str(renderer), "--publish", str(ARTIFACT_DIR),
             "--briefs-dir", str(APP_ROOT / "data" / "briefs"),
             "--time-budget", "1500"]
        if no_curate:
            command.append("--no-curate")
        if exclude_youtube:
            command.append("--exclude-youtube")
        if brief_file is not None:
            command.extend(["--brief-file", str(brief_file)])
        completed = subprocess.run(
            command,
            capture_output=True, text=True, timeout=1600,
        )
        if completed.returncode != 0:
            return False
        if brief_file is None:
            return True
        report = json.loads(brief_file.read_text(encoding="utf-8"))
        if report.get("slot") != "Personal Crew Radar":
            return True
        run_id = report.get("run_id")
        if not isinstance(run_id, str) or not re.fullmatch(r"[0-9a-f]{32}", run_id):
            return False
        meta = json.loads((ARTIFACT_DIR / "meta.json").read_text(encoding="utf-8"))
        version = meta.get("version")
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            return False
        current = (ARTIFACT_DIR / "current.html").read_bytes()
        saved = (ARTIFACT_DIR / "versions" / f"v{version}.html").read_bytes()
        return current == saved and f"<!-- personal-crew-research-run:{run_id} -->".encode() in current
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return False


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


def _configure_radar_curator(settings):
    """Select the shared local model for Radar and reject non-loopback endpoints."""
    scripts = APP_ROOT / "skills" / "personal-crew" / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    from networking_summarize import _configure_local_summary, _local_endpoint
    _configure_local_summary(settings)
    if not _local_endpoint(str(getattr(settings, "orch_base_url", "") or "")):
        raise ValueError("Radar curation requires a loopback model endpoint")


def _radar_fallback_curator(budget: float):
    """Use only the named loopback Inkling model; never silently substitute."""
    from engine.brief.curate import LocalCurator
    candidate = LocalCurator(base_url="http://127.0.0.1:8199/v1", model="inkling-2-mini-oq4e-mtp",
                             api_key="not-needed", trust_env=False, strict_model=True)
    candidate.set_budget(budget)
    if candidate.available():
        return candidate
    candidate.close()
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slot", nargs="?", default="Briefing",
                    help="morning | afternoon | night (any other name is slugged; the markdown slot then follows the hour)")
    ap.add_argument("--no-curate", action="store_true", help="skip the local model; use the source-sentence picker")
    ap.add_argument("--exclude-youtube", action="store_true", help="skip the YouTube collector for an independent research run")
    ap.add_argument("--unique-run", action="store_true", help="write a distinct report instead of replacing this slot's current daily report")
    ap.add_argument("--run-id", help="32 lowercase hexadecimal digits identifying this run")
    ap.add_argument("--local-curator", action="store_true", help="use the shared local model for Radar curation")
    ap.add_argument("--curate-budget", type=float, default=300.0,
                    help="wall-clock cap in seconds on model curation; the rest uses the picker")
    args = ap.parse_args(argv)
    if args.run_id and (not args.unique_run or not re.fullmatch(r"[0-9a-f]{32}", args.run_id)):
        ap.error("--run-id requires --unique-run and 32 lowercase hexadecimal digits")
    if args.local_curator and args.no_curate:
        ap.error("--local-curator cannot be combined with --no-curate")
    slot = args.slot
    settings = get_settings()
    if args.local_curator:
        try:
            _configure_radar_curator(settings)
        except (ImportError, ValueError):
            print("briefing FAILED: the Radar local curator is unavailable or not loopback", file=sys.stderr)
            return 1
    interests_path = INTERESTS_PATH
    try:
        payload = run_brief_payload(settings, interests_path, youtube_channels_path=YOUTUBE_CHANNELS_PATH,
                                source_overrides_path=SOURCE_OVERRIDES_PATH, include_youtube=not args.exclude_youtube)
    except Exception as exc:
        print(f"briefing FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    out_dir = BRIEFS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()
    run_id = (args.run_id or uuid.uuid4().hex) if args.unique_run else None
    suffix = "-" + run_id if run_id else ""
    out_file = out_dir / f"{now.strftime('%Y-%m-%d')}-{_slug(slot)}{suffix}.json"
    history = load_history(out_dir, now=now)
    if slot == "Personal Crew Radar":
        history = [entry for entry in history if entry[2].get("slot") != "Personal Crew Radar"
                   or _research_complete(entry[2])]
    brief_payload = payload.get("brief", {})
    current_news = brief_payload.get("news", []) if isinstance(brief_payload, dict) else []
    original_news = list(current_news)
    visible_news, changes = compare_with_history(current_news, history)
    if isinstance(brief_payload, dict):
        if slot == "Personal Crew Radar":
            other_news = [item for item in visible_news if not item.get("matched_topics")]
            visible_news = [item for item in visible_news if item.get("matched_topics")]
            brief_payload["other_news"] = other_news
        brief_payload["news"] = visible_news
        brief_payload["change_tracking"] = changes
        brief_payload["freshness"] = {"policy": "only new or changed items", "stale_warnings": [warning for warning in brief_payload.get("warnings", []) if str(warning).startswith("stale_items_dropped:")]}
        # 3 failed runs in a row -> source_unavailable warning (never a silent drop)
        brief_payload.setdefault("warnings", []).extend(
            update_health(SOURCE_HEALTH_PATH, payload.get("source_outcomes") or {}, now=now))
        if slot == "Personal Crew Radar" and args.local_curator:
            _enrich_research_context(visible_news)
        started = time.monotonic()
        curator, model_state = (None, "disabled") if args.no_curate else _curator(settings, args.curate_budget)
        fallback = None
        try:
            extractive = slot == "Personal Crew Radar" and args.local_curator
            counts = compose_brief.curate_news(visible_news, curator, source_extractive=extractive)
            remaining = args.curate_budget - (time.monotonic() - started)
            retry_items = [item for item in visible_news if not item.get("why")]
            if (slot == "Personal Crew Radar" and args.local_curator and retry_items and remaining > 1):
                fallback = _radar_fallback_curator(remaining)
                if fallback is not None:
                    model_state = "ready"
                    retry = compose_brief.curate_news(retry_items, None, fallback_curator=fallback,
                                                       fallback_model="inkling-2-mini-oq4e-mtp")
                    counts["model"] += retry["model"]
                    counts["summary"] += retry["summary"]
                    counts["none"] -= retry["model"] + retry["summary"]
                    if retry["model"]:
                        brief_payload.setdefault("warnings", []).append("local_inkling_fallback:source_excerpt_verify_source")
        finally:
            if curator is not None:
                curator.close()
            if fallback is not None:
                fallback.close()
        brief_payload["curation"] = {"model_state": model_state, **counts}
        if slot == "Personal Crew Radar" and args.local_curator:
            brief_payload["curation"]["policy"] = "source-extractive-v1"
        if slot == "Personal Crew Radar":
            # Preserve unsupported items for review and retry. They must not
            # suppress a future run via history or be passed off as curated.
            pending = [item for item in visible_news if not item.get("why")]
            pending_ids = {id(item) for item in pending}
            visible_news = [item for item in visible_news if id(item) not in pending_ids]
            brief_payload["news"] = visible_news
            brief_payload["pending_source_review"] = pending
            _reconcile_radar_recommendations(brief_payload, original_news, visible_news)

    result = {
        "generated_at": now.isoformat(),
        "slot": slot,
        "run_id": run_id,
        "errors": payload.get("errors", []),
        "news_count": len(visible_news),
        "brief": brief_payload,
    }
    if slot == "Personal Crew Radar":
        result["publication"] = {"status": "pending"}
    compose_brief.write_atomic(out_file, json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"briefing OK: {result['news_count']} new/updated items -> {out_file.relative_to(APP_ROOT)}")
    markdown_written = False
    try:
        md_path, stats = compose_brief.compose_file(out_file, tz=str(getattr(settings, "tz", "") or ""))
        markdown_written = True
        print(f"  markdown: {md_path.relative_to(APP_ROOT)} ({stats['slot']}, {stats['items']} items, "
              f"{stats['errors']} ERROR, {stats['warnings']} WARN)")
    except Exception as exc:  # the JSON is already written; say why the markdown is not
        print(f"  markdown NOT written: {type(exc).__name__}: {exc}", file=sys.stderr)
    if result["errors"]:
        print(f"  partial errors: {result['errors']}", file=sys.stderr)
    if slot != "Personal Crew Radar" or (_research_content_complete(result) and markdown_written):
        published = _publish_artifact(no_curate=args.local_curator, exclude_youtube=args.exclude_youtube,
                                      brief_file=out_file)
        if slot == "Personal Crew Radar":
            result["publication"] = {"status": "published" if published else "failed"}
    else:
        print("  artifact not published: Research run is incomplete", file=sys.stderr)
        result["publication"] = {"status": "not_published"}
    if slot == "Personal Crew Radar":
        compose_brief.write_atomic(out_file, json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
