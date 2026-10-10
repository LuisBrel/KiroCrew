"""Content jobs: ``data/content/<course>/<job>/`` plus an append-only ``jobs.jsonl``.

Each job folder holds ``spec.json`` (frozen at request time), ``job.json`` (its
current state), the rendered files and ``receipt.json``. ``jobs.jsonl`` only
ever gains lines. A queued or running job whose deadline has passed reads as
failed, the same rule media.list_jobs applies to a dead worker.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import threading
import time
import uuid
from pathlib import Path

from . import config
from .base import CANDIDATE_LABEL, JOB_ID, ContentError, check_course, check_id, inside, now_iso

INDEX = "jobs.jsonl"
MAX_INDEX_BYTES = 16 * 1024 * 1024
MAX_JOB_BYTES = 256 * 1024
DEAD = "The worker stopped or ran past its deadline; nothing more will be written."
_LOCK = threading.Lock()


def new_id() -> str:
    return "cg-" + secrets.token_hex(12)


def index_path() -> Path:
    return config.content_root() / INDEX


def job_dir(course_id, job_id) -> Path:
    check_course(course_id)
    check_id(job_id, JOB_ID, "job id")
    root = config.content_root()
    path = root / course_id / job_id
    inside(root, path)
    return path


def write_json(path: Path, data) -> None:
    """Atomic UTF-8 JSON write with a unique temp name."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def read_json(path: Path, limit=MAX_JOB_BYTES):
    if not path.is_file() or path.is_symlink():
        raise ContentError(f"{path.name} is missing")
    if path.stat().st_size > limit:
        raise ContentError(f"{path.name} is too large")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        raise ContentError(f"{path.name} is unreadable") from None


def _append(event: dict) -> None:
    root = config.content_root()
    root.mkdir(parents=True, exist_ok=True)
    with _LOCK, open(index_path(), "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def events():
    """Every parseable line of jobs.jsonl, oldest first; nothing when it is absent."""
    path = index_path()
    if not path.is_file():
        return []
    if path.stat().st_size > MAX_INDEX_BYTES:
        raise ContentError("data/content/jobs.jsonl is too large to read")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and isinstance(row.get("job_id"), str):
            rows.append(row)
    return rows


def create(course_id, backend, spec, *, deadline_seconds):
    job_id = new_id()
    directory = job_dir(course_id, job_id)
    directory.mkdir(parents=True, exist_ok=False)
    created = now_iso()
    job = {"job_id": job_id, "backend": backend, "kind": spec.get("kind", backend),
           "course_id": course_id, "script_id": spec.get("script_id"), "status": "queued",
           "created_at": created, "updated_at": created, "deadline": time.time() + deadline_seconds,
           "outputs": {}, "sha256": {}, "review": "candidate", "error": None}
    write_json(directory / "spec.json", spec)
    write_json(directory / "job.json", job)
    _append({"event": "created", "job_id": job_id, "course_id": course_id, "backend": backend,
             "status": "queued", "at": created})
    return job


def _course_of(job_id):
    for row in events():
        if row.get("job_id") == job_id and row.get("event") == "created":
            return row.get("course_id")
    raise ContentError("Unknown content job")


def load(job_id) -> dict:
    """The stored job record (no deadline rule applied)."""
    check_id(job_id, JOB_ID, "job id")
    course_id = _course_of(job_id)
    job = read_json(job_dir(course_id, job_id) / "job.json")
    if job.get("job_id") != job_id or job.get("course_id") != course_id:
        raise ContentError("Content job record does not match its folder")
    return job


def save(job, event) -> None:
    job["updated_at"] = now_iso()
    write_json(job_dir(job["course_id"], job["job_id"]) / "job.json", job)
    _append({"event": event, "job_id": job["job_id"], "course_id": job["course_id"],
             "backend": job["backend"], "status": job["status"], "at": job["updated_at"]})


def view(job, now=None) -> dict:
    """What callers see: the deadline rule applied and the candidate label added."""
    shown = dict(job)
    if shown.get("status") in ("queued", "running") and (now or time.time()) > float(shown.get("deadline", 0)):
        shown["status"], shown["error"] = "failed", DEAD
    if shown.get("status") == "completed" and shown.get("review") == "candidate":
        shown["label"] = CANDIDATE_LABEL
    return shown


def status(job_id) -> dict:
    return view(load(job_id))


def read_spec(job) -> dict:
    return read_json(job_dir(job["course_id"], job["job_id"]) / "spec.json")


def list_jobs(course_id=None):
    if course_id is not None:
        check_course(course_id)
    found = []
    for row in events():
        if row.get("event") != "created" or (course_id and row.get("course_id") != course_id):
            continue
        try:
            found.append(view(read_json(job_dir(row["course_id"], row["job_id"]) / "job.json")))
        except (ContentError, KeyError):
            continue
    return sorted(found, key=lambda job: job.get("created_at", ""), reverse=True)


def active_count() -> int:
    return sum(1 for job in list_jobs() if job["status"] in ("queued", "running"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
