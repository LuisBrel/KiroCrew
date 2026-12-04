#!/usr/bin/env python3
"""Manage the private Personal Crew Radar candidate queue.

Candidate imports are capped at six per Madrid calendar week and require public
HTTPS source links. This tool never searches LinkedIn or sends invitations.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import stat
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[3]
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))
from backend.radar import Radar  # noqa: E402
from backend.panel import Panel  # noqa: E402
from backend import youtube_ego  # noqa: E402
from backend.core import PanelError  # noqa: E402


def _read_transcript_file(path: Path) -> str:
    """Read a bounded regular file without following a final symlink."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > 150_000:
            raise PanelError("bad_transcript_file", "Use a regular transcript file under 150 KB.")
        raw = stream.read(150_001)
    if len(raw) > 150_000:
        raise PanelError("bad_transcript_file", "Use a regular transcript file under 150 KB.")
    return raw.decode("utf-8-sig")


def parse_timestamped_transcript(text: str) -> list[dict]:
    """Parse user-supplied YouTube-style timestamp lines; never invent times."""
    if re.match(r"^\s*WEBVTT(?:\s|$)", text) or re.search(r"(?m)^\s*(?:\d{2}:)?\d{2}:\d{2}[,.]\d{3}\s+-->", text):
        return parse_caption_transcript(text)
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = re.fullmatch(r"\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?(?:\s+|$)(.*)", line)
        if match:
            if rows and not rows[-1]["text"]:
                raise PanelError("bad_transcript", "Each timestamp needs transcript text.")
            parts = [int(part) for part in match.group(1).split(":")]
            if parts[-1] > 59 or (len(parts) == 3 and parts[1] > 59):
                raise PanelError("bad_transcript", "Use valid timestamps such as 1:23 or 01:02:03.")
            seconds = parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1]
            if seconds > 86400:
                raise PanelError("bad_transcript", "Transcript timestamps must be within one day.")
            rows.append({"start_ms": seconds * 1000, "text": match.group(2).strip()})
        elif rows:
            rows[-1]["text"] = (rows[-1]["text"] + " " + line).strip()
        else:
            raise PanelError("bad_transcript", "Start with a timestamp such as 0:00.")
    if not rows or any(not row["text"] for row in rows):
        raise PanelError("bad_transcript", "Each timestamp needs transcript text.")
    return rows


def parse_caption_transcript(text: str) -> list[dict]:
    """Parse supplied WebVTT/SRT cues without fetching captions or inventing times."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff\n ")
    webvtt = bool(re.match(r"^WEBVTT(?:[ \t]|\n|$)", normalized))
    blocks = re.split(r"\n[ \t]*\n", normalized.strip())
    if webvtt:
        blocks = blocks[1:]  # WEBVTT header and optional header metadata
    timestamp = r"(?:(\d{2,}):)?(\d{2}):(\d{2})[,.](\d{3})"
    timing = re.compile(r"^" + timestamp + r"\s+-->\s+" + timestamp + r"(?:\s+.*)?$")

    def millis(parts):
        hours, minutes, seconds, fraction = (int(part or 0) for part in parts)
        if minutes > 59 or seconds > 59:
            raise PanelError("bad_transcript", "Caption timestamps have invalid minutes or seconds.")
        value = ((hours * 60 + minutes) * 60 + seconds) * 1000 + fraction
        if value > 86_400_000:
            raise PanelError("bad_transcript", "Transcript timestamps must be within one day.")
        return value

    rows = []
    for block in blocks:
        lines = block.splitlines()
        if webvtt and lines and re.match(r"^(?:NOTE(?:\s|$)|STYLE\s*$|REGION\s*$)", lines[0]):
            continue
        if not lines:
            continue
        index = 0 if "-->" in lines[0] else 1
        match = timing.fullmatch(lines[index].strip()) if len(lines) > index else None
        if not match or index > 0 and (not lines[0].strip() or (not webvtt and not lines[0].strip().isdigit())):
            raise PanelError("bad_transcript", "Each caption cue needs a valid start and end timestamp.")
        start, end = millis(match.groups()[:4]), millis(match.groups()[4:])
        if end <= start:
            raise PanelError("bad_transcript", "A caption cue must end after it starts.")
        caption = html.unescape(re.sub(r"<[^>]*>", "", " ".join(lines[index + 1:])))
        caption = " ".join(caption.split())
        if not caption:
            raise PanelError("bad_transcript", "Each caption cue needs text.")
        rows.append({"start_ms": start, "text": caption})
    if not rows:
        raise PanelError("bad_transcript", "No timestamped caption cues were found.")
    return rows


def app_root() -> Path:
    configured = os.environ.get("PERSONAL_CREW_APP_ROOT", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    installed = Path.home() / ".kiro" / "crew" / "apps" / "personal-crew"
    return installed if installed.is_dir() else APP


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    imp = commands.add_parser("people-import", help="Import up to six public-source proposals")
    imp.add_argument("file", type=Path, help="JSON array of candidate cards")
    commands.add_parser("people-list", help="List the current six-card review batch")
    decide = commands.add_parser("people-decide", help="Record a review decision")
    decide.add_argument("id")
    decide.add_argument("decision", choices=("saved", "skipped", "already_connected"))
    job = commands.add_parser("job-record", help="Record one lane's manual or scheduled run")
    job.add_argument("lane", choices=("research", "youtube_uploads", "channel_discovery", "networking"))
    job.add_argument("status", choices=("success", "failed", "paused"))
    job.add_argument("--note", default="")
    commands.add_parser("jobs", help="Show the lane schedules and last successful runs")
    transcript = commands.add_parser("transcript-import", help="Import a local transcript JSON with its source")
    transcript.add_argument("file", type=Path)
    transcript.add_argument("--replace", action="store_true", help="Replace an existing transcript for the same video and language")
    text_import = commands.add_parser("transcript-import-text", help="Import timestamped text, WebVTT or SRT")
    text_import.add_argument("file", type=Path)
    text_import.add_argument("--video-id", required=True)
    text_import.add_argument("--language", required=True)
    text_import.add_argument("--provenance", required=True, choices=("user_supplied", "creator_provided", "authorized", "youtube_visible_review"))
    text_import.add_argument("--source-coverage", choices=("unknown", "partial"), default="unknown")
    text_import.add_argument("--title", default="")
    text_import.add_argument("--replace", action="store_true")
    visible = commands.add_parser("transcript-read-save", help="Read a visible YouTube transcript into private review-only records")
    visible.add_argument("video_id", help="Exact 11-character video ID")
    visible.add_argument("--language", default="und", help="Owner-reviewed language tag; defaults to und (unknown)")
    visible.add_argument("--title", default="")
    visible.add_argument("--replace", action="store_true", help="Replace the saved record for this video and language")
    search = commands.add_parser("transcript-search", help="Search saved timestamped segments")
    search.add_argument("video_id")
    search.add_argument("query")
    search.add_argument("--language", help="Search a specific saved language")
    summarize = commands.add_parser("transcript-summarize", help="Save a local model draft for a saved transcript")
    summarize.add_argument("video_id")
    summarize.add_argument("language")
    yt = commands.add_parser("youtube", help="Read or preview a YouTube action through Ego Lite and Laya")
    yt.add_argument("action", choices=sorted(youtube_ego.READS | youtube_ego.WRITES))
    yt.add_argument("--args", default="{}", help="JSON object with action arguments")
    yt.add_argument("--open", action="store_true", help="Open the exact page for owner review; never clicks account controls")
    native = commands.add_parser("youtube-native-preview", help="Read account and exact target for a future verified action; makes no account changes")
    native.add_argument("action", choices=("subscribe", "unsubscribe", "playlist_update", "playlist_add", "playlist_remove", "playlist_reorder", "playlist_copy", "playlist_move"))
    native.add_argument("--args", default="{}", help="JSON object with exact action arguments")
    apply_native = commands.add_parser("youtube-native-apply", help="Apply one supported reviewed YouTube action using its exact one-use preview")
    apply_native.add_argument("id")
    apply_native.add_argument("digest", help="Digest from the preview you reviewed")
    reconcile_native = commands.add_parser("youtube-native-reconcile", help="Read back one uncertain action without repeating the write")
    reconcile_native.add_argument("id")
    continue_native = commands.add_parser("youtube-native-continue", help="Continue a reviewed partial move after verifying both playlists")
    continue_native.add_argument("id")
    continue_native.add_argument("digest", help="Digest from the reviewed move")
    keep_copy = commands.add_parser("youtube-native-keep-copy", help="Verify both copies and close a partial move without source removal")
    keep_copy.add_argument("id")
    keep_copy.add_argument("digest", help="Digest from the reviewed move")
    commands.add_parser("youtube-list", help="List Radar's local YouTube tracking and review state")
    review = commands.add_parser("youtube-review", help="Record the outcome of a saved owner handoff")
    review.add_argument("id")
    review.add_argument("status", choices=("copy_reported", "destination_reported", "owner_reported", "skipped"),
                        help="For playlist moves, report the copy and destination check in order before completion")
    track = commands.add_parser("youtube-track", help="Track or untrack a channel locally")
    track.add_argument("key")
    track.add_argument("--name", default="")
    track.add_argument("--disable", action="store_true")
    group = commands.add_parser("youtube-group", help="Set a tracked channel's local group")
    group.add_argument("key")
    group.add_argument("group")
    mute = commands.add_parser("youtube-mute", help="Mute a video or channel in Radar")
    mute.add_argument("kind", choices=("video", "channel"))
    mute.add_argument("target")
    mute.add_argument("--title", default="")
    mute.add_argument("--reason", default="")
    unmute = commands.add_parser("youtube-unmute", help="Remove a local Radar mute")
    unmute.add_argument("kind", choices=("video", "channel"))
    unmute.add_argument("target")
    filt = commands.add_parser("youtube-filter", help="Save a local YouTube search filter")
    filt.add_argument("name")
    filt.add_argument("query")
    filt.add_argument("--type", choices=("video", "channel", "playlist"), default="video")
    remove_filter = commands.add_parser("youtube-filter-delete", help="Delete a saved filter")
    remove_filter.add_argument("id")
    dismiss = commands.add_parser("youtube-discovery-dismiss", help="Dismiss a channel discovery")
    dismiss.add_argument("key")
    upload = commands.add_parser("youtube-upload-review", help="Review a saved upload")
    upload.add_argument("video_id")
    upload.add_argument("status", choices=("new", "reviewed", "muted", "notification_confirmed", "notification_retry"))
    feedback = commands.add_parser("youtube-feedback", help="Record a native recommendation feedback proposal or owner report")
    feedback.add_argument("kind", choices=("video", "channel"))
    feedback.add_argument("target")
    feedback.add_argument("--reported", action="store_true", help="Record that the owner applied feedback in YouTube")
    args = parser.parse_args(argv)
    radar = Radar(app_root())
    try:
        if args.command == "people-import":
            if args.file.is_symlink() or not args.file.is_file() or args.file.stat().st_size > 100_000:
                parser.error("candidate file must be a regular, non-symlink file under 100 KB")
            payload = json.loads(args.file.read_text(encoding="utf-8"))
            result = radar.import_people(payload)
        elif args.command == "people-list":
            result = radar.people()
        elif args.command == "jobs":
            result = {"jobs": radar.jobs()}
        elif args.command == "job-record":
            result = radar.record_job_run(args.lane, args.status, args.note)
        elif args.command == "transcript-import":
            payload = json.loads(_read_transcript_file(args.file))
            if args.replace:
                payload["replace"] = True
            result = radar.import_transcript(payload)
        elif args.command == "transcript-import-text":
            payload = {"video_id": args.video_id, "language": args.language, "provenance": args.provenance,
                       "title": args.title, "source_coverage": args.source_coverage, "replace": args.replace,
                       "segments": parse_timestamped_transcript(_read_transcript_file(args.file))}
            result = radar.import_transcript(payload)
        elif args.command == "transcript-read-save":
            read = youtube_ego.run("transcript", {"video_id": args.video_id}, root=radar.root)
            if (not isinstance(read, dict) or read.get("ok") is not True or read.get("verified") is not True
                    or read.get("video_id") != args.video_id or read.get("complete") is not False
                    or not isinstance(read.get("segments"), list) or not read["segments"]):
                raise PanelError("ego_transcript_unverified", "The visible transcript could not be verified for this video.", 409)
            result = radar.import_transcript({"video_id": args.video_id, "title": args.title,
                "language": args.language, "provenance": "youtube_visible_review", "source_coverage": "partial",
                "segments": read["segments"], "replace": args.replace})
            result.update(provenance="youtube_visible_review", scheduled_processing="excluded",
                          language_source="unknown" if args.language.casefold() == "und" else "owner_specified")
        elif args.command == "transcript-search":
            result = radar.transcript_search(args.video_id, args.query, args.language)
        elif args.command == "transcript-summarize":
            result = Panel(radar.root).radar_transcript_summarize(args.video_id, args.language)
        elif args.command == "youtube":
            action_args = json.loads(args.args)
            result = Panel(radar.root).radar_youtube_ego(args.action, action_args, args.open)
        elif args.command == "youtube-native-preview":
            result = Panel(radar.root).radar_youtube_native_preview(args.action, json.loads(args.args))
        elif args.command == "youtube-native-apply":
            result = Panel(radar.root).radar_youtube_native_apply(args.id, args.digest)
        elif args.command == "youtube-native-reconcile":
            result = Panel(radar.root).radar_youtube_native_reconcile(args.id)
        elif args.command == "youtube-native-continue":
            result = Panel(radar.root).radar_youtube_native_continue(args.id, args.digest)
        elif args.command == "youtube-native-keep-copy":
            result = Panel(radar.root).radar_youtube_native_keep_copy(args.id, args.digest)
        elif args.command == "youtube-list":
            result = Panel(radar.root).radar_youtube()
        elif args.command == "youtube-review":
            result = radar.review_youtube_action(args.id, args.status)
        elif args.command == "youtube-track":
            result = radar.tracking(args.key, not args.disable, args.name)
        elif args.command == "youtube-group":
            result = radar.group(args.key, args.group)
        elif args.command == "youtube-mute":
            result = radar.mute(args.kind, args.target, args.title, args.reason)
        elif args.command == "youtube-unmute":
            result = radar.unmute(args.kind, args.target)
        elif args.command == "youtube-filter":
            result = radar.save_filter(args.name, {"query": args.query, "type": args.type})
        elif args.command == "youtube-filter-delete":
            result = radar.delete_filter(args.id)
        elif args.command == "youtube-discovery-dismiss":
            result = radar.dismiss_discovery(args.key)
        elif args.command == "youtube-upload-review":
            result = radar.review_upload_alert(args.video_id, args.status)
        elif args.command == "youtube-feedback":
            action = "not_interested" if args.kind == "video" else "dont_recommend_channel"
            result = radar.review_feedback(args.kind, args.target, action, not args.reported)
        else:
            result = radar.person_decision(args.id, args.decision)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": type(exc).__name__}), file=sys.stderr)
        return 2
    except Exception as exc:  # bounded local CLI; do not print candidate payload on errors
        code = getattr(exc, "code", "radar_error")
        message = getattr(exc, "message", "Radar operation failed.")
        print(json.dumps({"ok": False, "error": code, "message": message}), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
