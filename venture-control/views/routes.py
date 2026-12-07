"""Venture's four views (0.17.0): pipeline board, approvals inbox, calendar and library viewer.

Owner-only, like the workspace and records routes: the signed-in dashboard owner, never an agent session, an app
token or an internal caller. Five GETs read the Business folder; one POST sets the person's own "approved" or
"sent" mark on a draft. There is no send, mail or scraping endpoint, and nothing here opens a network connection.
"""
from __future__ import annotations

import asyncio
import copy
import json
from datetime import datetime, timezone
from typing import Any

from aiohttp import web

from .approvals import approvals_view, draft_view, mark
from .boards import calendar_view, pipeline_view
from .business import Reader, Rejected, Unconfigured, ViewError, root_from_rows
from .library import library_view
from .ventures import venture_command_view, venture_compute_view, venture_growth_view, ventures_list_view

APP = "venture-control"
SCHEMA = "venture.views.v1"
MAX_BODY = 4096
NO_STORE = {"Cache-Control": "no-store"}
UNREADABLE = "The Business folder could not be read just now; nothing was changed."


async def _admit(request, *, mutation: bool = False) -> None:
    if not isinstance(request.get("user"), str) or not request.get("user", "").strip():
        raise web.HTTPUnauthorized(text="sign in through the native dashboard")
    if request.headers.get("X-Session-Key") not in (None, "", "dashboard:ui"):
        raise web.HTTPForbidden(text="these views are owner-only; agent sessions cannot use them")
    if request.get("app") or request.get("internal_auth") or "X-Internal-Secret" in request.headers:
        raise web.HTTPForbidden(text="dashboard owner required; these views grant no agent capability")
    from kiro_crew.dashboard.handlers._shared import require_owner_dashboard_request
    denied = await require_owner_dashboard_request(request, "venture_views")
    if denied is not None:
        raise web.HTTPForbidden(text="authenticated native owner required")
    if mutation:
        from kiro_crew.dashboard.origin import check_origin
        if not check_origin(request, require=True, fallback_header="Referer"):
            raise web.HTTPForbidden(text="native origin verification failed")
    from kiro_crew.apps.manager import is_app_enabled
    if not await asyncio.to_thread(is_app_enabled, APP):
        raise web.HTTPForbidden(text="Venture is disabled")


def _today():
    return datetime.now().astimezone().date()


def _json(body: dict[str, Any], status: int = 200) -> web.Response:
    return web.json_response(body, status=status, headers=NO_STORE, dumps=lambda v: json.dumps(v, ensure_ascii=False))


def _envelope(view: str, status: str, **fields: Any) -> dict[str, Any]:
    return {"schema": SCHEMA, "view": view, "status": status,
            "observed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sends": False, **fields}


def _refusal(view: str, exc: Exception) -> web.Response:
    if isinstance(exc, ViewError):
        code = 200 if isinstance(exc, Unconfigured) else 400 if isinstance(exc, Rejected) else 409
        return _json(_envelope(view, exc.status, reason=str(exc)), status=code)
    return _json(_envelope(view, "unavailable", reason=UNREADABLE), status=503)


async def _reader(request) -> Reader:
    state = request.app.get("state")
    if state is None or not callable(getattr(state, "read_folders", None)):
        raise ViewError("The dashboard's folder service is not available.")
    rows = await state.read_folders(lambda value: copy.deepcopy(value))
    return Reader(await asyncio.to_thread(root_from_rows, rows))


def _query(request, allowed: set[str]) -> None:
    if set(request.query) - allowed or any(len(request.query.getall(k)) != 1 for k in request.query):
        raise web.HTTPBadRequest(text="unknown or repeated query field")
    if any(len(v) > 600 or any(ord(c) < 32 for c in v) for v in request.query.values()):
        raise web.HTTPBadRequest(text="query exceeds its bound")


async def pipeline(request, ctx=None):
    await _admit(request)
    _query(request, set())
    try:
        reader = await _reader(request)
        today = _today()
        body = await asyncio.to_thread(pipeline_view, reader, today)
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("pipeline", exc)
    return _json(_envelope("pipeline", "live" if body["count"] else "empty", today=today.isoformat(), **body))


async def calendar(request, ctx=None):
    await _admit(request)
    _query(request, {"days"})
    days = request.query.get("days", "90")
    if not days.isdigit() or not 7 <= int(days) <= 366:
        raise web.HTTPBadRequest(text="days is a whole number from 7 to 366")
    try:
        reader = await _reader(request)
        today = _today()
        body = await asyncio.to_thread(calendar_view, reader, today, int(days))
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("calendar", exc)
    return _json(_envelope("calendar", "live" if body["items"] else "empty", today=today.isoformat(), **body))


async def library(request, ctx=None):
    await _admit(request)
    _query(request, set())
    today, reason = _today(), None
    try:
        reader = await _reader(request)
    except ViewError as exc:
        reader, reason = None, str(exc)
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("library", exc)
    try:
        body = await asyncio.to_thread(library_view, reader, today, reason=reason)
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("library", exc)
    return _json(_envelope("library", "live" if body["entries"] else "empty", today=today.isoformat(), **body))


async def approvals(request, ctx=None):
    await _admit(request)
    _query(request, {"sent"})
    sent = request.query.get("sent", "no")
    if sent not in ("yes", "no"):
        raise web.HTTPBadRequest(text="sent is yes or no")
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(approvals_view, reader, include_sent=sent == "yes")
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("approvals", exc)
    return _json(_envelope("approvals", "live" if body["drafts"] else "empty", **body))


async def draft(request, ctx=None):
    await _admit(request)
    _query(request, {"file"})
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(draft_view, reader, request.query.get("file"))
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("draft", exc)
    return _json(_envelope("draft", "live", **body))


async def mark_draft(request, ctx=None):
    await _admit(request, mutation=True)
    _query(request, set())
    if request.content_type != "application/json":
        raise web.HTTPUnsupportedMediaType(text="use application/json")
    raw = bytearray()
    async for chunk in request.content.iter_chunked(1024):
        raw.extend(chunk)
        if len(raw) > MAX_BODY:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_BODY, actual_size=len(raw))
    try:
        body = json.loads(raw or b"{}")
    except (ValueError, RecursionError):
        raise web.HTTPBadRequest(text="send JSON: {\"file\", \"sha256\", \"mark\"}") from None
    try:
        reader = await _reader(request)
        result = await asyncio.to_thread(mark, reader, body)
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("mark", exc)
    return _json(_envelope("mark", "marked", **{k: v for k, v in result.items() if k != "status"}))


async def ventures_list(request, ctx=None):
    await _admit(request)
    _query(request, set())
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(ventures_list_view, reader)
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("ventures", exc)
    return _json(_envelope("ventures", "live" if body["ventures"] else "empty", **body))


async def venture_command(request, ctx=None):
    await _admit(request)
    _query(request, {"venture"})
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(venture_command_view, reader, request.query.get("venture"))
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("venture_command", exc)
    return _json(_envelope("venture_command", "live", **body))


async def venture_growth(request, ctx=None):
    await _admit(request)
    _query(request, {"venture"})
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(venture_growth_view, reader, request.query.get("venture"))
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("venture_growth", exc)
    return _json(_envelope("venture_growth", "live" if body["channels"] else "empty", **body))


async def venture_compute(request, ctx=None):
    await _admit(request)
    _query(request, {"venture"})
    try:
        reader = await _reader(request)
        body = await asyncio.to_thread(venture_compute_view, reader, request.query.get("venture"))
    except (ViewError, OSError, ValueError, TypeError, RecursionError) as exc:
        return _refusal("venture_compute", exc)
    return _json(_envelope("venture_compute", "live" if (body["local"] or body["cloud"]) else "empty", **body))


def register_routes(ctx=None):
    from kiro_crew.apps.route_registry import AppRoute
    return [AppRoute("GET", "/views/pipeline", pipeline), AppRoute("GET", "/views/calendar", calendar),
            AppRoute("GET", "/views/library", library), AppRoute("GET", "/views/approvals", approvals),
            AppRoute("GET", "/views/approvals/draft", draft), AppRoute("POST", "/views/approvals/mark", mark_draft),
            AppRoute("GET", "/views/ventures", ventures_list), AppRoute("GET", "/views/ventures/command", venture_command),
            AppRoute("GET", "/views/ventures/growth", venture_growth), AppRoute("GET", "/views/ventures/compute", venture_compute)]
