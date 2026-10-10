"""portable_fs: the no-follow open and the file lock behave the same on POSIX and Windows.

Real filesystem objects only. A reparse point is made with a directory junction on
Windows (no privilege needed) or a symlink on POSIX; a file symlink is used only when
this host may create one, and the test says so when it may not.
"""
from __future__ import annotations

import errno
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import portable_fs as pfs  # noqa: E402
from tests.host_caps import directory_junction, symlink_to  # noqa: E402


def test_regular_file_opens_and_reads_its_exact_bytes(tmp_path):
    path = tmp_path / "plain.bin"
    path.write_bytes(b"a\r\nb\x1ac\n")
    with os.fdopen(pfs.open_nofollow(path), "rb") as handle:
        assert handle.read() == b"a\r\nb\x1ac\n"


def test_reparse_point_is_refused_before_anything_is_opened(tmp_path, monkeypatch):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    directory_junction(link, target)
    opened = []
    real_open = os.open
    monkeypatch.setattr(pfs.os, "open", lambda *a, **k: opened.append(a) or real_open(*a, **k))
    with pytest.raises(OSError) as caught:
        pfs.open_nofollow(link)
    assert caught.value.errno == errno.ELOOP
    assert opened == []
    assert pfs.is_link(os.lstat(link))


def test_path_is_link_sees_a_junction_that_is_symlink_misses(tmp_path):
    # Path.is_symlink() is False for a junction, which needs no privilege to create, so a
    # component check built on it let one through (media.read_file, learning_backup.safe_path).
    target = tmp_path / "target"
    target.mkdir()
    (target / "file.txt").write_bytes(b"x")
    link = tmp_path / "link"
    directory_junction(link, target)
    assert pfs.path_is_link(link)
    assert not pfs.path_is_link(target)
    assert not pfs.path_is_link(target / "file.txt")
    assert not pfs.path_is_link(tmp_path / "missing")
    assert not pfs.path_is_link(target / "file.txt" / "below-a-file")


def test_file_symlink_is_refused(tmp_path):
    target = tmp_path / "secret.txt"
    target.write_text("SYNTHETIC PRIVATE")
    link = tmp_path / "alias.txt"
    symlink_to(link, target)
    with pytest.raises(OSError) as caught:
        pfs.open_nofollow(link)
    assert caught.value.errno == errno.ELOOP


def test_file_replaced_between_inspection_and_open_is_refused(tmp_path, monkeypatch):
    path = tmp_path / "data.json"
    path.write_text("inspected")
    other = tmp_path / "other.json"
    other.write_text("swapped in")
    real_open, fds = os.open, []

    def raced(target, flags, *args):
        os.replace(other, path)  # a different file now sits at the inspected path
        fds.append(real_open(target, flags, *args))
        return fds[-1]

    monkeypatch.setattr(pfs.os, "open", raced)
    with pytest.raises(OSError) as caught:
        pfs.open_nofollow(path)
    assert caught.value.errno == errno.EAGAIN
    with pytest.raises(OSError):
        os.fstat(fds[0])  # the refused descriptor was closed, not leaked


def test_path_that_stops_matching_the_descriptor_after_open_is_refused(tmp_path, monkeypatch):
    path = tmp_path / "data.json"
    path.write_text("x")
    elsewhere = tmp_path / "elsewhere.json"
    elsewhere.write_text("y")
    real_lstat, calls = os.lstat, []

    def lstat(target, *args, **kwargs):
        calls.append(target)
        return real_lstat(elsewhere if len(calls) > 1 else target, *args, **kwargs)

    monkeypatch.setattr(pfs.os, "lstat", lstat)
    with pytest.raises(OSError) as caught:
        pfs.open_nofollow(path)
    assert caught.value.errno == errno.ELOOP


def test_create_flag_makes_a_missing_lock_file(tmp_path):
    path = tmp_path / ".catalog.lock"
    fd = pfs.open_nofollow(path, os.O_RDWR | os.O_CREAT, 0o600)
    os.close(fd)
    assert path.is_file()
    with pytest.raises(FileNotFoundError):
        pfs.open_nofollow(tmp_path / "missing")


def _lock_file(tmp_path):
    path = tmp_path / "workspace.lock"
    path.touch()
    return path


def test_exclusive_lock_excludes_a_second_holder_until_unlocked(tmp_path):
    path = _lock_file(tmp_path)
    with path.open("r+") as first, path.open("r+") as second:
        pfs.flock(first.fileno(), pfs.LOCK_EX | pfs.LOCK_NB)
        with pytest.raises(BlockingIOError):
            pfs.flock(second.fileno(), pfs.LOCK_EX | pfs.LOCK_NB)
        with pytest.raises(BlockingIOError):
            pfs.flock(second, pfs.LOCK_SH | pfs.LOCK_NB)
        pfs.flock(first, pfs.LOCK_UN)
        pfs.flock(second, pfs.LOCK_EX | pfs.LOCK_NB)
        pfs.flock(second, pfs.LOCK_UN)
        pfs.flock(second, pfs.LOCK_UN)  # unlocking an unlocked file is a no-op, as with fcntl


def test_shared_locks_coexist_and_hold_off_an_exclusive_one(tmp_path):
    path = _lock_file(tmp_path)
    with path.open("rb") as a, path.open("rb") as b, path.open("r+") as writer:
        pfs.flock(a, pfs.LOCK_SH | pfs.LOCK_NB)
        pfs.flock(b, pfs.LOCK_SH | pfs.LOCK_NB)
        with pytest.raises(BlockingIOError):
            pfs.flock(writer, pfs.LOCK_EX | pfs.LOCK_NB)


def test_blocking_lock_waits_for_the_holder(tmp_path):
    path = _lock_file(tmp_path)
    with path.open("r+") as holder, path.open("r+") as waiter:
        pfs.flock(holder, pfs.LOCK_EX)
        acquired = threading.Event()
        thread = threading.Thread(target=lambda: (pfs.flock(waiter, pfs.LOCK_EX), acquired.set()), daemon=True)
        thread.start()
        assert not acquired.wait(0.4)
        pfs.flock(holder, pfs.LOCK_UN)
        assert acquired.wait(10)
        thread.join(10)
        pfs.flock(waiter, pfs.LOCK_UN)


def test_lock_held_by_another_process_and_released_when_it_exits(tmp_path):
    path = _lock_file(tmp_path)
    code = ("import sys,time;sys.path.insert(0,sys.argv[1]);import portable_fs as p\n"
            "f=open(sys.argv[2],'r+');p.flock(f,p.LOCK_EX|p.LOCK_NB);print('held',flush=True);time.sleep(30)")
    child = subprocess.Popen([sys.executable, "-B", "-c", code, str(SCRIPTS), str(path)], stdout=subprocess.PIPE)
    try:
        assert child.stdout.readline().strip() == b"held"
        with path.open("r+") as mine:
            with pytest.raises(BlockingIOError):
                pfs.flock(mine, pfs.LOCK_EX | pfs.LOCK_NB)
            child.kill()
            child.wait(10)
            deadline = time.monotonic() + 10
            while True:
                try:
                    pfs.flock(mine, pfs.LOCK_EX | pfs.LOCK_NB)
                    break
                except BlockingIOError:
                    assert time.monotonic() < deadline, "lock not released by the exited holder"
                    time.sleep(0.05)
            pfs.flock(mine, pfs.LOCK_UN)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(10)
        child.stdout.close()


def test_lock_operation_needs_shared_or_exclusive(tmp_path):
    path = _lock_file(tmp_path)
    with path.open("r+") as handle, pytest.raises(ValueError if os.name == "nt" else OSError):
        pfs.flock(handle, pfs.LOCK_NB)


def test_fsync_file_flushes_by_path_without_changing_the_bytes(tmp_path):
    path = tmp_path / "snapshot.zip"
    path.write_bytes(b"PK\x03\x04 exact bytes")
    os.chmod(path, 0o600)
    pfs.fsync_file(path)  # Windows refuses fsync on a read-only descriptor (EBADF)
    assert path.read_bytes() == b"PK\x03\x04 exact bytes"


def test_fsync_directory_after_a_link_into_it(tmp_path):
    (tmp_path / "staged").write_bytes(b"x")
    os.link(tmp_path / "staged", tmp_path / "final")
    pfs.fsync_directory(tmp_path)  # a no-op on Windows, a real directory fsync elsewhere
    assert (tmp_path / "final").read_bytes() == b"x"
