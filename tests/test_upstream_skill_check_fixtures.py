"""Fixture tests of tools/upstream_skill_check.py check/report paths, fully offline.

Every upstream lookup and fetch is replaced by a fixture, so nothing here reaches
the network. Companion to test_upstream_skill_check.py (registry and `list`).
"""
import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "upstream_skill_check.py"
spec = importlib.util.spec_from_file_location("upstream_skill_check_fixtures", SCRIPT)
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)

SHA = "8b1e034c0ffa629f5a1ebaa28d9f0b6526dcb154"


def source(**over):
    base = {"id": "fx", "title": "fixture", "kind": "github-tag", "repo": "owner/fx", "pinned": "v1.0.0"}
    return {**base, **over}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*_a, **_k):
        raise AssertionError("network or git call attempted")
    monkeypatch.setattr(U.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(U, "_git", refuse)


def test_commit_pin_is_never_reported_behind_a_tag():
    assert not U.is_update(SHA, "v1.4.0", "github-tag")
    assert U.is_commit_pin(SHA) and not U.is_commit_pin("v1.2.3") and not U.is_commit_pin("0.9.32")
    assert U.is_update("v1.2.3", "v1.3.0", "github-tag")


def test_check_exit_codes_current_behind_and_commit_pin(monkeypatch, capsys):
    monkeypatch.setattr(U, "resolve_latest", lambda s: "v1.0.0")
    assert U.cmd_check([source()], as_json=False) == 0
    assert "All tracked upstream sources are current." in capsys.readouterr().out
    monkeypatch.setattr(U, "resolve_latest", lambda s: "v2.0.0")
    assert U.cmd_check([source()], as_json=False) == 1
    assert U.cmd_check([source(pinned=SHA)], as_json=False) == 0
    out = capsys.readouterr().out
    assert "BEHIND" in out and "commit-pin" in out


def test_a_failed_lookup_exits_2_and_is_never_called_current(monkeypatch, capsys):
    def boom(s):
        raise OSError("no route")
    monkeypatch.setattr(U, "resolve_latest", boom)
    assert U.cmd_check([source()], as_json=False) == 2
    out = capsys.readouterr().out
    assert "CHECK INCOMPLETE" in out and "current." not in out and "ERROR" in out
    assert U.cmd_check([source()], as_json=True) == 2
    monkeypatch.setattr(U, "resolve_latest", lambda s: (_ for _ in ()).throw(OSError()) if s["id"] == "bad" else "v2.0.0")
    assert U.cmd_check([source(), source(id="bad")], as_json=False) == 2


def test_report_lookup_failure_exits_2(monkeypatch, capsys):
    monkeypatch.setattr(U, "resolve_latest", lambda s: (_ for _ in ()).throw(TimeoutError()))
    assert U.cmd_report(source(), do_scan=False) == 2
    assert "lookup failed" in capsys.readouterr().out


def test_report_vendor_managed_without_notes(capsys):
    assert U.cmd_report(source(kind="vendor-managed"), do_scan=False) == 0
    assert "not tracked upstream" in capsys.readouterr().out


def test_fetch_ref_clones_a_tag_and_fetches_a_commit(monkeypatch, tmp_path):
    calls = []

    def fake_git(args, timeout=60):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")
    monkeypatch.setattr(U, "_git", fake_git)
    U.fetch_ref("owner/fx", "v1.0.0", tmp_path / "a")
    assert calls[-1][:4] == ["clone", "--depth", "1", "--branch"]
    calls.clear()
    U.fetch_ref("owner/fx", SHA, tmp_path / "b")
    assert [c[0] if c[0] != "-C" else c[2] for c in calls] == ["init", "fetch", "checkout"]
    assert SHA in calls[1] and "--branch" not in sum(calls, [])


def tree(root, files):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def test_compare_trees_is_portable_and_recursive(tmp_path):
    local = tree(tmp_path / "local", {"SKILL.md": "a", "ref/x.md": "same", "ref/y.md": "old", "mine.md": "m"})
    upstream = tree(tmp_path / "up", {"SKILL.md": "a", "ref/x.md": "same", "ref/y.md": "new", "theirs.md": "t"})
    changed, only = U.compare_trees(local, upstream)
    assert changed == ["ref/y.md"]
    assert only == ["local only: mine.md", "upstream only: theirs.md"]


def test_report_compares_against_a_fixture_checkout(monkeypatch, tmp_path, capsys):
    local = tree(tmp_path / "vendored", {"SKILL.md": "v1", "LICENSE": "MIT"})
    upstream = tree(tmp_path / "upstream", {"skills/fx/SKILL.md": "v2", "skills/fx/LICENSE": "MIT"})
    monkeypatch.setattr(U, "resolve_latest", lambda s: "v2.0.0")

    def fake_fetch(repo, ref, dest):
        shutil.copytree(upstream, dest)
        return subprocess.CompletedProcess([], 0, "", "")
    monkeypatch.setattr(U, "fetch_ref", fake_fetch)
    src = source(local_abs_paths=[str(local)], report_subpath="skills/fx")
    assert U.cmd_report(src, do_scan=False) == 0
    out = capsys.readouterr().out
    assert "* changed files: 1" in out and "- SKILL.md" in out and "update : yes" in out


def test_pre_release_tags_and_version_order(monkeypatch):
    assert U.semver_key("v2.0.0-rc.1") is None and U.semver_key("v2.0.0") == (2, 0, 0)
    assert not U.is_update("1.4.0", "1.3.9", "npm")  # a newer pin is not behind
    assert U.is_update("1.3.9", "1.4.0", "pypi")
    assert U.is_update("main", "1.0.0", "npm")  # unorderable pins still compare by text


def test_report_without_any_ref_or_with_several_trees_exits_2(monkeypatch, capsys):
    monkeypatch.setattr(U, "resolve_latest", lambda s: None)
    assert U.cmd_report(source(pinned=None), do_scan=False) == 2
    assert "no upstream tag and no pin" in capsys.readouterr().out
    monkeypatch.setattr(U, "resolve_latest", lambda s: "v1.0.0")
    assert U.cmd_report(source(local_paths=["a", "b"]), do_scan=False) == 2
    assert "report_subpath" in capsys.readouterr().out


def test_a_clone_timeout_exits_2(monkeypatch, capsys):
    monkeypatch.setattr(U, "resolve_latest", lambda s: "v1.0.0")
    monkeypatch.setattr(U, "fetch_ref", lambda *a: (_ for _ in ()).throw(subprocess.TimeoutExpired("git", 180)))
    assert U.cmd_report(source(local_paths=["a"]), do_scan=False) == 2
    assert "timed out" in capsys.readouterr().out


def test_skillspector_is_found_on_path(monkeypatch, tmp_path):
    monkeypatch.setattr(U.shutil, "which", lambda name: str(tmp_path / name))
    assert U.skillspector_path() == tmp_path / "skillspector"
    monkeypatch.setattr(U.shutil, "which", lambda name: None)
    monkeypatch.setattr(U, "SKILLSPECTOR", tmp_path / "absent")
    assert U.skillspector_path() is None
