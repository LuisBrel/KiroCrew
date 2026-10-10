from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import AgentSystemError, PolicyViolationError

_BRANCH = re.compile(r"^(feature|fix|agent|training)/[a-z0-9][a-z0-9._/-]{1,80}$")


@dataclass(slots=True)
class CommandResult:
    args: list[str]
    returncode: int
    stdout: str
    stderr: str


def validate_branch_name(name: str) -> str:
    if not _BRANCH.fullmatch(name) or ".." in name or name.endswith("/"):
        raise PolicyViolationError("INVALID_BRANCH", "Branch name violates repository policy", {"branch": name})
    return name


def run_git(repo: Path, args: list[str], *, timeout: float = 30, check: bool = True) -> CommandResult:
    if any(not isinstance(arg, str) or "\x00" in arg for arg in args):
        raise PolicyViolationError("INVALID_GIT_ARGUMENT", "Git arguments must be NUL-free strings")
    completed = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        shell=False,
    )
    result = CommandResult(args=["git", "-C", str(repo), *args], returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
    if check and completed.returncode != 0:
        raise AgentSystemError("GIT_FAILED", "Git command failed", {"args": args, "stderr": completed.stderr[-4000:]})
    return result


def ensure_clean(repo: Path) -> None:
    result = run_git(repo, ["status", "--porcelain=v1"])
    if result.stdout.strip():
        raise PolicyViolationError("DIRTY_REPOSITORY", "Repository has uncommitted changes")


def create_worktree(repo: Path, worktree: Path, branch: str) -> None:
    validate_branch_name(branch)
    if worktree.exists():
        raise PolicyViolationError("WORKTREE_EXISTS", "Worktree path already exists", {"path": str(worktree)})
    run_git(repo, ["worktree", "add", "-b", branch, str(worktree), "HEAD"], timeout=60)


def remove_worktree(repo: Path, worktree: Path) -> None:
    run_git(repo, ["worktree", "remove", str(worktree)], timeout=60)
