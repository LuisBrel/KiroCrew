"""Course-linked files imported into the Learning Hub Library.

KiroCrew owns the authenticated multipart upload (``POST /api/upload/file``).
This module accepts only the resulting path, verifies that it is a regular file
inside KiroCrew's uploads directory, copies it into the app's own data root and
stores the course/unit/section association. No learner-facing API exposes a
host filesystem path after import.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import uuid
from pathlib import Path

import content_routes
import practice
import study_timer

SCHEMA = "learning-hub.library/v1"
RESOURCE_RE = re.compile(r"^lr-[0-9a-f]{20}$")
MAX_META = 2 * 1024 * 1024
MAX_FILE = 512 * 1024 * 1024
MAX_TITLE = 240
MAX_RESOURCES = 500
UPLOAD_PREFIX = re.compile(r"^[0-9a-f]{32}_(?=.+$)")

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".md": "text/markdown; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".vtt": "text/vtt; charset=utf-8",
    ".srt": "text/plain; charset=utf-8",
}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
AUDIO_EXT = {".wav", ".mp3", ".m4a"}
VIDEO_EXT = {".mp4", ".webm"}
ZIP_DOC_EXT = {".docx", ".pptx", ".xlsx"}


def library_root() -> Path:
    return study_timer._app_data() / "library"


def _course_root(course: str) -> Path:
    return library_root() / practice.check_course(course)


def _meta_path(course: str) -> Path:
    return library_root() / f"{practice.check_course(course)}.json"


def _data_home() -> Path:
    """The KiroCrew data home, injectable by tests and overridden by KIROCREW_HOME."""
    try:
        from kiro_crew.config.paths import data_home
        return Path(data_home()).expanduser()
    except (ImportError, OSError):
        configured = os.environ.get("KIROCREW_HOME")
        return Path(configured).expanduser() if configured else Path.home() / ".kiro" / "crew"


def uploads_root() -> Path:
    return (_data_home() / "uploads").resolve(strict=True)


def _read(course: str) -> dict:
    data = practice.read_json(_meta_path(course), MAX_META)
    if data is None:
        return {"schema": SCHEMA, "course_id": course, "resources": []}
    if data.get("schema") != SCHEMA or data.get("course_id") != course \
            or not isinstance(data.get("resources"), list):
        raise ValueError("This course's Library index is malformed")
    return data


def _text(value, name: str, cap: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > cap:
        raise ValueError(f"{name} must be text of at most {cap} characters")
    return value.strip()


def _scope(value) -> str:
    if not isinstance(value, str):
        raise ValueError("Choose the course, unit or section this material belongs to")
    return practice.check_scope(value)


def _kind(suffix: str) -> str:
    if suffix in IMAGE_EXT:
        return "image"
    if suffix in AUDIO_EXT:
        return "audio"
    if suffix in VIDEO_EXT:
        return "video"
    return "document"


def _source_name(value: str) -> str:
    name = Path(value).name.replace("\x00", "").strip()
    name = UPLOAD_PREFIX.sub("", name)
    name = re.sub(r"[^A-Za-z0-9._ -]+", "_", name).strip(" .")
    if not name:
        raise ValueError("The file name is not usable")
    return name[:180]


def _verify_upload(raw_path) -> tuple[Path, str, int]:
    if not isinstance(raw_path, str) or not raw_path:
        raise ValueError("Choose a file first")
    candidate = Path(raw_path).expanduser()
    if candidate.is_symlink() or not candidate.is_file():
        raise ValueError("The uploaded file is unavailable")
    try:
        source = candidate.resolve(strict=True)
        root = uploads_root()
    except OSError:
        raise ValueError("The uploaded file is unavailable") from None
    if not source.is_relative_to(root):
        raise ValueError("Only files created by KiroCrew's uploader can be imported")
    suffix = source.suffix.lower()
    if suffix not in MEDIA_TYPES:
        raise ValueError(f"Unsupported Library file type: {suffix or 'none'}")
    size = source.stat().st_size
    if size <= 0:
        raise ValueError("The uploaded file is empty")
    if size > MAX_FILE:
        raise ValueError("The uploaded file is too large to add to the Library")
    if suffix in ZIP_DOC_EXT:
        with source.open("rb") as handle:
            if handle.read(4) not in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
                raise ValueError("The uploaded document does not match its file type")
    return source, _source_name(source.name), size


def _copy_verified(source: Path, destination: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    copied = 0
    with source.open("rb") as src, destination.open("xb") as dst:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            copied += len(chunk)
            if copied > MAX_FILE:
                raise ValueError("The uploaded file is too large to add to the Library")
            digest.update(chunk)
            dst.write(chunk)
        dst.flush()
        os.fsync(dst.fileno())
    os.chmod(destination, 0o600)
    return copied, digest.hexdigest()


def read_uploaded_pdf(upload_path: str) -> tuple[str, bytes]:
    """Read a bounded PDF from the same authenticated upload area as Library imports."""
    limit = 8 * 1024 * 1024
    try:
        source, filename, size = _verify_upload(upload_path)
        if source.suffix.lower() != ".pdf" or size > limit:
            raise ValueError("Choose a PDF no larger than 8 MiB")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(source, flags)
        try:
            opened = os.fstat(fd)
            if not stat.S_ISREG(opened.st_mode) or opened.st_size > limit:
                raise ValueError("Choose a regular PDF file no larger than 8 MiB")
            if opened.st_size != size:
                raise ValueError("The uploaded PDF changed during import")
            with os.fdopen(fd, "rb", closefd=False) as handle:
                content = handle.read(limit + 1)
        finally:
            os.close(fd)
    except OSError:
        raise ValueError("The uploaded PDF is unavailable") from None
    if len(content) != size or not content.startswith(b"%PDF-"):
        raise ValueError("The uploaded PDF is invalid or changed during import")
    return filename, content


def _public(record: dict) -> dict:
    return {key: record[key] for key in (
        "resource_id", "course_id", "title", "scope", "kind", "mime",
        "filename", "original_name", "bytes", "sha256", "created_at",
    )}


def list_resources(course_id: str, *, query="", payload=None) -> dict:
    course = practice.check_course(course_id)
    if query or payload:
        raise ValueError("Library reads take no query or body")
    rows = [_public(row) for row in _read(course)["resources"]]
    rows.sort(key=lambda row: (row["created_at"], row["resource_id"]), reverse=True)
    return {"course_id": course, "resources": rows}


def import_file(course_id: str, payload, *, query="", now=None) -> dict:
    course = practice.check_course(course_id)
    if query:
        raise ValueError("The Library import route takes no query")
    if not isinstance(payload, dict) or set(payload) != {"upload_path", "scope", "title"}:
        raise ValueError("Adding material needs upload_path, scope and title")
    scope = _scope(payload.get("scope"))
    title = _text(payload.get("title"), "title", MAX_TITLE)
    source, filename, expected_size = _verify_upload(payload.get("upload_path"))
    resource_id = "lr-" + uuid.uuid4().hex[:20]
    course_dir = _course_root(course)
    folder = course_dir / resource_id
    staging = course_dir / f".{resource_id}.import"
    if folder.exists() or staging.exists():
        raise ValueError("The Library could not allocate a storage folder")
    try:
        staging.mkdir(parents=True)
        destination = staging / filename
        copied, digest = _copy_verified(source, destination)
        if copied != expected_size:
            raise ValueError("The uploaded file changed while it was being imported")
        os.replace(staging, folder)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    record = {
        "resource_id": resource_id,
        "course_id": course,
        "title": title,
        "scope": scope,
        "kind": _kind(destination.suffix.lower()),
        "mime": MEDIA_TYPES[destination.suffix.lower()],
        "filename": filename,
        "original_name": source.name[:MAX_TITLE],
        "bytes": copied,
        "sha256": digest,
        "created_at": practice.iso(practice.as_datetime(now)),
    }
    with practice.STORE_LOCK:
        data = _read(course)
        duplicate = next((row for row in data["resources"]
                          if row.get("sha256") == digest and row.get("scope") == scope), None)
        if duplicate is not None:
            shutil.rmtree(folder, ignore_errors=True)
            return {"status": "already-imported", "resource": _public(duplicate)}
        if len(data["resources"]) >= MAX_RESOURCES:
            shutil.rmtree(folder, ignore_errors=True)
            raise ValueError("This course's Library already holds 500 added files")
        data["resources"].append(record)
        try:
            practice.atomic_write_json(_meta_path(course), data)
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise
    return {"status": "added", "resource": _public(record)}


def _resource(course: str, resource_id: str) -> dict:
    if not isinstance(resource_id, str) or not RESOURCE_RE.fullmatch(resource_id):
        raise ValueError("Invalid Library resource")
    row = next((item for item in _read(course)["resources"]
                if item.get("resource_id") == resource_id), None)
    if row is None:
        raise KeyError("Unknown Library resource")
    return row


def serve_file(course_id: str, resource_id: str) -> content_routes.FileReply:
    course = practice.check_course(course_id)
    row = _resource(course, resource_id)
    root = _course_root(course).resolve(strict=True)
    target = (root / resource_id / row["filename"]).resolve(strict=True)
    if not target.is_relative_to(root) or target.is_symlink() or not target.is_file():
        raise ValueError("The Library file is unavailable")
    size = target.stat().st_size
    if size != row["bytes"]:
        raise ValueError("The Library file changed after import")
    handle = target.open("rb")
    try:
        return content_routes.FileReply(row["mime"], row["filename"], handle=handle, size=size)
    except BaseException:
        handle.close()
        raise


def delete_resource(course_id: str, resource_id: str, payload=None, *, query="", now=None) -> dict:
    course = practice.check_course(course_id)
    if query or payload:
        raise ValueError("Library deletes take no query or body")
    with practice.STORE_LOCK:
        data = _read(course)
        row = _resource(course, resource_id)
        folder = _course_root(course) / resource_id
        stamp = practice.as_datetime(now).strftime("%Y%m%dT%H%M%SZ")
        trash = _course_root(course) / ".trash" / f"{stamp}-{resource_id}"
        trash.parent.mkdir(parents=True, exist_ok=True)
        if folder.exists():
            os.replace(folder, trash)
        data["resources"] = [item for item in data["resources"]
                             if item.get("resource_id") != resource_id]
        practice.atomic_write_json(_meta_path(course), data)
    return {"status": "removed", "resource": _public(row), "recoverable": True}


def handles(parts) -> bool:
    parts = list(parts or [])
    return len(parts) >= 3 and parts[0] == "courses" and parts[2] == "library-resources"


def dispatch(method: str, parts, payload, query=""):
    if not handles(parts):
        raise KeyError("Unknown Library route")
    course = practice.check_course(parts[1])
    if len(parts) == 3 and method == "GET":
        return list_resources(course, query=query, payload=payload)
    if len(parts) == 3 and method == "POST":
        return import_file(course, payload, query=query)
    if len(parts) == 5 and parts[4] == "file" and method == "GET":
        if payload:
            raise ValueError("Library file reads take no body")
        return serve_file(course, parts[3])
    if len(parts) == 5 and parts[4] == "delete" and method == "POST":
        return delete_resource(course, parts[3], payload, query=query)
    raise KeyError("Unknown Library route")
