"""Shared contract for Learning Hub content backends (A4 audit section 2.1).

Every backend answers ``status()`` with a pure probe -- file paths,
``shutil.which()`` and ``importlib.util.find_spec()`` only; never a network
call, a subprocess or a model load -- and ``render(spec, out_dir)`` writes only
inside ``out_dir``. Words (podcast scripts, slide narration, variants) are
written by the tutor agents; no backend calls a language model.
"""
from __future__ import annotations

import re
import struct
import time
import zlib
from pathlib import Path
from typing import Literal, Protocol, TypedDict

STATES = ("ready", "not-installed", "not-configured", "unsupported-platform", "error")
State = Literal["ready", "not-installed", "not-configured", "unsupported-platform", "error"]
#: Backend names, in the order the GUI lists them. Narrated slides are their own
#: kind and are never registered as generated video (R13 ruling on A4 D1).
BACKENDS = ("narration", "podcast", "image", "narrated-slides", "variant")
JOB_STATUSES = ("queued", "running", "completed", "failed")
ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
SIMPLE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
JOB_ID = re.compile(r"cg-[0-9a-f]{24}")
SCRIPT_ID = re.compile(r"cs-[0-9a-f]{24}")
CANDIDATE_LABEL = "Candidate - check it against your sources before relying on it."


class ContentError(ValueError):
    """A refused content request; the message is safe to show the learner."""


class BackendStatus(TypedDict):
    backend: str
    engine: str
    state: State
    detail: str
    fix: str | None
    model_id: str | None
    checked_at: str


class Job(TypedDict):
    job_id: str
    backend: str
    kind: str
    course_id: str
    script_id: str | None
    status: Literal["queued", "running", "completed", "failed"]
    created_at: str
    updated_at: str
    deadline: float
    outputs: dict
    sha256: dict
    review: Literal["candidate", "reviewed"]
    error: str | None


class Backend(Protocol):
    name: str

    def status(self) -> BackendStatus: ...

    def render(self, spec: dict, out_dir: Path) -> dict: ...


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def make_status(backend, engine, state, detail, fix=None, model_id=None) -> BackendStatus:
    if state not in STATES:
        raise ValueError(f"Unknown backend state {state!r}")
    return {"backend": backend, "engine": engine, "state": state, "detail": str(detail)[:500],
            "fix": fix, "model_id": model_id, "checked_at": now_iso()}


def courses():
    try:
        from course_catalog import COURSES
    except ImportError:  # imported as backend.content without backend/ on sys.path
        from ..course_catalog import COURSES
    return COURSES


def check_course(course_id):
    if not isinstance(course_id, str) or course_id not in courses():
        raise ContentError("Unknown course")
    return course_id


def check_id(value, pattern=ID_PATTERN, what="identifier"):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ContentError(f"Invalid {what}")
    return value


def clean_text(value, what, *, low=1, high=2500):
    """Trimmed text within bounds, with no speech-control markup or control characters."""
    if not isinstance(value, str):
        raise ContentError(f"{what} must be text")
    text = value.strip()
    if not low <= len(text) <= high:
        raise ContentError(f"{what} must be {low}-{high} characters")
    if "[[" in text or any(ord(c) < 32 and c not in "\n\t" for c in text):
        raise ContentError(f"{what} cannot contain speech-control markup or control characters")
    return text


def inside(root: Path, path: Path) -> Path:
    """*path* resolved, refused unless it stays inside *root* with no symlink on the way."""
    root_resolved = Path(root).resolve()
    resolved = Path(path).resolve()
    if resolved != root_resolved and not resolved.is_relative_to(root_resolved):
        raise ContentError("Path escapes the content folder")
    probe = Path(path)
    while probe != probe.parent and probe != Path(root):
        if probe.is_symlink():
            raise ContentError("Content paths cannot contain symlinks")
        probe = probe.parent
    return resolved


def solid_png(width: int, height: int, rgb=(31, 41, 55)) -> bytes:
    """A valid RGB PNG of one colour, stdlib only."""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    row = b"\x00" + bytes(rgb) * width
    raw = zlib.compress(row * height, 9)
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


def png_size(path: Path):
    """(width, height) of a PNG file, or a ContentError when it is not one."""
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ContentError("The image output is not a PNG file")
    return struct.unpack(">II", head[16:24])
