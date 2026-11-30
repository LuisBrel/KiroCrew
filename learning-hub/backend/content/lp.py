"""Read-only access to Learning Protocol's media helpers and worker scripts.

Narration reuses LP's pure helpers (``validate_scenes``, ``inspect_wav``,
``timestamp``, the engine path and voice constants) and runs LP's TTS workers
as subprocesses. It never calls ``synthesize()``, whose output gate refuses any
folder outside ``learning-protocol/output/`` (A4 decision D2). Modules are
executed from source without writing bytecode or touching ``sys.modules``.
"""
from __future__ import annotations

from contextlib import contextmanager
import os
import threading
import types
from pathlib import Path

from .base import ContentError

LP_ROOT = Path(__file__).resolve().parents[2] / "learning-protocol"
LP_SCRIPTS = LP_ROOT / "scripts"
AUDIO = "learning_media_audio"
_CACHE = {}
_LOCK = threading.Lock()


def load(name):
    with _LOCK:
        if name in _CACHE:
            return _CACHE[name]
        path = LP_SCRIPTS / f"{name}.py"
        if not path.is_file():
            raise ContentError(f"learning-protocol/scripts/{name}.py is missing")
        module = types.ModuleType(f"learning_hub_content_lp_{name}")
        module.__file__ = str(path)
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
        _CACHE[name] = module
        return module


def audio():
    return load(AUDIO)


@contextmanager
def write_lock(path):
    """Serialize app gateway and backend writers on a dedicated lock file."""
    filesystem = load("portable_fs")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = filesystem.open_nofollow(path, os.O_RDWR | os.O_CREAT, 0o600)
    with os.fdopen(fd, "r+b") as handle:
        filesystem.flock(handle, filesystem.LOCK_EX)
        yield


def worker(engine) -> Path:
    """LP's batch worker script for a model TTS engine."""
    lp = audio()
    if engine == lp.ENGINE_QWEN3_TTS:
        return lp.QWEN_TTS_WORKER
    if engine == lp.ENGINE_KOKORO:
        return lp.KOKORO_WORKER
    if engine == lp.ENGINE_CHATTERBOX:
        return lp.CHATTERBOX_WORKER
    if engine == lp.ENGINE_HIGGS:
        return lp.HIGGS_WORKER
    if engine == lp.ENGINE_VOXCPM:
        return lp.VOXCPM_WORKER
    if engine == lp.ENGINE_DIA:
        return lp.DIA_WORKER
    raise ContentError(f"Engine {engine} has no worker script")
