#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT_DATE = "2026-07-30T20:30:00+00:00"


def git(*args: str, check: bool = True, input_text: str | None = None, extra_env: dict[str, str] | None = None):
    env = os.environ.copy()
    env.update({"GIT_AUTHOR_DATE": GIT_DATE, "GIT_COMMITTER_DATE": GIT_DATE})
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        input=input_text,
        capture_output=True,
        check=check,
        env=env,
    )


def training_commit(case_name: str, parent: str) -> str:
    with tempfile.TemporaryDirectory(prefix="apple-agent-index-") as directory:
        index = Path(directory) / "index"
        env = {"GIT_INDEX_FILE": str(index)}
        git("read-tree", parent, extra_env=env)
        content = (
            f"# Active training fixture: {case_name}\n\n"
            f"This branch intentionally activates `examples/failure-cases/{case_name}/`. "
            "The failing source and tests are training data; apply the included corrected reference patch only after review.\n"
        )
        blob = git("hash-object", "-w", "--stdin", input_text=content).stdout.strip()
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},TRAINING_BRANCH.md", extra_env=env)
        tree = git("write-tree", extra_env=env).stdout.strip()
    message = f"Training branch for {case_name}\n\nContains an intentionally broken fixture for evaluator and reviewer practice."
    return git("commit-tree", tree, "-p", parent, input_text=message + "\n").stdout.strip()


def main() -> int:
    if not shutil.which("git"):
        print(json.dumps({"status": "NOT_RUN_ENVIRONMENT_UNAVAILABLE"}))
        return 0
    if not (ROOT / ".git").exists():
        git("init", "-b", "main")
        git("config", "user.name", "Apple Agent System Builder")
        git("config", "user.email", "builder@example.invalid")
        git("add", "-A")
        git("commit", "-m", "Initial Apple Agent System 1.0.0")
        git("tag", "-a", "v1.0.0-initial", "-m", "Initial reproducible source snapshot")
    if git("status", "--porcelain").stdout.strip():
        raise RuntimeError("repository must be clean before bundle generation")

    bundles = ROOT / "git-bundles"
    bundles.mkdir(exist_ok=True)
    for old in bundles.glob("*.bundle"):
        old.unlink()

    main_commit = git("rev-parse", "main").stdout.strip()
    branches: list[str] = []
    for case in sorted((ROOT / "examples/failure-cases").iterdir()):
        if not case.is_dir():
            continue
        branch = f"training/{case.name}"
        commit = training_commit(case.name, main_commit)
        git("update-ref", f"refs/heads/{branch}", commit)
        branches.append(branch)

    initial = bundles / "initial-repository.bundle"
    failures = bundles / "golden-reference-failure-cases.bundle"
    git("bundle", "create", str(initial), "main", "v1.0.0-initial")
    git("bundle", "create", str(failures), *branches)
    for bundle in (initial, failures):
        verified = git("bundle", "verify", str(bundle), check=False)
        if verified.returncode:
            raise RuntimeError(f"bundle verification failed for {bundle.name}: {verified.stderr}")
    if git("status", "--porcelain").stdout.strip():
        raise RuntimeError("bundle generation left the repository dirty")
    print(json.dumps({
        "status": "PASS",
        "bundles": [initial.name, failures.name],
        "branches": branches,
        "initial_commit": main_commit,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
