"""Store learner-submitted bug reports and optional screenshots in app data."""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import tempfile
import threading
import uuid
import zlib
from pathlib import Path

import study_timer
import tutor_modes
from course_catalog import COURSES

REPORT_FIELDS = ("description", "route", "course_id", "tutor_mode", "logs", "screenshot_data_url")
STATUSES = ("open", "in_progress", "resolved", "closed")
MAX_SCREENSHOT_BYTES = 1_500_000  # 1.5 MB before base64 and the JSON envelope
MAX_LOG_BYTES = 32 * 1024
_REPORT_ID = re.compile(r"[0-9a-f]{32}")
_PNG_PREFIX = "data:image/png;base64,"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_LOCK = threading.Lock()


def _root() -> Path:
    return study_timer._app_data() / "bug-reports"


def _atomic_write(path: Path, data: bytes) -> None:
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def _json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def _read_index(root: Path) -> list[str]:
    try:
        index = json.loads((root / "index.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    ids = index.get("reports") if isinstance(index, dict) else None
    if not isinstance(ids, list) or any(not isinstance(rid, str) or not _REPORT_ID.fullmatch(rid) for rid in ids):
        raise OSError("Bug report index is invalid")
    return ids


def _text(payload: dict, field: str, limit: int) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must contain 1 to {limit} characters")
    return value.strip()


def _is_png(data: bytes) -> bool:
    # Validate the container without decompressing untrusted image data.
    if not data.startswith(_PNG_SIGNATURE) or data[8:16] != b"\x00\x00\x00\rIHDR":
        return False
    if len(data) < 33 or not int.from_bytes(data[16:20], "big") or not int.from_bytes(data[20:24], "big"):
        return False
    offset = len(_PNG_SIGNATURE)
    has_image_data = False
    while offset + 12 <= len(data):
        size = int.from_bytes(data[offset:offset + 4], "big")
        tag = data[offset + 4:offset + 8]
        end = offset + 8 + size
        if end + 4 > len(data) or zlib.crc32(data[offset + 4:end]) != int.from_bytes(data[end:end + 4], "big"):
            return False
        if tag == b"IEND":
            return has_image_data and size == 0 and end + 4 == len(data)
        has_image_data |= tag == b"IDAT" and size > 0
        offset = end + 4
    return False


def _decode_screenshot(value) -> bytes | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.startswith(_PNG_PREFIX):
        raise ValueError("screenshot_data_url must be a base64 PNG data URL")
    if len(value) - len(_PNG_PREFIX) > 4 * ((MAX_SCREENSHOT_BYTES + 2) // 3):
        raise ValueError("Screenshot must be at most 1.5 MB")
    try:
        data = base64.b64decode(value[len(_PNG_PREFIX):], validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Screenshot contains invalid base64") from None
    if len(data) > MAX_SCREENSHOT_BYTES:
        raise ValueError("Screenshot must be at most 1.5 MB")
    if not _is_png(data):
        raise ValueError("Screenshot must be a valid PNG")
    return data


def save_bug_report(payload: dict) -> dict:
    if not isinstance(payload, dict) or set(payload) - set(REPORT_FIELDS):
        raise ValueError("Expected a bug report with supported fields")
    description = _text(payload, "description", 4000)
    route = _text(payload, "route", 1024)
    if not route.isprintable():
        raise ValueError("route must be printable text on one line")
    course_id = payload.get("course_id")
    if course_id not in (None, "") and course_id not in COURSES:
        raise ValueError("Unknown course_id")
    mode = payload.get("tutor_mode")
    if mode not in (None, "") and not tutor_modes.is_mode(mode):
        raise ValueError("Unknown tutor_mode")
    logs = payload.get("logs", [])
    if not isinstance(logs, (list, str)):
        raise ValueError("logs must be a list or string")
    try:
        log_size = len(json.dumps(logs, ensure_ascii=True, allow_nan=False))
    except (ValueError, TypeError, RecursionError):
        raise ValueError("logs must contain valid JSON") from None
    if log_size > MAX_LOG_BYTES:
        raise ValueError("logs must be at most 32 KiB when encoded as JSON")

    screenshot = _decode_screenshot(payload.get("screenshot_data_url"))
    report_id = uuid.uuid4().hex
    now = study_timer.now_utc()
    report = {
        "id": report_id, "status": "open", "created_at": now, "updated_at": now,
        "description": description, "route": route, "course_id": course_id or None,
        "tutor_mode": mode or None, "logs": logs,
        "screenshot": f"{report_id}.png" if screenshot is not None else None,
    }
    report_bytes = _json_bytes(report)
    root = _root()
    report_path = root / f"{report_id}.json"
    screenshot_path = root / f"{report_id}.png"
    # The index publishes the report only after both files have been committed.
    # Status lives in the report JSON, so an update replaces a single file.
    with _LOCK:
        ids = _read_index(root)
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            if screenshot is not None:
                _atomic_write(screenshot_path, screenshot)
            _atomic_write(report_path, report_bytes)
            _atomic_write(root / "index.json", _json_bytes({"reports": [report_id, *ids]}))
        except OSError:
            report_path.unlink(missing_ok=True)
            screenshot_path.unlink(missing_ok=True)
            raise
    return report


def list_bug_reports() -> list[dict]:
    root = _root()
    with _LOCK:
        return [json.loads((root / f"{rid}.json").read_text(encoding="utf-8")) for rid in _read_index(root)]


def update_bug_report_status(report_id: str, status: str) -> dict:
    if not isinstance(report_id, str) or not _REPORT_ID.fullmatch(report_id):
        raise ValueError("Invalid bug report ID")
    if status not in STATUSES:
        raise ValueError("status must be one of: " + ", ".join(STATUSES))
    root = _root()
    with _LOCK:
        if report_id not in _read_index(root):
            raise KeyError("Bug report not found")
        path = root / f"{report_id}.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        if report["status"] != status:
            report.update(status=status, updated_at=study_timer.now_utc())
            _atomic_write(path, _json_bytes(report))
        return report
