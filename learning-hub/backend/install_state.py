"""Whether this app tree is a prepared install or the portable source.

Admission (``isolation.verify``) requires exactly what ``prepare_install.py``
writes: every course agent's ``name`` namespaced, its course MCP launch an
absolute path, and every sibling server disabled. Installing the portable source
directory directly leaves all three unprepared, and admission then refuses with
a 409 that the GUI used to hide -- which is how an install fault read as "the
conductor has not set the tutor up".

This module only inspects the tree. It never writes, repairs or guesses: a
missing or malformed file is reported, never treated as ready.
"""
from __future__ import annotations

import json
from pathlib import Path

from course_catalog import COURSES

MAX_REPORTED = 8


def _object(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _absolute_course_target(args, course) -> bool:
    """True for a launch whose script path is absolute and bound to *course*.

    Prepared files carry ``[<abs course.py>, "--course", <course>]``; the host
    materializes the same tail after a ``deps_boot`` prefix, so only the last
    three arguments are read. A relative ``mcp/course.py`` is what the portable
    source declares, and it resolves against the tutor's workspace at runtime,
    not the app root -- which is why admission refuses it.
    """
    if not isinstance(args, list) or len(args) < 3:
        return False
    target, flag, name = args[-3], args[-2], args[-1]
    return (isinstance(target, str) and Path(target).is_absolute()
            and flag == "--course" and name == course)


def problems(root, courses=COURSES) -> list[str]:
    """Every way this tree differs from a prepared install, in file order."""
    root = Path(root)
    manifest = _object(root / "app.json")
    if manifest is None:
        return ["app.json is missing or unreadable"]
    servers = manifest.get("mcpServers")
    if not isinstance(servers, dict) or not servers:
        return ["app.json declares no MCP servers"]
    found = []
    for course in courses:
        relative = f"agents/{course}.json"
        spec = _object(root / relative)
        if spec is None:
            found.append(f"{relative} is missing or unreadable")
            continue
        alias = f"learning-hub--{course}"
        if spec.get("name") != alias:
            found.append(f"{relative} name is {spec.get('name')!r}, not {alias!r}")
        # The course's own server is declared in app.json and materialized into the
        # spec by the host; the prepared spec itself carries only the disabled
        # siblings. Check both places, so either shape is verified.
        launch = servers.get(course)
        if not isinstance(launch, dict) or not _absolute_course_target(launch.get("args"), course):
            found.append(f"app.json launch for {course} is not an absolute course path")
        spec_servers = spec.get("mcpServers")
        spec_servers = spec_servers if isinstance(spec_servers, dict) else {}
        own = spec_servers.get(f"learning-hub:{course}")
        if isinstance(own, dict) and not _absolute_course_target(own.get("args"), course):
            found.append(f"{relative} course MCP launch is not an absolute path")
        enabled = sorted(
            name for name, entry in spec_servers.items()
            if name != f"learning-hub:{course}"
            and not (isinstance(entry, dict) and entry.get("disabled") is True)
        )
        if enabled:
            found.append(f"{relative} leaves {len(enabled)} server(s) enabled: {', '.join(enabled[:3])}")
    return found


def readiness(root, courses=COURSES) -> dict:
    """The bounded summary ``/health`` reports for the tutor install."""
    found = problems(root, courses)
    return {"ready": not found, "problem_count": len(found), "problems": found[:MAX_REPORTED]}
