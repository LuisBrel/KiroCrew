"""The engine bridge must refresh the adapter's sibling modules, not just the adapter.

``load_hub`` re-executes ``scripts/learning_hub.py`` on every call, but that file
imports ``state_store`` and ``tutor_handoff`` by plain name, so a cached module from an
earlier load kept serving the old file. Observed live: a fix to state_store's
transaction journal did not appear in the installed app after the documented
disable/enable update, only after a full gateway restart.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

import service  # noqa: E402

SIBLINGS = ("state_store", "tutor_handoff", "learning_hub_protocol_adapter")


def _protocol(tmp_path: Path, marker: str, stages: str) -> Path:
    protocol = tmp_path / "protocol"
    (protocol / "scripts").mkdir(parents=True, exist_ok=True)
    (protocol / "scripts/state_store.py").write_text(f'MARKER = "{marker}"\n')
    (protocol / "scripts/tutor_handoff.py").write_text(f"STAGES = {stages}\n")
    (protocol / "scripts/learning_hub.py").write_text(
        "from state_store import MARKER\n"
        "from tutor_handoff import STAGES\n"
        "class LearningHub:\n"
        "    def __init__(self, root): self.root = root\n"
        "    def marker(self): return (MARKER, len(STAGES))\n"
    )
    return protocol


def test_load_hub_refreshes_the_engines_sibling_modules(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))  # undo load_hub's sys.path insert
    protocol = _protocol(tmp_path, "first", "[]")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"schema_version": 1, "protocol_root": str(protocol),
                                  "state_root": str(protocol / "output/learner-workspaces/learning-hub"),
                                  "learner_id": "synthetic"}))
    hub, _ = service.load_hub(config)
    assert hub.marker() == ("first", 0)

    # Engine dependency change: the very next load must see it, with no restart.
    _protocol(tmp_path, "second", '["a", "b"]')
    hub2, _ = service.load_hub(config)
    assert hub2.marker() == ("second", 2)
    for name in SIBLINGS:  # leave no synthetic module behind for later tests
        sys.modules.pop(name, None)


def test_load_hub_prefers_the_configured_protocol_over_an_earlier_one(tmp_path, monkeypatch):
    """Switching back to a root loaded before must not import the other root's siblings."""
    monkeypatch.setattr(sys, "path", list(sys.path))
    configs = {}
    for name, marker in (("a", "first"), ("b", "second")):
        protocol = _protocol(tmp_path / name, marker, "[]")
        configs[name] = tmp_path / f"{name}.json"
        configs[name].write_text(json.dumps({"schema_version": 1, "protocol_root": str(protocol),
                                             "state_root": str(tmp_path / name / "state"),
                                             "learner_id": "synthetic"}))
    try:
        assert service.load_hub(configs["a"])[0].marker()[0] == "first"
        assert service.load_hub(configs["b"])[0].marker()[0] == "second"
        # a's scripts/ is still on sys.path, behind b's: it must move back to the front.
        assert service.load_hub(configs["a"])[0].marker()[0] == "first"
    finally:
        for name in SIBLINGS:
            sys.modules.pop(name, None)


def test_load_hub_refreshes_the_portable_fs_helper_too(tmp_path, monkeypatch):
    """state_store imports portable_fs (the protocol's no-follow open and file lock) by
    plain name, so it is an engine sibling too: a fix to it must go live on the next load."""
    monkeypatch.setattr(sys, "path", list(sys.path))
    protocol = _protocol(tmp_path, "unused", "[]")
    scripts = protocol / "scripts"
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"schema_version": 1, "protocol_root": str(protocol),
                                  "state_root": str(tmp_path / "state"), "learner_id": "synthetic"}))

    def helper(marker):
        (scripts / "portable_fs.py").write_text(f'MARKER = "{marker}"\n')
        (scripts / "state_store.py").write_text("from portable_fs import MARKER\n")

    try:
        helper("first")
        assert service.load_hub(config)[0].marker()[0] == "first"
        helper("second")
        assert service.load_hub(config)[0].marker()[0] == "second"
    finally:
        for name in SIBLINGS + ("portable_fs",):
            sys.modules.pop(name, None)
