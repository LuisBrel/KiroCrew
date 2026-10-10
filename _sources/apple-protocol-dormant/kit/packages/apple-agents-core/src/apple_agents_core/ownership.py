from __future__ import annotations

from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from .errors import PolicyViolationError
from .models import OwnershipMode
from .paths import normalize_pattern


@dataclass(frozen=True, slots=True)
class OwnershipClaim:
    task_id: str
    mode: OwnershipMode
    paths: tuple[str, ...]

    @classmethod
    def create(cls, task_id: str, mode: str, paths: list[str]) -> "OwnershipClaim":
        return cls(task_id=task_id, mode=OwnershipMode(mode), paths=tuple(normalize_pattern(p) for p in paths))


def pattern_matches(pattern: str, path: str) -> bool:
    normalized = PurePosixPath(path).as_posix()
    return fnmatchcase(normalized, pattern) or PurePosixPath(normalized).match(pattern)


def claims_conflict(first: OwnershipClaim, second: OwnershipClaim, candidate_paths: list[str]) -> bool:
    if first.task_id == second.task_id:
        return False
    if first.mode == OwnershipMode.SHARED_READ and second.mode == OwnershipMode.SHARED_READ:
        return False
    return any(
        any(pattern_matches(pattern, path) for pattern in first.paths)
        and any(pattern_matches(pattern, path) for pattern in second.paths)
        for path in candidate_paths
    )


def enforce_owned_path(task_id: str, path: str, claims: list[OwnershipClaim]) -> None:
    own_claims = [claim for claim in claims if claim.task_id == task_id and claim.mode == OwnershipMode.EXCLUSIVE]
    if not any(any(pattern_matches(pattern, path) for pattern in claim.paths) for claim in own_claims):
        raise PolicyViolationError(
            "OWNED_PATH_REQUIRED",
            f"Task {task_id} does not own {path}",
            {"task_id": task_id, "path": path},
        )
