"""R14 regressions: layout edge cases, cancel-safe apply, CRLF Core checkout, setup label, README count."""
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import re
from unittest.mock import AsyncMock

import pytest

ROOT = Path(__file__).parents[1]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = _load("r14_layout_under_test", "workspace/layout.py")
G = _load("r14_coordination_gate", "maintenance/verify_coordination_source.py")
LAYOUT = json.loads((ROOT / "workspace/layout.v1.json").read_text(encoding="utf-8"))


def regs(without=()):
    found = {}
    for node in LAYOUT["nodes"]:
        if node["app"] not in without:
            found.setdefault(node["app"], set()).add(node["agent"])
    return found


def test_a_folder_under_an_unavailable_optional_role_is_a_layout_error_not_a_key_error():
    # Venture 0.13.0: the shipped layout has no AWS node, so the test adds the 0.12.0 one back.
    layout = copy.deepcopy(LAYOUT)
    layout["nodes"].append({"key": "aws-deploy", "name": "AWS & Deployment", "parent": "venture",
                            "app": "software-engineering-control", "agent": "aws-operator-swe"})
    layout["nodes"].append({"key": "aws-child", "name": "Runbooks", "parent": "aws-deploy",
                            "app": "venture-control", "agent": "venture-control-conductor"})
    with pytest.raises(L.LayoutError, match="unavailable optional role"):
        L.plan_layout([], layout, registered=regs(without={"software-engineering-control"}))
    # With AWS available the same layout plans normally.
    plan = L.plan_layout([], layout, registered={**regs(), "software-engineering-control": {"aws-operator-swe"}})
    assert any(change.get("key") == "aws-child" for change in plan["changes"])


def test_unused_legacy_constant_is_gone():
    assert not hasattr(L, "LEGACY_APPS")


class _SlowState:
    """mutate_folders waits on an event, so the caller can be cancelled mid-commit."""

    def __init__(self):
        self.rows, self.lock, self.writes, self.pushes = [], asyncio.Lock(), 0, 0
        self.entered, self.release = asyncio.Event(), asyncio.Event()

    async def mutate_folders(self, fn):
        async with self.lock:
            self.entered.set()
            await self.release.wait()
            changed, result = fn(self.rows)
            if changed:
                self.writes += 1
            return result

    def push_slots_update(self):
        self.pushes += 1


def test_cancel_during_commit_still_finishes_the_write_and_pushes_once():
    async def run():
        state = _SlowState()
        plan = L.plan_layout([], LAYOUT, registered=regs())
        task = asyncio.create_task(L.apply_layout(
            state, plan, authorize=AsyncMock(return_value=True), layout=LAYOUT, registered=regs()))
        await state.entered.wait()
        task.cancel()
        await asyncio.sleep(0)
        state.release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert state.writes == 1 and len(state.rows) == 2 and state.pushes == 1  # R21: 21; 0.12.0: 18; 0.13.0: 8; 0.18.0: 2
    asyncio.run(run())


STUB = b"def validate(source):\n    return None\n"


def _core(tmp_path, body):
    target = tmp_path / G.VALIDATOR_PATH
    target.parent.mkdir(parents=True)
    target.write_bytes(body)
    return tmp_path


def test_crlf_checkout_of_the_reviewed_validator_is_accepted_and_runs_the_lf_bytes(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "VALIDATOR_BLOB", G.git_blob(STUB))
    module, raw = G.load_native_validator(_core(tmp_path, STUB.replace(b"\n", b"\r\n")))
    assert raw == STUB and G.git_blob(raw) == G.VALIDATOR_BLOB
    assert callable(module.validate)


@pytest.mark.parametrize("body", [STUB.replace(b"\n", b"\r"), STUB + b"# extra\n", STUB.replace(b"None", b"1")])
def test_any_other_difference_from_the_reviewed_validator_still_blocks(tmp_path, monkeypatch, body):
    monkeypatch.setattr(G, "VALIDATOR_BLOB", G.git_blob(STUB))
    with pytest.raises(G.SourceCheckError, match="reviewed blob"):
        G.load_native_validator(_core(tmp_path, body))


def test_setup_select_accessible_name_contains_its_visible_label():
    page = (ROOT / "workspace/setup.html").read_text(encoding="utf-8")
    assert "label.textContent=n.name+' — '+n.agent" in page
    assert "select.setAttribute('aria-label','Existing folder for '+label.textContent)" in page


def test_model_research_readme_count_matches_the_selected_test_files():
    readme = (ROOT / "modules/research/research_improvement/model_research/README.md").read_text(encoding="utf-8")
    tests = ROOT / "modules/research/research_improvement/tests"
    migration = len(re.findall(r"^def test_", (tests / "test_model_research_migration.py").read_text(encoding="utf-8"), re.M))
    assert f"{migration} migration tests" in readme
    assert "test_capture_neural.py" not in readme
    assert "81 selected tests passed" not in readme
