"""R32: scripts/sync_engine_checkout.py, the app's own updater for the engine's registered checkout.

The engine runs from its registered git checkout, not from the app's engine/ (README, Engine).
This script brings that checkout's main up to the app's engine.bundle: fast-forward only, after
refusing anything that is not a clean checkout of main with its origin intact. Every case runs in
throwaway repositories under tmp_path.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "scripts" / "sync_engine_checkout.py"
GIT = shutil.which("git")
pytestmark = pytest.mark.skipif(GIT is None, reason="git is not installed")
REPOSITORY = "fixture/video-pipeline"
ORIGIN = f"git@github.com:{REPOSITORY}.git"
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="zz-armada-probe", GIT_AUTHOR_EMAIL="zz@example.invalid",
           GIT_COMMITTER_NAME="zz-armada-probe", GIT_COMMITTER_EMAIL="zz@example.invalid")


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, (args, proc.stderr)
    return proc.stdout.strip()


def commit(repo: Path, name: str, text: str) -> str:
    (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", name)
    git(repo, "commit", "-q", "-m", f"{name}: {text}")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture()
def world(tmp_path):
    """upstream main c1 -> c2, engine.bundle at c2, and a registered checkout at c1."""
    target = tmp_path / "checkout" / "video-pipeline"
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    git(upstream, "init", "-q", "-b", "main")
    git(upstream, "config", "core.autocrlf", "false")
    (upstream / "configs").mkdir()
    (upstream / "configs" / "repository-identity.json").write_text(json.dumps(
        {"repository": REPOSITORY, "repositoryID": 1, "canonicalRoot": str(target.resolve())}), encoding="utf-8")
    git(upstream, "add", "configs")
    c1 = commit(upstream, "a.txt", "one\n")
    target.parent.mkdir(parents=True)
    git(tmp_path, "clone", "-q", str(upstream), str(target))
    git(target, "config", "core.autocrlf", "false")
    git(target, "remote", "set-url", "origin", ORIGIN)
    git(target, "remote", "set-url", "--push", "origin", ORIGIN)
    c2 = commit(upstream, "b.txt", "two\n")
    bundle = tmp_path / "app" / "engine.bundle"
    bundle.parent.mkdir()
    git(upstream, "bundle", "create", str(bundle), "HEAD", "--branches")
    return {"target": target.resolve(), "bundle": bundle, "c1": c1, "c2": c2, "upstream": upstream}


def run(world, *extra: str, target: Path | None = None) -> subprocess.CompletedProcess:
    target = world["target"] if target is None else target
    return subprocess.run([sys.executable, "-B", str(SCRIPT), "--checkout", str(target), "--bundle", str(world["bundle"]),
                           *extra], env=ENV, capture_output=True, text=True, timeout=180)


def state(repo: Path) -> dict:
    return {"head": git(repo, "rev-parse", "HEAD"),
            "refs": git(repo, "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads", "refs/tags"),
            "origin": git(repo, "remote", "get-url", "--all", "origin"),
            "push": git(repo, "remote", "get-url", "--push", "--all", "origin"),
            "remotes": git(repo, "remote")}


def refused(proc, reason: str) -> None:
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert proc.stdout == ""
    lines = proc.stderr.strip().splitlines()
    assert len(lines) == 1 and lines[0].startswith("REFUSED: "), proc.stderr
    assert reason in lines[0], lines[0]


def test_a_clean_main_behind_the_bundle_is_fast_forwarded(world):
    before = state(world["target"])
    proc = run(world)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == [
        f"OK: {world['target']} fast-forwarded {world['c1'][:12]}..{world['c2'][:12]} from {world['bundle']}"]
    after = state(world["target"])
    assert after["head"] == world["c2"]
    assert after["refs"] == before["refs"].replace(world["c1"], world["c2"])
    assert (after["origin"], after["push"], after["remotes"]) == (before["origin"], before["push"], before["remotes"])
    assert git(world["target"], "status", "--porcelain") == ""
    assert git(world["target"], "symbolic-ref", "--short", "HEAD") == "main"


def test_an_already_current_checkout_is_a_no_op(world):
    git(world["target"], "pull", "-q", "--ff-only", str(world["upstream"]), "main")
    before = state(world["target"])
    reflog = git(world["target"], "reflog", "show", "--format=%H")
    fetch_head = (world["target"] / ".git" / "FETCH_HEAD").read_bytes()
    proc = run(world)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == [f"OK: {world['target']} already at {world['c2'][:12]} (the bundle's main)"]
    assert state(world["target"]) == before
    assert git(world["target"], "reflog", "show", "--format=%H") == reflog
    assert (world["target"] / ".git" / "FETCH_HEAD").read_bytes() == fetch_head  # no fetch ran


def test_a_changed_tracked_file_is_refused_and_kept(world):
    (world["target"] / "a.txt").write_text("edited by hand\n", encoding="utf-8")
    proc = run(world)
    refused(proc, "uncommitted changes")
    assert git(world["target"], "rev-parse", "HEAD") == world["c1"]
    assert (world["target"] / "a.txt").read_text(encoding="utf-8") == "edited by hand\n"


def test_an_untracked_file_is_refused(world):
    (world["target"] / "notes.txt").write_text("mine\n", encoding="utf-8")
    refused(run(world), "uncommitted changes")
    assert git(world["target"], "rev-parse", "HEAD") == world["c1"]


def test_a_diverged_main_is_refused(world):
    local = commit(world["target"], "local.txt", "local work\n")
    refused(run(world), "diverged")
    assert git(world["target"], "rev-parse", "HEAD") == local


def test_a_checkout_ahead_of_the_bundle_is_refused(world):
    git(world["target"], "pull", "-q", "--ff-only", str(world["upstream"]), "main")
    ahead = commit(world["target"], "c.txt", "three\n")
    refused(run(world), "ahead of the bundle")
    assert git(world["target"], "rev-parse", "HEAD") == ahead


def test_another_branch_is_refused(world):
    git(world["target"], "checkout", "-q", "-b", "session/other")
    refused(run(world), "not on branch main")
    assert git(world["target"], "rev-parse", "HEAD") == world["c1"]


def test_a_detached_head_is_refused(world):
    git(world["target"], "checkout", "-q", "--detach")
    refused(run(world), "not on branch main")


def test_a_missing_or_foreign_origin_is_refused(world):
    git(world["target"], "remote", "set-url", "origin", "https://example.invalid/other.git")
    refused(run(world), "origin")
    git(world["target"], "remote", "remove", "origin")
    refused(run(world), "origin")
    assert git(world["target"], "rev-parse", "HEAD") == world["c1"]


def test_a_push_url_that_points_elsewhere_is_refused(world):
    git(world["target"], "remote", "set-url", "--push", "origin", "https://example.invalid/other.git")
    refused(run(world), "origin")


def test_a_checkout_that_is_not_the_registered_canonical_root_is_refused(world, tmp_path):
    moved = tmp_path / "elsewhere"
    shutil.copytree(world["target"], moved)
    refused(run(world, target=moved), "canonical root")
    assert git(moved, "rev-parse", "HEAD") == world["c1"]


def test_a_folder_that_is_not_a_git_checkout_is_refused(world, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    refused(run(world, target=plain), "not a git checkout")


def test_a_missing_bundle_is_refused(world):
    world["bundle"].unlink()
    refused(run(world), "engine.bundle")
    assert git(world["target"], "rev-parse", "HEAD") == world["c1"]


def test_the_defaults_come_from_the_scripts_location_and_the_home_folder():
    source = SCRIPT.read_text(encoding="utf-8")
    assert 'APP / "engine.bundle"' in source
    assert "Path(__file__).resolve().parents[1]" in source
    assert "Path.home()" in source
    for banned in ("luisbrel", "/Users/", "C:\\", '"reset"', '"stash"', '"--force"', '"push",', '"set-url"',
                   '"checkout"', '"pull"'):
        assert banned not in source, banned
    assert source.count("timeout=") >= 1
