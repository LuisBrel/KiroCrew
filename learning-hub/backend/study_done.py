"""Persistent per-course section completion ticks (survives app updates and reloads)."""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from pathlib import Path

import study_timer

_LOCK = threading.RLock()
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$")
MAX_BYTES = 1024 * 1024


def _store_path() -> Path:
    return study_timer._app_data() / "study" / "completed_sections.json"


def _read_all() -> dict[str, list[str]]:
    path = _store_path()
    try:
        if not path.is_file() or path.stat().st_size > MAX_BYTES:
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out: dict[str, list[str]] = {}
    for cid, sids in data.items():
        if isinstance(cid, str) and isinstance(sids, list):
            clean = [s for s in sids if isinstance(s, str) and _SAFE_ID.fullmatch(s)]
            if clean:
                out[cid] = sorted(set(clean))
    return out


def _atomic_write(data: dict[str, list[str]]) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".completed_sections_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def read_course(course_id: str) -> set[str]:
    """Return the persisted completed section IDs for *course_id*."""
    with _LOCK:
        return set(_read_all().get(course_id, []))


def read_courses(course_ids) -> dict[str, set[str]]:
    """Return a consistent completion snapshot for the requested courses."""
    with _LOCK:
        state = _read_all()
        return {course_id: set(state.get(course_id, ())) for course_id in course_ids}


def set_sections(course_id: str, section_ids: list[str], done: bool) -> list[str]:
    """Mark one or more section IDs as done or not done for *course_id*."""
    if not isinstance(section_ids, list) or not section_ids or len(section_ids) > 500:
        raise ValueError("section_ids must be a list of 1..500 section IDs")
    clean = []
    for sid in section_ids:
        if not isinstance(sid, str) or not _SAFE_ID.fullmatch(sid):
            raise ValueError("Invalid section_id")
        clean.append(sid)
    if type(done) is not bool:
        raise ValueError("done must be a boolean")
    with _LOCK:
        all_data = _read_all()
        cur = set(all_data.get(course_id, []))
        if done:
            cur.update(clean)
        else:
            cur.difference_update(clean)
        all_data[course_id] = sorted(cur)
        _atomic_write(all_data)
        return all_data[course_id]
