"""Concurrent ``load_hub`` calls must never see a half-imported adapter sibling.

``load_hub`` pops ``state_store``/``tutor_handoff`` and re-executes the adapter on
every call (see test_engine_sibling_reload.py). Without serialising that, two
requests at once (the GUI sends several) pop each other's half-finished import and
importlib raises ``KeyError: 'state_store'``, which server.py answers as 404
(R13 L-D1: 32 of 120 in-process calls, 16 of 75 HTTP calls).
"""
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import service  # noqa: E402

SIBLINGS = ("state_store", "tutor_handoff", "learning_hub_protocol_adapter")


def _slow_protocol(tmp_path: Path) -> Path:
    """A minimal adapter whose sibling imports take long enough to overlap."""
    scripts = tmp_path / "protocol/scripts"
    scripts.mkdir(parents=True)
    (scripts / "state_store.py").write_text('import time\ntime.sleep(0.01)\nMARKER = "store"\n')
    (scripts / "tutor_handoff.py").write_text('import time\ntime.sleep(0.01)\nSTAGES = ["a"]\n')
    (scripts / "learning_hub.py").write_text(
        "from state_store import MARKER\n"
        "from tutor_handoff import STAGES\n"
        "class LearningHub:\n"
        "    def __init__(self, root): self.root = root\n"
        "    def marker(self): return (MARKER, len(STAGES))\n"
    )
    return scripts.parent


def test_concurrent_load_hub_calls_raise_no_key_error(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))  # undo load_hub's sys.path insert
    protocol = _slow_protocol(tmp_path)
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"schema_version": 1, "protocol_root": str(protocol),
                                  "state_root": str(tmp_path / "state"), "learner_id": "synthetic"}))
    rounds, width = 6, 8
    errors, results = [], []

    def worker(barrier):
        try:
            barrier.wait(10)
            hub, _ = service.load_hub(config)
            results.append(hub.marker())
        except Exception as exc:  # recorded, asserted below
            errors.append(f"{type(exc).__name__}: {exc}")

    try:
        for _ in range(rounds):
            barrier = threading.Barrier(width)
            threads = [threading.Thread(target=worker, args=(barrier,)) for _ in range(width)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(30)
            assert not any(t.is_alive() for t in threads), "a load_hub call hung"
    finally:
        for name in SIBLINGS:  # leave no synthetic module behind for later tests
            sys.modules.pop(name, None)
    assert errors == []
    assert results == [("store", 1)] * (rounds * width)
