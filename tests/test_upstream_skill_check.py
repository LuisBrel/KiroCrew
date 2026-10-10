"""Offline checks of tools/upstream_skill_check.py and its registry tools/upstream-sources.yaml.

Nothing here touches the network: only `list`, the registry and the version comparison run.
"""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "upstream_skill_check.py"
spec = importlib.util.spec_from_file_location("upstream_skill_check", SCRIPT)
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)

KINDS = {"github-tag", "npm", "pypi", "vendor-managed", "license-only"}


def test_registry_sits_beside_the_script_and_paths_resolve_from_this_repository():
    assert U.REGISTRY == SCRIPT.with_name("upstream-sources.yaml")
    assert U.REGISTRY.is_file()
    assert U.REPO_ROOT == ROOT


def test_every_entry_is_well_formed():
    sources = U.load_registry()
    ids = [s["id"] for s in sources]
    assert ids and len(ids) == len(set(ids))
    for s in sources:
        assert s["kind"] in KINDS, s["id"]
        assert s.get("title"), s["id"]
        assert s.get("local_paths") or s.get("local_abs_paths"), s["id"]
        if s["kind"] == "github-tag":
            assert s.get("repo") and s.get("pinned"), s["id"]


def test_vendored_paths_are_portable_and_exist():
    text = U.REGISTRY.read_text(encoding="utf-8")
    assert "/" + "Users/" not in text and "\\" + "Users\\" not in text and "Desktop/" not in text
    for s in U.load_registry():
        for rel in s.get("local_paths", []):
            path = Path(rel)
            assert not path.is_absolute() and ".." not in path.parts, rel
            assert (ROOT / path).is_dir(), rel
        for value in s.get("local_abs_paths", []):
            assert value.startswith("~/"), value


def test_list_runs_offline(capsys):
    assert U.main(["list"]) == 0
    out = capsys.readouterr().out
    for s in U.load_registry():
        assert s["id"] in out


def test_is_update():
    assert U.is_update("v1.2.3", "v1.3.0", "github-tag")
    assert not U.is_update("v1.3.0", "v1.2.3", "github-tag")
    assert not U.is_update("839872f9", None, "github-tag")
    assert U.is_update("1.0.0", "1.0.1", "pypi")
    assert not U.is_update("v2.0.0", "2.0.0", "npm")


def test_multi_path_entries_name_a_subpath_for_each_local_path():
    for s in U.load_registry():
        paths = s.get("local_paths", [])
        if len(paths) > 1 and not s.get("report_subpath"):
            assert set(s.get("report_subpaths") or {}) == set(paths), s["id"]
