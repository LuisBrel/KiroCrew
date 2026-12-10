#!/usr/bin/env python3
"""App-level stdio MCP for learning-hub-conductor and learning-hub-study-coach.

Cross-course reads (catalog, study summary, weak areas, content jobs), the
learner's own proposal decisions, and the vendored session-folders planner.
No filesystem path, shell, attempt-writing, confirmation or teaching tool.

The provider modules (backend/tutor_engine.py and backend/content/api.py) ship
with the app. If one is missing or fails to import (a partial or damaged
install), every tool that needs it answers {"state": "not-built", ...} instead
of raising, so the conductor can say so.
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
import types
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
BACKEND = APP_ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
# Lowest priority: only lets a provider written as ``backend.<x>`` resolve.
if str(APP_ROOT) not in sys.path:
    sys.path.append(str(APP_ROOT))

from course_catalog import COURSE_TITLES, COURSES, FAMILY_IDS, ROADMAP_IDS, SESSION_FOLDER_LABELS  # noqa: E402

TEAM = "Learning Hub"
PLANNER = "setup/session-folders/session_folders.py"
# tool key -> (app-relative file that must exist, module name to import)
PROVIDERS = {
    "tutor": ("backend/tutor_engine.py", "tutor_engine"),
    "content": ("backend/content/api.py", "content.api"),
    "coach": ("backend/coaching_engine.py", "coaching_engine"),
}
ID_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


def app_version():
    """The manifest is the release identity; MCP initialization must not carry a second version."""
    try:
        return str(json.loads((APP_ROOT / "app.json").read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return "unknown"


def schema(properties=None, required=None):
    return {"type": "object", "properties": properties or {}, "required": required or [],
            "additionalProperties": False}


ID = {"type": "string", "maxLength": 128, "pattern": ID_PATTERN}
COURSE = {"type": "string", "enum": list(COURSES)}
TOOLS = [
    {"name": "list_courses", "description": "List every Learning Hub course with its title, tutor agent and sidebar folders. declared=false folders are created on the first tutor session, not by the session-folders planner.",
     "inputSchema": schema()},
    {"name": "study_summary", "description": "Read the learner's study-time summary: totals, weekly and monthly targets, recent sessions, time per course and study signals. Read only.",
     "inputSchema": schema()},
    {"name": "get_weak_areas", "description": "Read weak areas for one course, or all courses when course_id is omitted, with their evidence counts. Fewer than two scored attempts is insufficient evidence. Read only.",
     "inputSchema": schema({"course_id": COURSE})},
    {"name": "list_content_backends", "description": "List each local content backend (narration, podcast, image, narrated slides, variants) with its state, reason and fix. Never downloads or loads a model.",
     "inputSchema": schema()},
    {"name": "request_content", "description": "Start a local content job the learner asked for, from a saved script in a course, on one backend. Output is a candidate until the learner reviews it.",
     "inputSchema": schema({"course_id": COURSE, "script_id": ID, "backend": ID}, ["course_id", "script_id", "backend"])},
    {"name": "content_job_status", "description": "Read one content job's status. Poll sparingly; completed means a candidate, not reviewed content.",
     "inputSchema": schema({"job_id": ID}, ["job_id"])},
    {"name": "list_content", "description": "List generated content for one course, or all courses when course_id is omitted.",
     "inputSchema": schema({"course_id": COURSE})},
    {"name": "accept_proposal", "description": "Accept one weak-areas practice proposal, only after the learner says so for that proposal.",
     "inputSchema": schema({"proposal_id": ID}, ["proposal_id"])},
    {"name": "dismiss_proposal", "description": "Dismiss one weak-areas practice proposal, only after the learner says so for that proposal.",
     "inputSchema": schema({"proposal_id": ID}, ["proposal_id"])},
    {"name": "session_folders_check", "description": "Validate this app's declared sidebar folders (setup/session-folders.json). Reads files only.",
     "inputSchema": schema()},
    {"name": "session_folders_plan", "description": "Plan the chat_folder_create calls still missing. existing is the chat_folder_tree output pasted verbatim, or a JSON list of folder paths. Creates only, at most budget (1-10) calls, parents first.",
     "inputSchema": schema({"existing": {"type": "string", "maxLength": 120000},
                            "budget": {"type": "integer", "minimum": 1, "maximum": 10}}, ["existing"])},
    {"name": "get_cross_course_coach_brief", "description": "Read a cross-course coaching brief combining SQLite focus metrics, check pass rates, Worksheet runs, SM-2 due cards, unresolved Gemini Live voice doubts, weak topics, and urgency rankings. Read only.",
     "inputSchema": schema()},
]
TOOL_NAMES = tuple(tool["name"] for tool in TOOLS)


def validate_arguments(tool, arguments):
    if not isinstance(arguments, dict):
        raise ValueError("Arguments must be an object")
    spec = tool["inputSchema"]
    if set(arguments) - set(spec["properties"]) or set(spec["required"]) - set(arguments):
        raise ValueError("Unexpected or missing tool arguments")
    for key, value in arguments.items():
        rule = spec["properties"][key]
        if "enum" in rule and value not in rule["enum"]:
            raise ValueError("Unsupported argument value")
        kind = rule.get("type")
        if kind == "string":
            if not isinstance(value, str) or len(value) > rule.get("maxLength", 16000):
                raise ValueError("Invalid or oversized string")
            if "pattern" in rule and not re.fullmatch(rule["pattern"], value):
                raise ValueError("Invalid identifier")
        if kind == "integer" and (type(value) is not int or value < rule.get("minimum", 0)
                                  or value > rule.get("maximum", 1000000)):
            raise ValueError("Integer outside bounds")


def not_built(rel, detail):
    return {"state": "not-built", "provider": rel,
            "detail": detail + " This part of Learning Hub is not installed yet; nothing was done."}


def provider(key, root=None):
    """The provider module for *key*, or a not-built answer when it is absent."""
    rel, name = PROVIDERS[key]
    if not (Path(root or APP_ROOT) / rel).is_file():
        return None, not_built(rel, f"{rel} does not exist.")
    try:
        return importlib.import_module(name), None
    except ModuleNotFoundError as exc:
        return None, not_built(rel, f"{rel} needs {exc.name}, which does not exist yet.")


def _function(key, attribute, root=None):
    module, missing = provider(key, root)
    if missing:
        return None, missing
    function = getattr(module, attribute, None)
    if not callable(function):
        rel = PROVIDERS[key][0]
        return None, not_built(rel, f"{rel} has no {attribute}() yet.")
    return function, None


def planner(root=None):
    """The vendored session-folders planner, executed without writing bytecode."""
    path = Path(root or APP_ROOT) / PLANNER
    if not path.is_file():
        return None
    module = types.ModuleType("learning_hub_session_folders")
    module.__file__ = str(path)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
    return module


def list_courses():
    courses = []
    for cid in COURSES:
        title = COURSE_TITLES[cid]
        folder = f"{TEAM}/Courses/{SESSION_FOLDER_LABELS.get(cid, title)}"
        tutor_folder = f"{folder}/Tutor chats"
        courses.append({
            "id": cid, "title": title, "tutor": cid, "family": cid in FAMILY_IDS,
            "folder": folder, "tutor_folder": tutor_folder, "guided_folder": tutor_folder,
            # Roadmap folders are not in setup/session-folders.json; the gateway creates them on first use.
            "declared": cid not in ROADMAP_IDS,
        })
    return {"team": TEAM, "courses": courses}


def study_summary(hub):
    import study_timer
    from study_routes import _summary_context
    catalog_by_course, reviews_by_course = _summary_context(hub)
    return study_timer.summary(courses=COURSES, catalog_by_course=catalog_by_course,
                               reviews_by_course=reviews_by_course)


def folders(name, arguments, root=None):
    root = Path(root or APP_ROOT)
    module = planner(root)
    if module is None:
        return not_built(PLANNER, f"{PLANNER} does not exist.")
    decl, errors = module.load(root)
    # The planner wants one folder per shipped agent. The roadmap tutors have none on purpose (the 40-folder
    # cap): the gateway creates their folders on first use, so that one complaint is not a refusal.
    errors = [e for e in errors if not any(e == f"agent {cid!r} needs a folder inside 'Learning Hub' with that default_agent"
                                           for cid in ROADMAP_IDS)]
    if errors:
        return {"status": "refused", "errors": errors}
    if name == "session_folders_check":
        return {"status": "ok", "app": decl["app"], "folders": len(decl["folders"])}
    existing = module.parse_existing(arguments["existing"])
    result = module.plan(decl, existing, arguments.get("budget", module.DEFAULT_BUDGET))
    result["app"] = decl["app"]
    return result


CONTENT = {"list_content_backends": "list_backends", "request_content": "request",
           "content_job_status": "job_status", "list_content": "list_content"}
DECISIONS = {"accept_proposal": "accept", "dismiss_proposal": "dismiss"}


def invoke(name, arguments, load=None, root=None):
    """Run one tool. *load* returns the Learning Protocol hub; it is called only when needed."""
    tool = next((t for t in TOOLS if t["name"] == name), None)
    if tool is None:
        raise ValueError("Tool is not available to the conductor")
    validate_arguments(tool, arguments)
    if load is None:
        from service import load_hub

        def load():
            return load_hub()[0]
    if name == "list_courses":
        return list_courses()
    if name in ("session_folders_check", "session_folders_plan"):
        return folders(name, arguments, root)
    if name == "study_summary":
        return study_summary(load())
    if name == "get_weak_areas":
        function, missing = _function("tutor", "weak_areas", root)
        return missing or function(load(), course_id=arguments.get("course_id"))
    if name == "get_cross_course_coach_brief":
        function, missing = _function("coach", "build_cross_course_brief", root)
        return missing or function(load())
    if name in DECISIONS:
        function, missing = _function("tutor", "decide", root)
        return missing or function(arguments["proposal_id"], DECISIONS[name])
    function, missing = _function("content", CONTENT[name], root)
    if missing:
        return missing
    if name == "request_content":
        return function(arguments["course_id"], arguments["script_id"], arguments["backend"])
    if name == "content_job_status":
        return function(arguments["job_id"])
    if name == "list_content":
        return function(course_id=arguments.get("course_id"))
    return function()


def serve():
    for raw in iter(lambda: sys.stdin.readline(131073), ""):
        if len(raw) > 131072:
            return
        request = None
        try:
            request = json.loads(raw)
            if not isinstance(request, dict) or "id" not in request:
                continue
            method = request.get("method")
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                          "serverInfo": {"name": "learning-hub-conductor", "version": app_version()}}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                params = request.get("params", {})
                try:
                    value = invoke(params.get("name"), params.get("arguments", {}))
                    result = {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}]}
                except Exception as exc:
                    result = {"isError": True, "content": [{"type": "text", "text": str(exc)[:1500]}]}
            else:
                raise ValueError("Unsupported method")
            reply = {"jsonrpc": "2.0", "id": request["id"], "result": result}
        except Exception:
            reply = {"jsonrpc": "2.0", "id": request.get("id") if isinstance(request, dict) else None,
                     "error": {"code": -32600, "message": "Invalid request"}}
        print(json.dumps(reply, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    serve()
