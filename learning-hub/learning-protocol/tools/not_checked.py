"""Exit 4 (NOT CHECKED) with one line, instead of a traceback, when a third-party library is missing.

Exit code 4 means: nothing failed, but a check could not run on this machine
(``learning-hub/skills/course-factory/SKILL.md``, "Exit codes").
"""
from __future__ import annotations

NOT_CHECKED = 4
INSTALL_HINT = "pip install -r learning-hub/requirements.txt"


def missing_library(exc: ModuleNotFoundError) -> str | None:
    """The missing third-party top-level module, or None when an engine (``tools``) module is missing."""
    name = (exc.name or "").split(".")[0]
    return None if not name or name == "tools" else name


def message(name: str) -> str:
    return f"NOT CHECKED: {name} is not installed ({INSTALL_HINT})"
