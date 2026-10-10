"""Fail-closed paths for writable agent runtime state."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path


RUNTIME_ROOT_ENV = "AGENTS_RUNTIME_ROOT"
_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class RuntimeRootError(ValueError):
    """Raised when writable state would cross the source/runtime boundary."""


def _default_runtime_root() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "AgentsRuntime"
    xdg_state = os.environ.get("XDG_STATE_HOME")
    if xdg_state:
        return Path(xdg_state).expanduser() / "agents"
    return Path.home() / ".local" / "state" / "agents"


def runtime_root(source_root: Path | str | None = None) -> Path:
    """Return the external runtime root, rejecting source-tree locations."""

    configured = os.environ.get(RUNTIME_ROOT_ENV)
    root = Path(configured).expanduser() if configured else _default_runtime_root()
    root = root.resolve()
    if source_root is not None:
        source = Path(source_root).expanduser().resolve()
        try:
            root.relative_to(source)
        except ValueError:
            pass
        else:
            raise RuntimeRootError(
                f"{RUNTIME_ROOT_ENV} must be outside protocol source: {root}"
            )
    return root


def runtime_home(source_root: Path | str) -> Path:
    """Return the subprocess HOME override, rejecting source-tree paths."""

    configured = os.environ.get("AGENTS_RUNTIME_HOME")
    if not configured:
        raise RuntimeRootError("AGENTS_RUNTIME_HOME is required")
    home = Path(configured).expanduser().resolve()
    source = Path(source_root).expanduser().resolve()
    try:
        home.relative_to(source)
    except ValueError:
        return home
    raise RuntimeRootError(
        f"AGENTS_RUNTIME_HOME must be outside protocol source: {home}"
    )


def _validate_name(value: str, label: str) -> str:
    if not isinstance(value, str) or not _SAFE_NAME.fullmatch(value):
        raise RuntimeRootError(f"invalid {label}: {value!r}")
    return value


def runtime_state_dir(source_root: Path | str, component: str) -> Path:
    """Return a component directory without creating it."""

    return runtime_root(source_root) / _validate_name(component, "runtime component")


def runtime_state_file(source_root: Path | str, component: str, filename: str) -> Path:
    """Return a component state file without creating or touching the disk."""

    return runtime_state_dir(source_root, component) / _validate_name(filename, "runtime filename")
