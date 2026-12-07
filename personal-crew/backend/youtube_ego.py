"""YouTube UI bridge: Ego Lite pages selected and executed through local Laya.

Reads return only visible-page rows and a bounded local summary. Account writes
are prepared in the visible Ego Lite browser and handed to the user; this
module never clicks a YouTube account control and never calls a Google API.
"""
from __future__ import annotations

import json
import re
import secrets
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, parse_qs

from .core import APP_ROOT, PanelError

_CHANNEL = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
_VIDEO = re.compile(r"^[A-Za-z0-9_-]{11}$")
_PLAYLIST = re.compile(r"^[A-Za-z0-9_-]{2,64}$")
_HANDLE = re.compile(r"^@?[A-Za-z0-9._-]{3,30}$")
_TEXT = re.compile(r"[\x00-\x1f\x7f]")
READS = {"account", "subscriptions", "playlists", "playlist_items", "search", "video", "video_date", "transcript", "channel_videos",
         "channel", "channel_advice", "watch_later", "liked", "history", "open_playlist", "open_saved_target"}
WRITES = {"subscribe", "unsubscribe", "playlist_create", "playlist_add", "playlist_update",
          "playlist_delete", "playlist_remove", "playlist_reorder", "playlist_move", "playlist_copy", "rate",
          "bell_settings", "not_interested", "dont_recommend_channel"}
_KEYS = {
    "account": set(), "subscriptions": {"max"}, "playlists": {"max", "all"},
    "playlist_items": {"playlist_id", "max"},
    "search": {"query", "type", "max", "channel_id", "published_after", "published_before",
                "duration", "caption", "event_type", "order"},
    "video": {"video_id", "t"}, "video_date": {"video_id"}, "transcript": {"video_id"}, "channel_videos": {"target", "limit", "tab"},
    "channel": {"target"}, "watch_later": set(), "liked": set(), "history": set(),
    "channel_advice": {"target", "goal"},
    "open_playlist": {"playlist_id"},
    "open_saved_target": {"target_url"},
    "subscribe": {"channel"}, "unsubscribe": {"channel", "subscription_id"},
    "playlist_create": {"title", "description", "privacy"},
    "playlist_add": {"playlist_id", "video_id"},
    "playlist_update": {"playlist_id", "title", "description", "privacy"},
    "playlist_delete": {"playlist_id"}, "playlist_remove": {"playlist_id", "item_id", "video_id"},
    "playlist_reorder": {"playlist_id", "item_id", "video_id", "position"},
    "playlist_move": {"source_playlist_id", "destination_playlist_id", "item_id", "video_id"},
    "playlist_copy": {"source_playlist_id", "destination_playlist_id", "item_id", "video_id"},
    "rate": {"video_id", "rating"},
    "bell_settings": {"channel"}, "not_interested": {"target"}, "dont_recommend_channel": {"channel"},
}


def _text(value: Any, field: str, limit: int, *, required: bool = True, multiline: bool = False) -> str:
    if not isinstance(value, str):
        raise PanelError("bad_input", f"{field} must be text.")
    if multiline:
        value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value.replace("\r\n", "\n").replace("\r", "\n")).strip()
    else:
        value = _TEXT.sub("", value).strip()
    if (required and not value) or len(value) > limit:
        raise PanelError("bad_input", f"{field} is empty or exceeds {limit} characters.")
    return value


def _id(args: dict, field: str, pattern: re.Pattern, limit: int = 64) -> str:
    value = _text(args.get(field, ""), field, limit)
    if not pattern.fullmatch(value):
        raise PanelError("bad_input", f"{field} is not a valid YouTube identifier.")
    return value


def _builder(root: Path):
    tools = root / "vendor-skills" / "ego-browser" / "tools" / "sites"
    if not tools.is_dir():
        raise PanelError("youtube_unavailable", "The Ego Lite YouTube site pack is unavailable.", 503)
    import sys
    path = str(tools)
    if path not in sys.path:
        sys.path.insert(0, path)
    import urls  # type: ignore[import-not-found]
    return urls


def _channel_url(target: str, root: Path, tab: str = "videos") -> str:
    urls = _builder(root)
    target = _text(target, "channel", 40)
    if tab not in ("videos", "shorts", "streams"):
        raise PanelError("bad_input", "Channel tab must be videos, shorts or streams.")
    if _CHANNEL.fullmatch(target):
        return "https://www.youtube.com/channel/" + target + "/" + tab
    if not _HANDLE.fullmatch(target):
        raise PanelError("bad_input", "channel must be a YouTube channel ID or @handle.")
    return urls.yt_channel(target, tab)


def _route(action: str, args: dict, root: Path) -> tuple[str, str]:
    urls = _builder(root)
    if action == "account":
        return urls.yt_feed("home"), "Review the currently signed-in YouTube account page."
    if action == "subscriptions":
        return "https://www.youtube.com/feed/channels", "Review the visible YouTube subscriptions page."
    if action == "playlists":
        return urls.yt_feed("playlists"), "Review the visible YouTube playlist library page."
    if action == "watch_later":
        return urls.yt_feed("watch_later"), "Review the visible YouTube Watch Later page."
    if action == "liked":
        return urls.yt_feed("liked"), "Review the visible YouTube liked videos page."
    if action == "history":
        return urls.yt_feed("history"), "Review the visible YouTube watch history page."
    if action == "open_playlist":
        return urls.yt_playlist(_id(args, "playlist_id", _PLAYLIST)), "Review this exact YouTube playlist."
    if action == "open_saved_target":
        target = _text(args.get("target_url", ""), "target_url", 2048)
        try:
            parsed = urlsplit(target)
            port = parsed.port
        except ValueError:
            raise PanelError("bad_input", "Saved review target is not a validated YouTube page.") from None
        query = parse_qs(parsed.query)
        if (parsed.scheme != "https" or parsed.hostname not in {"www.youtube.com", "youtube.com"}
                or parsed.username or parsed.password or port not in (None, 443)
                or not (re.fullmatch(r"/@[A-Za-z0-9._-]{3,30}(?:/(?:videos|shorts|streams))?", parsed.path)
                        or re.fullmatch(r"/channel/UC[A-Za-z0-9_-]{22}(?:/(?:videos|shorts|streams))?", parsed.path)
                        or re.fullmatch(r"/shorts/[A-Za-z0-9_-]{11}/?", parsed.path)
                        or parsed.path == "/watch" and len(query.get("v", [])) == 1 and _VIDEO.fullmatch(query["v"][0])
                        or parsed.path == "/playlist" and len(query.get("list", [])) == 1 and _PLAYLIST.fullmatch(query["list"][0])
                        or parsed.path in {"/feed/channels", "/feed/playlists", "/feed/history"})):
            raise PanelError("bad_input", "Saved review target is not a validated YouTube page.")
        return target, "Review the exact saved YouTube target page."
    if action == "playlist_items":
        return urls.yt_playlist(_id(args, "playlist_id", _PLAYLIST)), "Review the visible videos on this playlist page."
    if action == "search":
        query = _text(args.get("query", ""), "query", 300)
        unsupported = [key for key in ("channel_id", "published_after", "published_before", "duration",
                                        "caption", "event_type", "order") if args.get(key) not in (None, "")]
        if unsupported:
            raise PanelError("ego_filter_unavailable",
                "Ego Lite can review visible YouTube search results, but these structured filters are not verified in the current UI: "
                + ", ".join(unsupported) + ". Remove them and rerun the visible search.", 422)
        return urls.yt_search(query), "Review the current YouTube search results page."
    if action in {"video", "video_date", "rate", "transcript"}:
        video_id = _id(args, "video_id", _VIDEO, 11)
        return urls.yt_watch(video_id, t=args.get("t") if action == "video" else None), "Review the exact YouTube video page " + video_id + "."
    if action == "channel_advice":
        return _channel_url(_text(args.get("target", ""), "target", 40), root), _text(args.get("goal", ""), "goal", 300)
    if action in {"channel_videos", "channel", "subscribe", "bell_settings", "dont_recommend_channel"}:
        target = _text(args.get("target") if action in {"channel_videos", "channel"} else args.get("channel", ""), "channel", 40)
        tab = args.get("tab", "videos") if action == "channel_videos" else "videos"
        return _channel_url(target, root, tab), "Review the exact YouTube channel " + target + " " + tab + " page."
    if action == "not_interested":
        target = _id(args, "target", _VIDEO, 11)
        return urls.yt_watch(target), "Identify video " + target + "; apply Not interested from its recommendation card menu in YouTube."
    if action == "unsubscribe":
        target = _text(args.get("channel", ""), "channel", 40)
        return _channel_url(target, root), "Review the exact YouTube channel before unsubscribing."
    if action == "playlist_create":
        return urls.yt_feed("playlists"), "Review the YouTube playlist library before creating the " + args["privacy"] + " playlist: " + args["title"] + "."
    if action == "playlist_add" or action in {"playlist_update", "playlist_delete", "playlist_remove", "playlist_reorder"}:
        return urls.yt_playlist(_id(args, "playlist_id", _PLAYLIST)), "Review the exact YouTube playlist target."
    if action in {"playlist_move", "playlist_copy"}:
        return urls.yt_playlist(_id(args, "source_playlist_id", _PLAYLIST)), "Review the source playlist and item before copying to destination " + _id(args, "destination_playlist_id", _PLAYLIST) + "."
    raise PanelError("bad_action", "This YouTube control is not available in Personal Crew Radar.", 404)


def _validate(action: str, args: dict, apply: bool) -> dict:
    if action not in READS | WRITES:
        raise PanelError("bad_action", "This YouTube control is not available in Personal Crew Radar.", 404)
    if not isinstance(args, dict):
        raise PanelError("bad_input", "YouTube action arguments must be an object.")
    allowed = set(_KEYS[action])
    if action in WRITES:
        allowed.add("owner_channel_id")  # Display-only context; never treated as account proof.
    if set(args) - allowed:
        raise PanelError("bad_input", "YouTube action arguments contain unsupported fields.")
    out = dict(args)
    if action == "channel_advice":
        if apply:
            raise PanelError("bad_input", "Advice is review-only and cannot apply an action.")
        out["target"] = _text(out.get("target", ""), "target", 40)
        out["goal"] = _text(out.get("goal", ""), "goal", 300)
    if action in {"search", "subscriptions", "playlists", "playlist_items"} and "max" in out:
        if not isinstance(out["max"], int) or isinstance(out["max"], bool) or not 1 <= out["max"] <= 50:
            raise PanelError("bad_input", "max must be between 1 and 50.")
    if action == "playlists" and "all" in out:
        if not isinstance(out["all"], bool):
            raise PanelError("bad_input", "all must be a boolean.")
        if out["all"]:
            raise PanelError("ego_filter_unavailable", "Ego Lite reads only the visible page; a complete playlist list is unavailable.", 422)
    if action == "search":
        if out.get("type", "video") not in {"video", "channel", "playlist"}:
            raise PanelError("bad_input", "type must be video, channel or playlist.")
        unsupported = [key for key in ("channel_id", "published_after", "published_before", "duration",
                                        "caption", "event_type", "order") if out.get(key) not in (None, "")]
        if unsupported:
            raise PanelError("ego_filter_unavailable",
                "Ego Lite can review visible YouTube search results, but these structured filters are not verified in the current UI: "
                + ", ".join(unsupported) + ". Remove them and rerun the visible search.", 422)
    if action == "channel_videos":
        out["target"] = _text(out.get("target", ""), "target", 40)
        out["tab"] = out.get("tab", "videos")
        if out["tab"] not in ("videos", "shorts", "streams"):
            raise PanelError("bad_input", "Channel tab must be videos, shorts or streams.")
        out["limit"] = out.get("limit", 5)
        if not isinstance(out["limit"], int) or isinstance(out["limit"], bool) or not 1 <= out["limit"] <= 25:
            raise PanelError("bad_input", "limit must be between 1 and 25.")
    if action == "video" and "t" in out:
        if not isinstance(out["t"], int) or isinstance(out["t"], bool) or not 0 <= out["t"] <= 86_400:
            raise PanelError("bad_input", "t must be a timestamp from 0 to 86400 seconds.")
    if action in {"channel", "subscribe", "bell_settings", "dont_recommend_channel"}:
        out["channel"] = _text(out.get("target") if action == "channel" else out.get("channel", ""), "channel", 40)
    if action == "not_interested":
        out["target"] = _id(out, "target", _VIDEO, 11)
    if action in {"subscribe", "unsubscribe"}:
        out["channel"] = _text(out.get("channel", ""), "channel", 40)
        if action == "unsubscribe" and out.get("subscription_id"):
            # Ego's native UI requires channel context; opaque API subscription IDs are unusable here.
            _text(out["subscription_id"], "subscription_id", 128)
    if action == "playlist_create":
        out["title"] = _text(out.get("title", ""), "title", 120)
        out["description"] = _text(out.get("description", ""), "description", 5000, required=False, multiline=True)
        out["privacy"] = out.get("privacy", "private")
        if out["privacy"] not in {"private", "unlisted", "public"}:
            raise PanelError("bad_input", "privacy must be private, unlisted or public.")
    if action == "playlist_update":
        if not any(key in out for key in ("title", "description", "privacy")):
            raise PanelError("bad_input", "Specify at least one playlist field to update.")
        for key in ("title", "description"):
            if key in out:
                out[key] = _text(out[key], key, 5000 if key == "description" else 120, required=False, multiline=key == "description")
        if "privacy" in out and out["privacy"] not in {"private", "unlisted", "public"}:
            raise PanelError("bad_input", "privacy must be private, unlisted or public.")
    if action in {"playlist_add", "playlist_remove", "playlist_reorder", "playlist_copy", "playlist_move"}:
        if "video_id" in out:
            out["video_id"] = _id(out, "video_id", _VIDEO, 11)
    if "item_id" in out:
        out["item_id"] = _text(out["item_id"], "item_id", 128)
    if action == "playlist_reorder" and not (out.get("item_id") or out.get("video_id")):
        raise PanelError("bad_input", "Specify the playlist item or video to reorder.")
    if action in {"playlist_remove", "playlist_copy", "playlist_move"} and not (out.get("item_id") or out.get("video_id")):
        raise PanelError("bad_input", "Specify the playlist item or video to review.")
    if action == "playlist_reorder":
        pos = out.get("position")
        if pos not in ("top", "bottom") and (not isinstance(pos, int) or isinstance(pos, bool) or not 0 <= pos <= 9999):
            raise PanelError("bad_input", "position must be top, bottom or a nonnegative integer.")
    if action == "rate" and out.get("rating") not in {"like", "dislike", "none"}:
        raise PanelError("bad_input", "rating must be like, dislike or none.")
    if action == "playlist_add":
        _id(out, "playlist_id", _PLAYLIST)
        _id(out, "video_id", _VIDEO, 11)
    if action == "playlist_update" or action in {"playlist_delete", "playlist_remove", "playlist_reorder"}:
        _id(out, "playlist_id", _PLAYLIST)
    if action in {"playlist_copy", "playlist_move"}:
        _id(out, "source_playlist_id", _PLAYLIST)
        _id(out, "destination_playlist_id", _PLAYLIST)
        if out["source_playlist_id"] == out["destination_playlist_id"]:
            raise PanelError("bad_input", "Source and destination playlists must be different.")
    if action in {"video", "rate"}:
        _id(out, "video_id", _VIDEO, 11)
    return out


def _run_laya(goal: str, url: str, *, apply: bool, root: Path, transcript: bool = False, video_date: bool = False, channel_filter: bool = False,
              advisory_only: bool = False) -> dict:
    launcher = root / "skills" / "personal-crew" / "scripts" / "laya.sh"
    if not launcher.is_file():
        raise PanelError("youtube_unavailable", "The shared Laya launcher is unavailable.", 503)
    space = "Personal Crew · YouTube " + secrets.token_hex(8)
    command = "ego-handoff" if apply else "ego-read"
    argv = [str(launcher), command, "--goal", goal, "--url", url, "--space", space]
    if transcript:
        argv.append("--youtube-transcript")
    if video_date:
        argv.append("--youtube-video-date")
    if channel_filter:
        argv.append("--youtube-channel-filter")
    if advisory_only:
        argv.append("--advisory-only")
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=180, check=False)
    except subprocess.TimeoutExpired:
        if apply:
            raise PanelError("ego_handoff_uncertain", "Ego Lite timed out while opening the page. Check the open space before retrying; Radar did not click a YouTube control.", 409) from None
        raise PanelError("ego_timeout", "The Ego Lite YouTube step timed out. Check the visible page before trying again.", 504) from None
    except OSError:
        raise PanelError("youtube_unavailable", "The shared Laya/Ego Lite launcher could not start.", 503) from None
    try:
        result = json.loads(done.stdout or "{}")
    except ValueError:
        result = {}
    if not isinstance(result, dict):
        result = {}
    if done.returncode != 0 or result.get("ok") is not True:
        if isinstance(result, dict) and result.get("handoff_attempted") is True:
            if result.get("handed_off") is True:
                message = "Ego Lite handed the page to you for review. Check the open space before continuing; Radar did not click a YouTube control."
                suggestion = result.get("suggestion")
                if (isinstance(suggestion, dict) and suggestion.get("unverified") is True
                        and isinstance(suggestion.get("label"), str)):
                    try:
                        label = _text(suggestion["label"], "suggestion", 180, required=True)
                        message += " Unverified Inkling suggestion from the earlier page snapshot: " + label + ". Verify it yourself."
                    except PanelError:
                        pass
                if advisory_only and "Unverified Inkling suggestion" not in message:
                    message += " No suggestion was available; review the page yourself."
                raise PanelError("ego_handoff_required", message, 409)
            raise PanelError("ego_handoff_uncertain", "Ego Lite attempted to hand off the page, but confirmation was lost. Check the open space before retrying; Radar did not click a YouTube control.", 409)
        reason = str(result.get("reason") or result.get("error") or "ego_read_failed")[:80]
        if not apply and reason in {"ego_router_conflict", "ego_not_connected", "ego_preflight_unavailable"}:
            messages = {
                "ego_router_conflict": "Ego Lite stopped because unmanaged browser skill links bypass the managed router. Review and repair the links using the Ego Lite preflight before retrying.",
                "ego_not_connected": "Ego Lite did not respond to its connection check. Open Ego Lite and check its connection before retrying.",
                "ego_preflight_unavailable": "Ego Lite did not pass its safety preflight. Check the managed router and installation before retrying.",
            }
            raise PanelError(reason, messages[reason], 409)
        if reason == "youtube_handoff_pending":
            raise PanelError("ego_handoff_pending", "A Personal Crew YouTube page is still handed to you in Ego Lite. Finish that handoff before starting another YouTube step.", 409)
        if reason == "handoff_state_unavailable":
            raise PanelError("ego_handoff_state_unavailable", "Ego Lite could not check for an outstanding YouTube handoff, so no new page was opened.", 409)
        if reason == "youtube_channel_tab_unavailable":
            raise PanelError("ego_channel_tab_unavailable", "YouTube did not visibly select the requested channel tab. Its uploads were not scanned; the channel may not offer that tab.", 409)
        if apply and (not isinstance(result, dict) or result.get("handoff_attempted") is not False):
            raise PanelError("ego_handoff_uncertain", "Ego Lite returned no conclusive handoff receipt. Check the open space before retrying; Radar did not click a YouTube control.", 409)
        raise PanelError("ego_page_unavailable", "Ego Lite could not verify the requested YouTube page (" + reason + "). No account change was made.", 409)
    if apply and (result.get("verified") is not True or result.get("handed_off") is not True):
        raise PanelError("ego_handoff_uncertain", "Ego Lite did not confirm the page handoff. Check the open space before retrying; Radar did not click a YouTube control.", 409)
    if not apply and result.get("verified") is not True:
        raise PanelError("ego_read_unverified", "Ego Lite did not verify the requested page; no read result was accepted.", 409)
    return result


def native_observation(url: str, kind: str, *, root: Path = APP_ROOT, guard_space: str | None = None) -> dict:
    """Read a fresh exact-target account observation through Ego Lite."""
    launcher = root / "skills" / "personal-crew" / "scripts" / "laya.sh"
    argv = [str(launcher), "ego-read", "--youtube-native-probe", kind,
            "--goal", "Review the exact current YouTube page.", "--url", url,
            "--space", "Personal Crew · YouTube native " + secrets.token_hex(8)]
    if guard_space is not None:
        argv += ["--youtube-native-guard-space", guard_space]
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=180, check=False)
        receipt = json.loads(done.stdout or "{}")
    except (OSError, subprocess.TimeoutExpired, ValueError):
        raise PanelError("youtube_native_unavailable", "The Ego Lite account preview could not be verified.", 409) from None
    if not isinstance(receipt, dict):
        raise PanelError("youtube_native_unavailable", "The Ego Lite account preview was invalid.", 409)
    if receipt.get("handoff_attempted") is True:
        raise PanelError("ego_handoff_required", "Ego Lite handed the page to you for review. Check the open space before continuing.", 409)
    if receipt.get("reason") == "prior_browser_space_active":
        raise PanelError("youtube_reconcile_busy", "The earlier Ego Lite operation is still open; finish reviewing that space before rechecking.", 409)
    observed = receipt.get("observation")
    if (done.returncode != 0 or receipt.get("ok") is not True or receipt.get("verified") is not True
            or receipt.get("url") != url or not isinstance(observed, dict)
            or set(observed) != {"account", "label", "state"}):
        raise PanelError("youtube_native_unavailable", "The account, target, or current state could not be verified.", 409)
    return observed


def native_intent(action: str, args: dict, *, root: Path = APP_ROOT) -> dict:
    """Build a reviewable intent only from a fresh signed-in Ego page probe."""
    if action not in {"subscribe", "unsubscribe", "playlist_update", "playlist_add", "playlist_remove", "playlist_reorder", "playlist_copy", "playlist_move"}:
        raise PanelError("youtube_native_unavailable", "This action has no native execution protocol.", 422)
    clean = _validate(action, args, False)
    if action in {"playlist_copy", "playlist_move"}:
        if set(clean) - {"source_playlist_id", "destination_playlist_id", "video_id", "owner_channel_id"} or not clean.get("video_id"):
            raise PanelError("youtube_native_unavailable", "Specify an exact source, destination and video ID for copying.", 422)
        source = native_observation(_route("open_playlist", {"playlist_id": clean["source_playlist_id"]}, root)[0], "playlist_items", root=root)
        destination = native_observation(_route("open_playlist", {"playlist_id": clean["destination_playlist_id"]}, root)[0], "playlist_items", root=root)
        if source.get("account") != destination.get("account"):
            raise PanelError("youtube_native_unavailable", "The signed-in account changed between playlist reads.", 409)
        src, dst, video = source.get("state"), destination.get("state"), clean["video_id"]
        if (not isinstance(src, dict) or not isinstance(dst, dict) or not isinstance(src.get("video_ids"), list)
                or not isinstance(dst.get("video_ids"), list) or src["video_ids"].count(video) != 1 or video in dst["video_ids"]):
            raise PanelError("youtube_native_unavailable", "The video must occur once in the source and be absent from the destination.", 409)
        before = {"source_id": clean["source_playlist_id"], "source_label": source["label"], "source": src,
                  "destination": dst, "video_id": video}
        after = {**before, "destination": {**dst, "video_ids": [*dst["video_ids"], video]}}
        if action == "playlist_move":
            after["source"] = {**src, "video_ids": [item for item in src["video_ids"] if item != video]}
        from .youtube_transactions import _intent
        return _intent({"action": action, "account": source["account"], "target": clean["destination_playlist_id"],
                        "target_label": destination["label"], "current": before, "proposed": after})
    if action == "playlist_update" and (set(clean) - {"playlist_id", "title", "owner_channel_id"} or not clean.get("title")):
        raise PanelError("youtube_native_unavailable", "Only private playlist title changes are supported by this preview.", 422)
    url, _goal = _route(action, clean, root)
    if action in {"playlist_add", "playlist_remove"} and (set(clean) - {"playlist_id", "video_id", "owner_channel_id"} or not clean.get("video_id")):
        raise PanelError("youtube_native_unavailable", "Specify one exact video ID for this action.", 422)
    if action == "playlist_reorder" and (set(clean) - {"playlist_id", "video_id", "position", "owner_channel_id"} or not clean.get("video_id") or clean.get("position") not in {"top", "bottom"}):
        raise PanelError("youtube_native_unavailable", "Specify one video ID and top or bottom for native ordering.", 422)
    kind = "playlist_items" if action in {"playlist_add", "playlist_remove", "playlist_reorder"} else "playlist" if action == "playlist_update" else "channel"
    observed = native_observation(url, kind, root=root)
    target = clean["playlist_id"] if kind in {"playlist", "playlist_items"} else clean["channel"]
    if kind == "channel" and not target.startswith("@") and not _CHANNEL.fullmatch(target):
        target = "@" + target
    if kind == "playlist_items":
        state = observed["state"]
        ids = state.get("video_ids", []) if isinstance(state, dict) else []
        if action == "playlist_add" and clean["video_id"] in ids:
            raise PanelError("youtube_native_unavailable", "The video is already present in the complete visible playlist.", 409)
        if action != "playlist_add" and ids.count(clean["video_id"]) != 1:
            raise PanelError("youtube_native_unavailable", "The video is missing or ambiguous in the complete visible playlist.", 409)
        remaining = [x for x in ids if x != clean["video_id"]]
        ordered = ([*ids, clean["video_id"]] if action == "playlist_add" else remaining if action == "playlist_remove" else
                   [clean["video_id"], *remaining] if clean["position"] == "top" else [*remaining, clean["video_id"]])
        proposed = {**state, "video_ids": ordered}
    else:
        proposed = ({"title": clean["title"], "privacy": "private"} if kind == "playlist"
                    else "Subscribed" if action == "subscribe" else "Subscribe")
    from .youtube_transactions import _intent
    effective_action = ("playlist_rename" if kind == "playlist" else
                        "playlist_move_" + clean["position"] if action == "playlist_reorder" else action)
    return _intent({"action": effective_action,
                    "account": observed["account"], "target": target, "target_label": observed["label"],
                    "current": observed["state"], "proposed": proposed})


def _record(row: dict, checked_at: str) -> dict | None:
    if not isinstance(row, dict):
        return None
    url = row.get("url")
    if not isinstance(url, str):
        return None
    try:
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.hostname not in {"www.youtube.com", "youtube.com"}
                or parsed.username or parsed.password or parsed.port not in (None, 443)):
            return None
    except ValueError:
        return None
    kind = row.get("kind")
    qs = parse_qs(parsed.query)
    ident = None
    native_url = None
    if kind == "video":
        short = re.fullmatch(r"/shorts/([A-Za-z0-9_-]{11})/?", parsed.path)
        values = qs.get("v", [])
        if short:
            ident = short.group(1)
            native_url = "https://www.youtube.com/shorts/" + ident
            url = "https://www.youtube.com/watch?v=" + ident
        elif parsed.path == "/watch" and len(values) == 1 and _VIDEO.fullmatch(values[0]):
            ident = values[0]
    elif kind == "playlist":
        values = qs.get("list", [])
        if parsed.path == "/playlist" and len(values) == 1 and _PLAYLIST.fullmatch(values[0]):
            ident = values[0]
    elif kind == "channel":
        pathmatch = re.fullmatch(r"/(?:channel/(UC[A-Za-z0-9_-]{22})|@([A-Za-z0-9._-]{3,30}))(?:/videos)?/?", parsed.path)
        if pathmatch:
            ident = pathmatch.group(1) or "@" + pathmatch.group(2)
    if not ident:
        return None
    out = {"id": ident, "type": kind, "title": str(row.get("title") or "")[:300],
           "channel": str(row.get("channel") or "")[:160] or None, "url": url,
           "metadata": str(row.get("metadata") or "")[:500] or None,
           "description": str(row.get("description") or "")[:1200] or None,
           "checked_at": checked_at, "access_status": "visible", "complete": False}
    if native_url:
        out["native_url"] = native_url
    return out if out["title"] else None


def run(action: str, args: dict | None = None, *, apply: bool = False, root: Path = APP_ROOT) -> dict:
    args = _validate(action, {} if args is None else args, apply)
    url, goal = _route(action, args, root)
    if action == "channel_advice":
        _run_laya(goal, url, apply=False, root=root, advisory_only=True)
        raise PanelError("ego_advisory_unavailable", "The advisory did not hand off the page; no action was taken.", 409)
    write = action in WRITES
    if apply:
        result = _run_laya(goal, url, apply=True, root=root)
        if not write:
            return {"mode": "opened_in_ego", "status": "handed_off", "verified": True,
                    "source": "Ego Lite via Laya", "action": action, "target": url,
                    "page_title": result.get("title", ""), "handed_off": True,
                    "note": "The exact page is open in Ego Lite for your review."}
        return {"mode": "awaiting_user", "status": "awaiting_user", "verified": True,
                "source": "Ego Lite via Laya", "action": action, "target": url,
                "proposed": {key: args[key] for key in sorted(args) if key != "owner_channel_id"},
                "page_title": result.get("title", ""), "handed_off": True,
                "note": "The exact page is open in Ego Lite. Confirm the signed-in account and target, then click the final YouTube control yourself."}
    if action == "video_date":
        result = _run_laya(goal, url, apply=False, root=root, video_date=True)
        owner = result.get("owner_url")
        date = result.get("date_text")
        age = result.get("age_text", "")
        if (result.get("verified") is not True or result.get("video_id") != args["video_id"]
                or not isinstance(owner, str) or not re.fullmatch(
                    r"https://www\.youtube\.com/(?:@[A-Za-z0-9._-]{3,30}|channel/UC[A-Za-z0-9_-]{22})", owner)
                or not isinstance(date, str) or not date or len(date) > 80
                or not isinstance(age, str) or len(age) > 80):
            raise PanelError("ego_video_date_unverified", "The visible date and owner could not be verified for this video.", 409)
        return {"ok": True, "verified": True, "video_id": args["video_id"], "url": url,
                "date_text": date, "age_text": age, "owner_url": owner}
    if action == "transcript":
        result = _run_laya(goal, url, apply=False, root=root, transcript=True)
        segments = result.get("segments")
        if (result.get("verified") is not True or result.get("video_id") != args["video_id"]
                or not isinstance(segments, list) or not 1 <= len(segments) <= 2000
                or any(not isinstance(row, dict) or set(row) != {"start_ms", "text"}
                       or not isinstance(row["start_ms"], int) or isinstance(row["start_ms"], bool)
                       or not 0 <= row["start_ms"] <= 86_400_000
                       or not isinstance(row["text"], str) or not row["text"].strip()
                       or len(row["text"]) > 5000 for row in segments)
                or sum(len(row["text"]) for row in segments) > 100_000):
            raise PanelError("ego_transcript_unverified", "The visible transcript could not be verified for this video.", 409)
        return {"ok": True, "verified": True, "source": "Ego Lite visible page via Laya",
                "video_id": args["video_id"], "url": result.get("url", url),
                "segments": segments, "language": None, "complete": False,
                "note": "Visible segments only; language and complete coverage are not verified. Review before saving."}
    result = _run_laya(goal, url, apply=False, root=root, **({"channel_filter": True} if action == "search" and args.get("type") == "channel" else {}))
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [_record(row, checked_at) for row in result.get("youtube_rows", [])]
    rows = [row for row in rows if row is not None]
    if action == "channel_videos":
        rows = [row for row in rows if row["type"] == "video"][:args["limit"]]
    elif action == "search":
        rows = [row for row in rows if row["type"] == args.get("type", "video")][:args.get("max", 25)]
    elif action in {"subscriptions", "playlists", "playlist_items"}:
        expected = {"subscriptions": "channel", "playlists": "playlist", "playlist_items": "video"}[action]
        rows = [row for row in rows if row["type"] == expected][:args.get("max", 25)]
    base = {"ok": True, "verified": True, "mode": "manual_preview" if write else "read",
            "source": "Ego Lite visible page via Laya", "route": result.get("route", {}).get("site_pack", "youtube"),
            "url": result.get("url", url), "summary": result.get("summary", ""),
            "summary_verified": False, "summary_provenance": result.get("summary_provenance", "local_model_draft"),
            "checked_at": checked_at, "results": rows, "count": len(rows), "incomplete": True,
            "access_status": "visible_page_partial"}
    if write:
        proposed = {key: args[key] for key in sorted(args) if key != "owner_channel_id"}
        warning = "No YouTube change has occurred. Account identity and current values must be checked in the visible page."
        if action == "playlist_move":
            warning += " Copy the exact item first and verify it appears in the destination before removing it from the source."
        current = {"observed": base["summary"], "account": "confirm in Ego Lite"}
        if action in {"subscribe", "unsubscribe"}:
            control = result.get("youtube_subscription_control")
            current["subscription_button"] = control if isinstance(control, str) and control in {"Subscribe", "Subscribed"} else None
        return {**base, "action": action, "target": {"url": url, **proposed},
                "current": current,
                "proposed": proposed,
                "warning": warning}
    if action == "account":
        return {**base, "channels": [], "account_check": "visible in Ego Lite; identity not inferred or stored"}
    if action == "channel_videos":
        return {**base, "source_tab": args["tab"]}
    if action == "subscriptions":
        return {**base, "subscriptions": [{"channelId": row["id"], "title": row["title"], "url": row["url"]}
                                           for row in rows if row["type"] == "channel"]}
    if action == "playlists":
        return {**base, "playlists": [{"playlistId": row["id"], "title": row["title"], "privacy": "unknown",
                                        "items": "unknown", "url": row["url"]}
                                       for row in rows if row["type"] == "playlist"]}
    if action == "playlist_items":
        return {**base, "items": [{"itemId": None, "videoId": row["id"], "title": row["title"],
                                    "position": None, "url": row["url"]}
                                   for row in rows if row["type"] == "video"]}
    return base
