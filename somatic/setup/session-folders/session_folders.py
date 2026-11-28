"""Plan the KiroCrew sidebar folders this app declares. Reads and decides; never writes.

Vendored byte-identical into every app at ``setup/session-folders/session_folders.py``.
The canonical copy is ``docs/kirocrew-app-kit/session-folders/`` in the kirocrew_apps
checkout, and ``tests/test_session_folders.py`` fails when a copy drifts from it.

Why a planner and not an install hook: KiroCrew's ``setup.onInstall`` runs a sandboxed
bash command with a minimal environment that carries no gateway credential, and no
manifest field declares sidebar folders. The folders are created instead by the app's
own conductor (``<app id>-conductor``) following ``SKILL.md`` beside this file when its
tools include ``chat_folder_tree`` and ``chat_folder_create``, or else by a core
``kirocrew-conductor`` session, which KiroCrew always grants both. This module holds no
credential, opens no socket and imports nothing from KiroCrew.

The declaration lives at ``<app>/setup/session-folders.json``::

    {"schema": 1, "app": "<app.json name>", "folders": [
        {"path": "<Team>", "default_agent": null},
        {"path": "<Team>/Conductor", "default_agent": "<app id>-conductor"},
        {"path": "<Team>/<agent name>", "default_agent": "<agent name>"}]}

The Conductor folder points at the app's own conductor agent, ``<app id>-conductor``,
when the app ships one, and at the core ``kirocrew-conductor`` when it does not.

Usage (paths are found from this file's own location):

    python session_folders.py check [--app ID]
    python session_folders.py plan --existing FILE|- [--budget N] [--app ID]   (- reads stdin)

``FILE`` is the ``chat_folder_tree`` output saved verbatim, or a JSON list of folder
paths. ``plan`` prints JSON: the ``chat_folder_create`` calls to make now, in order.
Every planned call creates a folder that is missing. Nothing here can ask for a move,
a rename or a delete, of a folder or of a session.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

SCHEMA = 1
MAX_FOLDERS = 40
MAX_NAME = 100
# KiroCrew allows 10 folder creates per 5 minutes, shared by every internal caller
# (dashboard/create_rate_limit.py), and stores at most 500 folders (chat_folders.py).
DEFAULT_BUDGET = 10
STORE_CAP = 500
BUILTIN_AGENTS = ("kirocrew-conductor", "kirocrew-worker")
CONDUCTOR = "Conductor"
# Apps whose own conductor shipped before the "<app id>-conductor" name existed.
# Keep it short: a new app names its conductor "<app id>-conductor" instead.
CONDUCTOR_EXCEPTIONS = {"software-engineering-control": "software-engineering-lead-swe"}
# Team + Conductor + one folder per agent must fit in MAX_FOLDERS; above this an
# app declares a grouped tree instead of one folder per agent. The app's own
# conductor is not counted: its folder is Conductor.
FULL_COVERAGE_MAX_AGENTS = MAX_FOLDERS - 2

_HEX_ID = re.compile(r"[0-9a-f]{12}")
_TREE_LINE = re.compile(r"^\s*([0-9a-f]{12})  (.+?)(?:  \(.*\))?\s*$")


def name_error(name: Any) -> str | None:
    """Why *name* cannot be one folder name, or None when it can."""
    if not isinstance(name, str) or not name:
        return "empty folder name"
    if name != name.strip():
        return f"{name!r}: leading or trailing whitespace"
    if len(name) > MAX_NAME:
        return f"{name[:40]!r}...: longer than {MAX_NAME} characters"
    if "/" in name or "\\" in name:
        return f"{name!r}: '/' or '\\' inside a name"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        return f"{name!r}: control character"
    if name in (".", ".."):
        return f"{name!r}: path traversal segment"
    if name.lower() == "root":
        return f"{name!r}: 'root' means the top level to chat_folder_create"
    if _HEX_ID.fullmatch(name):
        return f"{name!r}: reads as a folder id to chat_folder_create"
    return None


def split_path(path: Any) -> tuple[list[str], str | None]:
    """The names in a '/'-separated path, or an error."""
    if not isinstance(path, str) or not path:
        return [], "empty path"
    parts = path.split("/")
    for part in parts:
        err = name_error(part)
        if err:
            return [], f"path {path!r}: {err}"
    return parts, None


def app_root() -> Path:
    """The app this copy ships in: <app>/setup/session-folders/session_folders.py."""
    return Path(__file__).resolve().parents[2]


def declaration_path(root: Path) -> Path:
    return root / "setup" / "session-folders.json"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def shipped_agents(root: Path, manifest: dict[str, Any]) -> list[str]:
    """The ``name`` of every agent JSON the app's manifest lists."""
    names = []
    for rel in manifest.get("agents") or []:
        spec = read_json(root / rel)
        name = spec.get("name") if isinstance(spec, dict) else None
        if not isinstance(name, str) or not name:
            raise ValueError(f"agent file {rel} has no name")
        names.append(name)
    return names


def validate(decl: Any, app_name: str, agents: Iterable[str]) -> list[str]:
    """Every reason *decl* is not a valid declaration for *app_name*; empty when valid."""
    agents = list(agents)
    if not isinstance(decl, dict):
        return ["declaration must be a JSON object"]
    errors = []
    extra = sorted(set(decl) - {"schema", "app", "folders"})
    if extra:
        errors.append(f"unknown keys: {extra}")
    if decl.get("schema") != SCHEMA or isinstance(decl.get("schema"), bool):
        errors.append(f"schema must be {SCHEMA}")
    if decl.get("app") != app_name:
        errors.append(f"app is {decl.get('app')!r}, app.json name is {app_name!r}")
    folders = decl.get("folders")
    if not isinstance(folders, list) or not folders:
        return errors + ["folders must be a non-empty list"]
    if len(folders) > MAX_FOLDERS:
        errors.append(f"{len(folders)} folders, at most {MAX_FOLDERS}")
    allowed_agents = set(BUILTIN_AGENTS) | set(agents)
    seen: dict[str, Any] = {}
    team = None
    for index, entry in enumerate(folders):
        where = f"folders[{index}]"
        if not isinstance(entry, dict) or set(entry) != {"path", "default_agent"}:
            errors.append(f"{where}: must have exactly 'path' and 'default_agent'")
            continue
        parts, err = split_path(entry["path"])
        if err:
            errors.append(f"{where}: {err}")
            continue
        path = entry["path"]
        if path in seen:
            errors.append(f"{where}: duplicate path {path!r}")
            continue
        if index == 0:
            if len(parts) != 1:
                errors.append(f"{where}: the first folder must be the top-level team folder")
            team = parts[0]
        elif team is not None and (parts[0] != team or len(parts) == 1):
            errors.append(f"{where}: {path!r} is not inside the team folder {team!r}")
        elif len(parts) > 1 and "/".join(parts[:-1]) not in seen:
            errors.append(f"{where}: parent of {path!r} must be declared before it")
        agent = entry["default_agent"]
        if agent is not None and agent not in allowed_agents:
            errors.append(f"{where}: default_agent {agent!r} is not shipped by this app")
        seen[path] = agent
    if team is not None:
        conductor = f"{team}/{CONDUCTOR}"
        own_conductor = app_conductor(app_name)
        if seen.get(conductor, "missing") not in ("kirocrew-conductor", own_conductor):
            errors.append(f"{conductor!r} is required, with default_agent {own_conductor!r} "
                          "(the app's own conductor) or 'kirocrew-conductor'")
        covered = [agent for agent in agents if agent != own_conductor]
        if len(covered) <= FULL_COVERAGE_MAX_AGENTS:
            assigned = {agent for agent in seen.values() if isinstance(agent, str)}
            for agent in covered:
                if agent not in assigned:
                    errors.append(f"agent {agent!r} needs a folder inside {team!r} with that default_agent")
    return errors


def app_conductor(app_name: str) -> str:
    """The agent name an app's own conductor ships under: ``<app id>-conductor``,
    unless CONDUCTOR_EXCEPTIONS lists an older name for that app."""
    return CONDUCTOR_EXCEPTIONS.get(app_name, f"{app_name}-conductor")


def parse_existing(text: str) -> list[str]:
    """Folder paths from saved ``chat_folder_tree`` output, or from a JSON list of paths."""
    stripped = text.strip()
    if stripped.startswith("["):
        data = json.loads(stripped)
        if not isinstance(data, list) or not all(isinstance(p, str) for p in data):
            raise ValueError("a JSON existing-folder list must hold strings only")
        return list(data)
    paths = []
    for line in text.splitlines():
        match = _TREE_LINE.match(line)
        if match:
            paths.append(match.group(2))
    return paths


def plan(decl: dict[str, Any], existing: Iterable[str], budget: int = DEFAULT_BUDGET) -> dict[str, Any]:
    """The creates that bring the sidebar up to *decl*, at most *budget* of them now.

    Only missing paths are planned, parents before children, so a re-run after any
    number of partial runs plans exactly what is still missing.
    """
    if not 1 <= budget <= DEFAULT_BUDGET:
        raise ValueError(f"budget must be 1..{DEFAULT_BUDGET}")
    existing = list(existing)
    present = set(existing)
    ambiguous = {p for p in present if existing.count(p) > 1}
    missing: list[dict[str, Any]] = []
    skipped: list[str] = []
    for entry in decl["folders"]:
        path = entry["path"]
        parts = path.split("/")
        prefixes = {"/".join(parts[: i + 1]) for i in range(len(parts))}
        if prefixes & ambiguous:
            clash = min(prefixes & ambiguous)
            return {"status": "refused", "calls": [], "skipped": skipped, "remaining": 0,
                    "error": f"more than one existing folder has the path {clash!r}; "
                             "the person must rename one before this app's folders are created"}
        if path in present:
            skipped.append(path)
        else:
            missing.append(entry)
    if len(present) + len(missing) > STORE_CAP:
        return {"status": "refused", "calls": [], "skipped": skipped, "remaining": len(missing),
                "error": f"{len(present)} folders exist; adding {len(missing)} would pass "
                         f"KiroCrew's {STORE_CAP}-folder cap"}
    calls = []
    for entry in missing[:budget]:
        parts = entry["path"].split("/")
        calls.append({"name": parts[-1], "parent": "/".join(parts[:-1]) or None,
                      "path": entry["path"]})
    return {
        "status": "pending" if missing else "complete",
        "calls": calls,
        "skipped": skipped,
        "remaining": len(missing) - len(calls),
        "default_agents": [{"path": e["path"], "default_agent": e["default_agent"]}
                           for e in decl["folders"] if e["default_agent"]],
    }


class RateLimited(Exception):
    """The gateway answered 'too many folders created recently'."""


def apply(decl: dict[str, Any], list_paths: Callable[[], list[str]],
          create: Callable[[str, str | None], Any], budget: int = DEFAULT_BUDGET) -> dict[str, Any]:
    """The loop SKILL.md has the agent run, over any transport that can list and create.

    The transport is two callables and nothing else, so this cannot move, rename or
    delete anything. Stops at the first failed create or once *budget* is spent.
    """
    result = plan(decl, list_paths(), budget)
    created = []
    for call in result["calls"]:
        try:
            create(call["name"], call["parent"])
        except RateLimited:
            break
        created.append(call["path"])
    after = plan(decl, list_paths(), DEFAULT_BUDGET) if result["status"] == "pending" else result
    return {"status": after["status"] if result["status"] != "refused" else "refused",
            "created": created, "error": result.get("error"),
            "remaining": len(after["calls"]) + after["remaining"]}


def load(root: Path) -> tuple[dict[str, Any], list[str]]:
    """The declaration and its validation errors for the app at *root*."""
    manifest = read_json(root / "app.json")
    decl = read_json(declaration_path(root))
    return decl, validate(decl, str(manifest.get("name") or ""), shipped_agents(root, manifest))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("check", "plan"))
    parser.add_argument("--app", help="refuse unless the declaration belongs to this app id")
    parser.add_argument("--existing", help="saved chat_folder_tree output or a JSON path list; - reads stdin")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    args = parser.parse_args(argv)
    root = app_root()
    try:
        decl, errors = load(root)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "refused", "error": str(exc)}))
        return 2
    if args.app and decl.get("app") != args.app:
        errors.append(f"this copy belongs to {decl.get('app')!r}, not {args.app!r}")
    if errors:
        print(json.dumps({"status": "refused", "errors": errors}, indent=2))
        return 2
    if args.command == "check":
        print(json.dumps({"status": "ok", "app": decl["app"], "folders": len(decl["folders"])}))
        return 0
    if not args.existing:
        parser.error("plan needs --existing")
    try:
        if args.existing == "-":  # bytes, so a Windows console code page cannot garble names
            text = sys.stdin.buffer.read().decode("utf-8")
        else:
            text = Path(args.existing).read_text(encoding="utf-8")
        existing = parse_existing(text.lstrip("\ufeff"))
        result = plan(decl, existing, args.budget)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "refused", "error": str(exc)}))
        return 2
    result["app"] = decl["app"]
    print(json.dumps(result, indent=2))
    return 0 if result["status"] != "refused" else 2


if __name__ == "__main__":
    sys.exit(main())
