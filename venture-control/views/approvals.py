"""Approvals inbox (0.17.0): the drafts waiting for the person, and the two marks the person sets.

A draft is a Markdown file in the Business folder whose first line starts ``Draft.`` (or ``Draft for ...
review.``). The person reads it here and marks it "approved", sends it from their own e-mail, platform or post,
and then marks it "sent". Venture sends nothing: there is no send, mail or scraping endpoint, ever (D7).

The marks live next to the draft, in ``approvals.json`` of the same folder, so a client's marks are archived and
deleted with that client's folder. Each mark is bound to the SHA-256 of the exact draft the person read: a draft
changed after its approval shows as changed and must be approved again. Marking a client draft "sent" also adds
one line to that client's ``03-communication/sent-log.md`` (making that folder when it is missing); a draft in a
lead's folder (``Pipeline/leads/{slug}/``) gets no line here, and the SOP's sent record writes it in the lead's
``sent-log.md``. These two files, and that folder, are the only things the views write.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .business import MAX_TEXT, SLUG, Reader, Rejected, ViewError, short

SCHEMA = "venture.approvals.v1"
MARKS = "approvals.json"
DRAFT_LINE = re.compile(r"Draft(?: for(?: [A-Za-z-]+)* review)?\.")
SKIP = frozenset({"swe", "Library", "Templates"})
CHANNELS = ("email", "platform", "post", "phone", "in-person")
STATES = ("waiting", "approved", "changed", "sent")
SHA = re.compile(r"[0-9a-f]{64}")
MAX_DRAFTS = 500
MAX_MARKS = 2000
NOTE = ("Venture sends nothing. Read the draft, mark it approved, send it yourself from your own e-mail, the "
        "platform's messages or the post, then mark it sent.")
_LOCK = threading.Lock()


def _first_line(text: str) -> str:
    for line in text.split("\n"):
        if line.strip():
            return line.strip()
    return ""


def _title(text: str, name: str) -> str:
    for line in text.split("\n")[:60]:
        if line.startswith("#"):
            title = line.lstrip("#").strip()
            if title:
                return title[:200]
    return name


def _area(rel: str) -> tuple[str, str | None]:
    parts = rel.split("/")
    if parts[0] == "Clients" and len(parts) > 2 and SLUG.fullmatch(parts[1]):
        return "Clients/" + parts[1], parts[1]
    return parts[0] if len(parts) > 1 else ".", None


def check_rel(rel: Any) -> str:
    """A draft path from the browser: relative, '/'-separated, a .md file, outside the skipped folders."""
    if not isinstance(rel, str) or not 3 < len(rel) <= 600 or not rel.endswith(".md"):
        raise Rejected("Choose a draft from the inbox.")
    parts = rel.split("/")
    if ("\\" in rel or ":" in rel or rel.startswith("/") or any(p in ("", ".", "..") or p.startswith(".") for p in parts)
            or any(ord(c) < 32 for c in rel) or set(parts[:-1]) & SKIP):
        raise Rejected("Choose a draft from the inbox.")
    return rel


def _marks_rel(rel: str) -> str:
    folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
    return (folder + "/" if folder else "") + MARKS


def read_marks(reader: Reader, rel: str, *, strict: bool) -> list[dict[str, Any]]:
    marks_rel = _marks_rel(rel)
    if reader.path(marks_rel) is None:
        return []
    body = reader.text(marks_rel, MAX_TEXT)
    try:
        value = json.loads(body) if body is not None else None
    except (ValueError, RecursionError):
        value = None
    marks = value.get("marks") if isinstance(value, dict) and value.get("schema") == SCHEMA else None
    if not isinstance(marks, list) or any(not isinstance(m, dict) for m in marks):
        if strict:
            raise ViewError("The approvals.json in that folder could not be read; nothing was written.")
        reader.problem(marks_rel, "could not be read; its drafts show as waiting")
        return []
    return marks


def _state(mark: dict[str, Any] | None, digest: str) -> str:
    if not mark:
        return "waiting"
    if mark.get("sent_on"):
        return "sent"
    return "approved" if mark.get("sha256") == digest else "changed"


def _draft(reader: Reader, rel: str) -> tuple[str, str] | None:
    text = reader.text(rel)
    if text is None or not DRAFT_LINE.match(_first_line(text)):
        return None
    return text, hashlib.sha256(text.encode("utf-8")).hexdigest()


def approvals_view(reader: Reader, *, include_sent: bool = False) -> dict[str, Any]:
    rows, cache = [], {}
    for rel in reader.walk("", ".md", SKIP):
        if len(rows) >= MAX_DRAFTS:
            reader.truncated = True
            break
        if rel.rsplit("/", 1)[-1] == "sent-log.md":
            continue
        found = _draft(reader, rel)
        if found is None:
            continue
        text, digest = found
        marks_rel = _marks_rel(rel)
        if marks_rel not in cache:
            cache[marks_rel] = read_marks(reader, rel, strict=False)
        name = rel.rsplit("/", 1)[-1]
        mark = next((m for m in cache[marks_rel] if m.get("file") == name), None)
        state = _state(mark, digest)
        if state == "sent" and not include_sent:
            continue
        area, client = _area(rel)
        rows.append({"file": rel, "name": name, "area": area, "client": client, "title": _title(text, name),
                     "first_line": _first_line(text)[:200], "sha256": digest, "bytes": len(text.encode("utf-8")),
                     "state": state, "approved_on": short((mark or {}).get("approved_on"), 40),
                     "sent_on": short((mark or {}).get("sent_on"), 40), "channel": short((mark or {}).get("channel"), 20),
                     "edited_after_sent": state == "sent" and (mark or {}).get("sha256") != digest})
    order = {state: i for i, state in enumerate(("changed", "waiting", "approved", "sent"))}
    rows.sort(key=lambda r: (order[r["state"]], r["area"], r["file"]))
    counts = {state: sum(1 for r in rows if r["state"] == state) for state in STATES}
    return {"drafts": rows, "counts": counts, "channels": list(CHANNELS), "note": NOTE, "include_sent": include_sent,
            "problems": reader.problems, "truncated": reader.truncated}


def draft_view(reader: Reader, rel: Any) -> dict[str, Any]:
    rel = check_rel(rel)
    found = _draft(reader, rel)
    if found is None:
        raise ViewError("That file is not a draft in the Business folder.")
    text, digest = found
    name = rel.rsplit("/", 1)[-1]
    mark = next((m for m in read_marks(reader, rel, strict=False) if m.get("file") == name), None)
    area, client = _area(rel)
    return {"file": rel, "name": name, "area": area, "client": client, "title": _title(text, name), "text": text,
            "sha256": digest, "state": _state(mark, digest), "note": NOTE}


def _write(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".venture-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _sent_log(reader: Reader, client: str) -> tuple[Path, bytes, str] | None:
    """Check the client's sent log before anything is written: the folder, the links and the size."""
    base = "Clients/" + client
    folder = reader.path(base)
    if folder is None or not folder.is_dir():
        return None
    comm = folder / "03-communication"
    if comm.is_symlink() or (comm.exists() and reader.path(base + "/03-communication") is None):
        raise ViewError("The client's 03-communication folder is a link; nothing was written.")
    log = comm / "sent-log.md"
    if log.exists() and reader.path(base + "/03-communication/sent-log.md") is None:
        raise ViewError("The client's sent log is a link; nothing was written.")
    old = log.read_bytes() if log.exists() else b"# Sent log\n\nOne line per message the person sent: date | channel | what | file | draft version.\n\n"
    if len(old) > 4 * MAX_TEXT:
        raise ViewError("The client's sent log is too large to add to; nothing was written.")
    if old and not old.endswith(b"\n"):
        old += b"\n"
    return log, old, base


def _sent_line(found: tuple[Path, bytes, str], rel: str, title: str, channel: str, when: str, digest: str) -> None:
    log, old, base = found
    clean = " ".join(title.replace("|", "/").split())[:160]
    line = "- " + when[:10] + " | " + channel + " | " + clean + " | " + rel[len(base) + 1:] + " | " + digest[:12] + "\n"
    log.parent.mkdir(exist_ok=True)
    _write(log, old + line.encode("utf-8"))


def mark(reader: Reader, body: Any, *, now: str | None = None) -> dict[str, Any]:
    """Set "approved" or "sent" on one draft the person read (bound to its SHA-256). Venture sends nothing."""
    if not isinstance(body, dict):
        raise Rejected("Send the draft, its fingerprint and the mark.")
    wanted = body.get("mark")
    keys = {"file", "sha256", "mark"} | ({"channel"} if wanted == "sent" else set())
    if set(body) != keys or wanted not in ("approved", "sent"):
        raise Rejected("Send exactly the draft, its fingerprint and the mark (approved, or sent with its channel).")
    if not isinstance(body["sha256"], str) or not SHA.fullmatch(body["sha256"]):
        raise Rejected("The draft's fingerprint is missing; open the draft again.")
    if wanted == "sent" and body.get("channel") not in CHANNELS:
        raise Rejected("Say how you sent it: " + ", ".join(CHANNELS) + ".")
    rel = check_rel(body["file"])
    stamp = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with _LOCK:
        found = _draft(reader, rel)
        if found is None:
            raise ViewError("That file is not a draft in the Business folder.")
        text, digest = found
        if digest != body["sha256"]:
            raise ViewError("The draft changed since you opened it. Read it again before you mark it.")
        name = rel.rsplit("/", 1)[-1]
        marks = read_marks(reader, rel, strict=True)
        if len(marks) >= MAX_MARKS:
            raise ViewError("That folder's approvals.json is full; archive old marks first.")
        current = next((m for m in marks if m.get("file") == name), None)
        if current and current.get("sent_on"):
            raise ViewError("This draft is already marked sent on " + str(short(current.get("sent_on"), 40)) + ".")
        if wanted == "approved":
            entry = {"file": name, "sha256": digest, "approved_on": stamp, "sent_on": None, "channel": None}
        else:
            if not current or current.get("sha256") != digest or not current.get("approved_on"):
                raise ViewError("Mark it approved first: only an approved draft, unchanged since, can be marked sent.")
            entry = {**current, "sent_on": stamp, "channel": body["channel"]}
        marks = [m for m in marks if m.get("file") != name] + [entry]
        target = reader.path(rel).parent / MARKS
        if target.is_symlink() or (target.exists() and reader.path(_marks_rel(rel)) is None):
            raise ViewError("That folder's approvals.json is a link; nothing was written.")
        area, client = _area(rel)
        # The sent-log checks run first, so a refused line leaves the draft approved and the person can retry.
        log = _sent_log(reader, client) if wanted == "sent" and client else None
        _write(target, (json.dumps({"schema": SCHEMA, "marks": marks}, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        logged = False
        if log is not None:
            _sent_line(log, rel, _title(text, name), body["channel"], stamp, digest)
            logged = True
        readback = next((m for m in read_marks(Reader(reader.root), rel, strict=True) if m.get("file") == name), None)
        if readback != entry:
            raise ViewError("The mark was written but reads back differently; check approvals.json in that folder.")
    return {"status": "marked", "file": rel, "mark": wanted, "state": _state(entry, digest), "entry": entry,
            "sent_log_line": logged, "sent_by_venture": False, "note": NOTE}
