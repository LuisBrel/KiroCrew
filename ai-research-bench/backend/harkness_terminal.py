"""Bounded PTY transport for the configured Textual app."""

from __future__ import annotations

import atexit
import base64
import errno
import fcntl
import os
import pty
import secrets
import select
import signal
import struct
import subprocess
import termios
import threading
import time
from pathlib import Path
from typing import Any

_BUFFER_BYTES = 256 * 1024
_REPLY_BYTES = 24 * 1024
_IDLE_SECONDS = 90
_LIFETIME_SECONDS = 2 * 60 * 60
_MAX_SESSIONS = 3
_SESSIONS: dict[str, TextualTerminal] = {}
_LOCK = threading.Lock()


def _dimensions(value: dict[str, Any]) -> tuple[int, int]:
    cols, rows = value.get("cols"), value.get("rows")
    if type(cols) is not int or type(rows) is not int or not (24 <= cols <= 240 and 8 <= rows <= 100):
        raise ValueError("Terminal dimensions are out of range.")
    return cols, rows


def _set_size(fd: int, cols: int, rows: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


class TextualTerminal:
    def __init__(self, argv: list[str], workspace: Path, *, cols: int, rows: int) -> None:
        master, slave = pty.openpty()
        try:
            _set_size(slave, cols, rows)
            os.set_blocking(master, False)
            env = {key: value for key, value in os.environ.items() if key in {
                "HOME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "HARKNESS_HOME", "HARKNESS_MLX_URL", "HARKNESS_MLX_MODEL",
            }}
            env.update(TERM="xterm-256color", COLORTERM="truecolor", HARKNESS_PROTECTED_TUI="1", HARKNESS_LOCAL_ONLY="1")
            self.process = subprocess.Popen(  # noqa: S603 - caller only supplies the configured Harkness binary
                argv, cwd=workspace, env=env, stdin=slave, stdout=slave, stderr=slave, start_new_session=True, close_fds=True,
            )
        except BaseException:
            os.close(master)
            raise
        finally:
            os.close(slave)
        self.fd = master
        self.lock = threading.Lock()
        self.buffer = bytearray()
        self.offset = 0
        self.touched = time.monotonic()
        self.expires = self.touched + _LIFETIME_SECONDS
        self.closed = False
        self.size = (cols, rows)
        threading.Thread(target=self._read, name="harkness-textual-pty", daemon=True).start()

    def _read(self) -> None:
        try:
            while not self.closed and time.monotonic() < min(self.expires, self.touched + _IDLE_SECONDS):
                ready, _, _ = select.select([self.fd], [], [], 0.3)
                if not ready:
                    if self.process.poll() is not None:
                        break
                    continue
                try:
                    output = os.read(self.fd, 4096)
                except BlockingIOError:
                    continue
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not output:
                    break
                with self.lock:
                    self.buffer.extend(output)
                    excess = len(self.buffer) - _BUFFER_BYTES
                    if excess > 0:
                        del self.buffer[:excess]
                        self.offset += excess
        finally:
            self.close()
            os.close(self.fd)

    def close(self) -> None:
        with self.lock:
            if self.closed:
                return
            self.closed = True
        try:
            # Stop workspace children in the PTY group, including when Textual itself already exited.
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait(timeout=1)
            else:
                os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            self.process.poll()

    def exchange(self, cursor: int, input_text: str, dimensions: tuple[int, int] | None) -> dict[str, Any]:
        with self.lock:
            self.touched = time.monotonic()
            if not self.closed:
                if dimensions is not None and dimensions != self.size:
                    _set_size(self.fd, *dimensions)
                    self.size = dimensions
                    try:
                        os.killpg(self.process.pid, signal.SIGWINCH)
                    except ProcessLookupError:
                        pass
                payload = input_text.encode("utf-8")
                if payload:
                    try:
                        accepted = os.write(self.fd, payload)
                    except BlockingIOError:
                        accepted = 0
                else:
                    accepted = 0
            else:
                accepted = 0
            start = min(max(cursor - self.offset, 0), len(self.buffer))
            output = self.buffer[start:start + _REPLY_BYTES]
            next_cursor = self.offset + start + len(output)
            return {
                "ok": True, "cursor": next_cursor, "output": base64.b64encode(output).decode("ascii"),
                "history_trimmed": cursor < self.offset,
                "open": not self.closed or next_cursor < self.offset + len(self.buffer),
                "input_bytes_accepted": accepted,
                "exit_code": self.process.poll() if self.closed else None,
            }


def start(argv: list[str], workspace: Path, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    cols, rows = _dimensions(payload)
    with _LOCK:
        for sid in list(_SESSIONS):
            terminal = _SESSIONS[sid]
            if terminal.closed and time.monotonic() - terminal.touched > _IDLE_SECONDS:
                _SESSIONS.pop(sid)
        if sum(not session.closed for session in _SESSIONS.values()) >= _MAX_SESSIONS or len(_SESSIONS) >= 12:
            return 409, {"ok": False, "error": "Close another Harkness terminal before opening one."}
        session_id = secrets.token_urlsafe(32)
        _SESSIONS[session_id] = TextualTerminal(argv, workspace, cols=cols, rows=rows)
    return 201, {"ok": True, "terminal_id": session_id, "workspace_name": workspace.name}


def exchange(payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    sid = payload.get("terminal_id")
    if not isinstance(sid, str) or len(sid) != 43:
        return 400, {"ok": False, "error": "Invalid Harkness terminal."}
    with _LOCK:
        terminal = _SESSIONS.get(sid)
        if payload.get("action") == "close":
            _SESSIONS.pop(sid, None)
    if payload.get("action") == "close":
        if terminal is not None:
            terminal.close()
        return 200, {"ok": True, "open": False}
    if terminal is None:
        return 404, {"ok": False, "error": "This Harkness terminal has closed."}
    if payload.get("action") != "exchange":
        return 400, {"ok": False, "error": "Unknown Harkness terminal action."}
    cursor = payload.get("cursor")
    input_text = payload.get("input", "")
    if type(cursor) is not int or not 0 <= cursor < (1 << 53) or not isinstance(input_text, str) or len(input_text.encode("utf-8")) > 4096:
        return 400, {"ok": False, "error": "Invalid terminal input."}
    dimensions = _dimensions(payload) if "cols" in payload or "rows" in payload else None
    return 200, terminal.exchange(cursor, input_text, dimensions)


@atexit.register
def _close_all() -> None:
    with _LOCK:
        sessions = list(_SESSIONS.values())
        _SESSIONS.clear()
    for terminal in sessions:
        terminal.close()
