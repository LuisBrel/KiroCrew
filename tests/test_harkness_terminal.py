"""Regression coverage for the signed-app Textual pseudoterminal transport."""

from __future__ import annotations

import base64
import sys
import time
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1] / "ai-research-bench" / "backend"
sys.path.insert(0, str(BACKEND))

import harkness_terminal as terminal  # noqa: E402

_PTY_CHILD = """
import os, signal, sys, tty
tty.setraw(0)
def resize(*_args):
    size = os.get_terminal_size(0)
    print(f'resized={size.columns}x{size.lines}', flush=True)
signal.signal(signal.SIGWINCH, resize)
print('PTY READY', flush=True)
while True:
    data = os.read(0, 32)
    if not data:
        break
    print(data.hex(), flush=True)
"""


def test_terminal_delivers_keys_resize_and_explicit_teardown(tmp_path: Path) -> None:
    code, opened = terminal.start([sys.executable, "-uc", _PTY_CHILD], tmp_path, {"cols": 60, "rows": 24})
    assert code == 201
    sid = opened["terminal_id"]
    instance = terminal._SESSIONS[sid]
    cursor = 0
    transcript = bytearray()

    def exchange(keys: str = "", **size: int) -> dict:
        nonlocal cursor
        code, res = terminal.exchange({"action": "exchange", "terminal_id": sid, "cursor": cursor, "input": keys, **size})
        assert code == 200, res
        cursor = res["cursor"]
        transcript.extend(base64.b64decode(res["output"]))
        return res

    def receive(*strings: bytes) -> None:
        expires = time.monotonic() + 3
        while time.monotonic() < expires:
            exchange()
            if all(value in transcript for value in strings):
                return
            time.sleep(0.03)
        pytest.fail(bytes(transcript).decode(errors="replace"))

    try:
        receive(b"PTY READY")
        assert exchange("\033\003", cols=80, rows=20)["input_bytes_accepted"] == 2
        receive(b"resized=80x20", b"1b03")
        assert terminal.exchange({"action": "exchange", "terminal_id": "A" * 43, "cursor": 0})[0] == 404
    finally:
        assert terminal.exchange({"action": "close", "terminal_id": sid}) == (200, {"ok": True, "open": False})
        assert instance.process.poll() is not None
        assert sid not in terminal._SESSIONS


def test_terminal_auto_closes_when_client_disappears(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(terminal, "_IDLE_SECONDS", 0.15)
    _, opened = terminal.start([sys.executable, "-uc", _PTY_CHILD], tmp_path, {"cols": 60, "rows": 24})
    sid = opened["terminal_id"]
    instance = terminal._SESSIONS[sid]
    expires = time.monotonic() + 3
    try:
        while instance.process.poll() is None and time.monotonic() < expires:
            time.sleep(0.03)
        assert instance.process.poll() is not None
        _, final = terminal.exchange({"action": "exchange", "terminal_id": sid, "cursor": 0})
        assert final["open"] is False
    finally:
        terminal.exchange({"action": "close", "terminal_id": sid})
