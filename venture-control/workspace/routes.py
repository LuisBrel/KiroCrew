"""Native owner setup; no internal caller, app token or arbitrary state writer."""
from __future__ import annotations

import asyncio
import copy
import json
import re
from pathlib import Path
from typing import Any

from aiohttp import web
from .layout import APPS, AWS_APP, LayoutError, apply_layout, plan_layout

APP = "venture-control"
ROOT = Path(__file__).resolve().parent
MAX_BODY = 32768
MAX_AGENT_BYTES = 512 * 1024
MAX_AGENT_FILES = 4096


def _object(path: Path, cap: int = MAX_AGENT_BYTES) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise LayoutError("required source must be a regular non-symlink file")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    if len(raw) > cap:
        raise LayoutError("required source exceeds its read budget")
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise LayoutError("required source is not an object")
    return value


def _registered(layout):
    from kiro_crew.apps.bridges import _registration_source
    from kiro_crew.apps.execution import app_execution_denied
    from kiro_crew.apps.manager import get_app
    from kiro_crew.config.paths import kiro_agents_dir

    expected: dict[str, set[str]] = {}
    for node in layout["nodes"]:
        expected.setdefault(node["app"], set()).add(node["agent"])
    registered: dict[str, set[str]] = {}
    directory = kiro_agents_dir()
    inventory = list(directory.glob("*.json"))
    if len(inventory) > MAX_AGENT_FILES:
        raise LayoutError("native agent inventory exceeds its bound")
    for app, wanted in expected.items():
        info = get_app(app)
        if not info or info.get("enabled") is not True:
            if app == AWS_APP:
                continue  # Optional shared dependency, never another required Venture install.
            raise LayoutError("single Venture package is not enabled")
        if info.get("resources", "gateway") != "gateway":
            raise LayoutError("unsupported resource owner for " + app)
        manifest, app_root = _registration_source(app)
        if manifest is None or manifest.name != app or manifest.validate(app_root):
            raise LayoutError("authoritative package unavailable for " + app)
        if app_execution_denied(app, action="resource_register", app_root=app_root, caller="gateway"):
            raise LayoutError("native admission blocks " + app)
        root = app_root.resolve(strict=True)
        declared = {}
        for relative in manifest.agents:
            path = root / relative
            if path.resolve() != path or not path.is_relative_to(root):
                raise LayoutError("agent source escapes its package")
            spec = _object(path)
            name = spec.get("name")
            if not isinstance(name, str) or not name or name in declared:
                raise LayoutError("invalid/duplicate declared agent name")
            declared[name] = path
        if not wanted <= declared.keys():
            raise LayoutError("required roles not declared by " + app)
        for name in wanted:
            # Native App Kit registration may use a link to its declared source.
            # Permit ONLY that exact link, not an arbitrary symlink chain or alias.
            target = directory / f"{app}--{name}.json"
            if not target.is_file():
                raise LayoutError("native role missing: " + name)
            resolved = target.resolve(strict=True)
            if target.is_symlink() and resolved != declared[name]:
                raise LayoutError("native role link does not target its own source")
            if not target.is_symlink() and not resolved.is_relative_to(directory.resolve()):
                raise LayoutError("materialized role is outside the native agent directory")
            spec = _object(resolved)
            if spec.get("name") != name:
                raise LayoutError("materialized role identity differs: " + name)
            # The host may legitimately overlay approved tools. Never overwrite them
            # with source defaults or treat this source probe as a tool grant.
            for other in inventory:
                if other == target:
                    continue
                if other.name == f"{name}.json" or other.name.endswith(f"--{name}.json"):
                    # An alternate filename is itself ambiguous to dispatch. Never
                    # follow it into a foreign app/private workspace to guess intent.
                    raise LayoutError("ambiguous legacy/native role remains: " + name)
        registered[app] = set(wanted)
    return registered


async def _admit(request, *, mutation=False):
    if not isinstance(request.get("user"), str) or not request.get("user", "").strip():
        raise web.HTTPUnauthorized(text="sign in through the native dashboard")
    if request.headers.get("X-Session-Key") not in (None, "", "dashboard:ui"):
        raise web.HTTPForbidden(text="session agents cannot compose the shared folder tree")
    if request.get("app") or request.get("internal_auth") or "X-Internal-Secret" in request.headers:
        raise web.HTTPForbidden(text="native owner action required")
    from kiro_crew.dashboard.handlers._shared import require_owner_dashboard_request
    denied = await require_owner_dashboard_request(request, "venture_workspace")
    if denied is not None:
        raise web.HTTPForbidden(text="authenticated native owner required")
    if mutation:
        from kiro_crew.dashboard.origin import check_origin
        if not check_origin(request, require=True, fallback_header="Referer"):
            raise web.HTTPForbidden(text="native origin verification failed")
    from kiro_crew.apps.manager import is_app_enabled
    if not await asyncio.to_thread(is_app_enabled, APP):
        raise web.HTTPForbidden(text="Venture is disabled")


async def _body(request, *, applying=False):
    if request.content_type != "application/json":
        raise web.HTTPUnsupportedMediaType(text="use application/json")
    raw = bytearray()
    async for chunk in request.content.iter_chunked(4096):
        raw.extend(chunk)
        if len(raw) > MAX_BODY:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_BODY, actual_size=len(raw))
    value = json.loads(raw or b"{}")
    allowed = {"anchors", "adoptions", "mounts"} | ({"plan_sha256"} if applying else set())
    if not isinstance(value, dict) or set(value) - allowed:
        raise LayoutError("unknown fields; callers cannot supply approval or folder rows")
    for key in ("anchors", "adoptions", "mounts"):
        mapping = value.get(key, {})
        if not isinstance(mapping, dict) or len(mapping) > 64 or any(
                not isinstance(k, str) or not isinstance(v, str) or not k or not v or
                len(k) > 128 or len(v) > 128 for k, v in mapping.items()):
            raise LayoutError("use exact bounded folder-ID selections")
    if applying and (not isinstance(value.get("plan_sha256"), str) or
                     not re.fullmatch(r"[0-9a-f]{64}", value["plan_sha256"])):
        raise LayoutError("exact preview digest required")
    return value


async def _plan(request, body):
    layout = await asyncio.to_thread(_object, ROOT / "layout.v1.json")
    registered = await asyncio.to_thread(_registered, layout)
    state = request.app.get("state")
    if state is None or not callable(getattr(state, "read_folders", None)):
        raise LayoutError("native folder service unavailable")
    rows = await state.read_folders(lambda value: copy.deepcopy(value))
    plan = plan_layout(rows, layout, registered=registered, anchors=body.get("anchors"),
                       adoptions=body.get("adoptions"), mounts=body.get("mounts"))
    return state, layout, registered, plan


NO_STORE = {"Cache-Control": "no-store"}


def _blocked(exc):
    # LayoutError text is written by this package for the owner. OSError text
    # carries absolute host paths and KeyError/TypeError text is meaningless,
    # so those stay in the gateway log, never in the browser.
    message = str(exc) if isinstance(exc, LayoutError) else "folder plan could not be computed; nothing was changed"
    return web.json_response({"status": "blocked", "error": message}, status=409, headers=NO_STORE)


async def snapshot(request, ctx=None):
    await _admit(request)
    state = request.app.get("state")
    if state is None or not callable(getattr(state, "read_folders", None)):
        raise web.HTTPServiceUnavailable(text="native folder service unavailable")
    from .layout import _rows
    try:
        rows = _rows(await state.read_folders(lambda value: copy.deepcopy(value)))
        layout = await asyncio.to_thread(_object, ROOT / "layout.v1.json")
    except (LayoutError, ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        return _blocked(exc)
    return web.json_response({"folders": rows, "layout": layout, "read_only": True},
                             headers=NO_STORE)


async def preview(request, ctx=None):
    await _admit(request, mutation=True)
    try:
        body = await _body(request)
        *_, plan = await _plan(request, body)
        if plan["unowned_candidates"]:
            # apply_layout refuses an unresolved plan; say so before consent is offered.
            return web.json_response({"status": "blocked", "plan": plan, "error":
                "resolve these unowned top-level Venture folders first (anchor the one to keep, or "
                "attach the others with the layout CLI --mounts): " + ", ".join(plan["unowned_candidates"])},
                status=409, headers=NO_STORE)
        return web.json_response({"status": "preview-only", "plan": plan}, headers=NO_STORE)
    except (LayoutError, ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        return _blocked(exc)


async def apply(request, ctx=None):
    await _admit(request, mutation=True)
    try:
        body = await _body(request, applying=True)
        state, layout, registered, plan = await _plan(request, body)
        if plan["plan_sha256"] != body["plan_sha256"]:
            if not plan["changes"] and not plan["unowned_candidates"]:
                return web.json_response({"status": "already-at-requested-layout",
                                          "plan": plan, "aws_actions": False}, headers=NO_STORE)
            raise LayoutError("preview is stale; review the new plan")
        async def authorize(value):
            await _admit(request, mutation=True)
            return value == body["plan_sha256"]
        result = await apply_layout(state, plan, authorize=authorize, layout=layout,
                                    registered=registered, anchors=body.get("anchors"),
                                    adoptions=body.get("adoptions"), mounts=body.get("mounts"))
        # The transaction's return value alone is not native readback. A host
        # that drops new metadata, or a concurrent edit, must remain visible.
        from .layout import digest, _rows
        observed = _rows(await state.read_folders(lambda rows: copy.deepcopy(rows)))
        if digest(observed) != plan["after_sha256"]:
            return web.json_response({"status": "applied-readback-mismatch",
                                      "native_readback_verified": False,
                                      "error": "The folder operation returned, but the live state differs; inspect before retrying.",
                                      "aws_actions": False, "agents_dispatched": False}, status=409,
                                     headers=NO_STORE)
        return web.json_response({**result, "native_readback_verified": True,
                                  "aws_actions": False, "agents_dispatched": False}, headers=NO_STORE)
    except (LayoutError, ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        return _blocked(exc)


async def index(request, ctx=None):
    await _admit(request)
    try:
        page = await asyncio.to_thread((ROOT / "setup.html").read_text, encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise web.HTTPServiceUnavailable(text="Venture setup page is not installed; reinstall the app")
    return web.Response(text=page, content_type="text/html", headers=NO_STORE)


def register_routes(ctx=None):
    from kiro_crew.apps.route_registry import AppRoute
    return [AppRoute("GET", "/workspace", index), AppRoute("GET", "/workspace/snapshot", snapshot),
            AppRoute("POST", "/workspace/preview", preview), AppRoute("POST", "/workspace/apply", apply)]
