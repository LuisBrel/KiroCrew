"""Portable file primitives behind the protocol's own guards (standard library only).

Two things the protocol relies on are POSIX-only: ``os.O_NOFOLLOW`` and
``fcntl.flock``. Both are wrapped here once, so every caller keeps the same
guarantee on Windows instead of failing to import or silently losing it.

``open_nofollow(path, flags, mode)`` is ``os.open`` that never follows a final
symlink or reparse point (a Windows junction is one). ``O_NOFOLLOW`` is still
passed where the OS has it. On every OS the path is lstat-ed BEFORE the open, so
a link is refused without being opened, and AFTER the open the descriptor must
be the very object that was inspected (same ``st_dev``/``st_ino``) with the path
still not a link, so a swap in between is refused too. A link refusal raises
``OSError(ELOOP)``, as ``O_NOFOLLOW`` itself does.

``flock(file, operation)`` is ``fcntl.flock`` on POSIX and ``LockFileEx`` on
Windows, with fcntl's own operations: ``LOCK_SH`` or ``LOCK_EX``, optionally
``| LOCK_NB``, and ``LOCK_UN``. Shared locks coexist and exclude an exclusive
one; a blocking request waits for the holder; a contended ``LOCK_NB`` request
raises ``BlockingIOError``; closing the file releases the lock. Windows locks
are mandatory, so lock only a dedicated lock file, as every caller here does.

``fsync_file(path)`` and ``fsync_directory(path)`` make a written file and a
rename/link into a directory durable. Windows flushes a file only through a
writable handle (``os.fsync`` of a read-only descriptor is EBADF there) and has
no directory fsync (``os.open`` cannot open a directory; NTFS journals the
entry), so the file is opened read-write there and the directory call is a no-op.
"""
from __future__ import annotations

import errno
import os
import stat

try:
    import fcntl as _fcntl
except ImportError:  # Windows
    _fcntl = None

_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def is_link(info: os.stat_result) -> bool:
    """True for a symlink, or for any Windows reparse point (junctions included)."""
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & _REPARSE_POINT)


def path_is_link(path) -> bool:
    """``Path.is_symlink()`` that also sees Windows reparse points. A junction needs no
    privilege and is not a symlink to Python, so a component check built on
    ``is_symlink()`` let one through. A missing path (or one below a file) is not a link."""
    try:
        return is_link(os.lstat(path))
    except (FileNotFoundError, NotADirectoryError):
        return False


def _identity(info: os.stat_result) -> tuple:
    return (info.st_dev, info.st_ino)


def open_nofollow(path, flags: int = os.O_RDONLY, mode: int = 0o777) -> int:
    """``os.open(path, flags | O_NOFOLLOW, mode)`` with the same refusal on every OS."""
    try:
        before = os.lstat(path)
    except FileNotFoundError:
        if not flags & os.O_CREAT:
            raise
        before = None  # created by this open; the after-open check still applies
    if before is not None and is_link(before):
        raise OSError(errno.ELOOP, "Refusing to open a symlink or reparse point", os.fspath(path))
    fd = os.open(path, flags | _NOFOLLOW, mode)
    try:
        opened = os.fstat(fd)
        after = os.lstat(path)
        if is_link(after) or _identity(after) != _identity(opened):
            raise OSError(errno.ELOOP, "Path became a symlink or reparse point while opening", os.fspath(path))
        if before is not None and _identity(before) != _identity(opened):
            raise OSError(errno.EAGAIN, "File was replaced between inspection and open", os.fspath(path))
    except BaseException:
        os.close(fd)
        raise
    return fd


def fsync_file(path) -> None:
    """Flush a file's data to disk by path (read-write on Windows, never truncated)."""
    fd = os.open(path, os.O_RDWR if os.name == "nt" else os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fsync_directory(path) -> None:
    """Make a rename or link into *path* durable (a no-op on Windows, see above)."""
    if os.name == "nt":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


if _fcntl is not None:
    LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = _fcntl.LOCK_SH, _fcntl.LOCK_EX, _fcntl.LOCK_NB, _fcntl.LOCK_UN

    def flock(file, operation: int) -> None:
        _fcntl.flock(file, operation)

else:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = 1, 2, 4, 8  # fcntl's own values

    class _Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_void_p), ("InternalHigh", ctypes.c_void_p),
                    ("Offset", wintypes.DWORD), ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _LockFileEx = _kernel32.LockFileEx
    _LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                            ctypes.POINTER(_Overlapped)]
    _LockFileEx.restype = wintypes.BOOL
    _UnlockFileEx = _kernel32.UnlockFileEx
    _UnlockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                              ctypes.POINTER(_Overlapped)]
    _UnlockFileEx.restype = wintypes.BOOL
    _FAIL_IMMEDIATELY, _EXCLUSIVE = 0x1, 0x2
    _LOCK_VIOLATION, _NOT_LOCKED = 33, 158  # ERROR_LOCK_VIOLATION, ERROR_NOT_LOCKED
    _WHOLE = 0xFFFFFFFF  # the whole file, as flock locks it

    def flock(file, operation: int) -> None:
        handle = msvcrt.get_osfhandle(file if isinstance(file, int) else file.fileno())
        overlapped = _Overlapped()
        if operation & LOCK_UN:
            if not _UnlockFileEx(handle, 0, _WHOLE, _WHOLE, ctypes.byref(overlapped)):
                code = ctypes.get_last_error()
                if code != _NOT_LOCKED:  # flock(LOCK_UN) of an unlocked file is a no-op
                    raise ctypes.WinError(code)
            return
        kind = operation & (LOCK_SH | LOCK_EX)
        if kind not in (LOCK_SH, LOCK_EX):
            raise ValueError("flock needs exactly one of LOCK_SH or LOCK_EX")
        flags = (_EXCLUSIVE if kind == LOCK_EX else 0) | (_FAIL_IMMEDIATELY if operation & LOCK_NB else 0)
        if not _LockFileEx(handle, flags, 0, _WHOLE, _WHOLE, ctypes.byref(overlapped)):
            code = ctypes.get_last_error()
            if code == _LOCK_VIOLATION and operation & LOCK_NB:
                raise BlockingIOError(errno.EWOULDBLOCK, "Resource temporarily unavailable")
            raise ctypes.WinError(code)
