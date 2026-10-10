"""Where the LinkedIn desk keeps its private records: one definition for every tool.

The records are user data, so they live in the Personal Crew app's `data/linkedin/`,
the one folder a KiroCrew app update keeps. Never inside this skill's folder, which
an update or a vendor refresh replaces.

Resolution order: --root PATH (state.py only) > env LINKEDIN_DESK_STATE > <app>/data/linkedin.
The app folder is found from this file's real location (symlinks resolved), so the
same code works from a git checkout, from the installed app and through KiroCrew's
skill link. No absolute path is hard-coded.
"""

from __future__ import annotations

import os
from pathlib import Path

ENV = "LINKEDIN_DESK_STATE"
# tools/linkedin/desk_paths.py -> the ego-browser skill folder -> the Personal Crew app.
SKILL_ROOT = Path(os.path.realpath(__file__)).parents[2]


def app_root_for(skill_root: Path) -> Path:
    """vendor-skills/ego-browser -> the app folder two levels up."""
    return Path(os.path.realpath(skill_root)).parents[1]


def default_root_for(skill_root: Path) -> Path:
    return app_root_for(skill_root) / "data" / "linkedin"


def legacy_roots_for(skill_root: Path) -> tuple[Path, ...]:
    """Where earlier layouts kept the records; an app update wipes both. Read only for a warning."""
    return (app_root_for(skill_root) / "skills" / "linkedin" / "state", Path(skill_root) / "state")


APP_ROOT = app_root_for(SKILL_ROOT)
DEFAULT_ROOT = default_root_for(SKILL_ROOT)
LEGACY_ROOTS = legacy_roots_for(SKILL_ROOT)


class StateRootError(RuntimeError):
    """The default root cannot be trusted: this skill is not inside a Personal Crew app."""


def app_problem(app_root: Path = APP_ROOT) -> str:
    if not (Path(app_root) / "app.json").is_file():
        return (f"no app.json at {app_root}: this skill is not inside the Personal Crew app, "
                f"so set {ENV} to the folder that holds the LinkedIn records")
    return ""


def state_root(cli_root: str | None = None, env=None, skill_root: Path = SKILL_ROOT) -> Path:
    """The records folder in use. Raises StateRootError when only the default is left and it is unusable."""
    if cli_root:
        return Path(os.path.abspath(os.path.expanduser(cli_root)))
    env = os.environ if env is None else env
    value = (env.get(ENV) or "").strip()
    if value:
        return Path(os.path.abspath(os.path.expanduser(value)))
    problem = app_problem(app_root_for(skill_root))
    if problem:
        raise StateRootError(problem)
    return default_root_for(skill_root)


def source(cli_root: str | None = None, env=None) -> str:
    env = os.environ if env is None else env
    if cli_root:
        return "--root flag"
    if (env.get(ENV) or "").strip():
        return f"env {ENV}"
    return "default <app>/data/linkedin"
