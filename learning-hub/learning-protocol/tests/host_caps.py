"""Skip a test only when THIS host lacks the capability the test needs, and say which.

Each helper performs the real operation and skips only on the one condition that
means "this host cannot do this": WinError 1314 for a symlink (a Windows account
without the create-symbolic-link privilege), no ``os.mkfifo`` (no named pipes in
the filesystem), or a chmod that cannot hold POSIX permission bits (Windows keeps
only the read-only flag). Every other failure is raised, so an app bug is never
turned into a skip. ``unittest.SkipTest`` is honoured by pytest and unittest alike.

Learning Hub's own tests use these too (``learning-hub/tests/host_caps.py``
re-exports this file), so the rule lives in one place.
"""
from __future__ import annotations

import os
import stat
import unittest
from pathlib import Path

NO_SYMLINK_PRIVILEGE = 1314  # ERROR_PRIVILEGE_NOT_HELD
SYMLINK_REASON = ("host capability: this Windows account may not create symlinks "
                  "(WinError 1314); the symlink refusal is not exercised here")


def symlink_or_reason(link, target, target_is_directory: bool = False):
    """Create the symlink and return None, or return the skip reason when this host may not.

    For a test whose symlink case sits among other checks: run the rest, then skip with
    the reason at the end, so the other checks still run on this host."""
    try:
        Path(link).symlink_to(target, target_is_directory=target_is_directory)
    except OSError as exc:
        if getattr(exc, "winerror", None) == NO_SYMLINK_PRIVILEGE:
            return SYMLINK_REASON
        raise
    return None


def symlink_to(link, target, target_is_directory: bool = False) -> None:
    """``Path(link).symlink_to(target)``, or skip when this account may not create symlinks."""
    reason = symlink_or_reason(link, target, target_is_directory)
    if reason:
        raise unittest.SkipTest(reason)


def directory_junction(link, target) -> None:
    """A reparse point to a directory that needs no privilege: a junction on Windows, a
    directory symlink elsewhere. Lets a no-follow guard be exercised on this host."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        Path(link).symlink_to(target, target_is_directory=True)


def mkfifo(path) -> None:
    """``os.mkfifo(path)``, or skip where the platform has no named pipes in the filesystem."""
    if not hasattr(os, "mkfifo"):
        raise unittest.SkipTest("host capability: os.mkfifo does not exist on this platform; "
                                "the special-file refusal is not exercised here")
    os.mkfifo(path)


def chmod_posix(path, mode: int) -> None:
    """``os.chmod(path, mode)``, or skip when the filesystem cannot hold those permission bits."""
    os.chmod(path, mode)
    if stat.S_IMODE(os.stat(path).st_mode) & 0o777 != mode & 0o777:
        raise unittest.SkipTest(f"host capability: chmod {oct(mode)} is not representable here "
                                f"(got {oct(stat.S_IMODE(os.stat(path).st_mode) & 0o777)}); "
                                "POSIX mode retention is not exercised")


def require_posix_modes(directory) -> None:
    """Skip unless files in *directory* hold POSIX permission bits (probe: chmod 0o640).

    Call it right before a mode assertion that ends a test, so every earlier check runs."""
    probe = Path(directory) / ".host-caps-mode-probe"
    probe.write_bytes(b"")
    try:
        os.chmod(probe, 0o640)
        got = stat.S_IMODE(os.stat(probe).st_mode) & 0o777
    finally:
        os.chmod(probe, 0o600)
        probe.unlink()
    if got != 0o640:
        raise unittest.SkipTest(f"host capability: files here cannot hold POSIX permission bits "
                                f"(chmod 0o640 reads back {oct(got)}); the mode check is not exercised")
