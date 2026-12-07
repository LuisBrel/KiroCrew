#!/usr/bin/env python3
"""Independent account-read-only host runners for Personal Crew Radar lanes.

The source schedule stays disabled until its manual review gate passes. YouTube
lane runners use Ego Lite through Laya to read bounded visible public pages;
none use APIs/feeds, apply account changes or download captions. Networking searches configured public
sources, enriches proposals locally, and never scrapes LinkedIn.
"""
from __future__ import annotations

import json
import hashlib
import argparse
import datetime as dt
import os
import pathlib
import re
import stat
import subprocess
import sys
import time
import urllib.parse
import uuid
from typing import Any
from zoneinfo import ZoneInfo

DEFAULT_APP_ROOT = pathlib.Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
LANES = {"research", "youtube_uploads", "channel_discovery", "networking"}
TIMEOUTS = {"research": 1800, "youtube_uploads": 900, "channel_discovery": 600}
UPLOAD_SCAN_CHANNEL_BATCH = 4
UPLOAD_SCAN_VISIBLE_LIMIT = 25
UPLOAD_SCAN_ITEM_MAX = 100
UPLOAD_SCAN_TABS = ("videos", "shorts", "streams")
EGO_STOP_CODES = {"ego_handoff_required", "ego_handoff_uncertain", "ego_handoff_pending",
                  "ego_handoff_state_unavailable", "ego_timeout"}
EGO_PREFLIGHT_FAILURES = {"ego_router_conflict", "ego_not_connected", "ego_preflight_unavailable"}
UPLOAD_DATE_READ_LIMIT = 1


def _visible_upload_age(metadata: Any, checked_at: Any, now: dt.datetime) -> str:
    """Classify a coarse visible age against the last check, without guessing dates."""
    if not isinstance(metadata, str) or not isinstance(checked_at, str) or now.tzinfo is None:
        return "uncertain"
    try:
        previous = dt.datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
        if previous.tzinfo is None:
            return "uncertain"
        elapsed = (now - previous.astimezone(dt.timezone.utc)).total_seconds()
    except (ValueError, OverflowError):
        return "uncertain"
    if elapsed <= 0:
        return "uncertain"
    matches = re.findall(r"(?<![\w.,+\-])(\d{1,4})\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|weeks?|wks?|months?|mos?|years?|yrs?)\s+ago\b",
                         metadata, flags=re.IGNORECASE)
    if len(matches) != 1:
        return "uncertain"
    number, unit = int(matches[0][0]), matches[0][1].casefold()
    if unit.startswith(('sec',)):
        low, high = 1, 1
    elif unit.startswith(('min',)):
        low, high = 60, 60
    elif unit.startswith(('hour', 'hr')):
        low, high = 3600, 3600
    elif unit.startswith('day'):
        low, high = 86400, 86400
    elif unit.startswith(('week', 'wk')):
        low, high = 7 * 86400, 7 * 86400
    elif unit.startswith(('month', 'mo')):
        low, high = 28 * 86400, 31 * 86400
    else:
        low, high = 365 * 86400, 366 * 86400
    # Relative labels are rounded and the page and host clocks can differ.
    youngest = max(0.0, number - 0.5) * low
    oldest = (number + 1.5) * high
    margin = 300
    if elapsed > oldest + margin:
        return "new"
    if elapsed + margin < youngest:
        return "old"
    return "uncertain"


def _visible_upload_date(date_text: Any, checked_at: Any, now: dt.datetime) -> str:
    """Only call a date new if its entire possible UTC day follows the check."""
    if not isinstance(date_text, str) or not isinstance(checked_at, str) or now.tzinfo is None:
        return "uncertain"
    months = {name: index for index, name in enumerate(
        ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), 1)}
    # Expanded watch metadata may prepend a visible view count to the date.
    match = re.fullmatch(r"(?:[0-9][0-9,.]*[kKmM]?\s+views\s+)?(\d{1,2})\s+([A-Za-z]{3})\s+(\d{4})(?:\s+#[A-Za-z0-9_]+)*", date_text.strip())
    if not match:
        return "uncertain"
    try:
        previous = dt.datetime.fromisoformat(checked_at.replace('Z', '+00:00'))
        if previous.tzinfo is None:
            return "uncertain"
        day = dt.datetime(int(match[3]), months[match[2].casefold()], int(match[1]), tzinfo=dt.timezone.utc)
    except (ValueError, KeyError, OverflowError):
        return "uncertain"
    now = now.astimezone(dt.timezone.utc)
    previous = previous.astimezone(dt.timezone.utc)
    if previous >= now:
        return "uncertain"
    # A displayed local day may use any UTC offset from -12 through +14.
    earliest = day - dt.timedelta(hours=14)
    latest = day + dt.timedelta(days=1, hours=12)
    # A date still in progress could describe an upcoming premiere or stream.
    if latest > now + dt.timedelta(minutes=5):
        return "uncertain"
    if earliest > previous + dt.timedelta(minutes=5):
        return "new"
    if latest < previous - dt.timedelta(minutes=5):
        return "old"
    return "uncertain"


def _app_root() -> pathlib.Path:
    configured = os.environ.get("PERSONAL_CREW_APP_ROOT", "").strip()
    if configured:
        return pathlib.Path(configured).expanduser().resolve()
    return DEFAULT_APP_ROOT


def _load_backend(root: pathlib.Path):
    root_text = str(root)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)
    from backend.radar import Radar  # type: ignore[import-not-found]
    from backend import youtube_ego  # type: ignore[import-not-found]
    return Radar, youtube_ego


def _safe_data_dir(root: pathlib.Path) -> pathlib.Path:
    """Create the Radar run folder only after checking each component for symlinks."""
    current = root
    for part in ("data", "personal-crew-radar"):
        current = current / part
        if current.is_symlink():
            raise RuntimeError("Radar data path contains a symlink")
        current.mkdir(mode=0o700, exist_ok=True)
    try:
        current.chmod(0o700)
    except OSError:
        pass
    return current


def _tracked_targets(radar) -> list[str]:
    resolver = getattr(radar, "tracked_channel_targets", None)
    if callable(resolver):
        return resolver()
    doc = radar._read()
    tracked = doc.get("youtube", {}).get("tracked", {})
    muted = {(m.get("kind"), m.get("key")) for m in doc.get("youtube", {}).get("mutes", [])
             if isinstance(m, dict) and m.get("active") is True}
    return sorted(key for key, row in tracked.items()
                  if isinstance(row, dict) and row.get("tracked") and ("channel", key) not in muted)


def _run(argv: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)


def _read_regular_capped(path: pathlib.Path, maximum: int) -> bytes:
    """Read a bounded regular file without following a leaf symlink or blocking on a FIFO."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise ValueError("expected a bounded regular file")
        raw = stream.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError("file exceeds its size limit")
    return raw


def _fresh_research_report(root: pathlib.Path, started_at: dt.datetime,
                           finished_at: dt.datetime, run_id: str | None = None) -> dict | None:
    """Find the unique Radar brief written during this run, if any."""
    data_dir = root / "data"
    if data_dir.is_symlink() or not data_dir.is_dir():
        return None
    directory = root / "data" / "briefs"
    if directory.is_symlink() or not directory.is_dir():
        return None
    lower, upper = started_at.timestamp() - 2, finished_at.timestamp() + 2
    paths = []
    try:
        for path in directory.glob(f"*-personal-crew-radar-{run_id}.json" if run_id else "*.json"):
            try:
                info = path.lstat()
            except OSError:
                continue
            if stat.S_ISREG(info.st_mode):
                paths.append((info.st_mtime, path))
    except OSError:
        return None
    for _mtime, path in sorted(paths, key=lambda row: row[0], reverse=True)[:100]:
        try:
            payload = json.loads(_read_regular_capped(path, 4_000_000).decode("utf-8"))
            if not isinstance(payload, dict) or payload.get("slot") != "Personal Crew Radar":
                continue
            if run_id and payload.get("run_id") != run_id:
                continue
            generated = dt.datetime.fromisoformat(str(payload.get("generated_at") or "").replace("Z", "+00:00"))
            if generated.tzinfo is None or generated.utcoffset() is None:
                continue
            generated = generated.astimezone(dt.timezone.utc)
            timestamp = generated.timestamp()
            if lower <= timestamp <= upper:
                brief = payload.get("brief") if isinstance(payload.get("brief"), dict) else {}
                news = brief.get("news") if isinstance(brief.get("news"), list) else []
                pending = brief.get("pending_source_review") if isinstance(brief.get("pending_source_review"), list) else []
                errors = payload.get("errors") if isinstance(payload.get("errors"), list) else []
                curation = brief.get("curation") if isinstance(brief.get("curation"), dict) else {}
                publication = payload.get("publication") if isinstance(payload.get("publication"), dict) else {}
                return {"file": path.relative_to(root).as_posix(),
                        "generated_at": generated.isoformat(), "news_count": len(news), "pending_source_review_count": len(pending),
                        "source_errors": [_clip(error, 180) for error in errors[:20]],
                        "publication_state": str(publication.get("status") or "unknown")[:60],
                        "curation_state": str(curation.get("model_state") or "unknown")[:60],
                        "model_curated_count": curation.get("model") if isinstance(curation.get("model"), int) and not isinstance(curation.get("model"), bool) else 0}
        except (OSError, UnicodeDecodeError, ValueError, TypeError, OverflowError):
            continue
    return None


def _run_research(root: pathlib.Path) -> dict:
    launcher = root / "scripts" / "personal_python.sh"
    script = root / "skills" / "briefing" / "scripts" / "run_brief.py"
    if not launcher.is_file() or not os.access(launcher, os.X_OK) or not script.is_file():
        return {"ok": False, "error": "public_research_runner_unavailable"}
    started_at = dt.datetime.now(dt.timezone.utc)
    run_id = uuid.uuid4().hex
    try:
        result = _run([str(launcher), str(script), "Personal Crew Radar", "--curate-budget", "300", "--exclude-youtube", "--unique-run", "--local-curator", "--run-id", run_id],
                      TIMEOUTS["research"])
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "public_research_timeout"}
    except OSError:
        return {"ok": False, "error": "public_research_start_failed"}
    if result.returncode:
        return {"ok": False, "error": "public_research_failed", "detail": _clip(result.stderr or result.stdout)}
    report = _fresh_research_report(root, started_at, dt.datetime.now(dt.timezone.utc), run_id)
    if report is None:
        return {"ok": False, "error": "research_report_missing",
                "detail": "The Briefing runner exited successfully without writing a fresh Personal Crew Radar report."}
    if (report["source_errors"] or report["curation_state"] != "ready"
            or report["publication_state"] != "published"
            or (report["news_count"] and not report["model_curated_count"])):
        return {"ok": False, "partial": True, "error": "research_incomplete", **report,
                "note": "A fresh report was saved, but collection, local curation, or verified artifact publication failed. Review it and rerun before approving the lane."}
    pending_note = f" {report['pending_source_review_count']} item(s) need source review and will be retried." if report.get('pending_source_review_count') else ""
    return {"ok": True, **report,
            "note": "Public-source Briefing collector completed and wrote a fresh Radar report; history was preserved." + pending_note}


def _run_youtube_uploads(root: pathlib.Path, radar) -> dict:
    from backend.core import lock_for
    from backend import youtube_ego

    state = _safe_data_dir(root) / "youtube-upload-state.json"
    with lock_for(state):
        return _run_youtube_uploads_locked(root, radar, state, youtube_ego, rotate_tabs=True)


def _run_youtube_uploads_locked(root: pathlib.Path, radar, state: pathlib.Path, youtube_ego=None, *, rotate_tabs=False) -> dict:
    """Scan a bounded tracked-channel batch using visible Ego Lite pages via Laya."""
    targets = _tracked_targets(radar)
    if not targets:
        return {"ok": False, "paused": True, "error": "no_tracked_channels",
                "note": "Track at least one channel before approving scheduled Ego Lite upload checks."}
    if youtube_ego is None:
        try:
            from backend import youtube_ego as module
            youtube_ego = module
        except Exception:
            return {"ok": False, "error": "ego_youtube_unavailable"}
    if state.is_symlink():
        return {"ok": False, "error": "youtube_state_is_symlink"}
    existing_state = {"version": 1, "seen": {}, "channels": {}}
    if state.exists():
        try:
            existing_state = json.loads(_read_regular_capped(state, 5_000_000).decode("utf-8"))
            if (not isinstance(existing_state, dict) or not isinstance(existing_state.get("seen", {}), dict)
                    or not isinstance(existing_state.get("channels", {}), dict)
                    or not isinstance(existing_state.get("channel_checked_at", {}), dict)
                    or not isinstance(existing_state.get("tab_channels", {}), dict)
                    or not isinstance(existing_state.get("tab_cursors", {}), dict)
                    or not isinstance(existing_state.get("tab_checked_at", {}), dict)
                    or not isinstance(existing_state.get("tab_observed", {}), dict)):
                raise ValueError("saved state is not an object")
        except (OSError, UnicodeDecodeError, ValueError, TypeError, AttributeError):
            return {"ok": False, "error": "youtube_state_invalid"}
    tab_index = existing_state.get("upload_tab_index", 0) if rotate_tabs else 0
    if not isinstance(tab_index, int) or isinstance(tab_index, bool) or not 0 <= tab_index < len(UPLOAD_SCAN_TABS):
        return {"ok": False, "error": "youtube_state_invalid"}
    tab = UPLOAD_SCAN_TABS[tab_index]
    tab_cursors = dict(existing_state.get("tab_cursors") or {})
    tab_channels = dict(existing_state.get("tab_channels") or {})
    tab_checked_at = dict(existing_state.get("tab_checked_at") or {})
    tab_observed = dict(existing_state.get("tab_observed") or {})
    if (any(not isinstance(value, dict) for value in tab_channels.values())
            or any(not isinstance(value, dict) for value in tab_checked_at.values())
            or any(not isinstance(value, dict) for value in tab_observed.values())):
        return {"ok": False, "error": "youtube_state_invalid"}
    raw_cursor = tab_cursors.get(tab, existing_state.get("personal_crew_channel_cursor", 0) if tab == "videos" else 0)
    if not isinstance(raw_cursor, int) or isinstance(raw_cursor, bool) or raw_cursor < 0:
        return {"ok": False, "error": "youtube_state_invalid"}
    cursor = raw_cursor % len(targets)
    count = min(len(targets), UPLOAD_SCAN_CHANNEL_BATCH)
    scan_targets = [targets[(cursor + offset) % len(targets)] for offset in range(count)]
    next_cursor = (cursor + count) % len(targets)
    first_run = not existing_state.get("seen")
    seen = dict(existing_state.get("seen") or {})
    channels = dict(existing_state.get("channels") or {})
    checked_at = dict(existing_state.get("channel_checked_at") or {})
    if any(not isinstance(value, list) or len(value) > UPLOAD_SCAN_VISIBLE_LIMIT
           or any(not isinstance(video_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) for video_id in value)
           for rows in tab_observed.values() for value in rows.values()):
        return {"ok": False, "error": "youtube_state_invalid"}
    alias_reader = getattr(radar, "_channel_alias_map", None)
    aliases = alias_reader() if callable(alias_reader) else {}
    candidate_reader = getattr(radar, "upload_candidates", None)
    open_candidates = candidate_reader() if callable(candidate_reader) else {}
    if not isinstance(open_candidates, dict):
        return {"ok": False, "error": "upload_candidate_state_invalid"}
    fresh, seed, candidates, errors, scanned, observed_ids, coverage_warnings = [], [], [], [], [], [], []
    date_checks = []
    stop_code = None
    for offset, target in enumerate(scan_targets):
        effective_tab = tab
        try:
            args = {"target": target, "limit": UPLOAD_SCAN_VISIBLE_LIMIT}
            if tab != "videos":
                args["tab"] = tab
            try:
                result = youtube_ego.run("channel_videos", args, root=root)
            except Exception as exc:
                if tab == "videos" or getattr(exc, "code", None) != "ego_channel_tab_unavailable":
                    raise
                coverage_warnings.append({"channel": target, "code": "channel_tab_unavailable",
                    "message": f"The {tab} tab was not visibly selected; Videos was checked instead. {tab} coverage is unknown."})
                result = youtube_ego.run("channel_videos", {"target": target, "limit": UPLOAD_SCAN_VISIBLE_LIMIT}, root=root)
                effective_tab = "videos"
        except Exception as exc:
            code = getattr(exc, "code", type(exc).__name__)
            errors.append({"channel": target, "code": code,
                           "message": _clip(getattr(exc, "message", str(exc)), 160)})
            if code in EGO_STOP_CODES | EGO_PREFLIGHT_FAILURES:
                stop_code = code
                next_cursor = (cursor + offset) % len(targets)
                break
            continue
        if not isinstance(result, dict) or result.get("verified") is not True:
            errors.append({"channel": target, "code": "ego_read_unverified", "message": "Ego Lite did not verify this channel page."})
            continue
        rows = result.get("results", [])
        if not isinstance(rows, list):
            errors.append({"channel": target, "code": "ego_rows_invalid", "message": "Visible video rows were not a list."})
            continue
        valid_rows = []
        for row in rows:
            if not isinstance(row, dict) or row.get("type") != "video" or not isinstance(row.get("url"), str):
                continue
            parsed = urllib.parse.urlsplit(row["url"])
            ids = urllib.parse.parse_qs(parsed.query).get("v", [])
            if (parsed.scheme == "https" and parsed.hostname in {"youtube.com", "www.youtube.com"}
                    and parsed.path == "/watch" and len(ids) == 1
                    and re.fullmatch(r"[A-Za-z0-9_-]{11}", ids[0])):
                valid_rows.append((row, ids[0]))
        if not valid_rows:
            errors.append({"channel": target, "code": "ego_no_visible_video_rows",
                           "message": "The current page showed no extractable video cards; this channel remains unscanned for retry."})
            continue
        scanned.append(target)
        known_for_tab = channels if effective_tab == "videos" else dict(tab_channels.get(effective_tab) or {})
        times_for_tab = checked_at if effective_tab == "videos" else dict(tab_checked_at.get(effective_tab) or {})
        observed_for_tab = dict(tab_observed.get(effective_tab) or {})
        was_known = target in known_for_tab or any(aliases.get(key, key) == target for key in known_for_tab)
        prior_ids = observed_for_tab.get(target)
        if prior_ids is None:
            prior_ids = next((value for key, value in observed_for_tab.items() if aliases.get(key, key) == target), None)
        previous_check = times_for_tab.get(target)
        if previous_check is None:
            previous_check = next((value for key, value in times_for_tab.items() if aliases.get(key, key) == target), None)
        scan_now = dt.datetime.now(dt.timezone.utc)
        anchor = next((index for index, (_row, video_id) in enumerate(valid_rows[:UPLOAD_SCAN_VISIBLE_LIMIT])
                       if prior_ids and video_id in prior_ids), None)
        if was_known and prior_ids is None:
            coverage_warnings.append({"channel": target, "code": "overlap_unknown",
                "message": "The previous visible set was not saved for this channel and tab; overlap cannot be verified."})
        elif was_known and not any(video_id in prior_ids for _row, video_id in valid_rows[:UPLOAD_SCAN_VISIBLE_LIMIT]):
            coverage_warnings.append({"channel": target, "code": "no_visible_overlap",
                "message": "No video from the previous check of this channel and tab was visible; uploads between checks may have been missed."})
        for position, (row, video_id) in enumerate(valid_rows[:UPLOAD_SCAN_VISIBLE_LIMIT]):
            if video_id not in observed_ids:
                observed_ids.append(video_id)
            item = {"channel_id": target, "video_id": video_id,
                    "title": str(row.get("title") or video_id)[:240],
                    "url": "https://www.youtube.com/watch?v=" + video_id,
                    "published_at": None, "observed_age": str(row.get("metadata") or "")[:300], "highlights": []}
            if video_id not in seen:
                age = _visible_upload_age(item["observed_age"], previous_check, scan_now)
                if not was_known or first_run or age == "old":
                    seed.append(item)
                elif age == "new" and anchor is not None and position < anchor:
                    fresh.append(item)
                else:
                    item.update(reference_checked_at=previous_check if isinstance(previous_check, str) else "",
                                before_anchor=anchor is not None and position < anchor, comparison_tab=effective_tab)
                    candidates.append(item)
                    if item['before_anchor']:
                        date_checks.append((item, item['reference_checked_at'], target, False))
                seen[video_id] = ""
            else:
                candidate = open_candidates.get(video_id)
                if (isinstance(candidate, dict) and candidate.get("before_anchor") is True
                        and candidate.get("comparison_tab") == effective_tab
                        and aliases.get(candidate.get("channel_id"), candidate.get("channel_id")) == target
                        and _visible_upload_age(item["observed_age"], candidate.get("reference_checked_at"), scan_now) == "new"):
                    item["promote_candidate"] = True
                    fresh.append(item)
                elif (isinstance(candidate, dict) and candidate.get("before_anchor") is True
                      and candidate.get("comparison_tab") == effective_tab
                      and aliases.get(candidate.get("channel_id"), candidate.get("channel_id")) == target):
                    date_checks.append((item, candidate.get("reference_checked_at"), target, True))
        known_for_tab[target] = target
        times_for_tab[target] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        observed_for_tab[target] = list(dict.fromkeys(video_id for _row, video_id in valid_rows[:UPLOAD_SCAN_VISIBLE_LIMIT]))
        if effective_tab != "videos":
            tab_channels[effective_tab] = known_for_tab
            tab_checked_at[effective_tab] = times_for_tab
        tab_observed[effective_tab] = observed_for_tab
    if not scanned:
        if next_cursor != cursor or (rotate_tabs and not stop_code):
            tab_cursors[tab] = next_cursor
            existing_state["tab_cursors"] = tab_cursors
            if tab == "videos":
                existing_state["personal_crew_channel_cursor"] = next_cursor
            if rotate_tabs and not stop_code:
                existing_state["upload_tab_index"] = (tab_index + 1) % len(UPLOAD_SCAN_TABS)
            try:
                _write_private_json(state, existing_state)
            except Exception:
                return {"ok": False, "error": "youtube_state_unavailable", "errors": errors,
                        "note": "No channel page passed read-back, and the scan rotation could not be saved."}
        if stop_code:
            return {"ok": False, "paused": stop_code in EGO_STOP_CODES, "error": stop_code, "tab": tab, "errors": errors,
                    "note": "The YouTube batch stopped at an Ego Lite safety or availability check; see the error before retrying."}
        return {"ok": False, "error": "ego_youtube_reads_failed", "tab": tab, "errors": errors,
                "note": "No tracked channel page passed read-back; failed channels remain unscanned and will be retried on rotation."}
    # Resolve at most one anchored candidate per scan. A read or identity failure
    # never turns a candidate into an alert; rotate so later candidates get a turn.
    if date_checks and not stop_code:
        cursor_value = existing_state.get('upload_date_cursor', 0)
        if not isinstance(cursor_value, int) or isinstance(cursor_value, bool) or cursor_value < 0:
            return {"ok": False, "error": "youtube_state_invalid"}
        retry_ids = existing_state.get('upload_date_retry_ids', [])
        if (not isinstance(retry_ids, list) or len(retry_ids) > UPLOAD_SCAN_ITEM_MAX
                or any(not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', ident) for ident in retry_ids)
                or len(set(retry_ids)) != len(retry_ids)):
            return {"ok": False, "error": "youtube_state_invalid"}
        active_candidates = set(open_candidates) | {item['video_id'] for item in candidates}
        retry_ids = [ident for ident in retry_ids if ident in active_candidates]
        positions = {item['video_id']: index for index, (item, _reference, _target, _existing) in enumerate(date_checks)}
        start = next((positions[ident] for ident in retry_ids if ident in positions), cursor_value % len(date_checks))
        ordered = date_checks[start:] + date_checks[:start]
        stopped_id = ''
        for item, reference, target, existing in ordered[:UPLOAD_DATE_READ_LIMIT]:
            try:
                date_result = youtube_ego.run('video_date', {'video_id': item['video_id']}, root=root)
                owner_url = date_result.get('owner_url', '') if isinstance(date_result, dict) else ''
                owner_match = re.fullmatch(r'https://www\.youtube\.com/(?:channel/(UC[A-Za-z0-9_-]{22})|(@[A-Za-z0-9._-]{3,30}))', owner_url) if isinstance(owner_url, str) else None
                owner = (owner_match.group(1) or owner_match.group(2).casefold()) if owner_match else ''
                identity_ok = owner and aliases.get(owner, owner) == aliases.get(target, target)
                now = dt.datetime.now(dt.timezone.utc)
                date_kind = _visible_upload_date(date_result.get('date_text'), reference, now) if isinstance(date_result, dict) else 'uncertain'
                age_kind = _visible_upload_age(date_result.get('age_text'), reference, now) if isinstance(date_result, dict) else 'uncertain'
                # Contradictory visible timing evidence is not a basis to alert.
                timing_new = 'new' in {date_kind, age_kind} and 'old' not in {date_kind, age_kind}
                if (isinstance(date_result, dict) and date_result.get('verified') is True
                        and date_result.get('video_id') == item['video_id'] and identity_ok
                        and timing_new):
                    # Preserve a date only when the calendar form was parsed;
                    # a relative-age-only decision must not invent one.
                    cleaned_date = re.sub(r'^[0-9][0-9,.]*[kKmM]?\s+views\s+', '', date_result['date_text'].strip())
                    item['published_at'] = re.sub(r'(?:\s+#[A-Za-z0-9_]+)+$', '', cleaned_date) if date_kind == 'new' else None
                    if date_result.get('age_text'):
                        item['observed_age'] = date_result['age_text']
                    if existing:
                        item['promote_candidate'] = True
                    else:
                        candidates.remove(item)
                    fresh.append(item)
            except Exception as exc:
                code = getattr(exc, 'code', type(exc).__name__)
                if code in EGO_STOP_CODES | EGO_PREFLIGHT_FAILURES:
                    stop_code = code
                    stopped_id = item['video_id']
                    errors.append({'channel': target, 'code': code,
                                   'message': 'The exact-video date read stopped at a browser safety or availability check.'})
                    break
            # A completed read, including an inconclusive one, gets a fair turn.
            if item['video_id'] in retry_ids:
                retry_ids.remove(item['video_id'])
        if stopped_id and stopped_id not in retry_ids and len(retry_ids) < UPLOAD_SCAN_ITEM_MAX:
            retry_ids.append(stopped_id)
        existing_state['upload_date_retry_ids'] = retry_ids
        # A stop did not complete the read. Keep its position as a fallback;
        # its ID takes priority if it is visible again after reordering.
        existing_state['upload_date_cursor'] = start if stop_code else (start + min(UPLOAD_DATE_READ_LIMIT, len(ordered))) % len(date_checks)
    try:
        seeded = radar.record_upload_alerts(seed, initial_status="reviewed") if seed else {"added": 0, "added_ids": []}
        added = radar.record_upload_alerts(fresh, initial_status="new") if fresh else {"added": 0, "added_ids": []}
        uncertain = radar.record_upload_alerts(candidates, initial_status="candidate") if candidates else {"added": 0, "added_ids": []}
    except Exception as exc:
        return {"ok": False, "paused": True, "error": getattr(exc, "code", "upload_alert_write_failed"),
                "errors": errors, "note": "Visible pages were read, but upload records could not all be saved. The scan cursor was not advanced; a retry will deduplicate saved records."}
    tab_cursors[tab] = next_cursor
    existing_state.update(version=1, seen=seen, channels=channels, channel_checked_at=checked_at,
                          tab_channels=tab_channels, tab_checked_at=tab_checked_at, tab_cursors=tab_cursors,
                          tab_observed=tab_observed)
    if tab == "videos":
        existing_state["personal_crew_channel_cursor"] = next_cursor
    if rotate_tabs and not stop_code:
        existing_state["upload_tab_index"] = (tab_index + 1) % len(UPLOAD_SCAN_TABS)
    try:
        _write_private_json(state, existing_state)
    except Exception:
        return {"ok": False, "error": "youtube_state_unavailable", "errors": errors,
                "note": "Radar alerts were saved, but the private scan cursor could not be written."}
    pending = radar.pending_upload_alerts()
    note = f"Checked {len(scanned)} of {len(scan_targets)} tracked channels through Ego Lite/Laya for the {tab} rotation; see coverage warnings for fallback tabs. Results are partial and captions were not downloaded."
    if coverage_warnings:
        note += f" Coverage could not be confirmed for {len(coverage_warnings)} channel(s); uploads may have been missed."
    if candidates:
        note += f" {len(candidates)} unseen item(s) have uncertain freshness and need review; no notification was queued for them."
    if stop_code:
        note += " The batch stopped at an Ego Lite safety or availability check; see the error before retrying."
    return {"ok": not errors, **({"paused": stop_code in EGO_STOP_CODES, "error": stop_code} if stop_code else {}),
            "partial": True, "tab": tab, "count": len(seed) + len(fresh) + len(candidates),
            "first_run": first_run, "alerts_added": seeded.get("added", 0) + added.get("added", 0) + uncertain.get("added", 0),
            "new_alerts": len(pending), "new_items": pending, "scanned_channels": len(scanned),
            "scanned_targets": scanned, "observed_video_ids": observed_ids, "items": [{**item, "scan_status": "seeded"} for item in seed]
                         + [{**item, "scan_status": "new"} for item in fresh]
                         + [{**item, "scan_status": "candidate"} for item in candidates],
            "total_tracked_channels": len(targets), "errors": errors, "coverage_warnings": coverage_warnings,
            "note": note}

def _run_channel_discovery(radar, youtube_ego) -> dict:
    filters = radar._read().get("youtube", {}).get("filters", [])
    saved = [row for row in filters if isinstance(row, dict)
             and isinstance(row.get("filters"), dict)
             and row["filters"].get("type") == "channel"
             and str(row["filters"].get("query", "")).strip()]
    if not saved:
        return {"ok": False, "paused": True, "error": "no_channel_filters",
                "note": "Save at least one channel search filter before approving scheduled discovery."}
    total = 0
    calls = 0
    errors = []
    stop_code = None
    for row in saved[:20]:
        spec = row["filters"]
        args = {"query": spec["query"], "type": "channel", "max": 25}
        try:
            result = youtube_ego.run("search", args, apply=False, root=radar.root)
        except Exception as exc:
            code = getattr(exc, "code", type(exc).__name__)
            errors.append({"filter": row.get("name", ""), "code": code,
                           "message": _clip(getattr(exc, "message", str(exc)), 180)})
            if code in EGO_STOP_CODES | EGO_PREFLIGHT_FAILURES:
                stop_code = code
                break
            continue
        if not isinstance(result, dict) or result.get("verified") is not True or not isinstance(result.get("results"), list):
            errors.append({"filter": row.get("name", ""), "code": "ego_read_unverified",
                           "message": "Ego Lite did not verify the visible search results."})
            continue
        if result.get("incomplete"):
            # Store returned public results, but make the partial pagination clear.
            for item in result.get("results", []):
                if isinstance(item, dict):
                    item["incomplete"] = True
        saved_result = radar.record_channel_discoveries(result.get("results", []), row.get("name", ""),
                                                         spec.get("topic", ""))
        total += saved_result.get("new", 0)
        calls += 1
    if stop_code:
        return {"ok": False, "paused": stop_code in EGO_STOP_CODES, "error": stop_code, "count": total, "filters": calls,
                "errors": errors, "note": "Channel discovery stopped at an Ego Lite safety or availability check; successful results were kept."}
    if errors and not calls:
        return {"ok": False, "error": "channel_filters_failed", "filters": 0, "errors": errors,
                "note": f"All {len(errors)} saved channel filters failed; see the per-filter errors."}
    return {"ok": not errors, "count": total, "filters": calls, "errors": errors,
            "note": f"Ran {calls} of {len(saved[:20])} saved public channel filters; {total} new channels."
                    + (f" {len(errors)} filter(s) failed; successful results were kept." if errors else "")}


def _candidate_id(item: dict, radar=None) -> str:
    candidate_id = getattr(radar, "candidate_id", None)
    if callable(candidate_id):
        return candidate_id(item.get("name"), item.get("source_url"))
    name = re.sub(r"[\x00-\x1f\x7f]", "", str(item.get("name") or "")).strip()
    source = urllib.parse.urlsplit(str(item.get("source_url") or "").strip())
    clean = urllib.parse.urlunsplit((source.scheme, source.netloc, source.path.rstrip("/"), source.query, ""))
    return hashlib.sha256((name.casefold() + "\n" + clean.casefold()).encode()).hexdigest()[:24]


def _write_private_json(path: pathlib.Path, value) -> None:
    temp = path.with_name(path.name + f".{os.getpid()}.{time.time_ns()}.tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        stream = os.fdopen(fd, "w", encoding="utf-8")
        fd = -1
        with stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
        dir_fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        if fd >= 0:
            os.close(fd)
        if temp.exists():
            temp.unlink()


def _consume_networking_inbox(inbox: pathlib.Path, candidates: list, radar, capacity: dict) -> dict:
    if not isinstance(candidates, list) or len(candidates) > 200:
        return {"ok": False, "error": "networking_inbox_invalid"}
    if not candidates:
        return {"ok": False, "paused": True, "error": "networking_inbox_empty",
                "note": "The empty networking queue was preserved; configure public sources before approving this lane."}
    if capacity["remaining"] <= 0:
        return {"ok": True, "count": 0, "queued": len(candidates), "limit_reached": True,
                "note": "The six-person weekly recommendation limit has been reached; the remaining queue is preserved."}
    try:
        validated = radar.validate_people_candidates(candidates, maximum=200)
    except Exception as exc:
        return {"ok": False, "error": "networking_inbox_invalid",
                "detail": {"code": getattr(exc, "code", type(exc).__name__),
                           "message": _clip(getattr(exc, "message", str(exc)), 180)},
                "note": "The entire candidate queue was validated before import; nothing was consumed."}
    consumed, added = set(), []
    room = capacity["remaining"]
    # A batch containing only known people should not delay later candidates
    # until the next scheduled week. Validate the whole inbox first, then
    # consume bounded batches until the weekly allowance is filled.
    for offset in range(0, len(candidates), 6):
        if room <= 0:
            break
        imported = radar.import_people(candidates[offset:offset + 6])
        newly_added = imported.get("added", [])
        consumed.update(newly_added)
        consumed.update(imported.get("duplicates", []))
        added.extend(newly_added)
        room -= len(newly_added)
        if imported.get("limit_reached"):
            break
    remaining = [item for item, clean in zip(candidates, validated) if clean["id"] not in consumed]
    if remaining:
        _write_private_json(inbox, remaining)
    else:
        processed = inbox.with_name(f"networking-inbox.processed.{time.time_ns()}.json")
        os.replace(inbox, processed)
        try:
            processed.chmod(0o600)
        except OSError:
            pass
    return {"ok": True, "count": len(added), "queued": len(remaining),
            "note": f"Imported {len(added)} sourced proposals; {len(remaining)} stay queued. Invitations remain manual."}


def _run_networking(root: pathlib.Path, radar) -> dict:
    """Import only a locally curated/source-linked queue; never scrape LinkedIn."""
    data_dir = _safe_data_dir(root)
    inbox = data_dir / "networking-inbox.json"
    from backend.core import lock_for
    with lock_for(inbox):
        return _run_networking_locked(root, radar, data_dir, inbox)


def _run_networking_locked(root: pathlib.Path, radar, data_dir: pathlib.Path,
                           inbox: pathlib.Path) -> dict:
    if inbox.is_symlink():
        return {"ok": False, "error": "networking_inbox_is_symlink"}
    capacity = radar.networking_context()
    if inbox.exists():
        try:
            candidates = json.loads(_read_regular_capped(inbox, 100_000).decode("utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return {"ok": False, "error": "networking_inbox_invalid"}
        return _consume_networking_inbox(inbox, candidates, radar, capacity)

    config_path = data_dir / "networking-goals.json"
    if config_path.is_symlink() or not config_path.is_file():
        return {"ok": False, "paused": True,
                "error": "public_candidate_source_not_configured",
                "note": "No public source configuration exists; LinkedIn is not scraped."}
    try:
        sys.path.insert(0, str(root / "skills" / "personal-crew" / "scripts"))
        import networking_discover
        config = networking_discover.load_config(config_path)
        if not any(row.get("enabled") is True for row in config.get("sources", []) if isinstance(row, dict)):
            return {"ok": False, "paused": True, "error": "public_candidate_source_not_configured"}
        if capacity["remaining"] <= 0:
            return {"ok": True, "count": 0, "limit_reached": True,
                    "note": "The six-person weekly recommendation limit has been reached."}
        known_keys = capacity.get("existing_keys", set())
        identity_keys = getattr(radar, "_person_dedup_keys", None)
        exclude = (lambda item: bool(identity_keys(item) & known_keys)) if callable(identity_keys) else None
        proposal = networking_discover.collect(config, existing_ids=capacity["existing_ids"],
            limit=capacity["remaining"],
            enricher=lambda items: _enrich_networking_candidates(root, items), exclude_candidate=exclude)
        imported = radar.import_people(proposal["candidates"])
        failed = proposal["failed_sources"]
        bounded = sum(run.get("status") == "bounded" for run in proposal["runs"] if isinstance(run, dict))
        enrichment = proposal.get("enrichment", {})
        incomplete_enrichment = bool(proposal["candidates"]) and enrichment.get("status") != "complete"
        ok = not failed
        return {"ok": ok, "count": len(imported.get("added", [])), "source_runs": proposal["runs"],
                "enrichment": enrichment, "partial": bool(failed or incomplete_enrichment),
                "note": f"Collected {len(imported.get('added', []))} source-linked public candidates; invitations remain manual."
                        + (f" {bounded} source(s) reached the planned lookup limit." if bounded else "")
                        + (" Local model enrichment was incomplete; review source evidence and diagnostics." if incomplete_enrichment else "")
                        + (f" {failed} source(s) failed or were incomplete; successful candidates were kept." if failed else "")}
    except Exception as exc:
        return {"ok": False, "error": "public_candidate_discovery_failed",
                "detail": {"code": getattr(exc, "code", type(exc).__name__),
                           "message": _clip(getattr(exc, "message", str(exc)), 180)}}


def _enrich_networking_candidates(root: pathlib.Path, items: list[dict]) -> dict:
    """Run Laya and the existing local brief curator, with source-text fallback."""
    fallback = {"status": "fallback", "items": [{} for _ in items],
                "laya_classified": 0, "local_summaries": 0}
    script = root / "skills" / "personal-crew" / "scripts" / "networking_enrich.py"
    if not script.is_file() or script.is_symlink():
        return fallback
    scripts = root / "skills" / "personal-crew" / "scripts"
    sys.path.insert(0, str(scripts))
    try:
        import laya_runtime
        model_root = root if (root / "data" / "models").is_dir() else laya_runtime.INSTALLED_ROOT
        python, report = laya_runtime.resolve(model_root)
        if not python:
            fallback["status"] = "models_unavailable"
            return fallback
        run = subprocess.run([python, str(script), "--app-root", str(root), "--model-root", str(model_root)],
            input=json.dumps(items, ensure_ascii=False), capture_output=True, text=True,
            # The child may run six serial, bounded local-model summaries;
            # its own 1200-second limit must expire before this outer guard.
            timeout=1320, check=False)
        lines = [line for line in run.stdout.splitlines() if line.strip()]
        result = json.loads(lines[-1]) if lines else {}
        if (run.returncode != 0 or not isinstance(result, dict) or not isinstance(result.get("items"), list)
                or len(result["items"]) != len(items)):
            return fallback
        return result
    except (OSError, subprocess.SubprocessError, ValueError, ImportError):
        return fallback


def _clip(value: str, maximum: int = 240) -> str:
    return " ".join(str(value or "").split())[:maximum]


def _manual_review_result(result: dict) -> dict:
    """Keep manual approval artifacts bounded and focused on review evidence."""
    fields = ("lane", "status", "ok", "paused", "partial", "error", "tab", "count", "first_run", "alerts_added",
              "new_alerts", "scanned_channels", "total_tracked_channels", "filters", "file", "generated_at",
              "news_count", "pending_source_review_count", "curation_state", "model_curated_count", "source_errors", "publication_state", "note")
    summary = {key: result[key] for key in fields if key in result}
    if isinstance(result.get("items"), list):
        summary["items"] = [
            {key: (_clip(item.get(key), 240) if key in {"title", "url", "published_at", "observed_age"}
                   else [_clip(text, 240) for text in item.get("highlights", [])[:2]
                         if isinstance(text, str)] if key == "highlights" else item.get(key))
             for key in ("video_id", "channel_id", "title", "url", "published_at", "observed_age", "highlights", "scan_status")
             if key in item}
            for item in result["items"][:UPLOAD_SCAN_ITEM_MAX] if isinstance(item, dict)
        ]
        summary["items_truncated"] = len(result["items"]) > UPLOAD_SCAN_ITEM_MAX
    targets = result.get("scanned_targets")
    if isinstance(targets, list):
        summary["scanned_targets"] = [_clip(target, 60) for target in targets[:UPLOAD_SCAN_CHANNEL_BATCH] if isinstance(target, str)]
    errors = result.get("errors")
    if isinstance(errors, list):
        summary["errors"] = [{key: _clip(row.get(key, ""), 180 if key == "message" else 60)
                               for key in ("channel", "filter", "code", "message") if key in row}
                              for row in errors[:20] if isinstance(row, dict)]
    warnings = result.get("coverage_warnings")
    if isinstance(warnings, list):
        summary["coverage_warnings"] = [{key: _clip(row.get(key, ""), 180 if key == "message" else 60)
                                        for key in ("channel", "code", "message") if key in row}
                                       for row in warnings[:UPLOAD_SCAN_CHANNEL_BATCH] if isinstance(row, dict)]
    runs = result.get("source_runs")
    if isinstance(runs, list):
        summary["source_runs"] = [{**{key: _clip(row.get(key, ""), 160)
                                       for key in ("provider", "query", "status", "error") if key in row},
                                   **{key: row[key] for key in ("count", "incomplete_search", "profile_budget_exhausted", "profile_lookup_failed")
                                      if key in row and isinstance(row[key], (int, bool))}}
                                  for row in runs[:20] if isinstance(row, dict)]
    processing = result.get("transcript_processing")
    if isinstance(processing, dict):
        summary["transcript_processing"] = {key: processing[key] for key in
            ("status", "attempted", "video_id", "language", "coverage", "source_coverage", "error") if key in processing}
    enrichment = result.get("enrichment")
    if isinstance(enrichment, dict):
        summary["enrichment"] = {
            **{key: _clip(enrichment[key], 160) for key in
               ("status", "error", "laya_status", "laya_error", "summary_status", "model")
               if isinstance(enrichment.get(key), str)},
            **{key: enrichment[key] for key in ("laya_classified", "local_summaries", "accepted_candidates")
               if isinstance(enrichment.get(key), int) and not isinstance(enrichment[key], bool)},
        }
    return summary


def _process_uploaded_transcript_drafts(root: pathlib.Path, radar, observed_ids: list[str], *, panel_factory=None) -> dict:
    """Draft at most one already-saved transcript, without fetching captions."""
    valid = {value for value in observed_ids if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", value)}
    if not valid:
        return {"status": "none_available", "attempted": 0}
    attempted = 0
    try:
        candidates = [row for row in radar.transcript_index()
                      if row.get("video_id") in valid and not row.get("draft_summary") and row.get("language")
                      and row.get("provenance") in {"user_supplied", "creator_provided", "authorized"}]
        if not candidates:
            return {"status": "none_available", "attempted": 0}
        # Rotate the first candidate across the 3-hour upload windows so an
        # unavailable transcript does not indefinitely block later records.
        local = dt.datetime.now(ZoneInfo("Europe/Madrid"))
        window = max(0, min(4, (local.hour - 9) // 3))
        row = candidates[(local.date().toordinal() * 5 + window) % len(candidates)]
        if panel_factory is None:
            from backend.panel import Panel
            panel_factory = Panel
        attempted = 1
        result = panel_factory(root).radar_transcript_summarize(row["video_id"], row["language"])
        return {"status": "drafted", "attempted": 1, "video_id": row["video_id"],
                "language": row["language"], "coverage": result.get("draft_coverage"),
                "source_coverage": result.get("source_coverage", "unknown")}
    except Exception as exc:
        return {"status": "unavailable", "attempted": attempted,
                "error": _clip(getattr(exc, "code", type(exc).__name__), 60)}


def _notify(ctx: Any, message: str) -> bool:
    if ctx is None or not hasattr(ctx, "notify"):
        return False
    try:
        result = ctx.notify(message)
        return isinstance(result, dict) and result.get("ok") is True and not result.get("error")
    except Exception:
        return False


def run_lane(lane: str, ctx: Any = None, *, root: pathlib.Path | None = None,
             record_job: bool = True) -> dict:
    if lane not in LANES:
        raise ValueError("Unknown Personal Crew Radar lane")
    root = root or _app_root()
    _load_backend(root)
    from backend.core import lock_for
    # Keep scanning, delivery and outbox acknowledgement in one critical
    # section even when a caller invokes run_lane directly. The manual and
    # scheduled wrappers acquire this same re-entrant cross-process lock.
    lock_path = root / "data" / "personal-crew-radar" / f"lane-{lane}.lock"
    with lock_for(lock_path):
        return _run_lane_locked(lane, ctx, root=root, record_job=record_job)


def _run_lane_locked(lane: str, ctx: Any = None, *, root: pathlib.Path,
                     record_job: bool = True) -> dict:
    Radar, youtube_ego = _load_backend(root)
    radar = Radar(root)
    try:
        if lane == "research":
            result = _run_research(root)
        elif lane == "youtube_uploads":
            result = _run_youtube_uploads(root, radar)
        elif lane == "channel_discovery":
            result = _run_channel_discovery(radar, youtube_ego)
        else:
            result = _run_networking(root, radar)
        status = "success" if result.get("ok") else "paused" if result.get("paused") else "failed"
    except Exception as exc:
        result = {"ok": False, "error": "lane_failed",
                  "detail": {"code": getattr(exc, "code", type(exc).__name__),
                             "message": _clip(getattr(exc, "message", str(exc)), 180)}}
        status = "failed"
    if lane == "youtube_uploads" and not result.get("ok") and "new_items" not in result:
        try:
            pending = radar.pending_upload_alerts()
            result = {**result, "new_alerts": len(pending), "new_items": pending}
        except Exception:
            # Keep the original failure; no outbox acknowledgement is attempted.
            pass
    if lane == "youtube_uploads" and result.get("new_alerts"):
        items = result.get("new_items", [])
        ids = []
        for item in items:
            if not isinstance(item, dict):
                continue
            video_id = item.get("video_id")
            if isinstance(video_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) and video_id not in ids:
                ids.append(video_id)
                if len(ids) == 8:
                    break
        if ids and ctx is not None:
            try:
                reservation = radar.reserve_upload_notifications(ids)
                reserved = reservation["items"]
                attempt = reservation["attempt"]
            except Exception as exc:
                result = {**result, "ok": False, "error": "upload_notification_reservation_failed",
                          "reservation_error": type(exc).__name__,
                          "note": "No upload notification was sent because its delivery attempt could not be recorded."}
                status = "failed"
                reserved = []
            if reserved:
                reserved_ids = [item["video_id"] for item in reserved]
                lines = ["📺 **Personal Crew Radar · possible recent uploads**",
                         "Check the visible upload date in YouTube."]
                lines += [f"• {_clip(item.get('title') or item['video_id'], 140)} — https://www.youtube.com/watch?v={item['video_id']}" for item in reserved]
                if len(items) > len(ids):
                    lines.append("• More uploads remain in Radar.")
                delivered = _notify(ctx, "\n".join(lines))
                if delivered:
                    try:
                        acknowledgement = radar.mark_upload_alerts_notified(reserved_ids, attempt=attempt)
                        if set(acknowledgement.get("notified", [])) != set(reserved_ids):
                            raise RuntimeError("notification acknowledgement incomplete")
                    except Exception as exc:
                        result = {**result, "ok": False, "error": "upload_notification_ack_failed",
                                  "ack_error": type(exc).__name__,
                                  "note": "Delivery was reported successful, but acknowledgement failed. The affected alerts need review before retrying."}
                        status = "failed"
                else:
                    result = {**result, "ok": False, "error": "upload_notification_failed",
                              "note": "Notification delivery is unconfirmed. Check Radar before deciding whether to retry."}
                    status = "failed"
    if lane == "youtube_uploads" and isinstance(result.get("observed_video_ids"), list):
        # Delivery is attempted before optional model work, so caption/model
        # availability never prevents an upload alert from being published.
        result["transcript_processing"] = _process_uploaded_transcript_drafts(root, radar, result["observed_video_ids"])
    detail = result.get("detail")
    detail_note = detail.get("message", "") if isinstance(detail, dict) else detail or ""
    note = _clip(result.get("note") or " ".join(str(part) for part in (result.get("error") or "", detail_note) if part) or "Completed")
    if record_job:
        radar.record_job_run(lane, status, note)
    if status == "failed":
        _notify(ctx, f"Personal Crew Radar {lane} lane needs review ({result.get('error', 'failed')}).")
    return {"lane": lane, "status": status, **result}


def _script_entrypoint(lane: str, ctx: Any) -> dict:
    """Translate Radar status into the KiroCrew script-cron protocol.

    KiroCrew ignores the function's return value. Skip signals a deliberately
    paused lane; failures raise so the host does not record them as successful.
    """
    result = _scheduled_run(lane, _app_root(), ctx)
    if result.get("status") == "success" and result.get("ok") is True:
        return result
    if result.get("status") == "paused":
        try:
            from kiro_crew.cron_script import Skip
        except ImportError:
            raise RuntimeError("Radar lane is paused; KiroCrew script context is unavailable.") from None
        raise Skip()
    code = _clip(result.get("error") or "unknown_failure", 80)
    raise RuntimeError(f"Personal Crew Radar {lane} lane failed: {code}")


def research_main(ctx):
    return _script_entrypoint("research", ctx)


def youtube_uploads_main(ctx):
    return _script_entrypoint("youtube_uploads", ctx)


def channel_discovery_main(ctx):
    return _script_entrypoint("channel_discovery", ctx)


def networking_main(ctx):
    return _script_entrypoint("networking", ctx)


def _manual_review_run(lane: str, root: pathlib.Path) -> dict:
    if lane not in LANES:
        raise ValueError("unknown Personal Crew Radar lane")
    _load_backend(root)
    from backend.core import lock_for
    lock_path = root / "data" / "personal-crew-radar" / f"lane-{lane}.lock"
    with lock_for(lock_path):
        return _manual_review_run_locked(lane, root)


def _manual_review_run_locked(lane: str, root: pathlib.Path) -> dict:
    Radar, _ = _load_backend(root)
    radar = Radar(root)
    radar.invalidate_lane_approval(lane, "A new manual review run started; the prior approval was revoked.")
    app_version = radar.app_version()
    if app_version == "unknown":
        raise RuntimeError("installed app version could not be verified; manual review stopped")
    fingerprint = radar.review_fingerprint(lane)
    result = run_lane(lane, root=root, record_job=False)
    if app_version != radar.app_version() or fingerprint != radar.review_fingerprint(lane):
        result = {"lane": lane, "status": "paused", "ok": False,
                  "error": "lane_configuration_changed_during_manual_review",
                  "note": "Lane inputs changed during the run. Run and review it again with the current configuration."}
    run_id = hashlib.sha256(f"{lane}:{time.time_ns()}:{os.getpid()}".encode()).hexdigest()[:24]
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    artifact = {"schema_version": 1, "lane": lane, "run_id": run_id,
                "created_at": stamp, "status": result.get("status"), "app_version": app_version,
                "review_fingerprint": fingerprint, "result": _manual_review_result(result)}
    encoded = (json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path = None
    try:
        if len(encoded) > 500_000:
            raise RuntimeError("manual review report exceeded its 500 KB cap")
        _safe_data_dir(root)
        runs_dir = root / "data" / "personal-crew-radar" / "runs"
        if runs_dir.is_symlink():
            raise RuntimeError("Radar run-artifact path contains a symlink")
        runs_dir.mkdir(mode=0o700, exist_ok=True)
        runs_dir.chmod(0o700)
        filename = f"{lane}-{stamp.replace(':', '').replace('-', '')}-{run_id}.json"
        path = runs_dir / filename
        if path.exists() or path.is_symlink():
            raise RuntimeError("manual review artifact target already exists")
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        dir_fd = os.open(runs_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
        rel = path.relative_to(root).as_posix()
        radar.record_job_run(lane, result.get("status", "failed"),
            _clip(result.get("note", result.get("error", "Completed")), 300), run_id=run_id,
            review_artifact=rel, review_sha256=hashlib.sha256(encoded).hexdigest(),
            review_fingerprint=fingerprint, review_app_version=app_version, manual_review=True)
    except Exception:
        if path is not None:
            path.unlink(missing_ok=True)
        radar.record_job_run(lane, "failed", "The manual review artifact could not be saved; run and review the lane again.")
        raise
    return {**artifact, "artifact": rel, "sha256": hashlib.sha256(encoded).hexdigest(),
            "approved": False, "note": "Inspect this artifact in Radar; schedules remain disabled until review."}


def _scheduled_run(lane: str, root: pathlib.Path, ctx: Any = None) -> dict:
    """Enforce the manual review artifact gate even if a host job is resumed early."""
    if lane not in LANES:
        raise ValueError("unknown Personal Crew Radar lane")
    _load_backend(root)
    from backend.core import lock_for
    lock_path = root / "data" / "personal-crew-radar" / f"lane-{lane}.lock"
    with lock_for(lock_path):
        return _scheduled_run_locked(lane, root, ctx)


def _scheduled_run_locked(lane: str, root: pathlib.Path, ctx: Any = None) -> dict:
    Radar, _ = _load_backend(root)
    radar = Radar(root)
    state = radar._read()
    job = state.get("jobs", {}).get(lane, {})
    run_id = job.get("last_run_id") if isinstance(job, dict) else None
    if not isinstance(job, dict) or job.get("manual_review_approved") is not True or not run_id:
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_required",
                "note": "This lane has no owner-approved successful manual review; no scheduled work was run."}
    current_version = radar.app_version()
    if current_version == "unknown":
        radar.invalidate_lane_approval(lane, "The installed app version could not be verified.")
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_stale",
                "note": "The installed app version could not be verified; no scheduled work was run."}
    if (job.get("review_app_version") != current_version
            or job.get("review_fingerprint") != radar.review_fingerprint(
                lane, state=state, app_version=current_version)):
        radar.invalidate_lane_approval(lane, "The app or lane configuration changed after review.")
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_stale",
                "note": "The app or lane configuration changed after review; no scheduled work was run."}
    try:
        artifact = radar.job_artifact(lane, run_id, state=state)
    except Exception:
        radar.invalidate_lane_approval(lane, "The approved manual review artifact is unavailable or changed.")
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_artifact_unavailable",
                "note": "The approved manual review artifact is unavailable or no longer matches; no scheduled work was run."}
    latest_state = radar._read()
    latest_job = latest_state.get("jobs", {}).get(lane, {})
    latest_version = radar.app_version()
    if (not isinstance(latest_job, dict) or latest_job.get("manual_review_approved") is not True
            or latest_job.get("last_run_id") != run_id):
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_revoked",
                "note": "The approved review changed while it was being checked; no scheduled work was run."}
    latest_fingerprint = radar.review_fingerprint(lane, state=latest_state, app_version=latest_version)
    if (artifact.get("status") != "success" or latest_version == "unknown"
            or artifact.get("app_version") != latest_version
            or artifact.get("review_fingerprint") != latest_fingerprint
            or latest_job.get("review_app_version") != latest_version
            or latest_job.get("review_fingerprint") != latest_fingerprint):
        radar.invalidate_lane_approval(lane, "The approved artifact is stale or no longer successful.")
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "manual_review_not_successful",
                "note": "The approved manual review artifact is not successful; no scheduled work was run."}
    if lane == "youtube_uploads" and not callable(getattr(ctx, "notify", None)):
        return {"lane": lane, "status": "paused", "ok": False, "paused": True,
                "error": "notification_context_missing",
                "note": "This scheduled entrypoint has no KiroCrew notification context. Use the reviewed script-cron entrypoint before enabling upload checks; no scan was run."}
    return run_lane(lane, ctx, root=root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lane", choices=sorted(LANES), required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--manual-review", action="store_true",
                       help="run once and save a private review artifact")
    mode.add_argument("--scheduled", action="store_true",
                       help="run one owner-approved lane and record its local status")
    args = parser.parse_args(argv)
    try:
        if args.manual_review:
            result = _manual_review_run(args.lane, _app_root())
            code = 0 if result.get("status") == "success" else 2
        else:
            lane_result = _scheduled_run(args.lane, _app_root())
            result = {"schema_version": 1, **lane_result}
            code = 0 if result.get("status") == "success" and result.get("ok") is True else 2
    except Exception as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__, "message": _clip(str(exc), 220)}))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
