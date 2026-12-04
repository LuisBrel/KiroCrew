"""Private state and read models for Personal Crew Radar.

The dashboard owns local tracking, mutes, filters, review decisions and reports.
YouTube reads, handoffs and individually reviewed subscription changes use
Ego Lite through Laya. Scheduled jobs only produce bounded visible-page
observations and review proposals; no YouTube API is used.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import secrets
import stat
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import status as S
from .channels import HANDLE_RE, CHANNEL_RE, _key
from .core import APP_ROOT, PanelError, atomic_write, lock_for, resolve_inside

STATE_REL = "data/personal-crew-radar/state.json"
STATE_CAP = 2_000_000
RUN_ARTIFACT_CAP = 500_000
GROUP_MAX = 80
FILTER_MAX = 40
MUTE_MAX = 3000
PEOPLE_MAX = 300
PEOPLE_ARCHIVE_MAX = 2000
TRANSCRIPT_MAX = 80
TRANSCRIPT_TEXT_CAP = 100_000
TRANSCRIPT_FILE_CAP = 1_000_000
CATEGORIES = {"applied_ai_peer", "career_contact", "research_collaborator"}
DECISIONS = {"saved", "skipped", "already_connected"}
_BAD_CTRL = re.compile(r"[\x00-\x1f\x7f]")
_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _upload_alert_time(row):
    """Return a sortable UTC timestamp, tolerating old or malformed metadata."""
    for key in ("published_at", "discovered_at"):
        value = row.get(key) if isinstance(row, dict) else None
        if not isinstance(value, str) or not value:
            continue
        try:
            return _utc_timestamp(value)
        except (ValueError, OverflowError):
            continue
    return 0.0


def _utc_timestamp(value):
    if not isinstance(value, str) or not value:
        return 0.0
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).timestamp()
    except (ValueError, OverflowError):
        return 0.0


def _text(value, label, maximum, *, required=False):
    if not isinstance(value, str):
        raise PanelError("bad_input", f"{label} must be text.")
    value = _BAD_CTRL.sub("", value).strip()
    if required and not value:
        raise PanelError("bad_input", f"{label} is required.")
    if len(value) > maximum:
        raise PanelError("bad_input", f"{label} is too long (maximum {maximum} characters).")
    return value


def _public_url(value, *, linkedin=False):
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        u = urllib.parse.urlsplit(value.strip())
    except ValueError:
        return None
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        return None
    host = u.hostname.lower().rstrip(".")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal")):
        return None
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        if not ip.is_global:
            return None
    except ValueError:
        pass
    if linkedin and not (host == "linkedin.com" or host.endswith(".linkedin.com")):
        return None
    return value.strip()


def _empty():
    return {"schema": 1, "updated_at": None,
            "youtube": {"groups": [], "tracked": {}, "mutes": [], "filters": [], "review": [], "discoveries": [],
                        "dismissed_discoveries": [], "upload_alerts": [], "account_actions": []},
            "people": {"candidates": []}, "jobs": {}, "transcripts": []}


class Radar:
    def __init__(self, root: Path = APP_ROOT):
        self.root = root
        self.path = root / STATE_REL

    def app_version(self):
        try:
            path = resolve_inside(self.root, ("app.json",))
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 200_000:
                return "unknown"
            raw = json.loads(path.read_text(encoding="utf-8"))
            version = raw.get("version") if isinstance(raw, dict) else None
            return str(version) if isinstance(version, str) and version else "unknown"
        except (OSError, ValueError, PanelError):
            return "unknown"

    def review_fingerprint(self, lane, *, state=None, app_version=None):
        """Bind schedule approval to the installed code and lane configuration."""
        if lane not in {"research", "youtube_uploads", "channel_discovery", "networking"}:
            raise PanelError("bad_lane", "Unknown Personal Crew Radar lane.")
        state = state if isinstance(state, dict) else self._read()
        if lane == "youtube_uploads":
            mutes = state.get("youtube", {}).get("mutes", [])
            config = {
                "tracked": self.tracked_channel_targets(state),
                "channel_aliases": self._config_digest_inputs(("data", "briefing", "youtube-channels.json")),
                "muted_channels": sorted({row.get("key") for row in mutes
                                           if isinstance(row, dict) and row.get("kind") == "channel"
                                           and row.get("active") is True}),
            }
        elif lane == "channel_discovery":
            config = state.get("youtube", {}).get("filters", [])
        elif lane == "networking":
            config = self._config_digest_inputs(("data", "personal-crew-radar", "networking-goals.json"))
        else:
            config = {
                "briefing_files": self._config_digest_inputs(
                    ("skills", "briefing", "config", "interests.yaml"),
                    ("skills", "briefing", "config", "source-registry.yaml"),
                    ("data", "briefing", "source-overrides.json"),
                    ("data", "briefing", "youtube-channels.json"),
                ),
                "collector_fixtures": self._collector_fixture_inputs(),
            }
        version = app_version if isinstance(app_version, str) else self.app_version()
        material = {"lane": lane, "app_version": version, "config": config,
                    "code": self._review_code_inputs()}
        raw = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _collector_fixture_inputs(self):
        """Track fixture additions and removals, which enable live collectors."""
        parts = ("skills", "briefing", "tests", "fixtures", "live")
        try:
            directory = resolve_inside(self.root, parts)
            if not directory.exists():
                return {"status": "missing", "files": {}}
            if not directory.is_dir():
                return {"status": "unsafe_or_unavailable", "files": {}}
            names = sorted(entry.name for entry in directory.iterdir()
                           if entry.suffix in {".json", ".xml", ".html"})
            if len(names) > 5000:
                raise PanelError("review_fixtures_too_large", "The collector fixture set exceeds the review limit.", 409)
            return {"status": "present", "files": self._config_digest_inputs(
                *(parts + (name,) for name in names))}
        except OSError:
            return {"status": "unsafe_or_unavailable", "files": {}}

    def _review_code_inputs(self):
        """Hash the installed Radar execution surface, including same-version updates."""
        roots = ("backend", "crons", "scripts", "skills/briefing/scripts",
                 "skills/personal-crew/scripts", "skills/ai-radar", "vendor-skills/ego-browser/tools",
                 "vendor-skills/ego-browser/references/sites", "lib/agent-core", "lib/sloplib")
        paths = []
        status = {}
        for relative in roots:
            directory = self.root / relative
            if directory.is_symlink() or not directory.is_dir():
                status[relative] = "missing_or_unsafe"
                continue
            status[relative] = "present"
            for base, dirs, files in os.walk(directory, followlinks=False):
                dirs[:] = sorted(name for name in dirs if name not in {"__pycache__", ".pytest_cache", "tests", "node_modules"})
                for name in sorted(files):
                    path = Path(base) / name
                    if path.suffix not in {".py", ".sh", ".mjs", ".js", ".json", ".yaml", ".md"}:
                        continue
                    paths.append(path.relative_to(self.root).parts)
                    if len(paths) > 5000:
                        raise PanelError("review_code_too_large", "The Radar code surface exceeds the review limit.", 409)
        return {"roots": status, "files": self._config_digest_inputs(*paths)}

    def _config_digest_inputs(self, *paths):
        values = {}
        for parts in paths:
            name = "/".join(parts)
            try:
                path = resolve_inside(self.root, parts)
                if path.is_symlink():
                    values[name] = "unsafe"
                elif not path.is_file():
                    values[name] = "missing"
                elif path.stat().st_size > 1_000_000:
                    values[name] = "too_large"
                else:
                    values[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            except (OSError, PanelError):
                values[name] = "unsafe_or_unavailable"
        return values

    @staticmethod
    def candidate_id(name, source_url):
        clean_name = _text(name, "Name", 120, required=True)
        source = _public_url(source_url)
        if not source:
            raise PanelError("bad_candidate", "Each candidate needs a public HTTPS source link.")
        parsed = urllib.parse.urlsplit(source)
        path = parsed.path.rstrip("/")
        if parsed.hostname == "arxiv.org":
            path = re.sub(r"(/abs/[^/]+)v[0-9]+$", r"\1", path)
        clean_source = urllib.parse.urlunsplit((parsed.scheme.lower(), (parsed.netloc or "").lower(), path, parsed.query, ""))
        return hashlib.sha256((clean_name.casefold().strip() + "\n" + clean_source.casefold()).encode()).hexdigest()[:24]

    def _read(self):
        try:
            # Preserve a clear error for a symlink at the state leaf. The
            # resolver also rejects symlinked ancestors before any read.
            leaf = self.root / "data" / "personal-crew-radar" / "state.json"
            if leaf.is_symlink():
                raise PanelError("unsafe_state", "Radar state is a symlink and was not read.", 409)
            path = resolve_inside(self.root, ("data", "personal-crew-radar", "state.json"))
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        except FileNotFoundError:
            return _empty()
        except OSError:
            raise PanelError("state_unavailable", "Radar state could not be read.", 409) from None
        try:
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise PanelError("state_invalid", "Radar state must be a regular file; it was not changed.", 409)
                raw = stream.read(STATE_CAP + 1)
        except OSError:
            raise PanelError("state_unavailable", "Radar state could not be read.", 409) from None
        if len(raw) > STATE_CAP:
            raise PanelError("state_too_large", "Radar state is over its size limit; it was not changed.", 413)
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise PanelError("state_invalid", "Radar state is invalid JSON; it was not changed.", 409) from None
        if not isinstance(doc, dict) or doc.get("schema") != 1 or not isinstance(doc.get("youtube"), dict) or not isinstance(doc.get("people"), dict):
            raise PanelError("state_invalid", "Radar state does not match its schema; it was not changed.", 409)
        if not isinstance(doc.get("jobs", {}), dict):
            raise PanelError("state_invalid", "Radar job state does not match its schema; it was not changed.", 409)
        if not isinstance(doc.get("transcripts", []), list):
            raise PanelError("state_invalid", "Radar transcript state does not match its schema; it was not changed.", 409)
        doc.setdefault("jobs", {})
        doc.setdefault("transcripts", [])
        doc["youtube"].setdefault("upload_alerts", [])
        doc["youtube"].setdefault("dismissed_discoveries", [])
        doc["youtube"].setdefault("account_actions", [])
        return doc

    def jobs(self, state=None):
        timezone_name = None
        try:
            schedule_path = resolve_inside(self.root, ("crons", "personal-crew-radar.schedule.json"))
            schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
            definitions = schedule.get("jobs", []) if isinstance(schedule, dict) else []
            if isinstance(schedule, dict) and isinstance(schedule.get("timezone"), str):
                timezone_name = schedule["timezone"]
        except (OSError, ValueError, PanelError):
            definitions = []
        doc = state if isinstance(state, dict) else self._read()
        state = doc.get("jobs", {})
        version = self.app_version()
        result = []
        for definition in definitions:
            if not isinstance(definition, dict):
                continue
            lane = definition.get("id")
            if lane not in {"research", "youtube_uploads", "channel_discovery", "networking"}:
                continue
            latest = state.get(lane, {}) if isinstance(state, dict) else {}
            status = latest.get("status", "paused_manual_review")
            fingerprint = self.review_fingerprint(lane, state=doc, app_version=version)
            approval_fresh = (version != "unknown" and latest.get("manual_review_approved") is True
                              and latest.get("review_app_version") == version
                              and latest.get("review_fingerprint") == fingerprint)
            if definition.get("manual_review_required") and latest.get("last_run_id"):
                if (version == "unknown" or latest.get("review_app_version") != version
                        or latest.get("review_fingerprint") != fingerprint):
                    status = "stale_manual_review"
                elif approval_fresh:
                    # This file carries the install default, not the live
                    # KiroCrew Schedule state. The owner may pause/resume each
                    # host job there, so report review readiness without
                    # guessing whether its registered schedule is running.
                    if latest.get("status") == "success":
                        status = "approved_ready"
                elif latest.get("status") == "success":
                    status = "awaiting_manual_review"
            result.append({**definition, "timezone": definition.get("timezone") or timezone_name, "status": status,
                           "last_run": latest.get("last_run"), "last_successful_run": latest.get("last_successful_run"),
                           "last_note": latest.get("last_note", ""),
                           "last_run_id": latest.get("last_run_id"),
                           "last_execution_id": latest.get("last_execution_id"),
                           "review_artifact": latest.get("review_artifact"),
                           "manual_review_approved": approval_fresh,
                           "reviewed_at": latest.get("reviewed_at")})
        return result

    def record_job_run(self, lane, status, note="", *, run_id=None, review_artifact=None,
                       review_sha256=None, review_fingerprint=None, review_app_version=None,
                       manual_review=False):
        lane = _text(lane, "Radar lane", 40, required=True)
        if lane not in {"research", "youtube_uploads", "channel_discovery", "networking"}:
            raise PanelError("bad_lane", "Unknown Personal Crew Radar lane.")
        if status not in {"success", "failed", "paused"}:
            raise PanelError("bad_status", "Job status must be success, failed or paused.")
        note = _text(note, "Job note", 300)
        stamp = _now()
        def change(doc):
            latest = doc.setdefault("jobs", {}).setdefault(lane, {})
            if manual_review and latest.get("last_run_id") == run_id:
                previous = (latest.get("review_artifact"), latest.get("review_sha256"),
                            latest.get("review_fingerprint"), latest.get("review_app_version"))
                incoming = (review_artifact, review_sha256, review_fingerprint, review_app_version)
                if previous != incoming:
                    raise PanelError("run_id_collision", "A manual run ID is already bound to different review evidence.", 409)
            latest["status"], latest["last_run"], latest["last_note"] = status, stamp, note
            if manual_review:
                latest.update(last_run_id=run_id, review_artifact=review_artifact,
                              review_sha256=review_sha256, review_fingerprint=review_fingerprint,
                              review_app_version=review_app_version, manual_review_approved=False,
                              reviewed_at=None, review_note="")
            elif run_id:
                # Keep last_run_id bound to the manual-review artifact. A
                # scheduled execution may have its own run identifier, but it
                # must not make the approved artifact pointer refer elsewhere.
                latest["last_execution_id"] = run_id
            if not manual_review and status in {"failed", "paused"}:
                latest.update(manual_review_approved=False, reviewed_at=None,
                              last_run_id=None, review_artifact=None, review_sha256=None,
                              review_fingerprint=None, review_app_version=None,
                              last_execution_id=None)
            if status == "success":
                latest["last_successful_run"] = stamp
            return {"lane": lane, **latest}
        return self._mutate(change)

    def invalidate_lane_approval(self, lane, note="A fresh successful manual review is required."):
        lane = _text(lane, "Radar lane", 40, required=True)
        if lane not in {"research", "youtube_uploads", "channel_discovery", "networking"}:
            raise PanelError("bad_lane", "Unknown Personal Crew Radar lane.")
        note = _text(note, "Review note", 300)
        def change(doc):
            latest = doc.setdefault("jobs", {}).setdefault(lane, {})
            latest.update(manual_review_approved=False, reviewed_at=None, review_note=note,
                          last_run_id=None, review_artifact=None, review_sha256=None,
                          review_fingerprint=None, review_app_version=None,
                          status="paused", last_run=_now(), last_note=note)
            return {"lane": lane, "manual_review_approved": False}
        return self._mutate(change)

    def job_artifact(self, lane, run_id, *, state=None):
        lane = _text(lane, "Radar lane", 40, required=True)
        run_id = _text(run_id, "Radar run ID", 80, required=True)
        doc = state if isinstance(state, dict) else self._read()
        job = doc.get("jobs", {}).get(lane, {})
        if job.get("last_run_id") != run_id or not job.get("review_artifact"):
            raise PanelError("run_missing", "That manual run artifact is no longer the current review target.", 404)
        return self._read_job_artifact(lane, run_id, job)

    def _read_job_artifact(self, lane, run_id, job):
        rel = job.get("review_artifact")
        expected_parent = "data/personal-crew-radar/runs/"
        if not isinstance(rel, str) or not rel.startswith(expected_parent) or "/" in rel[len(expected_parent):]:
            raise PanelError("unsafe_run", "Review artifacts must be direct files under the Radar runs folder.", 409)
        try:
            path = resolve_inside(self.root, ("data", "personal-crew-radar", "runs", rel[len(expected_parent):]))
        except PanelError:
            raise PanelError("unsafe_run", "That manual run artifact path is unsafe.", 409) from None
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        except OSError:
            raise PanelError("run_missing", "That manual run artifact is unavailable.", 404) from None
        try:
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise PanelError("run_missing", "That manual run artifact is unavailable.", 404)
                if info.st_size > RUN_ARTIFACT_CAP:
                    raise PanelError("run_too_large", "The manual run artifact exceeds its size limit.", 413)
                raw = stream.read(RUN_ARTIFACT_CAP + 1)
        except OSError:
            raise PanelError("run_missing", "That manual run artifact is unavailable.", 404) from None
        if len(raw) > RUN_ARTIFACT_CAP:
            raise PanelError("run_too_large", "The manual run artifact exceeds its size limit.", 413)
        if hashlib.sha256(raw).hexdigest() != job.get("review_sha256"):
            raise PanelError("run_changed", "The manual run artifact changed after it was recorded.", 409)
        try:
            artifact = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise PanelError("run_invalid", "The manual run artifact is invalid JSON.", 409) from None
        if not isinstance(artifact, dict) or artifact.get("lane") != lane or artifact.get("run_id") != run_id:
            raise PanelError("run_mismatch", "The manual run artifact does not match its recorded lane.", 409)
        return artifact

    def approve_lane(self, lane, run_id, note=""):
        lane = _text(lane, "Radar lane", 40, required=True)
        run_id = _text(run_id, "Radar run ID", 80, required=True)
        note = _text(note, "Review note", 300)
        artifact = self.job_artifact(lane, run_id)
        if artifact.get("status") != "success":
            raise PanelError("run_not_successful", "Only a successful manual run can pass review.", 409)
        current_version = self.app_version()
        if current_version == "unknown":
            raise PanelError("review_version_unavailable", "The installed app version could not be verified; the lane stays paused.", 409)
        current_fingerprint = self.review_fingerprint(lane)
        if (artifact.get("app_version") != current_version
                or artifact.get("review_fingerprint") != current_fingerprint):
            raise PanelError("review_stale", "The app or lane configuration changed after this run; run and review the lane again.", 409)
        stamp = _now()
        def change(doc):
            job = doc.get("jobs", {}).get(lane, {})
            if job.get("last_run_id") != run_id or job.get("status") != "success":
                raise PanelError("run_changed", "The lane changed after this run was opened; review the latest run.", 409)
            locked_version = self.app_version()
            if locked_version == "unknown":
                raise PanelError("review_version_unavailable", "The installed app version could not be verified; the lane stays paused.", 409)
            locked_fingerprint = self.review_fingerprint(lane, state=doc)
            if (locked_version != current_version or locked_fingerprint != current_fingerprint
                    or job.get("review_app_version") != locked_version
                    or job.get("review_fingerprint") != locked_fingerprint
                    or job.get("manual_review_approved") is True):
                raise PanelError("review_stale", "The lane approval changed while you were reviewing; run it again.", 409)
            latest_artifact = self._read_job_artifact(lane, run_id, job)
            if (latest_artifact.get("app_version") != locked_version
                    or latest_artifact.get("review_fingerprint") != locked_fingerprint
                    or latest_artifact.get("status") != "success"):
                raise PanelError("review_stale", "The manual review artifact is stale or no longer successful.", 409)
            job.update(manual_review_approved=True, reviewed_at=stamp, review_note=note)
            return {"lane": lane, "run_id": run_id, "manual_review_approved": True, "reviewed_at": stamp}
        return self._mutate(change)

    def _write(self, doc):
        doc["updated_at"] = _now()
        encoded = (json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if len(encoded) > STATE_CAP:
            raise PanelError("state_too_large", "This change would exceed the Radar state limit.", 413)
        with lock_for(self.path):
            # Recheck the destination at the final write boundary.
            state_dir = resolve_inside(self.root, ("data", "personal-crew-radar"))
            state_dir.mkdir(parents=True, exist_ok=True)
            resolve_inside(self.root, ("data", "personal-crew-radar"))
            try:
                state_dir.chmod(0o700)
            except OSError:
                raise PanelError("state_permissions", "Private Radar state permissions could not be enforced.", 500) from None
            target = resolve_inside(self.root, ("data", "personal-crew-radar", "state.json"))
            atomic_write(self.root, target, encoded)
            try:
                target.chmod(0o600)
            except OSError:
                raise PanelError("state_permissions", "Private Radar state permissions could not be enforced.", 500) from None

    def _mutate(self, fn):
        with lock_for(self.path):
            doc = self._read()
            result = fn(doc)
            self._write(doc)
            return result

    @staticmethod
    def _channel_key(value):
        value = _text(value, "Channel key", 80, required=True)
        if HANDLE_RE.fullmatch(value):
            return value.casefold()
        if CHANNEL_RE.fullmatch(value):
            return value
        raise PanelError("bad_channel", "Use a channel ID or a YouTube @handle.")

    @staticmethod
    def _video_key(value):
        value = _text(value, "Video ID", 2048, required=True)
        if _VIDEO_ID.fullmatch(value):
            return value
        try:
            url = urllib.parse.urlsplit(value)
            host = (url.hostname or "").lower()
            if host in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
                query = urllib.parse.parse_qs(url.query)
                candidate = query.get("v", [""])[0]
                if not candidate:
                    match = re.fullmatch(r"/(?:shorts|live)/([A-Za-z0-9_-]{11})/?", url.path)
                    candidate = match.group(1) if match else ""
            elif host == "youtu.be":
                candidate = (url.path or "").strip("/").split("/")[0]
            else:
                candidate = ""
        except ValueError:
            candidate = ""
        if not _VIDEO_ID.fullmatch(candidate):
            raise PanelError("bad_video", "Use a YouTube video ID or a youtube.com/watch URL.")
        return candidate

    def _channel_alias_map(self):
        path = self.root / "data" / "briefing" / "youtube-channels.json"
        try:
            path = resolve_inside(self.root, ("data", "briefing", "youtube-channels.json"))
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 1_000_000:
                return {}
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, PanelError):
            return {}
        rows = raw.get("channels", []) if isinstance(raw, dict) else []
        aliases = {}
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            keys = []
            for value in (row.get("channel_id"), row.get("handle")):
                try:
                    keys.append(self._channel_key(value))
                except PanelError:
                    continue
            if not keys:
                continue
            canonical = next((key for key in keys if CHANNEL_RE.fullmatch(key)), keys[0])
            for key in keys:
                aliases[key] = canonical
        return aliases

    def tracked_channel_targets(self, state=None):
        """Return deduplicated channel IDs/handles after applying mutes through aliases."""
        yt = (state if isinstance(state, dict) else self._read()).get("youtube", {})
        tracked = yt.get("tracked", {}) if isinstance(yt.get("tracked"), dict) else {}
        aliases = self._channel_alias_map()
        muted = {aliases.get(row.get("key"), row.get("key")) for row in yt.get("mutes", [])
                 if isinstance(row, dict) and row.get("kind") == "channel" and row.get("active") is True}
        targets = set()
        for key, row in tracked.items():
            if not isinstance(row, dict) or row.get("tracked") is not True:
                continue
            canonical = aliases.get(key, key)
            if canonical not in muted:
                targets.add(canonical)
        return sorted(targets)

    def research(self):
        # Use one consistent private state snapshot for jobs and saved
        # transcripts in this view. In particular, the scheduled job status
        # must not trigger a second state read that can race a local write.
        doc = self._read()
        reports = []
        try:
            base = resolve_inside(self.root, ("data", "ai-radar"))
        except PanelError:
            base = None
        if base is not None and base.is_dir():
            candidates = []
            for path in base.glob("*.html"):
                if not re.fullmatch(r"[A-Za-z0-9_.-]+\.html", path.name):
                    continue
                try:
                    info = path.lstat()
                except OSError:
                    continue
                if stat.S_ISREG(info.st_mode):
                    candidates.append((info.st_mtime, path))
            for mtime, path in sorted(candidates, key=lambda row: (row[0], row[1].name), reverse=True)[:100]:
                title = re.sub(r"[-_]+", " ", path.stem).strip()[:120] or "Saved Radar report"
                reports.append({"file": path.name, "title": title,
                                "modified": datetime.fromtimestamp(mtime, timezone.utc).isoformat(),
                                "legacy": path.name.casefold().startswith("legacy-")})
        return {"reports": reports, "briefs": [row for row in S.brief_index(self.root)
                                               if row.get("slot") == "personal-crew-radar"][:30],
                "archive_preserved": True,
                "note": "Research uses public project and source feeds. Historical AI Radar reports remain readable.",
                "jobs": self.jobs(state=doc), "transcripts": self.transcript_index(state=doc),
                "transcript_cleanup_pending": [ident for ident in doc.get("transcript_cleanup_pending", [])
                                               if isinstance(ident, str) and re.fullmatch(r"[a-f0-9]{24}", ident)][:TRANSCRIPT_MAX]}

    def transcript_index(self, state=None):
        doc = state if isinstance(state, dict) else self._read()
        rows = doc.get("transcripts", [])
        out = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            out.append({k: row.get(k) for k in ("id", "video_id", "title", "language", "provenance", "summary", "draft_summary", "draft_coverage", "imported_at")})
            coverage = row.get("source_coverage")
            out[-1]["source_coverage"] = coverage if isinstance(coverage, str) and coverage in {"unknown", "partial"} else "unknown"
            out[-1]["url"] = "https://www.youtube.com/watch?v=" + str(row.get("video_id", ""))
            count = row.get("segment_count")
            out[-1]["segment_count"] = (len(row["segments"]) if isinstance(row.get("segments"), list) else
                                        count if isinstance(count, int) and not isinstance(count, bool) and 0 <= count <= 2000 else 0)
        out.sort(key=lambda row: _utc_timestamp(row.get("imported_at")), reverse=True)
        return out[:TRANSCRIPT_MAX]

    def transcript(self, video_id, language=None):
        return self.transcript_by_language(video_id, language)

    def _transcript_path(self, ident, reference, *, create=False):
        if (not isinstance(ident, str) or not re.fullmatch(r"[a-f0-9]{24}", ident)
                or not isinstance(reference, str)
                or not re.fullmatch(re.escape(ident) + r"-[a-f0-9]{64}\.json", reference)):
            raise PanelError("transcript_storage_invalid", "The transcript storage reference is invalid.", 409)
        folder = resolve_inside(self.root, ("data", "personal-crew-radar", "transcripts"))
        if create:
            folder.mkdir(parents=True, mode=0o700, exist_ok=True)
            resolve_inside(self.root, ("data", "personal-crew-radar", "transcripts"))
            try:
                folder.chmod(0o700)
            except OSError:
                raise PanelError("transcript_storage_unavailable", "Private transcript storage permissions could not be enforced.", 500) from None
        return resolve_inside(self.root, ("data", "personal-crew-radar", "transcripts", reference))

    def _transcript_segments(self, row):
        """Read inline legacy segments or verify a private content-addressed file."""
        if isinstance(row.get("segments"), list):
            return row["segments"]
        ident, reference = row.get("id"), row.get("segments_ref")
        path = self._transcript_path(ident, reference)
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size > TRANSCRIPT_FILE_CAP:
                    raise ValueError("invalid transcript file")
                raw = stream.read(TRANSCRIPT_FILE_CAP + 1)
            expected = reference[len(ident) + 1:-5]
            if len(raw) > TRANSCRIPT_FILE_CAP or hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError("transcript file fingerprint mismatch")
            segments = json.loads(raw.decode("utf-8"))
            count = row.get("segment_count")
            if (not isinstance(count, int) or isinstance(count, bool)
                    or not isinstance(segments, list) or len(segments) != count
                    or not 1 <= len(segments) <= 2000
                    or any(not isinstance(item, dict) or set(item) != {"start_ms", "text"}
                           or not isinstance(item["start_ms"], int) or isinstance(item["start_ms"], bool)
                           or not 0 <= item["start_ms"] <= 86_400_000
                           or not isinstance(item["text"], str) or not item["text"] or len(item["text"]) > 5000
                           for item in segments)):
                raise ValueError("invalid transcript segments")
            if sum(len(item["text"]) for item in segments) > TRANSCRIPT_TEXT_CAP:
                raise ValueError("transcript text exceeds limit")
            return segments
        except (OSError, UnicodeDecodeError, ValueError, TypeError, KeyError):
            raise PanelError("transcript_storage_unavailable", "The saved transcript file is missing or invalid; it was not changed.", 409) from None

    def _store_transcript_segments(self, ident, segments):
        raw = json.dumps(segments, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(raw) > TRANSCRIPT_FILE_CAP:
            raise PanelError("transcript_too_large", "The encoded transcript exceeds its private storage limit.", 413)
        reference = ident + "-" + hashlib.sha256(raw).hexdigest() + ".json"
        path = self._transcript_path(ident, reference, create=True)
        if path.exists():
            self._transcript_segments({"id": ident, "segments_ref": reference, "segment_count": len(segments)})
        else:
            atomic_write(self.root, path, raw)
            try:
                path.chmod(0o600)
                fd = os.open(path.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            except OSError:
                raise PanelError("transcript_storage_unavailable", "The transcript file could not be secured or synced.", 500) from None
        return reference

    def _migrate_inline_transcripts(self, doc):
        """Stage valid legacy records before the enclosing atomic state write."""
        for row in doc.get("transcripts", []):
            if not isinstance(row, dict) or not isinstance(row.get("segments"), list):
                continue
            segments, ident = row["segments"], row.get("id")
            if (not isinstance(ident, str) or not re.fullmatch(r"[a-f0-9]{24}", ident)
                    or not 1 <= len(segments) <= 2000
                    or any(not isinstance(item, dict) or set(item) != {"start_ms", "text"}
                           or not isinstance(item["start_ms"], int) or isinstance(item["start_ms"], bool)
                           or not 0 <= item["start_ms"] <= 86_400_000
                           or not isinstance(item["text"], str) or not item["text"] or len(item["text"]) > 5000
                           for item in segments)
                    or sum(len(item["text"]) for item in segments) > TRANSCRIPT_TEXT_CAP):
                continue  # preserve unfamiliar legacy data inline rather than alter it
            reference = self._store_transcript_segments(ident, segments)
            row.update(segments_ref=reference, segment_count=len(segments))
            del row["segments"]

    def _remove_transcript_file(self, ident, reference):
        if not reference:
            return True
        try:
            path = self._transcript_path(ident, reference)
            path.unlink(missing_ok=True)
            return self._sync_directory(path.parent)
        except (OSError, PanelError):
            return False

    @staticmethod
    def _sync_directory(folder):
        try:
            fd = os.open(folder, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            return True
        except OSError:
            return False

    def _remove_transcript_files(self, ident):
        """Remove this record's known and interrupted-write segment files."""
        try:
            folder = resolve_inside(self.root, ("data", "personal-crew-radar", "transcripts"))
            if not folder.exists():
                return True
            pattern = re.compile(re.escape(ident) + r"-[a-f0-9]{64}\.json")
            paths = [path for path in folder.iterdir() if pattern.fullmatch(path.name)]
            if len(paths) > 10_000:
                return False
            results = [self._remove_transcript_file(ident, path.name) for path in paths]
            return all(results)
        except (OSError, PanelError):
            return False

    def transcript_by_language(self, video_id, language=None, state=None):
        video_id = _text(video_id, "Video ID", 11, required=True)
        if not _VIDEO_ID.fullmatch(video_id):
            raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
        language = _text(language, "Language", 35) if language is not None else ""
        with lock_for(self.path):
            doc = state if isinstance(state, dict) else self._read()
            rows = [r for r in doc.get("transcripts", [])
                    if isinstance(r, dict) and r.get("video_id") == video_id
                    and (not language or str(r.get("language", "")).casefold() == language.casefold())]
            if not rows:
                raise PanelError("transcript_missing", "No transcript is saved for that video and language.", 404)
            row = sorted(rows, key=lambda item: _utc_timestamp(item.get("imported_at")), reverse=True)[0]
            return {**row, "segments": self._transcript_segments(row)}

    def transcript_search(self, video_id, query, language=None):
        query = _text(query, "Search text", 120, required=True).casefold()
        row = self.transcript_by_language(video_id, language)
        hits = []
        for segment in row.get("segments", []):
            if query in segment.get("text", "").casefold():
                ms = segment.get("start_ms", 0)
                seconds = max(0, int(ms) // 1000)
                hits.append({"start_ms": ms, "time": f"{seconds // 3600:02}:{(seconds // 60) % 60:02}:{seconds % 60:02}", "text": segment["text"]})
        source_coverage = row.get("source_coverage")
        if not isinstance(source_coverage, str) or source_coverage not in {"unknown", "partial"}:
            source_coverage = "unknown"
        return {"video_id": row["video_id"], "query": query, "matches": hits[:100], "source_coverage": source_coverage}

    def import_transcript(self, payload):
        if not isinstance(payload, dict) or set(payload) - {"video_id", "title", "language", "provenance", "source_coverage", "segments", "summary", "replace"}:
            raise PanelError("bad_transcript", "Transcript input has unsupported fields.")
        replace = payload.get("replace", False)
        if not isinstance(replace, bool):
            raise PanelError("bad_transcript", "replace must be true or false.")
        video_id = _text(payload.get("video_id"), "Video ID", 11, required=True)
        if not _VIDEO_ID.fullmatch(video_id):
            raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
        language = _text(payload.get("language"), "Language", 35, required=True)
        if not re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", language):
            raise PanelError("bad_transcript", "Language must be a short language tag such as en or es-ES.")
        provenance = payload.get("provenance")
        if not isinstance(provenance, str) or provenance not in {"user_supplied", "creator_provided", "authorized", "youtube_visible_review"}:
            raise PanelError("bad_transcript", "Choose a supported transcript source.")
        source_coverage = payload.get("source_coverage", "unknown")
        if not isinstance(source_coverage, str) or source_coverage not in {"unknown", "partial"}:
            raise PanelError("bad_transcript", "Transcript source coverage must be unknown or partial.")
        if provenance == "youtube_visible_review" and source_coverage != "partial":
            raise PanelError("bad_transcript", "Visible YouTube transcript records must be marked partial and are for manual review.")
        title = _text(payload.get("title", ""), "Video title", 300)
        summary = _text(payload.get("summary", ""), "Summary", 6000)
        segments = payload.get("segments")
        if not isinstance(segments, list) or not segments or len(segments) > 2000:
            raise PanelError("bad_transcript", "Provide between 1 and 2000 timestamped transcript segments.")
        clean_segments, total = [], 0
        for item in segments:
            if not isinstance(item, dict) or set(item) - {"start_ms", "text"}:
                raise PanelError("bad_transcript", "Each transcript segment needs only start_ms and text.")
            start_ms = item.get("start_ms")
            if not isinstance(start_ms, int) or isinstance(start_ms, bool) or not 0 <= start_ms <= 86_400_000:
                raise PanelError("bad_transcript", "Transcript timestamps must be milliseconds within one day.")
            segment_text = item.get("text")
            if isinstance(segment_text, str):
                segment_text = re.sub(r"[\r\n\t]+", " ", segment_text)
            text = _text(segment_text, "Transcript segment", 5000, required=True)
            total += len(text)
            if total > TRANSCRIPT_TEXT_CAP:
                raise PanelError("transcript_too_large", "Transcript text exceeds the 100 KB limit.", 413)
            clean_segments.append({"start_ms": start_ms, "text": text})
        clean_segments.sort(key=lambda segment: segment["start_ms"])
        stamp = _now()
        ident = hashlib.sha256(f"{video_id}:{language.casefold()}".encode()).hexdigest()[:24]
        record = {"id": ident, "video_id": video_id, "title": title, "language": language,
                  "provenance": provenance, "source_coverage": source_coverage, "summary": summary, "segments": clean_segments, "imported_at": stamp}
        old_reference = None
        def change(doc):
            nonlocal old_reference
            if ident in doc.get("transcript_cleanup_pending", []):
                raise PanelError("transcript_cleanup_pending", "Finish deleting the previous transcript's private files before importing it again.", 409)
            self._migrate_inline_transcripts(doc)
            rows = doc.setdefault("transcripts", [])
            old = next((row for row in rows if isinstance(row, dict) and row.get("id") == ident), None)
            if old is None and len(rows) >= TRANSCRIPT_MAX:
                raise PanelError("too_many_transcripts", "The saved transcript limit has been reached.", 409)
            if old is not None:
                fields = ("video_id", "title", "provenance", "summary")
                if (all(old.get(field) == record[field] for field in fields)
                        and self._transcript_segments(old) == clean_segments
                        and old.get("source_coverage", "unknown") == source_coverage
                        and str(old.get("language", "")).casefold() == language.casefold()):
                    return {"id": ident, "video_id": video_id, "language": old.get("language"),
                            "segment_count": len(clean_segments), "source_coverage": source_coverage, "imported_at": old.get("imported_at"), "unchanged": True}
                if not replace:
                    raise PanelError("transcript_exists", "A transcript for this video and language already exists. Confirm replacement before saving changes.", 409)
                old_reference = old.get("segments_ref")
            reference = self._store_transcript_segments(ident, clean_segments)
            stored = {key: value for key, value in record.items() if key != "segments"}
            stored.update(segments_ref=reference, segment_count=len(clean_segments))
            rows[:] = [row for row in rows if not isinstance(row, dict) or row.get("id") != ident]
            rows.append(stored)
            return {"id": ident, "video_id": video_id, "language": language, "segment_count": len(clean_segments), "source_coverage": source_coverage, "imported_at": stamp}
        with lock_for(self.path):
            result = self._mutate(change)
            current = next((row for row in self._read().get("transcripts", [])
                            if isinstance(row, dict) and row.get("id") == ident), None)
            if old_reference and current and current.get("segments_ref") != old_reference:
                if not self._sync_directory(self.path.parent) or not self._remove_transcript_file(ident, old_reference):
                    result["storage_cleanup"] = "pending"
            return result

    @staticmethod
    def transcript_source_hash(row):
        material = {key: row.get(key) for key in ("video_id", "language", "title", "segments")}
        material["source_coverage"] = row.get("source_coverage", "unknown")
        return hashlib.sha256(json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def save_transcript_draft(self, video_id, language, source_hash, summary, coverage):
        if not isinstance(source_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", source_hash):
            raise PanelError("bad_transcript", "Invalid transcript source fingerprint.")
        summary = _text(summary, "Draft summary", 1200, required=True)
        if coverage not in {"full", "excerpt"}:
            raise PanelError("bad_transcript", "Invalid summary coverage.")
        ident = hashlib.sha256(f"{video_id}:{language.casefold()}".encode()).hexdigest()[:24]
        def change(doc):
            row = next((r for r in doc.setdefault("transcripts", []) if isinstance(r, dict) and r.get("id") == ident), None)
            hydrated = {**row, "segments": self._transcript_segments(row)} if row is not None else None
            if hydrated is None or self.transcript_source_hash(hydrated) != source_hash:
                raise PanelError("transcript_changed", "The transcript changed while its summary was generated; try again.", 409)
            row.update(draft_summary=summary, draft_coverage=coverage, draft_source_hash=source_hash, draft_at=_now())
            return {"id": ident, "draft_summary": summary, "draft_coverage": coverage,
                    "source_coverage": row.get("source_coverage", "unknown"), "draft_at": row["draft_at"]}
        return self._mutate(change)

    def delete_transcript(self, transcript_id):
        transcript_id = _text(transcript_id, "Transcript ID", 24, required=True)
        if not re.fullmatch(r"[a-f0-9]{24}", transcript_id):
            raise PanelError("bad_transcript", "Use a saved transcript ID.")
        def change(doc):
            rows = doc.setdefault("transcripts", [])
            before = len(rows)
            rows[:] = [row for row in rows if not isinstance(row, dict) or row.get("id") != transcript_id]
            pending = doc.setdefault("transcript_cleanup_pending", [])
            if len(rows) == before and transcript_id not in pending:
                raise PanelError("transcript_missing", "That saved transcript is no longer available.", 404)
            if transcript_id not in pending:
                if len(pending) >= TRANSCRIPT_MAX:
                    raise PanelError("transcript_cleanup_full", "Retry pending transcript cleanup before deleting more records.", 409)
                pending.append(transcript_id)
            return {"id": transcript_id, "deleted": True}
        with lock_for(self.path):
            result = self._mutate(change)
            if not self._sync_directory(self.path.parent) or not self._remove_transcript_files(transcript_id):
                result["storage_cleanup"] = "pending"
            else:
                def clear(doc):
                    pending = doc.setdefault("transcript_cleanup_pending", [])
                    pending[:] = [ident for ident in pending if ident != transcript_id]
                self._mutate(clear)
            return result

    def report(self, name):
        name = _text(name, "Report file", 180, required=True)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.html", name):
            raise PanelError("bad_report", "Choose a report from the saved history.")
        try:
            path = resolve_inside(self.root, ("data", "ai-radar", name))
        except PanelError:
            raise PanelError("report_missing", "That saved report is no longer available.", 404) from None
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        except FileNotFoundError:
            raise PanelError("report_missing", "That saved report is no longer available.", 404) from None
        except OSError:
            raise PanelError("report_unavailable", "That saved report could not be read safely.", 409) from None
        try:
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise PanelError("report_invalid", "That report is not a regular file.", 409)
                if info.st_size > 5_000_000:
                    raise PanelError("report_too_large", "That report is too large to preview.", 413)
                raw = stream.read(5_000_001)
        except OSError:
            raise PanelError("report_unavailable", "That saved report could not be read safely.", 409) from None
        if len(raw) > 5_000_000:
            raise PanelError("report_too_large", "That report is too large to preview.", 413)
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise PanelError("report_invalid", "That report is not valid UTF-8.", 409) from None
        return {"file": name, "content": content}

    def _youtube_channel_check_times(self):
        """Read committed per-channel scan times; old or unreadable state is unknown."""
        try:
            path = resolve_inside(self.root, ("data", "personal-crew-radar", "youtube-upload-state.json"))
            with lock_for(path):
                fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
                with os.fdopen(fd, "rb") as stream:
                    info = os.fstat(stream.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size > 5_000_000:
                        return {}
                    raw = stream.read(5_000_001)
            if len(raw) > 5_000_000:
                return {}
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                return {}
            formats = data.get("tab_checked_at", {})
            formats = formats if isinstance(formats, dict) else {}
            sources = {"videos": data.get("channel_checked_at", {}),
                       "shorts": formats.get("shorts", {}), "streams": formats.get("streams", {})}
            return {tab: {key: value for key, value in times.items()
                          if isinstance(key, str) and isinstance(value, str) and len(value) <= 40 and _utc_timestamp(value) > 0}
                    for tab, times in sources.items() if isinstance(times, dict)}
        except (OSError, ValueError, UnicodeDecodeError, PanelError):
            return {}

    def youtube(self, channels):
        doc = self._read()
        meta = doc["youtube"]
        try:
            with lock_for(channels.path):
                channel_doc, _ = channels._read(write_seed=False)
        except PanelError:
            channel_doc = {"channels": []}
        rows = []
        tracked = meta.get("tracked") if isinstance(meta.get("tracked"), dict) else {}
        groups = meta.get("groups") if isinstance(meta.get("groups"), list) else []
        aliases = self._channel_alias_map()
        check_times = self._youtube_channel_check_times()
        for ch in channel_doc.get("channels", []):
            if not isinstance(ch, dict):
                continue
            identities = []
            for identity in (ch.get("channel_id"), ch.get("handle")):
                try:
                    identities.append(self._channel_key(identity))
                except PanelError:
                    continue
            if not identities:
                continue
            key = next((identity for identity in identities if CHANNEL_RE.fullmatch(identity)), identities[0])
            alias_keys = list(dict.fromkeys([key, *identities,
                                             *(alias for alias, canonical in aliases.items() if canonical == key)]))
            local_rows = [tracked.get(identity) for identity in alias_keys
                          if isinstance(tracked.get(identity), dict)]
            local = next((entry for entry in local_rows if entry.get("group")), {})
            rows.append({**ch, "radar_key": key, "tracked": any(entry.get("tracked") is True for entry in local_rows),
                         "group": local.get("group") or "", "subscription": "not_checked",
                         "bell": "manual", "muted": self._is_muted(meta, "channel", key, aliases)})
        known = {row["radar_key"] for row in rows}
        for key, local in tracked.items():
            canonical = aliases.get(key, key)
            if canonical in known or not isinstance(local, dict) or not local.get("tracked"):
                continue
            is_id = bool(CHANNEL_RE.fullmatch(canonical))
            rows.append({"radar_key": canonical, "channel_id": canonical if is_id else None,
                         "handle": None if is_id else canonical, "url":
                         f"https://www.youtube.com/channel/{canonical}" if is_id else f"https://www.youtube.com/{canonical}",
                         "name": local.get("name") or canonical, "tracked": True,
                         "group": local.get("group") or "", "subscription": "not_checked",
                         "bell": "manual", "muted": self._is_muted(meta, "channel", canonical, aliases)})
        for row in rows:
            canonical = row["radar_key"]
            latest = {}
            for tab in ("videos", "shorts", "streams"):
                stamps = [stamp for key, stamp in check_times.get(tab, {}).items() if aliases.get(key, key) == canonical]
                latest[tab] = max(stamps, key=_utc_timestamp) if stamps else None
            row["last_tab_checks"] = latest
            row["last_videos_check"] = latest["videos"]
        try:
            matrix_path = resolve_inside(self.root, ("skills", "ai-radar", "references", "youtube-capabilities.json"))
            matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, PanelError):
            matrix = {"capabilities": []}
        discoveries = meta.get("discoveries", [])
        if not isinstance(discoveries, list):
            discoveries = []
        native_transactions = meta.get("execution_transactions", [])
        if not isinstance(native_transactions, list):
            native_transactions = []
        result = {"channels": rows, "groups": groups, "filters": meta.get("filters", []),
                "mutes": meta.get("mutes", []), "review": meta.get("review", []),
                "account_actions": meta.get("account_actions", [])[:300] if isinstance(meta.get("account_actions"), list) else [],
                "native_transactions": [{"id": item.get("id"), "status": item.get("status"),
                    "action": item.get("intent", {}).get("action"), "account": item.get("intent", {}).get("account"),
                    "target_label": item.get("intent", {}).get("target_label"), "target": item.get("intent", {}).get("target"),
                    "finished_at": item.get("finished_at"),
                    **({"digest": item.get("digest")} if item.get("status") == "partial" and item["intent"].get("action") == "playlist_move" else {}),
                    "source_label": item["intent"]["current"].get("source_label") if item["intent"].get("action") == "playlist_move" and isinstance(item["intent"].get("current"), dict) else None,
                    "source_id": item["intent"]["current"].get("source_id") if item["intent"].get("action") == "playlist_move" and isinstance(item["intent"].get("current"), dict) else None,
                    "video_id": item["intent"]["current"].get("video_id") if item["intent"].get("action") == "playlist_move" and isinstance(item["intent"].get("current"), dict) else None,
                    "recoverable": bool(item.get("operation_space")) and (item.get("status") == "uncertain" or item.get("lease_version") == 1)}
                    for item in native_transactions if isinstance(item, dict) and isinstance(item.get("intent"), dict)
                    and item.get("status") in {"executing", "uncertain", "partial"}][:100],
                "upload_alerts": meta.get("upload_alerts", [])[:100] if isinstance(meta.get("upload_alerts"), list) else [],
                "discoveries": [{**row, "muted": self._is_muted(meta, "channel", row.get("key") or row.get("id"), aliases)}
                                for row in discoveries[:100] if isinstance(row, dict)],
                "account_status": "not_checked", "capabilities": matrix.get("capabilities", []),
                "views": ["Discover", "Library", "Review changes"],
                "notes": ["Account state is not checked until you request an account read.",
                          "Watch Later, history, notification bells and recommendation feedback use YouTube's native interface."]}
        result["jobs"] = self.jobs(state=doc)
        return result

    def record_channel_discoveries(self, rows, filter_name="", topic=""):
        """Persist bounded public channel search results with stable IDs."""
        if not isinstance(rows, list) or len(rows) > 200:
            raise PanelError("bad_discoveries", "A discovery run can contain at most 200 channels.")
        filter_name = _text(filter_name, "Saved filter name", 60)
        topic = _text(topic, "Topic", 120)
        stamp = _now()
        normalized = []
        for item in rows:
            if not isinstance(item, dict):
                continue
            ident = item.get("id") or item.get("channelId")
            try:
                key = self._channel_key(ident)
            except PanelError:
                continue
            title = _text(item.get("title") or key, "Channel name", 180, required=True)
            description = _text(item.get("description") or "", "Channel description", 1200)
            url = _public_url(item.get("url") or f"https://www.youtube.com/channel/{key}")
            if not url:
                continue
            normalized.append({"id": key, "key": key, "name": title, "description": description,
                               "url": url, "filter": filter_name, "topic": topic,
                               "published_at": _text(item.get("publishedAt") or "", "Published date", 40),
                               "incomplete": item.get("incomplete") is True,
                               "discovered_at": stamp})
        def change(doc):
            yt = doc.setdefault("youtube", {})
            saved = yt.setdefault("discoveries", [])
            dismissed = set(yt.setdefault("dismissed_discoveries", []))
            by_id = {row.get("id"): row for row in saved if isinstance(row, dict) and row.get("id")}
            added = 0
            for row in normalized:
                if row["id"] in dismissed:
                    continue
                old = by_id.get(row["id"])
                if old:
                    # Preserve the first discovery timestamp while refreshing its source/title.
                    row["discovered_at"] = old.get("discovered_at") or stamp
                else:
                    added += 1
                by_id[row["id"]] = row
            yt["discoveries"] = sorted(by_id.values(), key=lambda row: _utc_timestamp(row.get("discovered_at")), reverse=True)[:500]
            return {"saved": len(normalized), "new": added, "total": len(yt["discoveries"])}
        return self._mutate(change)

    @staticmethod
    def _is_muted(yt, kind, key, aliases=None):
        aliases = aliases or {}
        canonical = aliases.get(key, key)
        return any(m.get("kind") == kind and aliases.get(m.get("key"), m.get("key")) == canonical and m.get("active") is True
                   for m in (yt.get("mutes") or []) if isinstance(m, dict))

    def tracking(self, raw_key, enabled, raw_name=""):
        key = self._channel_key(raw_key)
        aliases = self._channel_alias_map()
        key = aliases.get(key, key)
        if not isinstance(enabled, bool):
            raise PanelError("bad_input", "tracked must be true or false.")
        name = _text(raw_name, "Channel name", 120)
        def change(doc):
            tracked = doc["youtube"].setdefault("tracked", {})
            keys = {key, *(alias for alias, canonical in aliases.items() if canonical == key)}
            for alias in keys:
                entry = tracked.setdefault(alias, {})
                entry["tracked"] = enabled
                if name:
                    entry["name"] = name
                entry.setdefault("group", "")
                entry["updated_at"] = _now()
            return {"key": key, "tracked": enabled}
        return self._mutate(change)

    def group(self, raw_key, raw_group):
        key = self._channel_key(raw_key)
        aliases = self._channel_alias_map()
        key = aliases.get(key, key)
        group = _text(raw_group, "Group", 60)
        def change(doc):
            yt = doc["youtube"]
            groups = yt.setdefault("groups", [])
            if group and group not in groups:
                if len(groups) >= GROUP_MAX:
                    raise PanelError("too_many_groups", "The local topic group limit has been reached.", 409)
                groups.append(group)
            tracked = yt.setdefault("tracked", {})
            keys = {key, *(alias for alias, canonical in aliases.items() if canonical == key)}
            for alias in keys:
                entry = tracked.setdefault(alias, {})
                entry["group"] = group
                entry["updated_at"] = _now()
            return {"key": key, "group": group}
        return self._mutate(change)

    def mute(self, raw_kind, raw_target, raw_title="", raw_reason=""):
        kind = raw_kind if raw_kind in ("channel", "video") else None
        if not kind:
            raise PanelError("bad_input", "Mute target must be a channel or video.")
        target = _text(raw_target, "Target", 2048, required=True)
        if kind == "channel":
            key = self._channel_key(target)
            key = self._channel_alias_map().get(key, key)
        else:
            key = self._video_key(target)
        aliases = self._channel_alias_map() if kind == "channel" else {}
        title = _text(raw_title, "Title", 240)
        reason = _text(raw_reason, "Reason", 400)
        def change(doc):
            yt = doc["youtube"]
            mutes = yt.setdefault("mutes", [])
            existing = next((m for m in mutes if isinstance(m, dict) and m.get("kind") == kind
                             and (aliases.get(m.get("key"), m.get("key"))
                                  if kind == "channel" else m.get("key")) == key), None)
            if existing:
                existing.update(active=True, title=title, reason=reason, updated_at=_now())
            else:
                if len(mutes) >= MUTE_MAX:
                    raise PanelError("too_many_mutes", "The local mute limit has been reached.", 409)
                mutes.append({"kind": kind, "key": key, "title": title, "reason": reason,
                              "active": True, "updated_at": _now()})
            if kind == "video":
                for alert in yt.setdefault("upload_alerts", []):
                    if isinstance(alert, dict) and alert.get("video_id") == key:
                        alert.update(status="muted", notification_status="suppressed", reviewed_at=_now())
            return {"kind": kind, "key": key, "active": True, "effect": "muted_in_radar_only"}
        return self._mutate(change)

    def unmute(self, raw_kind, raw_target):
        kind = raw_kind if raw_kind in ("channel", "video") else None
        if not kind:
            raise PanelError("bad_input", "Mute target must be a channel or video.")
        key = self._channel_key(raw_target) if kind == "channel" else self._video_key(raw_target)
        aliases = self._channel_alias_map() if kind == "channel" else {}
        if kind == "channel":
            key = aliases.get(key, key)
        def change(doc):
            for mute in doc["youtube"].get("mutes", []):
                mute_key = aliases.get(mute.get("key"), mute.get("key")) if kind == "channel" else mute.get("key")
                if mute.get("kind") == kind and mute_key == key:
                    mute.update(active=False, updated_at=_now())
            if kind == "video":
                for alert in doc["youtube"].setdefault("upload_alerts", []):
                    if isinstance(alert, dict) and alert.get("video_id") == key and alert.get("status") == "muted":
                        alert.update(status="new", reviewed_at=_now())
            return {"kind": kind, "key": key, "active": False}
        return self._mutate(change)

    def save_filter(self, raw_name, spec):
        name = _text(raw_name, "Filter name", 60, required=True)
        supported = {"query", "type"}
        if not isinstance(spec, dict) or set(spec) - supported:
            raise PanelError("bad_filter", "Only visible-search query and result type can be saved; structured filters are not verified in Ego Lite.")
        query = _text(spec.get("query", ""), "Filter query", 200, required=True)
        result_type = spec.get("type", "video")
        if result_type not in ("video", "channel", "playlist"):
            raise PanelError("bad_filter", "Filter type must be video, channel or playlist.")
        cleaned = {"query": query, "type": result_type}
        def change(doc):
            filters = doc["youtube"].setdefault("filters", [])
            stable_id = hashlib.sha256(name.casefold().encode()).hexdigest()[:16]
            record = next((f for f in filters if f.get("id") == stable_id), None)
            if record is None and len(filters) >= FILTER_MAX:
                raise PanelError("too_many_filters", "The saved filter limit has been reached.", 409)
            record = {"id": stable_id, "name": name, "filters": cleaned, "updated_at": _now()}
            filters[:] = [f for f in filters if f.get("id") != stable_id] + [record]
            return record
        return self._mutate(change)

    def delete_filter(self, filter_id):
        filter_id = _text(filter_id, "Filter ID", 40, required=True)
        def change(doc):
            rows = doc["youtube"].setdefault("filters", [])
            before = len(rows)
            rows[:] = [row for row in rows if not isinstance(row, dict) or row.get("id") != filter_id]
            if len(rows) == before:
                raise PanelError("filter_missing", "That saved filter is no longer available.", 404)
            return {"id": filter_id, "deleted": True}
        return self._mutate(change)

    def dismiss_discovery(self, raw_key):
        key = self._channel_key(raw_key)
        def change(doc):
            yt = doc["youtube"]
            rows = yt.setdefault("discoveries", [])
            before = len(rows)
            rows[:] = [row for row in rows if not isinstance(row, dict) or (row.get("key") or row.get("id")) != key]
            if len(rows) == before:
                raise PanelError("discovery_missing", "That saved discovery is no longer available.", 404)
            dismissed = yt.setdefault("dismissed_discoveries", [])
            if key not in dismissed:
                dismissed.append(key)
                if len(dismissed) > 2000:
                    del dismissed[:-2000]
            return {"key": key, "dismissed": True}
        return self._mutate(change)

    def record_upload_alerts(self, items, *, initial_status="new"):
        if not isinstance(items, list) or len(items) > 100:
            raise PanelError("bad_upload_alerts", "An upload scan can contain at most 100 alerts.")
        if initial_status not in {"new", "reviewed", "candidate"}:
            raise PanelError("bad_upload_alerts", "Initial upload status must be new, reviewed or a candidate.")
        stamp = _now()
        aliases = self._channel_alias_map()
        normalized = []
        promotion_ids = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            video_id = _text(item.get("video_id"), "Video ID", 11, required=True)
            if not _VIDEO_ID.fullmatch(video_id):
                raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
            if item.get("promote_candidate") is True:
                promotion_ids.add(video_id)
            channel_value = item.get("channel_id") or ""
            channel_id = self._channel_key(channel_value) if channel_value else ""
            channel_id = aliases.get(channel_id, channel_id)
            highlights = item.get("highlights", [])
            if not isinstance(highlights, list) or len(highlights) > 12:
                highlights = []
            record = {"video_id": video_id, "channel_id": channel_id,
                "title": _text(item.get("title") or video_id, "Video title", 240, required=True),
                "url": "https://www.youtube.com/watch?v=" + video_id,
                "published_at": _text(item.get("published_at") or "", "Published date", 40),
                "observed_age": _text(item.get("observed_age") or "", "Visible age", 300),
                "highlights": [_text(text, "Upload highlight", 500) for text in highlights if isinstance(text, str)][:12]}
            if initial_status == "candidate":
                record.update(reference_checked_at=_text(item.get("reference_checked_at") or "", "Previous check", 80),
                              before_anchor=item.get("before_anchor") is True,
                              comparison_tab=item.get("comparison_tab") if isinstance(item.get("comparison_tab"), str)
                              and item.get("comparison_tab") in {"videos", "shorts", "streams"} else "")
            normalized.append(record)
        def change(doc):
            rows = doc["youtube"].setdefault("upload_alerts", [])
            active_mutes = {mute.get("key") for mute in doc["youtube"].setdefault("mutes", [])
                            if isinstance(mute, dict) and mute.get("kind") == "video" and mute.get("active") is True}
            muted_channels = {aliases.get(mute.get("key"), mute.get("key"))
                              for mute in doc["youtube"].setdefault("mutes", [])
                              if isinstance(mute, dict) and mute.get("kind") == "channel" and mute.get("active") is True}
            by_video = {row.get("video_id"): row for row in rows if isinstance(row, dict) and row.get("video_id")}
            added_ids, alertable_ids = [], []
            for item in normalized:
                old = by_video.get(item["video_id"])
                status = old.get("status", initial_status) if old else initial_status
                notification_status = old.get("notification_status") if old else None
                if (old and status == "candidate" and initial_status == "new"
                        and item["video_id"] in promotion_ids and notification_status == "suppressed"):
                    status, notification_status = "new", "pending"
                if notification_status not in {"pending", "uncertain", "sent", "suppressed"}:
                    # Existing pre-outbox "new" alerts have already passed
                    # through the old notification path; do not replay them.
                    notification_status = "pending" if old is None and status == "new" else "sent" if status == "new" else "suppressed"
                record = {**(old or {}), **item, "discovered_at": old.get("discovered_at", stamp) if old else stamp,
                          "status": status, "notification_status": notification_status}
                if item["video_id"] in active_mutes:
                    record.update(status="muted", notification_status="suppressed")
                if item["channel_id"] and aliases.get(item["channel_id"], item["channel_id"]) in muted_channels:
                    record.update(status="muted", notification_status="suppressed")
                if old is None:
                    added_ids.append(item["video_id"])
                if record["status"] == "new" and record["notification_status"] == "pending":
                    alertable_ids.append(item["video_id"])
                by_video[item["video_id"]] = record
            all_rows = sorted(by_video.values(), key=_upload_alert_time, reverse=True)
            pending = [row for row in all_rows if row.get("status") == "candidate" or
                       (row.get("status") == "new" and row.get("notification_status") in {"pending", "uncertain"})]
            if len(pending) > 100:
                raise PanelError("upload_outbox_full", "Review pending upload alerts before scanning more uploads.", 409)
            kept = pending + [row for row in all_rows if row not in pending][:100 - len(pending)]
            rows[:] = sorted(kept, key=_upload_alert_time, reverse=True)
            return {"added": len(added_ids), "added_ids": added_ids,
                    "alertable_ids": list(dict.fromkeys(alertable_ids)), "total": len(rows)}
        return self._mutate(change)

    def upload_candidates(self):
        """Return unresolved candidates for a later evidence-based recheck."""
        rows = self._read().get("youtube", {}).get("upload_alerts", [])
        return {row["video_id"]: dict(row) for row in rows
                if isinstance(row, dict) and row.get("status") == "candidate"
                and isinstance(row.get("video_id"), str) and _VIDEO_ID.fullmatch(row["video_id"])}

    def pending_upload_alerts(self):
        aliases = self._channel_alias_map()
        def change(doc):
            yt = doc["youtube"]
            mutes = yt.setdefault("mutes", [])
            muted_videos = {row.get("key") for row in mutes
                            if isinstance(row, dict) and row.get("kind") == "video" and row.get("active") is True}
            muted_channels = {aliases.get(row.get("key"), row.get("key")) for row in mutes
                              if isinstance(row, dict) and row.get("kind") == "channel" and row.get("active") is True}
            pending = []
            for row in yt.setdefault("upload_alerts", []):
                if not isinstance(row, dict) or row.get("status") != "new" or row.get("notification_status") != "pending":
                    continue
                channel_id = row.get("channel_id")
                if row.get("video_id") in muted_videos or (channel_id and aliases.get(channel_id, channel_id) in muted_channels):
                    row.update(status="muted", notification_status="suppressed", reviewed_at=_now())
                    continue
                pending.append(dict(row))
            return pending
        return self._mutate(change)

    def reserve_upload_notifications(self, video_ids):
        """Persist an uncertain delivery attempt before any external send."""
        if not isinstance(video_ids, list) or len(video_ids) > 8:
            raise PanelError("bad_upload_alerts", "Reserve at most eight notification IDs at once.")
        ids = list(dict.fromkeys(_text(item, "Video ID", 11, required=True) for item in video_ids))
        if any(not _VIDEO_ID.fullmatch(item) for item in ids):
            raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
        attempt = secrets.token_hex(12)
        aliases = self._channel_alias_map()
        def change(doc):
            yt = doc["youtube"]
            mutes = yt.setdefault("mutes", [])
            muted_videos = {row.get("key") for row in mutes if isinstance(row, dict)
                            and row.get("kind") == "video" and row.get("active") is True}
            muted_channels = {aliases.get(row.get("key"), row.get("key")) for row in mutes if isinstance(row, dict)
                              and row.get("kind") == "channel" and row.get("active") is True}
            reserved = []
            by_id = {row.get("video_id"): row for row in yt.setdefault("upload_alerts", []) if isinstance(row, dict)}
            for ident in ids:
                row = by_id.get(ident)
                if not row or row.get("status") != "new" or row.get("notification_status") != "pending":
                    continue
                channel = row.get("channel_id")
                if ident in muted_videos or (channel and aliases.get(channel, channel) in muted_channels):
                    row.update(status="muted", notification_status="suppressed", reviewed_at=_now())
                    continue
                row.update(notification_status="uncertain", notification_attempt=attempt, notification_attempted_at=_now())
                reserved.append(dict(row))
            return {"attempt": attempt, "items": reserved}
        return self._mutate(change)

    def mark_upload_alerts_notified(self, video_ids, *, attempt=None):
        if not isinstance(video_ids, list) or len(video_ids) > 100:
            raise PanelError("bad_upload_alerts", "At most 100 notification IDs can be recorded at once.")
        ids = list(dict.fromkeys(_text(item, "Video ID", 11, required=True) for item in video_ids))
        if any(not _VIDEO_ID.fullmatch(item) for item in ids):
            raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
        stamp = _now()
        def change(doc):
            changed = []
            for row in doc["youtube"].setdefault("upload_alerts", []):
                if not isinstance(row, dict):
                    continue
                eligible = (row.get("notification_status") == "pending" if attempt is None else
                            row.get("notification_status") == "uncertain" and row.get("notification_attempt") == attempt)
                if row.get("video_id") in ids and row.get("status") == "new" and eligible:
                    row.update(notification_status="sent", notified_at=stamp)
                    row.pop("notification_attempt", None)
                    changed.append(row["video_id"])
            return {"notified": changed}
        return self._mutate(change)

    def review_upload_alert(self, video_id, status):
        video_id = _text(video_id, "Video ID", 11, required=True)
        if not _VIDEO_ID.fullmatch(video_id) or status not in {"new", "reviewed", "muted", "notification_confirmed", "notification_retry"}:
            raise PanelError("bad_upload_review", "Choose a valid upload review action.")
        def change(doc):
            rows = doc["youtube"].setdefault("upload_alerts", [])
            row = next((item for item in rows if isinstance(item, dict) and item.get("video_id") == video_id), None)
            if row is None:
                raise PanelError("upload_missing", "That upload alert is no longer available.", 404)
            if status in {"notification_confirmed", "notification_retry"}:
                if row.get("notification_status") != "uncertain" or row.get("status") != "new":
                    raise PanelError("notification_not_uncertain", "This notification is no longer awaiting delivery review.", 409)
                row["notification_status"] = "sent" if status == "notification_confirmed" else "pending"
                row["notification_reviewed_at"] = _now()
                row.pop("notification_attempt", None)
                return {"video_id": video_id, "status": row["status"], "notification_status": row["notification_status"]}
            mutes = doc["youtube"].setdefault("mutes", [])
            mute = next((item for item in mutes if isinstance(item, dict) and item.get("kind") == "video" and item.get("key") == video_id), None)
            if status == "muted":
                if mute:
                    mute.update(active=True, title=row.get("title", ""), reason="Muted from upload alerts", updated_at=_now())
                else:
                    if len(mutes) >= MUTE_MAX:
                        raise PanelError("too_many_mutes", "The local mute limit has been reached.", 409)
                    mutes.append({"kind": "video", "key": video_id, "title": row.get("title", ""),
                                  "reason": "Muted from upload alerts", "active": True, "updated_at": _now()})
            elif status in {"new", "reviewed"} and mute:
                mute.update(active=False, updated_at=_now())
            previous_status = row.get("status")
            row["status"], row["reviewed_at"] = status, _now()
            if status == "new" and previous_status == "candidate":
                row["notification_status"] = "pending"
            if status != "new" and row.get("notification_status") in {"pending", "uncertain"}:
                row["notification_status"] = "suppressed"
            return {"video_id": video_id, "status": status}
        if status in {"notification_confirmed", "notification_retry"}:
            with lock_for(self.root / "data" / "personal-crew-radar" / "lane-youtube_uploads.lock"):
                return self._mutate(change)
        return self._mutate(change)

    def review_feedback(self, raw_kind, raw_target, action, proposed=False):
        """Record a native YouTube feedback suggestion; never click it remotely."""
        if (raw_kind not in ("channel", "video")
                or (raw_kind == "video" and action != "not_interested")
                or (raw_kind == "channel" and action != "dont_recommend_channel")):
            raise PanelError("bad_input", "Choose an exact supported YouTube feedback action.")
        target = self._channel_key(raw_target) if raw_kind == "channel" else _text(raw_target, "Video ID", 11, required=True)
        if raw_kind == "video" and not _VIDEO_ID.fullmatch(target):
            raise PanelError("bad_video", "Use an 11-character YouTube video ID.")
        if not isinstance(proposed, bool):
            raise PanelError("bad_input", "proposed must be true or false.")
        def change(doc):
            rows = doc["youtube"].setdefault("review", [])
            rid = hashlib.sha256(f"{raw_kind}:{target}:{action}".encode()).hexdigest()[:20]
            if not any(r.get("id") == rid for r in rows if isinstance(r, dict)) and len(rows) >= 500:
                resolved = next((index for index, row in enumerate(rows)
                                 if isinstance(row, dict) and row.get("status") != "proposed"), None)
                if resolved is None:
                    raise PanelError("too_many_review_items", "Review changes are full; apply or remove resolved items first.", 409)
                rows.pop(resolved)
            rows[:] = [r for r in rows if not isinstance(r, dict) or r.get("id") != rid]
            rows.append({"id": rid, "kind": raw_kind, "target": target, "action": action,
                         "status": "proposed" if proposed else "reported_by_owner",
                         "updated_at": _now(), "method": "native_youtube"})
            return rows[-1]
        return self._mutate(change)

    def record_youtube_action(self, action, target_url, proposed):
        """Save one exact Ego Lite handoff as pending; this is never an execution receipt."""
        action = _text(action, "YouTube action", 40, required=True)
        if not re.fullmatch(r"[a-z_]{3,40}", action):
            raise PanelError("bad_input", "YouTube action name is invalid.")
        target_url = _public_url(target_url)
        if not target_url or (urllib.parse.urlsplit(target_url).hostname or "").lower().rstrip(".") not in {"youtube.com", "www.youtube.com"}:
            raise PanelError("bad_input", "The review target must be a public YouTube URL.")
        if not isinstance(proposed, dict) or len(proposed) > 12:
            raise PanelError("bad_input", "The proposed YouTube change is invalid.")
        safe_proposed = {}
        for key, value in proposed.items():
            if not isinstance(key, str) or not re.fullmatch(r"[a-z_]{1,40}", key):
                raise PanelError("bad_input", "The proposed YouTube change has an invalid field.")
            if isinstance(value, str):
                if key == "description":
                    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value.replace("\r\n", "\n").replace("\r", "\n")).strip()
                    if len(cleaned) > 5000:
                        raise PanelError("bad_input", "description is too long (maximum 5000 characters).")
                    safe_proposed[key] = cleaned
                else:
                    safe_proposed[key] = _text(value, key, 500, required=False)
            elif isinstance(value, (bool, int)):
                safe_proposed[key] = value
            else:
                raise PanelError("bad_input", "The proposed YouTube change contains an unsupported value.")
        def change(doc):
            rows = doc["youtube"].setdefault("account_actions", [])
            old = next((row for row in rows if isinstance(row, dict) and row.get("status") == "pending"
                        and row.get("action") == action and row.get("target_url") == target_url
                        and row.get("proposed") == safe_proposed), None)
            if old:
                return dict(old)
            ident = secrets.token_hex(12)
            if len(rows) >= 300:
                resolved = next((i for i, row in enumerate(rows) if isinstance(row, dict) and row.get("status") != "pending"), None)
                if resolved is None:
                    raise PanelError("too_many_review_items", "YouTube account review is full; review or dismiss pending actions first.", 409)
                rows.pop(resolved)
            row = {"id": ident, "action": action, "target_url": target_url,
                   "proposed": safe_proposed, "status": "pending", "method": "ego_lite_handoff",
                   "created_at": _now(), "updated_at": _now()}
            if action == "playlist_move":
                row["move_stage"] = "awaiting_copy"
            rows.append(row)
            return dict(row)
        return self._mutate(change)

    def review_youtube_action(self, ident, status):
        ident = _text(ident, "YouTube action review ID", 24, required=True)
        if not re.fullmatch(r"[a-f0-9]{24}", ident) or status not in {"copy_reported", "destination_reported", "owner_reported", "skipped"}:
            raise PanelError("bad_input", "Choose a saved YouTube action and a valid review step.")
        def change(doc):
            rows = doc["youtube"].setdefault("account_actions", [])
            row = next((item for item in rows if isinstance(item, dict) and item.get("id") == ident), None)
            if row is None:
                raise PanelError("youtube_action_missing", "That YouTube review action is no longer saved.", 404)
            if row.get("status") != "pending":
                raise PanelError("youtube_action_resolved", "This review is already resolved.", 409)
            if row.get("action") == "playlist_move":
                stage = row.get("move_stage", "awaiting_copy")
                expected = {"copy_reported": "awaiting_copy", "destination_reported": "copy_reported", "owner_reported": "destination_reported"}
                if status in expected:
                    if stage == status:
                        return {k: row.get(k) for k in ("id", "action", "target_url", "status", "move_stage", "updated_at")}
                    if stage != expected[status]:
                        raise PanelError("youtube_move_out_of_order", "Record the copy and destination check before marking the move complete.", 409)
                    row["move_stage"] = "source_removal_reported" if status == "owner_reported" else status
            elif status in {"copy_reported", "destination_reported"}:
                raise PanelError("bad_input", "Those review steps apply only to playlist moves.")
            if status in {"owner_reported", "skipped"}:
                row["status"] = status
            row["updated_at"] = _now()
            return {k: row.get(k) for k in ("id", "action", "target_url", "status", "move_stage", "updated_at")}
        return self._mutate(change)

    def _networking_queue_status(self):
        """Report a bounded queued proposal count without consuming the inbox."""
        try:
            path = resolve_inside(self.root, ("data", "personal-crew-radar", "networking-inbox.json"))
            with lock_for(path):
                fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
                with os.fdopen(fd, "rb") as stream:
                    info = os.fstat(stream.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size > 100_000:
                        return {"status": "unavailable", "count": None}
                    raw = stream.read(100_001)
            if len(raw) > 100_000:
                return {"status": "unavailable", "count": None}
            data = json.loads(raw.decode("utf-8"))
            self.validate_people_candidates(data, maximum=200)
            return {"status": "pending" if data else "empty", "count": len(data)}
        except FileNotFoundError:
            return {"status": "empty", "count": 0}
        except (OSError, ValueError, TypeError, OverflowError, UnicodeDecodeError, PanelError):
            return {"status": "unavailable", "count": None}

    def people(self):
        doc = self._read()
        rows = doc["people"].get("candidates") if isinstance(doc["people"].get("candidates"), list) else []
        safe = []
        for row in rows:
            if not isinstance(row, dict) or not row.get("id") or row.get("category") not in CATEGORIES:
                continue
            source = _public_url(row.get("source_url"))
            profile = _public_url(row.get("profile_url"), linkedin=True) if row.get("profile_url") else None
            public_identity = self._github_identity_url(row.get("public_identity_url")) if row.get("public_identity_url") else None
            if not source:
                continue
            safe.append({"id": row["id"], "name": _text(row.get("name", ""), "Name", 120),
                         "category": row["category"], "mini_bio": _text(row.get("mini_bio", ""), "Bio", 1200),
                         "bio_is_legacy_draft": (str(row.get("mini_bio", "")).startswith("Local summary of public source metadata")
                                                 and "local summary (" in str(row.get("source_note", ""))),
                         "local_summary_draft": _text(row.get("local_summary_draft", ""), "Local summary draft", 700),
                         "topic": row.get("topic") if row.get("topic") in {"research paper", "code repository or tool", "AI model release", "AI engineering technique", "career or learning", "other"} else None,
                         "fit": _text(row.get("fit", ""), "Fit", 900),
                         "starter": _text(row.get("starter", ""), "Conversation starter", 500),
                         "source_url": source, "profile_url": profile,
                         "public_identity_url": public_identity,
                         "public_identity_status": "provided_unverified" if public_identity else "unavailable",
                         "decision": row.get("decision") if row.get("decision") in DECISIONS else "new",
                         "source_note": _text(row.get("source_note", ""), "Source note", 250),
                         "discovered_at": row.get("discovered_at"), "profile_status": "provided_unverified" if profile else "unavailable"})
        safe.sort(key=lambda row: _utc_timestamp(row.get("discovered_at")), reverse=True)
        # Older imports may already contain multiple IDs for the same sourced
        # identity. Flag them for review without merging records or decisions.
        by_key = {}
        for row in safe:
            for key in self._person_dedup_keys(row):
                by_key.setdefault(key, []).append(row)
        for row in safe:
            matches = {}
            for key in self._person_dedup_keys(row):
                for other in by_key.get(key, []):
                    if other["id"] != row["id"]:
                        matches[other["id"]] = {field: other[field] for field in ("id", "name", "decision", "source_url")}
            row["possible_duplicates"] = list(matches.values())[:8]
            row["possible_duplicate_count"] = len(matches)
        fresh = [row for row in safe if row["decision"] == "new"]
        saved = [row for row in safe if row["decision"] == "saved"]
        resolved = [row for row in safe if row["decision"] in {"skipped", "already_connected"}]
        return {"candidates": fresh, "saved": saved, "resolved": resolved,
                "archived_count": self._people_archive_count(), "queued_proposals": self._networking_queue_status(), "limit": 6,
                "categories": [{"id": "applied_ai_peer", "label": "Applied AI peers"},
                               {"id": "career_contact", "label": "Career contacts"},
                               {"id": "research_collaborator", "label": "Research collaborators"}],
                "policy": "Public-source research only. No LinkedIn feed/profile scraping and no invitations are sent here.",
                "jobs": self.jobs(state=doc)}

    def _people_archive_rows(self):
        archive_leaf = self.root / "data" / "personal-crew-radar" / "people-archive.json"
        if archive_leaf.is_symlink():
            raise PanelError("unsafe_archive", "The people archive is a symlink.", 409)
        try:
            path = resolve_inside(self.root, ("data", "personal-crew-radar", "people-archive.json"))
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        except FileNotFoundError:
            return []
        except PanelError as exc:
            raise PanelError("unsafe_archive", "The people archive path is unsafe.", 409) from exc
        except OSError:
            raise PanelError("archive_invalid", "The private people archive is unavailable.", 409) from None
        try:
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise PanelError("archive_invalid", "The people archive must be a regular file.", 409)
                if info.st_size > 8_000_000:
                    raise PanelError("archive_too_large", "The private people archive exceeds its size limit.", 413)
                raw = stream.read(8_000_001)
            if len(raw) > 8_000_000:
                raise PanelError("archive_too_large", "The private people archive exceeds its size limit.", 413)
            payload = json.loads(raw.decode("utf-8"))
            rows = payload.get("candidates", []) if isinstance(payload, dict) else []
            if not isinstance(rows, list):
                raise PanelError("archive_invalid", "The private people archive is invalid.", 409)
            return [row for row in rows if isinstance(row, dict)]
        except PanelError:
            raise
        except (OSError, UnicodeDecodeError, ValueError):
            raise PanelError("archive_invalid", "The private people archive is invalid.", 409) from None

    def _people_archive_count(self):
        return len(self._people_archive_rows())

    def archive_people(self, candidate_ids):
        if not isinstance(candidate_ids, list) or not 1 <= len(candidate_ids) <= 100:
            raise PanelError("bad_archive", "Archive between one and 100 resolved people at a time.")
        ids = []
        for value in candidate_ids:
            ident = _text(value, "Candidate ID", 24, required=True)
            if not re.fullmatch(r"[a-f0-9]{24}", ident):
                raise PanelError("bad_archive", "Use saved candidate IDs.")
            if ident not in ids:
                ids.append(ident)
        with lock_for(self.path):
            doc = self._read()
            archived = self._people_archive_rows()
            rows = doc["people"].setdefault("candidates", [])
            archived_ids = {row.get("id") for row in archived if isinstance(row, dict)}
            resolved = {row.get("id"): row for row in rows if isinstance(row, dict)
                        and row.get("decision") in {"skipped", "already_connected"}}
            if set(ids) - archived_ids - set(resolved):
                raise PanelError("archive_unresolved", "Only currently resolved Radar candidates can be archived.", 409)
            # A crash after writing the archive but before removing state rows
            # leaves the candidate in both places. Retrying the same operation
            # reconciles that interrupted transaction without duplicating it.
            already_archived = archived_ids.intersection(ids)
            to_archive = [resolved[ident] for ident in ids if ident not in archived_ids]
            active_archived = {row.get("id") for row in rows if isinstance(row, dict)
                               and row.get("id") in ids and row.get("id") in already_archived}
            if not to_archive and not active_archived:
                return {"archived": ids, "already_archived": sorted(already_archived),
                        "count": len(ids), "archive_count": len(archived)}
            if len(archived) + len(to_archive) > PEOPLE_ARCHIVE_MAX:
                raise PanelError("archive_full", "The private people archive has reached its limit.", 409)
            new_archive = {"schema": 1, "updated_at": _now(), "candidates": [*archived, *to_archive]}
            encoded = (json.dumps(new_archive, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
            if len(encoded) > 8_000_000:
                raise PanelError("archive_too_large", "The people archive would exceed its size limit.", 413)
            archive_dir = resolve_inside(self.root, ("data", "personal-crew-radar"))
            archive_dir.mkdir(parents=True, exist_ok=True)
            resolve_inside(self.root, ("data", "personal-crew-radar"))
            archive_path = resolve_inside(self.root, ("data", "personal-crew-radar", "people-archive.json"))
            try:
                archive_dir.chmod(0o700)
            except OSError:
                raise PanelError("archive_permissions", "Private people archive permissions could not be enforced.", 500) from None
            atomic_write(self.root, archive_path, encoded)
            try:
                archive_path.chmod(0o600)
            except OSError:
                raise PanelError("archive_permissions", "Private people archive permissions could not be enforced.", 500) from None
            remove_ids = set(ids)
            rows[:] = [row for row in rows if not isinstance(row, dict) or row.get("id") not in remove_ids]
            self._write(doc)
            return {"archived": ids, "already_archived": sorted(already_archived),
                    "count": len(ids), "archive_count": len(new_archive["candidates"])}

    def validate_people_candidates(self, candidates, *, maximum=6):
        """Validate and normalize full candidate cards before any inbox commit."""
        if not isinstance(candidates, list) or len(candidates) > maximum:
            raise PanelError("bad_candidates", f"Import at most {maximum} candidate cards at once.")
        normalized = []
        for item in candidates:
            if not isinstance(item, dict) or set(item) - {"name", "category", "topic", "mini_bio", "local_summary_draft", "fit", "starter", "source_url", "profile_url", "public_identity_url", "source_note"}:
                raise PanelError("bad_candidate", "A candidate card has unsupported fields.")
            name = _text(item.get("name"), "Name", 120, required=True)
            category = item.get("category")
            if category not in CATEGORIES:
                raise PanelError("bad_candidate", "Each candidate must use an approved Radar category.")
            topic = item.get("topic")
            if topic is not None and topic not in {"research paper", "code repository or tool", "AI model release", "AI engineering technique", "career or learning", "other"}:
                raise PanelError("bad_candidate", "The candidate topic must use a supported Laya label.")
            source = _public_url(item.get("source_url"))
            if not source:
                raise PanelError("bad_candidate", "Each candidate needs a public HTTPS source link.")
            profile = item.get("profile_url")
            if profile and not _public_url(profile, linkedin=True):
                raise PanelError("bad_candidate", "Profile links must be HTTPS LinkedIn URLs.")
            public_identity = self._github_identity_url(item.get("public_identity_url")) if item.get("public_identity_url") else None
            if item.get("public_identity_url") and not public_identity:
                raise PanelError("bad_candidate", "Public identity links must be exact HTTPS GitHub profile URLs.")
            ident = self.candidate_id(name, source)
            normalized.append({"id": ident, "name": name, "category": category,
                "topic": topic,
                "mini_bio": _text(item.get("mini_bio", ""), "Bio", 1200, required=True),
                "local_summary_draft": _text(item.get("local_summary_draft", ""), "Local summary draft", 700),
                "fit": _text(item.get("fit", ""), "Fit", 900, required=True),
                "starter": _text(item.get("starter", ""), "Conversation starter", 500, required=True),
                "source_url": source, "profile_url": _public_url(profile, linkedin=True) if profile else None,
                "public_identity_url": public_identity,
                "source_note": _text(item.get("source_note", ""), "Source note", 250)})
        return normalized

    @staticmethod
    def _person_record_key(row):
        ident = row.get("id")
        if isinstance(ident, str) and ident:
            return ident
        raw = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
        return "legacy:" + hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _github_identity_url(value):
        """Accept only a clean, one-segment github.com profile URL."""
        safe = _public_url(value)
        if not safe:
            return None
        try:
            parsed = urllib.parse.urlsplit(safe)
        except ValueError:
            return None
        if (parsed.hostname != "github.com" or parsed.port not in (None, 443)
                or parsed.query or parsed.fragment
                or not re.fullmatch(r"/[A-Za-z0-9-]{1,39}/?", parsed.path)):
            return None
        return "https://github.com/" + parsed.path.strip("/")

    def _person_dedup_keys(self, row):
        """Recognize legacy IDs and explicitly identified GitHub repository owners."""
        keys = set()
        try:
            keys.add("source:" + self.candidate_id(row.get("name"), row.get("source_url")))
        except (PanelError, TypeError, ValueError):
            pass
        try:
            source = urllib.parse.urlsplit(_public_url(row.get("source_url")) or "")
            parts = source.path.strip("/").split("/")
            identity = self._github_identity_url(row.get("public_identity_url"))
            owner = parts[0] if len(parts) == 2 else ""
            if (source.hostname == "github.com" and owner
                    and str(row.get("source_note") or "").startswith("GitHub public repository search")
                    and (str(row.get("name") or "").casefold() == owner.casefold()
                         or (identity and identity.rsplit("/", 1)[-1].casefold() == owner.casefold()))):
                keys.add("github-owner:" + owner.casefold())
        except (TypeError, ValueError):
            pass
        return keys

    def import_people(self, candidates):
        """Import a bounded set of public-source candidate cards with stable IDs."""
        normalized = self.validate_people_candidates(candidates, maximum=6)
        now = datetime.now(ZoneInfo("Europe/Madrid"))
        week = (now.date().fromordinal(now.date().toordinal() - now.weekday())).isoformat()
        stamp = now.isoformat(timespec="seconds")
        def change(doc):
            rows = doc["people"].setdefault("candidates", [])
            archived = self._people_archive_rows()
            existing_ids = ({row.get("id") for row in rows if isinstance(row, dict)}
                            | {row.get("id") for row in archived if row.get("id")})
            existing_keys = set().union(*(self._person_dedup_keys(row) for row in [*rows, *archived]
                                          if isinstance(row, dict)))
            weekly_rows = {}
            for row in [*rows, *archived]:
                if isinstance(row, dict) and row.get("week") == week:
                    weekly_rows.setdefault(self._person_record_key(row), row)
            existing_week = len(weekly_rows)
            weekly_room = max(0, 6 - existing_week)
            unique_new = []
            seen_new = set()
            preview_keys = set(existing_keys)
            for row in normalized:
                keys = self._person_dedup_keys(row)
                if row["id"] not in existing_ids and row["id"] not in seen_new and not keys.intersection(preview_keys):
                    unique_new.append(row["id"])
                    seen_new.add(row["id"])
                    preview_keys.update(keys)
            if len(rows) + min(len(unique_new), weekly_room) > PEOPLE_MAX:
                raise PanelError("too_many_candidates", "The private candidate history is full; archive resolved candidates before importing more.", 409)
            added, duplicate, deferred = [], [], []
            for row in normalized:
                keys = self._person_dedup_keys(row)
                if row["id"] in existing_ids or keys.intersection(existing_keys):
                    duplicate.append(row["id"])
                    continue
                if existing_week >= 6:
                    if row["id"] not in deferred:
                        deferred.append(row["id"])
                    continue
                record = {**row, "decision": "new", "discovered_at": stamp, "week": week}
                rows.append(record)
                existing_ids.add(row["id"])
                existing_keys.update(keys)
                existing_week += 1
                added.append(row["id"])
            return {"added": added, "duplicates": duplicate, "deferred": deferred, "weekly_count": existing_week,
                    "week_start": week, "limit": 6, "limit_reached": existing_week >= 6}
        return self._mutate(change)

    def networking_context(self):
        with lock_for(self.path):
            rows = self._read().get("people", {}).get("candidates", [])
            archived = self._people_archive_rows()
            all_rows = [*rows, *archived]
            unique = {}
            for row in all_rows:
                if isinstance(row, dict):
                    unique.setdefault(self._person_record_key(row), row)
        now = datetime.now(ZoneInfo("Europe/Madrid"))
        week = (now.date().fromordinal(now.date().toordinal() - now.weekday())).isoformat()
        existing_week = sum(1 for row in unique.values() if row.get("week") == week)
        return {"existing_ids": {row.get("id") for row in unique.values() if row.get("id")},
                "existing_keys": set().union(*(self._person_dedup_keys(row) for row in unique.values())),
                "remaining": max(0, 6 - existing_week), "weekly_count": existing_week, "week_start": week}

    def person_decision(self, candidate_id, decision):
        candidate_id = _text(candidate_id, "Candidate ID", 80, required=True)
        if decision not in DECISIONS:
            raise PanelError("bad_decision", "Choose Save, Skip or Already connected.")
        def change(doc):
            rows = doc["people"].setdefault("candidates", [])
            row = next((r for r in rows if r.get("id") == candidate_id), None)
            if row is None:
                raise PanelError("candidate_missing", "That candidate is no longer in this review.", 404)
            row["decision"], row["decision_at"] = decision, _now()
            return {"id": candidate_id, "decision": decision}
        return self._mutate(change)
