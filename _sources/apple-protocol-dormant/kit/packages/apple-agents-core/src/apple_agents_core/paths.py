from __future__ import annotations

import os
from pathlib import Path, PurePosixPath

from .errors import PolicyViolationError


def normalize_pattern(pattern: str) -> str:
    candidate = PurePosixPath(pattern)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise PolicyViolationError("UNSAFE_PATH_PATTERN", "Path pattern escapes the repository", {"pattern": pattern})
    return candidate.as_posix()


def canonicalize_repository_path(root: Path, user_path: str, *, must_exist: bool = False) -> Path:
    if not user_path or "\x00" in user_path:
        raise PolicyViolationError("INVALID_PATH", "Path is empty or contains a NUL byte")
    candidate_input = Path(user_path)
    if candidate_input.is_absolute() or ".." in candidate_input.parts:
        raise PolicyViolationError("PATH_ESCAPE", "Absolute paths and parent traversal are forbidden", {"path": user_path})
    root_resolved = root.resolve(strict=True)
    candidate = root_resolved.joinpath(candidate_input)
    try:
        resolved = candidate.resolve(strict=must_exist)
    except FileNotFoundError as exc:
        raise PolicyViolationError("PATH_NOT_FOUND", "Required path does not exist", {"path": user_path}) from exc
    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise PolicyViolationError("PATH_ESCAPE", "Resolved path is outside the repository", {"path": user_path}) from exc
    return resolved


def detect_casefold_collisions(paths: list[str]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}
    for path in paths:
        key = os.path.normpath(path).casefold()
        groups.setdefault(key, []).append(path)
    return [sorted(group) for group in groups.values() if len(group) > 1]


def canonicalize_relative(user_path: str) -> str:
    """Return a normalized portable repository-relative path or reject it."""
    if not user_path or "\x00" in user_path or "\\" in user_path:
        raise PolicyViolationError("INVALID_PATH", "Path must be a non-empty POSIX relative path")
    candidate = PurePosixPath(user_path)
    if candidate.is_absolute() or ".." in candidate.parts or any(part in {"", "."} for part in candidate.parts):
        raise PolicyViolationError("PATH_ESCAPE", "Path must remain repository-relative", {"path": user_path})
    return candidate.as_posix()


def resolve_within(root: Path, user_path: str, *, must_exist: bool = False) -> Path:
    """Resolve a relative path without allowing symlink or parent escape."""
    relative = canonicalize_relative(user_path)
    root.mkdir(parents=True, exist_ok=True)
    root_resolved = root.resolve(strict=True)
    candidate = root_resolved / relative
    try:
        resolved = candidate.resolve(strict=must_exist)
    except FileNotFoundError as exc:
        raise PolicyViolationError("PATH_NOT_FOUND", "Required path does not exist", {"path": user_path}) from exc
    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise PolicyViolationError("PATH_ESCAPE", "Resolved path is outside the repository", {"path": user_path}) from exc
    return resolved
