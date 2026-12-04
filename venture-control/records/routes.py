"""Owner-authenticated projections through the existing native HTTP handlers.

No internal secret, fabricated user claim, raw SQLite/filesystem read, shared
artifact DB, scheduler, or background job. Agent tool grants remain separate.
The NativeRequestView preserves the real authenticated request context; it only
supplies a fixed endpoint's validated query/body to the same native handler.
"""
from __future__ import annotations

import asyncio
import importlib
import hashlib
import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from urllib.parse import quote

from aiohttp import web
from multidict import CIMultiDict, CIMultiDictProxy, MultiDict, MultiDictProxy
from yarl import URL
from .finance import (
    ScenarioError, calculate, parse_saved,
    calculate_subscriptions, parse_saved_subscriptions,
)

MAX_RESPONSE = 4 * 1024 * 1024
MAX_BODY = 64 * 1024
MAX_ROWS = 200
TIMEOUT = 15
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,199}")
PAGE = re.compile(r"[0-9]{1,5}")
NATIVE = {
    "artifacts": ("kiro_crew.dashboard.handlers.artifacts", "api_artifacts_list", "/api/artifacts"),
    "artifact": ("kiro_crew.dashboard.handlers.artifacts", "api_artifact_detail", "/api/artifacts/{slug}"),
    "save_artifact": ("kiro_crew.dashboard.handlers.artifacts", "api_artifacts_create", "/api/artifacts"),
    "tasks": ("kiro_crew.dashboard.handlers.tasks", "api_tasks_list", "/api/tasks"),
    "knowledge": ("kiro_crew.dashboard.handlers.knowledge", "list_items", "/api/knowledge/items"),
    "sources": ("kiro_crew.dashboard.handlers.knowledge", "list_sources", "/api/knowledge/sources"),
}


class ReadbackError(ValueError):
    pass


class RequestError(ValueError):
    """The browser asked for something this view never serves (HTTP 400)."""


class NativeFailure(ReadbackError):
    def __init__(self, message, status):
        super().__init__(message)
        self.status = status


class NativeRequestView(Mapping):
    """Narrow request view. Cannot add/replace authentication or session claims."""
    def __init__(self, original, *, path, query=None, match=None, body=None):
        self._original = original
        self.query = MultiDictProxy(MultiDict(query or {}))
        self.match_info = dict(match or {})
        self.path = path
        self.rel_url = URL(path).with_query(query or {})
        self.method = "POST" if body is not None else "GET"
        self._body = None if body is None else json.dumps(body, allow_nan=False).encode()
        headers = CIMultiDict(original.headers)
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(self._body))
        self.headers = CIMultiDictProxy(headers)
        self.content_type = "application/json" if body is not None else original.content_type
        self.content_length = len(self._body) if body is not None else original.content_length
        self.can_read_body = body is not None or original.can_read_body
    def __getitem__(self, key):
        return self._original[key]
    def __iter__(self):
        return iter(self._original)
    def __len__(self):
        return len(self._original)
    def __getattr__(self, key):
        return getattr(self._original, key)
    async def read(self):
        return self._body if self._body is not None else await self._original.read()
    async def json(self, *, loads=json.loads):
        return loads(await self.read())


async def _admit(request, *, mutation=False):
    if not isinstance(request.get("user"), str) or not request.get("user", "").strip():
        raise web.HTTPUnauthorized(text="sign in through the native dashboard")
    if request.headers.get("X-Session-Key") not in (None, "", "dashboard:ui"):
        raise web.HTTPForbidden(text="open this owner-only view in the dashboard, not an agent session")
    if request.get("app") or request.get("internal_auth") or "X-Internal-Secret" in request.headers:
        raise web.HTTPForbidden(text="dashboard owner required; this route grants no agent capability")
    from kiro_crew.dashboard.handlers._shared import require_owner_dashboard_request
    denied = await require_owner_dashboard_request(request, "venture_native_records")
    if denied is not None:
        raise web.HTTPForbidden(text="authenticated native owner required")
    from kiro_crew.apps.manager import is_app_enabled
    if not await asyncio.to_thread(is_app_enabled, "venture-control"):
        raise web.HTTPForbidden(text="Venture is disabled")
    if mutation:
        from kiro_crew.dashboard.origin import check_origin
        if not check_origin(request, require=True, fallback_header="Referer"):
            raise web.HTTPForbidden(text="native origin verification failed")


def _handler(key):
    module, name, _ = NATIVE[key]
    return getattr(importlib.import_module(module), name)


async def _native(request, key, *, query=None, match=None, body=None):
    path = NATIVE[key][2]
    for name, value in (match or {}).items():
        path = path.replace("{" + name + "}", quote(value, safe=""))
    view = NativeRequestView(request, path=path, query=query, match=match, body=body)
    try:
        handler = _handler(key)
        response = await asyncio.wait_for(handler(view), timeout=TIMEOUT)
    except (ImportError, AttributeError) as exc:
        raise ReadbackError("required native API is not installed: " + key) from exc
    except asyncio.TimeoutError as exc:
        raise ReadbackError("native API timed out: " + key) from exc
    except web.HTTPException as exc:
        raise NativeFailure(f"native {key} read/write refused or failed (HTTP {exc.status})", exc.status) from exc
    if not isinstance(response, web.Response) or response.status >= 300:
        status = getattr(response, "status", 503)
        raise NativeFailure(f"native {key} read/write refused or failed (HTTP {status})", status)
    data = response.body
    if not isinstance(data, bytes) or len(data) > MAX_RESPONSE:
        raise ReadbackError("native response exceeds the bounded JSON contract")
    try:
        result = json.loads(data)
    except (ValueError, TypeError) as exc:
        raise ReadbackError("native API did not return valid JSON") from exc
    if not isinstance(result, (dict, list)):
        raise ReadbackError("native JSON has an unexpected shape")
    return result


def _query(request, allowed):
    if set(request.query) - set(allowed) or any(len(request.query.getall(k)) != 1 for k in request.query):
        raise RequestError("unknown or repeated query field")
    if any(len(v) > 512 or any(ord(c) < 32 for c in v) for v in request.query.values()):
        raise RequestError("query exceeds its bound")


def _rows(payload, key):
    if not isinstance(payload, dict) or payload.get("available") is False:
        raise ReadbackError("native " + key + " service is unavailable")
    rows = payload.get(key)
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise ReadbackError("native " + key + " response has an unsupported shape")
    return rows


def _str(value, cap=1000):
    return value[:cap] if isinstance(value, str) else None


def _tags(row):
    tags = row.get("tags", [])
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        raise ReadbackError("native artifact tags have an invalid shape")
    return tags


def _artifact(row):
    if not isinstance(row, dict):
        raise ReadbackError("native artifact has an invalid shape")
    slug = row.get("slug")
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        raise ReadbackError("native artifact has invalid identity")
    return {"slug": slug, "name": _str(row.get("name"), 200), "kind": _str(row.get("kind"), 32),
            "version": row.get("version") if type(row.get("version")) is int else None,
            "description": _str(row.get("description"), 2000),
            "tags": _tags(row)[:16],
            "updated_at": _str(row.get("updated_at"), 64),
            "origin_session_key": _str(row.get("origin_session_key"), 256),
            "href": "/artifacts/" + quote(slug, safe=""), "origin": "native-artifacts"}


def _envelope(items, origin, scope, *, total=None, truncated=False, count_exact=True):
    if total is not None and (type(total) is not int or total < 0):
        raise ReadbackError("native response has an invalid total")
    if count_exact and total is not None and total < len(items):
        raise ReadbackError("native response has a contradictory total")
    return {"status": "live" if items else "empty", "items": items,
            "total": (len(items) if total is None else total) if count_exact else None,
            "count_exact": count_exact, "returned_count": len(items), "truncated": truncated,
            "observed_at": datetime.now(timezone.utc).isoformat(), "origin": origin,
            "scope": scope, "agent_access_proven": False}


NO_STORE = {"Cache-Control": "no-store"}


def _json(body, status=200):
    return web.json_response(body, status=status, headers=NO_STORE)


def _failure(exc):
    if isinstance(exc, RequestError):
        return _json({"status": "rejected", "items": None, "error": str(exc),
                      "agent_access_proven": False}, status=400)
    # ReadbackError text is written by this module; anything else is a Python
    # message (TypeError, RecursionError, ...) and is not shown to the browser.
    message = str(exc) if isinstance(exc, ReadbackError) else "native response could not be validated"
    status = 404 if isinstance(exc, NativeFailure) and exc.status == 404 else 503
    return _json({"status": "unavailable", "items": None, "error": message,
                  "agent_access_proven": False}, status=status)


async def artifacts(request, ctx=None):
    await _admit(request)
    try:
        _query(request, {"module", "session", "folder", "include_slug"})
        module = request.query.get("module", "research")
        if module not in {"research", "finance", "all"}:
            raise RequestError("unknown module")
        wanted = ["venture", "venture:research", "venture:finance"] if module == "all" else ["venture:" + module]
        scope = {k: request.query[k] for k in ("session", "folder") if k in request.query}
        rows, seen = [], set()
        for tag in wanted:
            payload = await _native(request, "artifacts", query={"tag": tag, **scope})
            # Tags group an owner's records; they are NOT an authorization boundary.
            for r in _rows(payload, "artifacts"):
                if tag in _tags(r) and r.get("slug") not in seen:
                    seen.add(r.get("slug"));rows.append(r)
        query = {"tag": wanted[0] if len(wanted) == 1 else wanted, **scope}
        values = {_artifact(r)["slug"]: _artifact(r) for r in rows[:MAX_ROWS]}
        explicit = request.query.get("include_slug")
        if explicit:
            if not SLUG.fullmatch(explicit):
                raise RequestError("invalid selected artifact slug")
            if "session" in request.query or "folder" in request.query:
                raise RequestError("explicit artifact selection cannot bypass a session/folder filter")
            try:
                extra = await _native(request, "artifact", match={"slug": explicit})
            except NativeFailure as exc:
                if exc.status != 404:
                    raise
                extra = None
            if extra is not None:
                selected = _artifact(extra)
                if selected["slug"] != explicit:
                    raise ReadbackError("native artifact response differs from the selected identity")
                values[explicit] = selected
        missing = bool(explicit) and explicit not in values
        total = len(rows) + (1 if explicit and not missing and not any(r.get("slug") == explicit for r in rows) else 0)
        body = _envelope(list(values.values()), "native-artifacts", query,
                         total=total, truncated=len(rows)>MAX_ROWS)
        if missing:
            body["selected_missing"] = explicit
        return _json(body)
    except (ReadbackError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


async def tasks(request, ctx=None):
    await _admit(request)
    try:
        _query(request, {"lane"})
        lane = request.query.get("lane")
        if not lane:
            return _json({"status": "unconfigured", "items": None,
                          "reason": "choose an exact native session/task lane", "agent_access_proven": False})
        rows = _rows(await _native(request, "tasks", query={"lane": lane, "limit": "200"}), "tasks")
        result = []
        for row in rows:
            if row.get("lane") != lane:
                raise ReadbackError("native task response escaped the selected lane")
            result.append({k: row.get(k) for k in ("task_id", "id", "kind", "state", "lane", "session_key",
                                                  "created_at", "updated_at", "wait_reason", "terminal")})
        return _json(_envelope(result[:MAX_ROWS], "native-tasks", {"lane": lane},
                               total=None, truncated=len(result)>=MAX_ROWS, count_exact=len(result)<MAX_ROWS))
    except (ReadbackError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


async def sources(request, ctx=None):
    await _admit(request)
    try:
        _query(request, set())
        payload = await _native(request, "sources")
        rows = payload if isinstance(payload, list) else _rows(payload, "sources")
        if any(not isinstance(r, dict) for r in rows):
            raise ReadbackError("invalid native source list")
        # Metadata for the dashboard OWNER; never exported to specialist sessions.
        result = [{"id": _str(r.get("id"), 256), "name": _str(r.get("name") or r.get("title"), 200),
                   "source_type": _str(r.get("source_type"), 64), "status": _str(r.get("status"), 64),
                   "sync_status": _str(r.get("sync_status"), 64)}
                  for r in rows[:MAX_ROWS]]
        return _json(_envelope(result, "native-knowledge", "owner source selector",
                               total=len(rows), truncated=len(rows)>MAX_ROWS))
    except (ReadbackError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


async def knowledge(request, ctx=None):
    await _admit(request)
    try:
        _query(request, {"source_id", "page"})
        source = request.query.get("source_id")
        if not source or source == "__none__":
            return _json({"status": "unconfigured", "items": None,
                          "reason": "select an exact approved source", "agent_access_proven": False})
        page = request.query.get("page", "1")
        # ASCII digits only: '\u00b2'.isdigit() is True and int() would raise.
        if not PAGE.fullmatch(page) or not 1 <= int(page) <= 10000:
            raise RequestError("invalid page")
        query = {"source_id": source, "page": page, "limit": "50"}
        payload = await _native(request, "knowledge", query=query)
        rows = _rows(payload, "items")
        if any(r.get("source_id") != source for r in rows):
            raise ReadbackError("native Knowledge response escaped the selected source")
        result = [{k: r.get(k) for k in ("id", "title", "source_id", "status", "item_type", "updated_at")}
                  | {"summary": _str(r.get("summary"), 2000)} for r in rows]
        total = payload.get("total")
        # _envelope rejects a non-integer total; do not compare one first.
        truncated = type(total) is int and total > len(rows)
        return _json(_envelope(result, "native-knowledge", query, total=total, truncated=truncated))
    except (ReadbackError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


async def create_scenario(request, ctx=None):
    await _admit(request, mutation=True)
    try:
        if request.content_type != "application/json":
            raise ScenarioError("use application/json")
        data = bytearray()
        async for chunk in request.content.iter_chunked(4096):
            data.extend(chunk)
            if len(data) > MAX_BODY:
                raise ScenarioError("scenario request too large")
        record = calculate(json.loads(data))
        scenario_id = "venture-finance-" + hashlib.sha256(json.dumps(record["inputs"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:32]
        body = {"slug": scenario_id, "name": record["inputs"]["name"], "kind": "json", "source": "manual",
                "tags": ["venture", "venture:finance", "venture:scenario"],
                "description": "Owner-entered forecast assumptions; not actuals or a financial commitment.",
                "content": json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)}
        # Exact input-bound identity makes a same-input retry idempotent, including
        # two concurrent owner requests. A native conflict never causes overwrite.
        existing = False
        try:
            readback = await _native(request, "artifact", match={"slug": scenario_id})
            existing = True
        except NativeFailure as exc:
            if exc.status != 404:
                raise
            try:
                await _native(request, "save_artifact", body=body)
            except NativeFailure as write_exc:
                if write_exc.status != 409:
                    raise
                existing = True
            readback = await _native(request, "artifact", match={"slug": scenario_id})
        if not isinstance(readback, dict) or readback.get("slug") != scenario_id:
            raise ReadbackError("native scenario readback identity differs")
        if "venture:finance" not in _tags(readback):
            raise ReadbackError("scenario identity is already used by unrelated material")
        try:
            stored = parse_saved(readback.get("content"))
        except (ScenarioError, ValueError, TypeError, RecursionError) as exc:
            raise ReadbackError("stored scenario cannot be read back: " + str(exc)) from exc
        if stored != record:
            raise ReadbackError("native scenario readback differs; do not retry blindly")
        return _json({"status": "saved-and-read-back", "artifact": _artifact(readback),
                      "scenario": record, "reused_existing": existing,
                      "financial_commitment_authorized": False}, status=200 if existing else 201)
    except ReadbackError as exc:
        return _failure(exc)
    except RecursionError:
        return _json({"status": "rejected", "error": "scenario JSON is nested too deeply"}, status=400)
    except ScenarioError as exc:
        return _json({"status": "rejected", "error": str(exc)}, status=400)
    except json.JSONDecodeError:
        return _json({"status": "rejected", "error": "scenario body is not valid JSON"}, status=400)
    except (ValueError, TypeError):
        return _json({"status": "rejected", "error": "scenario input could not be validated"}, status=400)


async def scenario(request, ctx=None):
    await _admit(request)
    try:
        slug = request.match_info.get("slug", "")
        if not SLUG.fullmatch(slug):
            raise RequestError("invalid artifact identity")
        record = await _native(request, "artifact", match={"slug": slug})
        if not isinstance(record, dict) or record.get("slug") != slug:
            raise ReadbackError("native scenario response differs from the selected identity")
        if "venture:finance" not in _tags(record):
            raise ReadbackError("not a Finance-tagged artifact")
        try:
            saved = parse_saved(record.get("content"))
        except (ScenarioError, ValueError, TypeError, RecursionError) as exc:
            raise ReadbackError("stored scenario is not a valid Venture scenario: " + str(exc)) from exc
        return _json({"status": "live", "artifact": _artifact(record), "scenario": saved})
    except (ReadbackError, RequestError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


async def create_subscriptions(request, ctx=None):
    await _admit(request)
    try:
        if request.content_type != "application/json":
            raise ScenarioError("use application/json")
        data = bytearray()
        async for chunk in request.content.iter_chunked(4096):
            data.extend(chunk)
            if len(data) > MAX_BODY:
                raise ScenarioError("subscription request too large")
        record = calculate_subscriptions(json.loads(data))
        sub_id = "venture-finance-subs-" + hashlib.sha256(json.dumps(record["inputs"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:27]
        body = {"slug": sub_id, "name": record["inputs"]["name"], "kind": "json", "source": "manual",
                "tags": ["venture", "venture:finance", "venture:subscriptions"],
                "description": "Owner-entered recurring costs and discounts; not bank actuals or a financial commitment.",
                "content": json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)}
        existing = False
        try:
            readback = await _native(request, "artifact", match={"slug": sub_id})
            existing = True
        except NativeFailure as exc:
            if exc.status != 404:
                raise
            try:
                await _native(request, "save_artifact", body=body)
            except NativeFailure as write_exc:
                if write_exc.status != 409:
                    raise
                existing = True
            readback = await _native(request, "artifact", match={"slug": sub_id})
        if not isinstance(readback, dict) or readback.get("slug") != sub_id:
            raise ReadbackError("native subscription readback identity differs")
        if "venture:finance" not in _tags(readback):
            raise ReadbackError("subscription identity is already used by unrelated material")
        try:
            stored = parse_saved_subscriptions(readback.get("content"))
        except (ScenarioError, ValueError, TypeError, RecursionError) as exc:
            raise ReadbackError("stored subscription ledger cannot be read back: " + str(exc)) from exc
        if stored != record:
            raise ReadbackError("native subscription readback differs; do not retry blindly")
        return _json({"status": "saved-and-read-back", "artifact": _artifact(readback),
                      "ledger": record, "reused_existing": existing,
                      "financial_commitment_authorized": False}, status=200 if existing else 201)
    except ReadbackError as exc:
        return _failure(exc)
    except RecursionError:
        return _json({"status": "rejected", "error": "subscription JSON is nested too deeply"}, status=400)
    except ScenarioError as exc:
        return _json({"status": "rejected", "error": str(exc)}, status=400)
    except json.JSONDecodeError:
        return _json({"status": "rejected", "error": "subscription body is not valid JSON"}, status=400)
    except (ValueError, TypeError):
        return _json({"status": "rejected", "error": "subscription input could not be validated"}, status=400)


async def subscriptions_ledger(request, ctx=None):
    await _admit(request)
    try:
        slug = request.match_info.get("slug", "")
        if not SLUG.fullmatch(slug):
            raise RequestError("invalid artifact identity")
        record = await _native(request, "artifact", match={"slug": slug})
        if not isinstance(record, dict) or record.get("slug") != slug:
            raise ReadbackError("native subscription response differs from the selected identity")
        if "venture:finance" not in _tags(record):
            raise ReadbackError("not a Finance-tagged artifact")
        try:
            saved = parse_saved_subscriptions(record.get("content"))
        except (ScenarioError, ValueError, TypeError, RecursionError) as exc:
            raise ReadbackError("stored subscription ledger is not valid: " + str(exc)) from exc
        return _json({"status": "live", "artifact": _artifact(record), "ledger": saved})
    except (ReadbackError, RequestError, ValueError, TypeError, RecursionError) as exc:
        return _failure(exc)


def register_routes(ctx=None):
    from kiro_crew.apps.route_registry import AppRoute
    return [AppRoute("GET", "/records/artifacts", artifacts), AppRoute("GET", "/records/tasks", tasks),
            AppRoute("GET", "/records/sources", sources), AppRoute("GET", "/records/knowledge", knowledge),
            AppRoute("POST", "/records/finance/scenarios", create_scenario),
            AppRoute("GET", "/records/finance/scenarios/{slug}", scenario),
            AppRoute("POST", "/records/finance/subscriptions", create_subscriptions),
            AppRoute("GET", "/records/finance/subscriptions/{slug}", subscriptions_ledger)]
