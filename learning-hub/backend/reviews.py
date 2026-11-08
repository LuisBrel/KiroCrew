"""Owner review of course artifacts -- an app-owned overlay, never a protocol write.

Course artifacts (interactive lessons) come from the Learning Protocol state,
which the app treats as read-only. So a review is recorded HERE, in the app's own
storage, bound to the artifact's content digest: change the artifact and the
previous decision no longer applies (the row reports the mismatch instead of
pretending the review still holds).

Same shape as the media review path, deliberately: a decision must bind to what
was reviewed, every write keeps a recoverable backup, and the return value is a
receipt rather than an assertion.
"""
import hashlib
import json
import os
import threading
import time
import uuid
from pathlib import Path

DECISIONS = ("reviewed", "candidate")
MAX_STORE = 256 * 1024
_LOCK = threading.RLock()


def store_path() -> Path:
    """The app's own data directory (declared as `storage: true` in app.json)."""
    return Path(__file__).resolve().parents[1] / "data" / "reviews.json"


def artifact_digest(artifact) -> str:
    """Content digest of an artifact record.

    Canonical (sorted keys, no whitespace) so the same artifact hashes the same
    way regardless of JSON formatting, while ANY content change moves the digest.
    """
    blob = json.dumps(artifact, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()


def _read(path: Path) -> dict:
    if not path.is_file():
        return {"version": 1, "courses": {}}
    raw = path.read_bytes()
    if len(raw) > MAX_STORE:
        raise ValueError("Review store is larger than expected; refusing to read it")
    try: data = json.loads(raw or b"{}")
    except ValueError:
        # json.loads' own message ("Expecting property name enclosed in double
        # quotes...") used to reach the caller as the 400 text.
        raise ValueError("Review store contains malformed JSON") from None
    if not isinstance(data, dict) or not isinstance(data.get("courses"), dict):
        raise ValueError("Review store is malformed")
    return data


def list_reviews(course: str, artifacts=None) -> dict:
    with _LOCK:
        data = _read(store_path())
        # A course's container is skipped when an edit left it as something other than
        # an object, exactly like a single malformed row below.
        stored_rows = data["courses"].get(course)
        rows = stored_rows if isinstance(stored_rows, dict) else {}
        art_map = {}
        if artifacts and isinstance(artifacts, (list, tuple)):
            art_map = {a.get("id"): a for a in artifacts if isinstance(a, dict) and a.get("id")}
        items = []
        for artifact_id, row in sorted(rows.items()):
            if not isinstance(row, dict):
                continue
            stale = False
            if art_map and artifact_id in art_map:
                stale = (row.get("artifact_sha256") != artifact_digest(art_map[artifact_id]))
            item = {
                "artifact_id": artifact_id,
                "decision": row.get("decision"),
                "by": row.get("by"),
                "at": row.get("at"),
                "stale": stale,
            }
            if "note" in row:
                item["note"] = row["note"]
            if "artifact_sha256" in row:
                item["artifact_sha256"] = row["artifact_sha256"]
            items.append(item)
        return {"items": items}


def record_review(course: str, artifact, artifact_id: str, decision: str, note=None) -> dict:
    """Record the owner's decision on one artifact of one course."""
    if not isinstance(artifact_id, str) or not artifact_id or len(artifact_id) > 128:
        raise ValueError("Invalid artifact identifier")
    if decision not in DECISIONS:
        raise ValueError("Unknown review decision")
    if note is not None and (not isinstance(note, str) or len(note) > 500):
        raise ValueError("Invalid review note")
    if artifact is None:
        raise KeyError("No such artifact in this course record")
    digest = artifact_digest(artifact)
    with _LOCK:
        path = store_path()
        data = _read(path)
        rows = data["courses"].get(course)
        if rows is None:
            rows = {}
            data["courses"][course] = rows
        if not isinstance(rows, dict):
            # Refuse rather than replace a malformed container: overwriting it would
            # discard whatever the owner's file still holds.
            raise ValueError("Review store is malformed for this course; repair or remove the review store file")
        receipt = {
            "decision": decision,
            "by": "owner",
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "artifact_sha256": digest,
        }
        if note:
            receipt["note"] = note
        current = rows.get(artifact_id)
        if isinstance(current, dict) and current.get("decision") == decision and current.get("artifact_sha256") == digest:
            return {"artifact_id": artifact_id, **{k: current.get(k) for k in ("decision", "by", "at", "artifact_sha256")}, "unchanged": True}
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file():
            backup = path.with_name(f"reviews.json.bak-{int(time.time())}")
            backup.write_bytes(path.read_bytes())
        rows[artifact_id] = receipt
        # Unique per writer: a shared "reviews.json.tmp" let two concurrent reviews
        # replace each other's half-written temp.
        tmp = path.with_name(f"reviews.json.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
        return {"artifact_id": artifact_id, **receipt}
