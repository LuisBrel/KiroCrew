"""Read-only, owner-registered course video catalogue. No generation capability."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import threading
import time
import uuid

MAX_VIDEO = 25 * 1024 * 1024
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_CATALOG_LOCK = threading.RLock()


def _open_nofollow(path):
    """The bundled protocol's no-follow open: O_NOFOLLOW where the OS has it, and a
    link/reparse-point check before and an identity check after the open everywhere
    (Windows has no O_NOFOLLOW, so ``os.O_NOFOLLOW`` itself raised there)."""
    from content import lp
    return lp.load("portable_fs").open_nofollow(path, os.O_RDONLY)


def _is_link(path):
    """A symlink or, on Windows, any reparse point: a junction needs no privilege and
    ``Path.is_symlink()`` is False for it, so the checks below let one through."""
    from content import lp
    return lp.load("portable_fs").path_is_link(path)


def _open_media(root, relative, limit):
    """An open handle and byte size for one file under *root*, with every path refusal applied.

    Shared by the whole-file reader and the streaming video reader so the containment,
    symlink and size rules cannot drift apart between them.
    """
    pure = PurePosixPath(relative)
    if pure.is_absolute() or ".." in pure.parts or "\\" in relative:
        raise ValueError("Invalid media path")
    root = Path(root)
    # Reject a caller-selected media-root link, but normalize system path
    # aliases (macOS exposes /var through /private/var) before containment.
    # The per-component check below remains the child-link boundary.
    if _is_link(root):
        raise ValueError("Media symlinks are not allowed")
    root = root.resolve(strict=True)
    path = root / pure
    for ancestor in (path, *path.parents):
        if ancestor == root.parent:
            break
        if _is_link(ancestor):
            raise ValueError("Media symlinks are not allowed")
    if not path.resolve().is_relative_to(root): raise ValueError("Media path escaped root")
    handle = os.fdopen(_open_nofollow(path), "rb")
    info = os.fstat(handle.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        handle.close()
        raise ValueError("Media size or file type rejected")
    return handle, info.st_size


def read_file(root, relative, limit):
    """The whole file, refused when it is not one regular file of an allowed size."""
    handle, _size = _open_media(root, relative, limit)
    with handle:
        data = handle.read(limit + 1)
    if len(data) > limit: raise ValueError("Media size rejected")
    return data


def media_root(config):
    """Where the older explainer media lives.

    The app may run with a state root outside the protocol tree (macOS TCC and
    the host's managed-app-data rule both make that necessary), so media is
    derived from that state root unless the config names one explicitly.
    """
    given = config.get("media_root")
    if isinstance(given, str) and given.strip():
        return Path(given).expanduser().absolute()
    state = config.get("state_root")
    if isinstance(state, str) and state.strip():
        return Path(state).expanduser().absolute() / "media-explainers"
    # Older callers/tests carry only protocol_root: keep their legacy location.
    return Path(config["protocol_root"]).expanduser().absolute() / "output/media-explainers"


def parse_catalog(raw):
    """The registered-video catalogue, refused by name when the JSON is damaged.

    json.loads' own message ("Expecting property name enclosed in double
    quotes...") used to reach the caller as the 400 text.
    """
    try: return json.loads(raw)
    except ValueError: raise ValueError("Invalid media catalogue JSON") from None


def catalog(config, course):
    root = media_root(config)
    if not (root / "catalog.json").exists(): return root, []
    data = parse_catalog(read_file(root, "catalog.json", 128 * 1024))
    # A catalogue that is valid JSON but not an object used to reach .get() and
    # escape as an AttributeError (reported as the generic "record unavailable").
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("items"), list) or len(data["items"]) > 100:
        raise ValueError("Invalid media catalogue")
    rows = []
    seen = set()
    for item in data["items"]:
        if not isinstance(item, dict) or not ID.fullmatch(item.get("id", "")) or item["id"] in seen:
            raise ValueError("Invalid or duplicate video identifier")
        seen.add(item["id"])
        if item.get("course_id") != course: continue
        if item.get("status") not in ("candidate", "reviewed") or not isinstance(item.get("title"), str) or not 1 <= len(item["title"]) <= 200:
            raise ValueError("Invalid media description")
        if not re.fullmatch(r"[a-f0-9]{64}", item.get("sha256", "")) or item.get("video") != f"{item['id']}/explanation.mp4":
            raise ValueError("Invalid registered video")
        if item.get("captions") != f"{item['id']}/audio/narration.srt":
            raise ValueError("Invalid registered captions")
        # Optional grouping hint so the gallery can show which section a video
        # belongs to. Owner-authored, bounded, and never invented by this app.
        section = item.get("topic_id", item.get("section"))
        if section is not None and (not isinstance(section, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,120}", section)):
            raise ValueError("Invalid registered section")
        rows.append(item)
    return root, rows


def list_media(config, course):
    _, rows = catalog(config, course)
    items = []
    for row in rows:
        item = {key: row[key] for key in ("id", "course_id", "title", "status")}
        section = row.get("topic_id", row.get("section"))
        if isinstance(section, str):
            item["section"] = section
        review = row.get("review")
        if isinstance(review, dict):
            item["review"] = {key: review[key] for key in ("decision", "by", "at") if key in review}
        items.append(item)
    return {"items": items}


def video_file(config, course, identifier):
    """An open handle and byte size for a registered video, digest verified by streaming.

    The same refusals as :func:`video_bytes` -- registered identifier, no symlink anywhere
    on the path, the size cap, and the recorded sha256 -- but the file is hashed a chunk at
    a time and rewound, so serving a video never costs the gateway its RAM. The CALLER owns
    the handle and must close it.
    """
    if not ID.fullmatch(identifier): raise ValueError("Invalid video identifier")
    root, rows = catalog(config, course)
    item = next((row for row in rows if row["id"] == identifier), None)
    if item is None: raise KeyError("No video registered in this course")
    handle, size = _open_media(root, item["video"], MAX_VIDEO)
    digest = hashlib.sha256()
    try:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk: break
            digest.update(chunk)
        if digest.hexdigest() != item["sha256"]:
            raise ValueError("Video content changed; owner registration must be reviewed")
        handle.seek(0)
    except BaseException:
        handle.close()
        raise
    return handle, size


def video_bytes(config, course, identifier):
    if not ID.fullmatch(identifier): raise ValueError("Invalid video identifier")
    root, rows = catalog(config, course)
    item = next((row for row in rows if row["id"] == identifier), None)
    if item is None: raise KeyError("No video registered in this course")
    data = read_file(root, item["video"], MAX_VIDEO)
    if hashlib.sha256(data).hexdigest() != item["sha256"]: raise ValueError("Video content changed; owner registration must be reviewed")
    return data


MAX_JOBS = 40
REVIEW_DECISIONS = ("reviewed", "candidate")


def list_jobs(config, course):
    """Render jobs for one course, newest first.

    Mirrors the worker's own deadline rule so a job whose worker died reads as
    failed instead of rendering forever. Only the state travels: job messages
    embed absolute paths, and no learner- or operator-facing surface needs them.
    """
    root = media_root(config) / "_jobs"
    if not root.is_dir():
        return {"items": []}
    now = time.time()
    items = []
    for folder in root.iterdir():
        if len(items) >= MAX_JOBS: break
        if not folder.is_dir() or not ID.fullmatch(folder.name): continue
        status_file = folder / "status.json"
        if not status_file.is_file(): continue
        try:
            data = json.loads(read_file(root, f"{folder.name}/status.json", 16 * 1024))
        except (ValueError, OSError):
            continue
        if data.get("course_id") != course: continue
        status = data.get("status")
        if status in ("queued", "running") and isinstance(data.get("deadline"), (int, float)) and now > data["deadline"]:
            status = "failed"
        if status not in ("queued", "running", "completed", "failed"):
            continue
        items.append({
            "id": folder.name,
            "status": status,
            "created_at": data.get("created_at"),
            "video_sha256": data.get("video_sha256"),
        })
    items.sort(key=lambda row: str(row.get("created_at") or ""), reverse=True)
    return {"items": items}


def review_media(config, course, identifier, decision, note=None):
    """The owner's decision on a registered candidate video.

    Fail-closed and receipted: the video's bytes must still hash to the
    registered digest (so a review binds to what was actually watched), the
    catalogue is backed up before it is rewritten, and the decision is recorded
    on the item. Only candidate<->reviewed moves; nothing else about the
    registration is touched.
    """
    if not ID.fullmatch(identifier): raise ValueError("Invalid video identifier")
    if decision not in REVIEW_DECISIONS: raise ValueError("Unknown review decision")
    if note is not None and (not isinstance(note, str) or len(note) > 500):
        raise ValueError("Invalid review note")
    with _CATALOG_LOCK:
        root, rows = catalog(config, course)
        item = next((row for row in rows if row["id"] == identifier), None)
        if item is None: raise KeyError("No video registered in this course")
        # Bind the decision to the reviewed bytes: this raises when the file no
        # longer matches the registered digest, so a stale review cannot be taken.
        video_bytes(config, course, identifier)
        path = root / "catalog.json"
        data = parse_catalog(read_file(root, "catalog.json", 128 * 1024))
        if not isinstance(data, dict): raise ValueError("Invalid media catalogue")
        catalog_items = data.get("items") if isinstance(data.get("items"), list) else []
        target = next((row for row in catalog_items if isinstance(row, dict) and row.get("id") == identifier), None)
        if target is None: raise KeyError("No video registered in this course")
        receipt = {
            "decision": decision,
            "by": "owner",
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "video_sha256": item["sha256"],
        }
        if note: receipt["note"] = note
        if target.get("status") == decision and target.get("review", {}).get("video_sha256") == item["sha256"]:
            return {"id": identifier, "status": decision, "review": target["review"], "unchanged": True}
        backup = path.with_name(f"catalog.json.bak-review-{int(time.time())}")
        shutil.copy2(path, backup)
        target["status"] = decision
        target["review"] = receipt
        tmp = path.with_name(f"catalog.json.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp-review")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
        return {"id": identifier, "status": decision, "review": receipt, "backup": str(backup)}


def delete_media(config, course, identifier):
    """Remove one registered video from a course's gallery (owner action).

    Recoverable by design: the catalogue is backed up, the media folder is moved
    into a timestamped ``.trash-<utc>`` directory inside the media root (never
    unlinked), and only then is the entry unregistered. A missing folder is not
    an error -- the registration is still removed -- and a symlinked folder is
    refused rather than followed.
    """
    if not ID.fullmatch(identifier):
        raise ValueError("Invalid video identifier")
    with _CATALOG_LOCK:
        root, rows = catalog(config, course)
        item = next((row for row in rows if row["id"] == identifier), None)
        if item is None:
            raise KeyError("No video registered in this course")
        path = root / "catalog.json"
        data = parse_catalog(read_file(root, "catalog.json", 128 * 1024))
        if not isinstance(data, dict):
            raise ValueError("Invalid media catalogue")
        catalog_items = data.get("items") if isinstance(data.get("items"), list) else []
        target = next((row for row in catalog_items if isinstance(row, dict) and row.get("id") == identifier), None)
        if target is None:
            raise KeyError("No video registered in this course")
        folder = root / identifier
        if _is_link(folder):
            raise ValueError("Media symlinks are not allowed")
        trashed_to = None
        if folder.is_dir():
            trash_root = root / f".trash-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}"
            trash_root.mkdir(parents=True, exist_ok=True)
            destination = trash_root / identifier
            if destination.exists():
                # A second delete inside the same second must not clobber the first.
                destination = trash_root / f"{identifier}-{uuid.uuid4().hex[:8]}"
            shutil.move(str(folder), str(destination))
            trashed_to = str(destination)
        backup = path.with_name(f"catalog.json.bak-delete-{int(time.time())}")
        shutil.copy2(path, backup)
        data["items"] = [row for row in catalog_items
                         if not (isinstance(row, dict) and row.get("id") == identifier)]
        tmp = path.with_name(f"catalog.json.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp-delete")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
        return {
            "id": identifier,
            "removed": True,
            "title": item.get("title"),
            "trashed_to": trashed_to,
            "backup": str(backup),
            "recoverable": True,
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
