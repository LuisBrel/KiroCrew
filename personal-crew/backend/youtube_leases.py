"""Cross-process liveness proof for a single YouTube move worker.

The open file description is inherited by the browser command chain. Recovery
must hold the same lock while it checks quiescence and reads back both pages.
Lease files are permanent: unlinking one would let a second inode bypass a
still-live worker.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import re
import stat

from .core import PanelError, resolve_inside

ENV_FD = "PERSONAL_CREW_YOUTUBE_LEASE_FD"


def assert_move_lease(radar, ident, fd):
    """Validate and hold the exact persistent lease inode for this record."""
    if not isinstance(ident, str) or not re.fullmatch(r"[a-f0-9]{48}", ident) or not isinstance(fd, int):
        raise PanelError("youtube_lease_unavailable", "The move worker lock is unavailable.", 409)
    path = resolve_inside(radar.root, ("data", "personal-crew-radar", "youtube-move-" + ident + ".lock"))
    try:
        info, entry = os.fstat(fd), os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or (info.st_dev, info.st_ino) != (entry.st_dev, entry.st_ino)):
            raise OSError("lease mismatch")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise PanelError("youtube_lease_unavailable", "The move worker lock is unavailable.", 409) from None


@contextlib.contextmanager
def move_lease(radar, ident):
    if not isinstance(ident, str) or not re.fullmatch(r"[a-f0-9]{48}", ident):
        raise PanelError("youtube_intent_invalid", "The action identifier is invalid.")
    # A prepared transaction has already created this private directory.
    path = resolve_inside(radar.root, ("data", "personal-crew-radar", "youtube-move-" + ident + ".lock"))
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except OSError:
        raise PanelError("youtube_lease_unavailable", "The move worker lock could not be opened.", 409) from None
    try:
        info, entry = os.fstat(fd), os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or (info.st_dev, info.st_ino) != (entry.st_dev, entry.st_ino)):
            raise PanelError("youtube_lease_unavailable", "The move worker lock is unsafe.", 409)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise PanelError("youtube_execution_busy", "The move worker or its browser command is still running.", 409) from None
        yield fd
    finally:
        # Closing, rather than LOCK_UN, preserves the lock in inherited child
        # descriptions if this process exits while a browser command runs.
        os.close(fd)
