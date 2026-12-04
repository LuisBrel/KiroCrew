"""The YouTube channel list: data/briefing/youtube-channels.json.

Contract shared with the briefing loader (worker F, round 13):

  {"schema": 1, "channels": [{"handle": "@x" | null, "channel_id": "UC…" | null,
    "url": "https://www.youtube.com/@x", "name": "…", "enabled": true,
    "added_at": "<ISO>", "source": "default" | "luis"}]}

* every entry has a handle (^@[A-Za-z0-9._-]{3,30}$) or a channel_id (^UC[A-Za-z0-9_-]{22}$)
* duplicates are refused; at most 100 entries; writes are atomic
* the first time, the file is seeded from config/source-registry.yaml; after that
  the file IS the list (a deleted file is seeded again, an unreadable one is never
  overwritten)
* no network: channel ids are resolved later, at brief time
"""
from __future__ import annotations

import json
import re
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .core import PanelError, atomic_write, json_schema_problems, lock_for, plan, sha256_bytes

SCHEMA = 1
LIMIT = 100
HANDLE_RE = re.compile(r"^@[A-Za-z0-9._-]{3,30}$")
CHANNEL_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
NAME_MAX = 120
INPUT_MAX = 300
SOURCES = {"default", "luis"}
REL = "data/briefing/youtube-channels.json"
SCHEMA_REL = "skills/briefing/references/youtube-channels.schema.json"
_CTRL = re.compile(r"[\x00-\x1f\x7f]")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_input(raw) -> dict:
    """A pasted URL or handle -> {"handle": …} or {"channel_id": …}. Mirrors ui/panel.mjs."""
    if not isinstance(raw, str):
        raise PanelError("bad_input", "Paste a YouTube channel address or an @handle.")
    s = raw.strip()
    if not s:
        raise PanelError("bad_input", "Paste a YouTube channel address or an @handle.")
    if len(s) > INPUT_MAX:
        raise PanelError("bad_input", "That is too long to be a channel address.")
    if re.search(r"\s", s) or _CTRL.search(s):
        raise PanelError("bad_input", "A channel address has no spaces.")
    if s.startswith("@"):
        if HANDLE_RE.match(s):
            return {"handle": s}
        raise PanelError("bad_input", "A handle is @ followed by 3–30 letters, digits, dots, dashes or underscores.")
    if CHANNEL_RE.match(s):
        return {"channel_id": s}
    if not re.match(r"^[a-z][a-z0-9+.-]*:", s, re.I):
        s = "https://" + s
    try:
        u = urllib.parse.urlsplit(s)
        port = u.port
    except ValueError:
        raise PanelError("bad_input", "That is not a URL or an @handle.") from None
    if u.scheme.lower() not in ("http", "https"):
        raise PanelError("bad_input", "Only http(s) YouTube addresses are accepted.")
    if u.username or u.password or port:
        raise PanelError("bad_input", "Paste the plain channel address, without a user name or port.")
    if (u.hostname or "").lower() not in HOSTS:
        raise PanelError("bad_input", "Only youtube.com channel addresses are accepted.")
    parts = [p for p in u.path.split("/") if p]
    if not parts:
        raise PanelError("bad_input", "That is the YouTube home page, not a channel.")
    first = urllib.parse.unquote(parts[0])
    if first.startswith("@"):
        if HANDLE_RE.match(first):
            return {"handle": first}
        raise PanelError("bad_input", "The @handle in that address is not valid.")
    if first == "channel":
        if len(parts) > 1 and CHANNEL_RE.match(parts[1]):
            return {"channel_id": parts[1]}
        raise PanelError("bad_input", "A channel id starts with UC and is 24 characters long.")
    if first in ("c", "user"):
        raise PanelError("bad_input", "Old /c/ and /user/ links cannot be resolved offline. Open the channel and copy its @handle address.")
    if first in ("watch", "shorts", "playlist", "live", "results", "feed"):
        raise PanelError("bad_input", "That is a video, playlist or page link. Paste the channel’s own address.")
    raise PanelError("bad_input", "Not a channel address. Use youtube.com/@name or youtube.com/channel/UC…")


def canonical_url(handle: str | None, channel_id: str | None) -> str:
    return f"https://www.youtube.com/{handle}" if handle else f"https://www.youtube.com/channel/{channel_id}"


def clean_name(name, fallback: str) -> str:
    if name is None or name == "":
        return fallback
    if not isinstance(name, str):
        raise PanelError("bad_name", "The display name must be text.")
    name = _CTRL.sub("", name).strip()
    if len(name) > NAME_MAX:
        raise PanelError("bad_name", f"The display name is at most {NAME_MAX} characters.")
    return name or fallback


FIELDS = ("handle", "channel_id", "url", "name", "enabled", "added_at", "source")


def _key(e: dict) -> set[str]:
    """Identity of an entry: its handle compared case-insensitively, its channel_id exactly.

    The two can never collide in one set: a handle starts with "@", an id with "UC".
    """
    out = set()
    if isinstance(e.get("handle"), str) and e["handle"]:
        out.add(e["handle"].casefold())
    if isinstance(e.get("channel_id"), str) and e["channel_id"]:
        out.add(e["channel_id"])
    return out


def _iso(value) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validate_doc(doc) -> list[str]:
    """Problems with a channels document, [] when it follows the contract.

    Accepts and refuses exactly what the briefing loader's validator does
    (skills/briefing/scripts/engine/brief/youtube_channels.py), plus the duplicate
    rule JSON Schema cannot express: no two entries share a handle (case-insensitive)
    or a channel_id (exact).
    """
    errs = []
    if not isinstance(doc, dict):
        return ["the top level must be an object"]
    extra = sorted(set(doc) - {"schema", "channels"})
    if extra:
        errs.append("unknown top-level keys: " + ", ".join(map(str, extra)))
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema must be {SCHEMA}")
    ch = doc.get("channels")
    if not isinstance(ch, list):
        return errs + ["'channels' must be a list"]
    if len(ch) > LIMIT:
        errs.append(f"at most {LIMIT} channels")
    handles: set[str] = set()
    ids: set[str] = set()
    for i, e in enumerate(ch):
        where = f"channel {i + 1}"
        if not isinstance(e, dict):
            errs.append(f"{where} is not an object")
            continue
        missing = [f for f in FIELDS if f not in e]
        if missing:
            errs.append(f"{where}: missing {', '.join(missing)}")
        unknown = sorted(set(e) - set(FIELDS))
        if unknown:
            errs.append(f"{where}: unknown keys {', '.join(map(str, unknown))}")
        h, c = e.get("handle"), e.get("channel_id")
        if h is not None and (not isinstance(h, str) or not HANDLE_RE.match(h)):
            errs.append(f"{where}: bad handle")
        if c is not None and (not isinstance(c, str) or not CHANNEL_RE.match(c)):
            errs.append(f"{where}: bad channel_id")
        if h is None and c is None:
            errs.append(f"{where}: needs a handle or a channel_id")
        if not isinstance(e.get("url"), str) or not e["url"].startswith("https://www.youtube.com/"):
            errs.append(f"{where}: bad url")
        if not isinstance(e.get("name"), str) or not e["name"].strip():
            errs.append(f"{where}: bad name")
        if not isinstance(e.get("enabled"), bool):
            errs.append(f"{where}: enabled must be true or false")
        if not _iso(e.get("added_at")):
            errs.append(f"{where}: added_at is not an ISO timestamp")
        if e.get("source") not in SOURCES:
            errs.append(f"{where}: source must be default or luis")
        if isinstance(h, str):
            if h.casefold() in handles:
                errs.append(f"{where}: duplicates handle {h}")
            handles.add(h.casefold())
        if isinstance(c, str):
            if c in ids:
                errs.append(f"{where}: duplicates channel_id {c}")
            ids.add(c)
    return errs


def schema_problems(root: Path, doc) -> list[str] | None:
    """Validate against F's JSON Schema when it exists; None when it does not."""
    return json_schema_problems(root, SCHEMA_REL, doc)


class Channels:
    def __init__(self, root: Path):
        self.root = root
        self.path = root / REL
        self.registry = root / "skills" / "briefing" / "config" / "source-registry.yaml"

    # ------------------------------------------------------------------ seed
    def seed_entries(self) -> list[dict]:
        try:
            reg = yaml.safe_load(self.registry.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            return []
        out, seen = [], set()
        stamp = now_iso()
        for s in reg.get("sources") or []:
            if not isinstance(s, dict) or s.get("category") != "youtube":
                continue
            handle = s.get("handle") if isinstance(s.get("handle"), str) and HANDLE_RE.match(s["handle"]) else None
            cid = None
            configured_id = s.get("channel_id")
            if isinstance(configured_id, str) and CHANNEL_RE.fullmatch(configured_id):
                cid = configured_id
            url = str(s.get("url") or "")
            if cid is None:
                q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get("channel_id")
                if q and CHANNEL_RE.fullmatch(q[0]):
                    cid = q[0]
            if not handle and not cid:
                try:
                    got = parse_input(url)
                except PanelError:
                    continue
                handle, cid = got.get("handle"), got.get("channel_id")
            e = {"handle": handle, "channel_id": cid, "url": canonical_url(handle, cid),
                 "name": re.sub(r"\s*\(@[^)]*\)\s*$", "", str(s.get("name") or handle or cid))[:NAME_MAX],
                 "enabled": s.get("status") == "enabled", "added_at": stamp, "source": "default"}
            if _key(e) & seen:
                continue
            seen |= _key(e)
            out.append(e)
        return out[:LIMIT]

    # ------------------------------------------------------------------ io
    def _read(self, write_seed: bool = True) -> tuple[dict, bool]:
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            doc = {"schema": SCHEMA, "channels": self.seed_entries()}
            if write_seed:
                self._write(doc)
            return doc, True
        if len(raw) > 512_000:
            raise PanelError("malformed", f"{REL} is too large to be a channel list; it was not changed.", 409)
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise PanelError("malformed", f"{REL} is not valid JSON ({exc}). It was not changed. Fix it, or delete it to start again from the default channels.", 409) from None
        errs = validate_doc(doc) + (schema_problems(self.root, doc) or [])
        if errs:
            raise PanelError("malformed", f"{REL} does not follow the channel-list format: " + "; ".join(errs[:5]) + ". It was not changed.", 409)
        return doc, False

    def _encode(self, doc: dict) -> bytes:
        errs = validate_doc(doc) + (schema_problems(self.root, doc) or [])
        if errs:
            raise PanelError("invalid", "Not saved: " + "; ".join(errs[:5]), 422)
        return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    def _write(self, doc: dict) -> None:
        atomic_write(self.root, self.path, self._encode(doc))

    def _change(self, fn, dry: bool):
        """Load, apply ``fn(doc)``, validate. ``dry`` returns the diff and writes nothing."""
        with lock_for(self.path):
            before = self.path.read_bytes() if self.path.is_file() else None
            doc, _ = self._read(write_seed=not dry)
            fn(doc)
            data = self._encode(doc)
            if dry:
                return plan(REL, before, data)
            atomic_write(self.root, self.path, data)
        return self.view()

    def view(self) -> dict:
        with lock_for(self.path):
            doc, seeded = self._read()
        chans = []
        for e in doc["channels"]:
            st = {"state": "resolved", "label": "Resolved"} if e.get("channel_id") else {"state": "unknown", "label": "Not yet", "detail": "resolves at the next brief"}
            chans.append({**e, "status": st})
        return {"schema": SCHEMA, "channels": chans, "limit": LIMIT, "path": REL, "seeded": seeded,
                "schema_file": SCHEMA_REL if (self.root / SCHEMA_REL).is_file() else None}

    def _find(self, doc: dict, key) -> int:
        if not isinstance(key, str) or not key or len(key) > 40:
            raise PanelError("bad_key", "Unknown channel.")
        k = key.casefold() if key.startswith("@") else key
        for i, e in enumerate(doc["channels"]):
            if k in _key(e):
                return i
        raise PanelError("not_found", "That channel is not in your list.", 404)

    # ------------------------------------------------------------------ edits
    def add(self, raw, name=None, dry: bool = False) -> dict:
        got = parse_input(raw)
        handle, cid = got.get("handle"), got.get("channel_id")
        label = clean_name(name, handle or cid)

        def go(doc):
            new = {"handle": handle, "channel_id": cid, "url": canonical_url(handle, cid), "name": label,
                   "enabled": True, "added_at": now_iso(), "source": "luis"}
            if _key(new) & set().union(*[_key(e) for e in doc["channels"]] or [set()]):
                raise PanelError("duplicate", f"{handle or cid} is already in your list.", 409)
            if len(doc["channels"]) >= LIMIT:
                raise PanelError("limit", f"You already have {LIMIT} channels, the limit. Remove one first.", 409)
            doc["channels"].append(new)
        return self._change(go, dry)

    def remove(self, key, dry: bool = False) -> dict:
        return self._change(lambda doc: doc["channels"].pop(self._find(doc, key)), dry)

    def set_enabled(self, key, enabled, dry: bool = False) -> dict:
        if not isinstance(enabled, bool):
            raise PanelError("bad_value", "enabled must be true or false.")

        def go(doc):
            doc["channels"][self._find(doc, key)]["enabled"] = enabled
        return self._change(go, dry)

    def sha(self) -> str | None:
        try:
            return sha256_bytes(self.path.read_bytes())
        except FileNotFoundError:
            return None
