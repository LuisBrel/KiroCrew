"""Bounded owner-workspace file access; not a hostile-process OS sandbox."""
from __future__ import annotations
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
from .errors import PolicyViolationError


def contained(root: Path, relative: str, *, existing: bool = False) -> Path:
    root = root.resolve(strict=True)
    parts = relative.split('/') if isinstance(relative, str) else []
    if not parts or any(p in {'', '.', '..'} for p in parts) or '\\' in relative or '\0' in relative or ':' in relative or PurePosixPath(relative).is_absolute():
        raise PolicyViolationError('PATH_INVALID', 'Use an unambiguous contained relative path')
    candidate = root
    for part in parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise PolicyViolationError('SYMLINK_FORBIDDEN', 'File operations may not traverse symbolic links')
    if not candidate.resolve().is_relative_to(root):
        raise PolicyViolationError('PATH_ESCAPE', 'Path leaves the selected root')
    if existing and not candidate.is_file():
        raise PolicyViolationError('FILE_REQUIRED', 'A contained regular file is required')
    return candidate


def bounded_bytes(root: Path, relative: str, limit: int = 1_000_000) -> bytes:
    if limit < 1:
        raise ValueError('Positive read limit required')
    path = contained(root, relative, existing=True)
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > limit:
            raise PolicyViolationError('FILE_LIMIT', 'Only bounded regular files are accepted')
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    if len(data) > limit:
        raise PolicyViolationError('FILE_LIMIT', 'File grew beyond the read limit')
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise PolicyViolationError('SOURCE_CHANGED', 'File changed while being inspected')
    return data


def atomic_text(root: Path, relative: str, text: str, *, mode: int = 0o644) -> None:
    path = contained(root, relative)
    if not path.parent.is_dir():
        raise PolicyViolationError('DIRECTORY_REQUIRED', 'Create and review the output directory first')
    descriptor, temporary = tempfile.mkstemp(prefix='.protocol-write-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        contained(root, relative)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
