#!/usr/bin/env python3
"""Register a built source course in Learning Hub from one record, or check every carrier agrees.

A course is carried in six places: ``backend/course_catalog.py`` (the approved ids and
titles), the Learning Protocol hub catalog ``learning-protocol/knowledge/learning-hub/
catalog.json`` (topics and source folder), ``agents/<id>.json`` (its tutor), ``app.json``
(``agents`` and ``mcpServers``) and ``setup/session-folders.json`` (two sidebar folders).

    python register_course.py add --id cloud-computing --title "Cloud Computing" \
        --source-folder input/cloud_computing [--template statistics]
    python register_course.py check

``add`` writes every carrier from that one record. The catalog topics are derived from
``<source-folder>/study_package.json`` units and sections, the same shape every existing
row uses. The tutor is copied from an existing tutor (``--template``) with only its
identity changed, so its tool scope stays the one ``prepare_install.py`` approves.
``add`` refuses an id that is already registered and writes nothing until every input
is valid. Family courses (``FAMILY_IDS``) are admitted through
``curriculum-families.v1.json`` instead and are skipped by the catalog check.
It never installs, never touches host configuration and opens no network connection.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
CATALOG_PY = Path("backend/course_catalog.py")
HUB_CATALOG = Path("learning-protocol/knowledge/learning-hub/catalog.json")
APP_JSON = Path("app.json")
FOLDERS = Path("setup/session-folders.json")
COURSE_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
SOURCE_FOLDER = re.compile(r"input/[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
ROLES = [
    {"id": "primary-course-source", "role": "primary",
     "title": "Official coursebook or approved primary syllabus",
     "availability": "not-registered", "required": True},
    {"id": "generated-study-guide", "role": "supplemental",
     "title": "Generated study guide: useful support, not proof of source coverage",
     "availability": "not-registered", "required": False},
]


def _json(root: Path, rel: Path):
    return json.loads((root / rel).read_text(encoding="utf-8"))


def _dump(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _folders_text(decl: dict) -> str:
    """session-folders.json in its existing layout: one folder object per line."""
    rows = ",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in decl["folders"])
    head = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in decl.items() if k != "folders")
    return "{\n" + head + ',\n  "folders": [\n' + rows + "\n  ]\n}\n"


def _catalog_literals(root: Path) -> dict:
    """Read the course registry constants without importing the target tree."""
    tree = ast.parse((root / CATALOG_PY).read_text(encoding="utf-8"))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ("COURSE_TITLES", "FAMILY_IDS", "SESSION_FOLDER_LABELS", "ROADMAP_IDS"):
                values[node.targets[0].id] = ast.literal_eval(node.value)
    return values


def catalog(root: Path) -> tuple[dict, tuple]:
    values = _catalog_literals(root)
    return values["COURSE_TITLES"], tuple(values["FAMILY_IDS"])


def topics(package: dict) -> list:
    """Catalog topics from study_package units and sections (unit-N, section-N.M)."""
    out = []
    for unit in package.get("units") or []:
        number, title = str(unit.get("number", "")).strip(), unit.get("title")
        if not number or not isinstance(title, str) or not title:
            raise ValueError("every unit needs a number and a title")
        out.append({"id": f"unit-{number}", "title": title, "kind": "unit"})
        for section in unit.get("sections") or []:
            s_number, s_title = str(section.get("number", "")).strip(), section.get("title")
            if not s_number or not isinstance(s_title, str) or not s_title:
                raise ValueError(f"unit {number}: every section needs a number and a title")
            out.append({"id": f"section-{s_number}", "title": s_title,
                        "parent_id": f"unit-{number}", "kind": "section"})
    if not out:
        raise ValueError("study_package.json has no units")
    return out


def tutor(template: dict, template_id: str, template_title: str, course: str, title: str) -> dict:
    """A copy of *template* with only its identity changed to *course*."""
    spec = json.loads(json.dumps(template))
    old = f"You are the dedicated {template_title} tutor. Your course identifier is {template_id}."
    if old not in spec.get("prompt", ""):
        raise ValueError(f"template prompt does not open with {old!r}")
    spec["name"] = course
    spec["description"] = f"Dedicated {title} tutor with course-bound Learning Protocol tools."
    spec["prompt"] = spec["prompt"].replace(old, f"You are the dedicated {title} tutor. Your course identifier is {course}.", 1)
    spec["tools"] = spec["allowedTools"] = ["@learning-hub:" + course]
    return spec


def _insert_title(source: str, course: str, title: str, before: str | None) -> str:
    entry = f"    {json.dumps(course)}: {json.dumps(title, ensure_ascii=False)},\n"
    lines = source.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.startswith("COURSE_TITLES = {"))
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("}"))
    at = end
    if before is not None:
        at = next(i for i in range(start, end) if lines[i].lstrip().startswith(json.dumps(before) + ":"))
    lines.insert(at, entry)
    return "".join(lines)


def add(root: Path, course: str, title: str, source_folder: str, template_id: str) -> list[str]:
    if not COURSE_ID.fullmatch(course) or len(course) > 64:
        raise ValueError("course id must be lowercase words joined by '-'")
    if not isinstance(title, str) or not title.strip() or title != title.strip() or "/" in title or len(title) > 100:
        raise ValueError("title must be a trimmed folder-safe name of at most 100 characters")
    if not SOURCE_FOLDER.fullmatch(source_folder):
        raise ValueError("source folder must be input/<slug>")
    values = _catalog_literals(root)
    titles, families = values["COURSE_TITLES"], values["FAMILY_IDS"]
    if course in titles:
        raise ValueError(f"{course} is already registered")
    if title in titles.values():
        raise ValueError(f"title {title!r} is already used")
    if title in values.get("SESSION_FOLDER_LABELS", {}).values():
        raise ValueError(f"session folder {title!r} is already used")
    if template_id not in titles or template_id in families:
        raise ValueError("template must be an existing source-course tutor")
    hub = _json(root, HUB_CATALOG)
    if any(row.get("source_folder") == source_folder for row in hub["courses"]):
        raise ValueError(f"{source_folder} already belongs to a catalog row")
    package = json.loads((root / "learning-protocol" / source_folder / "study_package.json").read_text(encoding="utf-8"))
    row = {"id": course, "title": title, "source_folder": source_folder, "topics": topics(package),
           "source_status": "authored-package-needs-source-verification", "source_roles": ROLES}
    spec = tutor(_json(root, Path(f"agents/{template_id}.json")), template_id, titles[template_id], course, title)
    manifest = _json(root, APP_JSON)
    folders = _json(root, FOLDERS)
    agent_rel = f"agents/{course}.json"
    if (root / agent_rel).exists():
        raise ValueError(f"{agent_rel} already exists")

    # Every input is valid: write the carriers.
    before = families[0] if families else None
    (root / CATALOG_PY).write_text(_insert_title((root / CATALOG_PY).read_text(encoding="utf-8"), course, title, before),
                                   encoding="utf-8", newline="\n")
    hub["courses"].append(row)
    (root / HUB_CATALOG).write_text(_dump(hub), encoding="utf-8", newline="\n")
    (root / agent_rel).write_text(_dump(spec), encoding="utf-8", newline="\n")
    agents = manifest["agents"]
    family_agents = [f"agents/{f}.json" for f in families]
    at = min((agents.index(a) for a in family_agents if a in agents), default=len(agents))
    agents.insert(at, agent_rel)
    servers = manifest["mcpServers"]
    order = [k for k in servers if k != "conductor" and k not in families]
    rebuilt = {k: servers[k] for k in order}
    rebuilt[course] = {"command": "python3", "args": ["mcp/course.py", "--course", course]}
    rebuilt.update({k: servers[k] for k in servers if k not in rebuilt})
    manifest["mcpServers"] = rebuilt
    (root / APP_JSON).write_text(_dump(manifest), encoding="utf-8", newline="\n")
    rows = folders["folders"]

    course_rows = [i for i, f in enumerate(rows) if f["path"].startswith("Learning Hub/Courses/")]
    at = (course_rows[-1] + 1) if course_rows else next(
        i + 1 for i, f in enumerate(rows) if f["path"] == "Learning Hub/Courses")
    rows.insert(at, {"path": f"Learning Hub/Courses/{title}", "default_agent": course})
    rows.insert(at + 1, {"path": f"Learning Hub/Courses/{title}/Tutor chats", "default_agent": course})
    (root / FOLDERS).write_text(_folders_text(folders), encoding="utf-8", newline="\n")
    return [str(CATALOG_PY), str(HUB_CATALOG), agent_rel, str(APP_JSON), str(FOLDERS)]


def check(root: Path) -> list[str]:
    """Every way the carriers disagree with ``backend/course_catalog.py``; empty when in sync."""
    values = _catalog_literals(root)
    titles, families = values["COURSE_TITLES"], values["FAMILY_IDS"]
    stable_labels = values.get("SESSION_FOLDER_LABELS", {})
    courses = set(titles)
    errors = []
    manifest = _json(root, APP_JSON)
    tutors = {p[len("agents/"):-len(".json")] for p in manifest.get("agents", [])} - {
        "learning-hub-conductor", "learning-hub-study-coach"}
    if tutors != courses:
        errors.append(f"app.json agents differ: missing {sorted(courses - tutors)}, extra {sorted(tutors - courses)}")
    servers = set(manifest.get("mcpServers", {})) - {"conductor"}
    if servers != courses:
        errors.append(f"app.json mcpServers differ: missing {sorted(courses - servers)}, extra {sorted(servers - courses)}")
    for course in sorted(courses):
        args = manifest.get("mcpServers", {}).get(course, {}).get("args")
        if course in servers and args != ["mcp/course.py", "--course", course]:
            errors.append(f"app.json mcpServers.{course} does not launch its own course")
        path = root / "agents" / f"{course}.json"
        if not path.is_file():
            errors.append(f"agents/{course}.json is missing")
            continue
        spec = json.loads(path.read_text(encoding="utf-8"))
        if spec.get("name") != course or spec.get("tools") != ["@learning-hub:" + course] \
                or spec.get("allowedTools") != ["@learning-hub:" + course]:
            errors.append(f"agents/{course}.json identity or tool scope is not its own course")
    hub = {row.get("id"): row for row in _json(root, HUB_CATALOG).get("courses", [])}
    sources = courses - set(families)
    if set(hub) != sources:
        errors.append(f"hub catalog.json differs: missing {sorted(sources - set(hub))}, extra {sorted(set(hub) - sources)}")
    for course in sorted(sources & set(hub)):
        if hub[course].get("title") != titles[course] and course not in ("german", "python"):
            errors.append(f"hub catalog.json {course} title {hub[course].get('title')!r} != {titles[course]!r}")
    rows = _json(root, FOLDERS).get("folders", [])
    paths = {f.get("path"): f.get("default_agent") for f in rows}
    roadmaps = set(values.get("ROADMAP_IDS", ()))
    for course in sorted(courses - roadmaps):  # roadmap folders are created on first use, not declared
        folder = f"Learning Hub/Courses/{stable_labels.get(course, titles[course])}"
        for path in (folder, f"{folder}/Tutor chats"):
            if paths.get(path) != course:
                errors.append(f"session-folders.json needs {path!r} -> {course}")
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("add", help="register one built source course")
    a.add_argument("--id", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--source-folder", required=True)
    a.add_argument("--template", default="statistics")
    sub.add_parser("check", help="verify every carrier lists exactly the catalog's courses")
    parser.add_argument("--root", default=str(APP), help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        if args.command == "add":
            for rel in add(root, args.id, args.title, args.source_folder, args.template):
                print("wrote", rel)
            errors = check(root)
        else:
            errors = check(root)
    except (ValueError, OSError, KeyError, StopIteration) as error:
        print(f"refused: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    for error in errors:
        print("MISMATCH:", error)
    print("OK: every carrier lists the same courses" if not errors else f"{len(errors)} mismatch(es)")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
