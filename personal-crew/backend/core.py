"""Shared guards for every panel write: path allowlist, atomic writes, errors.

Security model (each guard has a test in tests/test_panel_backend.py):

* Paths from the client are RELATIVE strings checked segment by segment: no
  absolute path, no drive, no backslash, no ``..``/``.``, no empty or hidden
  segment, no NUL, no Windows device name. The joined path is then refused if any
  component under the app root is a symlink or junction, and its resolved form
  must still sit inside the app root.
* Writes are allowed only to an explicit allowlist (see ``WRITE_ALLOW``); every
  writer calls ``assert_writable`` again right before ``atomic_write``.
* ``atomic_write`` writes a temp file in the same folder, fsyncs it and
  ``os.replace``s it over the target, so a reader never sees half a file.
"""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import tempfile
import threading
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent

MAX_BODY = 640_000            # request body cap (bytes)
READ_CAP = 512_000            # largest text file the panel will show
DIFF_CAP = 200_000            # largest diff returned to the page

_SEG = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._ +()-]{0,127}$")
_WIN_DEVICES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}

# (first segments, glob-ish rule) of every place the panel may write.
#   skills/<skill>/**.{md,yaml,yml,json}   only through skills_fs (it adds the per-file policy)
#   data/briefing/youtube-channels.json     the channel list
#   data/briefing/source-overrides.json     source switches and the sources Luis added
#   data/linkedin/voice-profile.md          the LinkedIn voice profile form
#   data/edits/**                           the edit journal and its backups
WRITE_ALLOW = (
    ("skills",),
    ("data", "briefing", "youtube-channels.json"),
    ("data", "briefing", "source-overrides.json"),
    ("data", "briefing", "brief-run.json"),
    ("data", "briefing", "brief-run.log"),
    ("data", "linkedin", "voice-profile.md"),
    ("data", "personal-crew-radar"),
    ("data", "projects-goals"),
    ("data", "edits"),
)
EDIT_EXT = {".md", ".yaml", ".yml", ".json"}

try:
    import fcntl  # macOS / Linux
except ImportError:  # Windows: in-process locking only (the app ships for macOS)
    fcntl = None


class _PathLock:
    """A re-entrant in-process lock plus an advisory OS file lock on the first entry.

    The page (inside the gateway) and the conductor's configure.py (its own
    process) both read-modify-write the same files, so a threading lock alone
    cannot keep one from losing the other's change.
    """

    def __init__(self, key: str):
        self._rlock = threading.RLock()
        self._depth = 0
        self._fh = None
        self._file = os.path.join(tempfile.gettempdir(),
                                  "kirocrew-personal-crew-%s.lock" % hashlib.sha256(key.encode()).hexdigest()[:20])

    def __enter__(self):
        self._rlock.acquire()
        try:
            if self._depth == 0 and fcntl is not None:
                self._fh = open(self._file, "a")
                fcntl.flock(self._fh, fcntl.LOCK_EX)
        except BaseException:
            if self._fh is not None:
                self._fh.close()
                self._fh = None
            self._rlock.release()
            raise
        self._depth += 1
        return self

    def __exit__(self, *exc):
        self._depth -= 1
        if self._depth == 0 and self._fh is not None:
            try:
                fcntl.flock(self._fh, fcntl.LOCK_UN)
            finally:
                self._fh.close()
                self._fh = None
        self._rlock.release()
        return False


_locks: dict[str, _PathLock] = {}
_locks_guard = threading.Lock()


class PanelError(Exception):
    """An expected refusal: shown to Luis as-is."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def lock_for(path: Path) -> _PathLock:
    # Resolve aliases in the parent directory while leaving the leaf name
    # untouched. Resolving the full path would follow a leaf symlink before
    # callers have had a chance to refuse it.
    absolute = os.path.abspath(os.fspath(path))
    key = os.path.normcase(os.path.join(os.path.realpath(os.path.dirname(absolute)),
                                        os.path.basename(absolute)))
    with _locks_guard:
        return _locks.setdefault(key, _PathLock(key))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def clean_rel(rel) -> tuple[str, ...]:
    """Validate a client-supplied relative path and return its segments."""
    if not isinstance(rel, str):
        raise PanelError("bad_path", "A path must be text.")
    if not rel or len(rel) > 400:
        raise PanelError("bad_path", "The path is empty or too long.")
    if "\x00" in rel or "\\" in rel or ":" in rel:
        raise PanelError("bad_path", "The path contains a character that is not allowed.")
    if rel.startswith("/") or rel.startswith("~"):
        raise PanelError("bad_path", "Absolute paths are not allowed.")
    parts = tuple(rel.split("/"))
    for p in parts:
        if p in ("", ".", ".."):
            raise PanelError("bad_path", "The path may not contain empty, '.' or '..' segments.")
        if not _SEG.match(p) or p.endswith((" ", ".")):
            raise PanelError("bad_path", f"'{p}' is not an allowed file or folder name.")
        if p.split(".")[0].lower() in _WIN_DEVICES:
            raise PanelError("bad_path", f"'{p}' is a reserved device name.")
    return parts


def _is_link(p: Path) -> bool:
    if p.is_symlink():
        return True
    isj = getattr(os.path, "isjunction", None)
    return bool(isj and isj(p))


def resolve_inside(root: Path, parts: tuple[str, ...]) -> Path:
    """Join ``parts`` under ``root``; refuse symlinks/junctions and escapes."""
    cur = root
    for p in parts:
        cur = cur / p
        if _is_link(cur):
            raise PanelError("bad_path", "Links are not followed by the panel.", 403)
    real_root = root.resolve()
    real = cur.resolve(strict=False)
    try:
        real.relative_to(real_root)
    except ValueError:
        raise PanelError("bad_path", "That path is outside the app.", 403) from None
    return cur


def rel_of(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def assert_writable(root: Path, path: Path) -> None:
    """Last check before any write: the target must match WRITE_ALLOW."""
    rel = rel_of(root, path)
    parts = clean_rel(rel)
    resolve_inside(root, parts)
    for allow in WRITE_ALLOW:
        if parts[: len(allow)] == allow:
            if allow == ("skills",) and (len(parts) < 3 or Path(parts[-1]).suffix.lower() not in EDIT_EXT):
                break
            return
    raise PanelError("not_writable", f"The panel may not write {rel}.", 403)


def atomic_write(root: Path, path: Path, data: bytes) -> None:
    assert_writable(root, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    resolve_inside(root, clean_rel(rel_of(root, path.parent)))  # re-check after mkdir
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def read_bytes_capped(path: Path, cap: int = READ_CAP) -> bytes | None:
    """File bytes, or None when the file is missing. Refuses files over ``cap``."""
    try:
        size = path.stat().st_size
    except FileNotFoundError:
        return None
    if size > cap:
        raise PanelError("too_large", f"{path.name} is {size} bytes; the panel shows files up to {cap}.", 413)
    return path.read_bytes()


def encode_text(text) -> bytes:
    """UTF-8 bytes of client text; refuses non-text, NULs and lone surrogates."""
    if not isinstance(text, str):
        raise PanelError("bad_content", "The content must be text.")
    if "\x00" in text:
        raise PanelError("bad_content", "The content contains a NUL character.")
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        raise PanelError("bad_content", "The content is not valid UTF-8 text.") from None


def json_schema_problems(root: Path, schema_rel: str, doc) -> list[str] | None:
    """Validate ``doc`` against the JSON Schema at ``schema_rel``; None when there is none.

    The schemas are the briefing skill's own contract files (worker F). A broken
    schema file is reported, never silently skipped.
    """
    p = root / schema_rel
    if not p.is_file():
        return None
    try:
        import jsonschema  # noqa: PLC0415 - optional; the gateway ships it
    except ImportError:
        return None
    try:
        import json  # noqa: PLC0415
        schema = json.loads(p.read_text(encoding="utf-8"))
        cls = jsonschema.Draft202012Validator if "2020-12" in str(schema.get("$schema", "")) else jsonschema.validators.validator_for(schema)
        return [e.message for e in cls(schema).iter_errors(doc)][:10]
    except Exception as exc:  # noqa: BLE001 - a broken schema file must not block Luis's list
        return [f"schema file could not be used: {exc}"]


def plan(rel: str, before: bytes | None, after: bytes) -> dict:
    """What a write WOULD do, for a preview: the diff and both hashes. Nothing is written."""
    old = before.decode("utf-8", "replace") if before is not None else ""
    return {"path": rel, "base_sha": sha256_bytes(before) if before is not None else None,
            "new_sha": sha256_bytes(after), "changed": before != after,
            "diff": unified_diff(old, after.decode("utf-8"), rel)}


def unified_diff(old: str, new: str, path: str) -> str:
    lines = difflib.unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                 fromfile="a/" + path, tofile="b/" + path, n=3)
    out = "".join(l if l.endswith("\n") else l + "\n" for l in lines)
    if len(out) > DIFF_CAP:
        out = out[:DIFF_CAP] + "\n… diff truncated …\n"
    return out.rstrip("\n")
