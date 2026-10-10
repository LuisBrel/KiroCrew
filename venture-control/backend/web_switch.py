"""Owner-only web switch for Venture's three research roles: web on or off, per role or all off.

WHAT IT CAN CHANGE. Only the ``tools`` list of three of Venture's OWN installed agent templates
(``ROLES``, fixed paths inside the installed app folder), and only by adding or removing
``web_fetch`` and ``web_search``: "on" is exactly the shipped list read from the app's pinned
roster (``company/suite-display-index.v2.json``, ``declaredToolAccess``), "off" is that list minus
the two web tools. A template whose other tools drifted from the pin, a pin that lists anything
else, a link or junction anywhere under the installed folder on the way to a file, a role name
that is not one of the three exactly, and any path outside the two agents folders are refused.
Its own state (desired setting, toggle history, backups, soft prompts) lives in the app's data
folder. It never writes KiroCrew's config, its agents folder or another app.

A (enforced). After writing the template, ask Core to re-materialize this app's agents with
``kiro_crew.apps.bridges.refresh_app_agents(app_name, io_failures=...)`` (``bridges.py:3345``;
Core's Mochi does the same, ``mochi/agent_policy.py:281``). ``tools`` is framework-owned
(``bridges.py:719-737``), so the rebuilt agent holds exactly the template's list. Detected by
CAPABILITY (importable, callable, binds these arguments), never by a version number.

E (soft fallback). When that function is missing, cannot take the arguments, raises, or its
answer does not show every switched role rebuilt, the templates are put back byte for byte and
the switch is "not available on this KiroCrew". A role switched off then gets a copy of its
own prompt that says web is off, pinned through the app's ``data/agent_mcp_policy.json``
(read ``bridges.py:211-222``, applied ``:256-314``). The web tools stay mounted, so this is
labelled "soft: not enforced", and it takes effect when KiroCrew next rebuilds the app's agents.

A running session keeps its tools until a new session starts, under either mechanism.
"""
from __future__ import annotations

import asyncio
import copy
import hashlib
import importlib
import inspect
import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

from aiohttp import web

logger = logging.getLogger(__name__)

APP = "venture-control"
SCHEMA = "venture.web-switch.v1"
WEB_TOOLS = ("web_fetch", "web_search")
ALL = "all"
# role -> template path inside the installed app folder. Fixed; a request never supplies a path.
ROLES = {
    "research-opportunity-lead": "modules/research/agents/research-opportunity-lead.json",
    "ux-researcher": "agents/ux-researcher.json",
    "apple-market-researcher": "agents/apple-market-researcher.json",
}
AGENT_DIRS = ("agents", "modules/research/agents")
INDEX = "company/suite-display-index.v2.json"
POLICY_FILE = "agent_mcp_policy.json"  # Core: bridges.AGENT_MCP_POLICY_FILE, read from data/
STATE_DIR = "web-switch"
HISTORY_MAX = 500
HISTORY_SHOWN = 200
MAX_JSON = 1024 * 1024
MAX_BODY = 4096
TEMPLATES, SOFT, SHIPPED = "templates", "soft", "shipped"
SOFT_LABEL = "soft: not enforced"
SESSION_NOTE = "A running session keeps its tools until a new session starts."
WEB_OFF_TEXT = ("\n\nWeb is switched off for this role by the Venture owner. Do not call web_fetch or "
                "web_search. If a task needs the web, say so and stop.\n")
NO_STORE = {"Cache-Control": "no-store"}
AVAILABILITY = {
    "": "Enforced: Venture removes the web tools from this role's installed template and KiroCrew rebuilds the agent.",
    "missing": "Enforced switch not available on this KiroCrew (it has no agent refresh). Falls back to " + SOFT_LABEL + ".",
    "not_callable": "Enforced switch not available on this KiroCrew (its agent refresh is not callable). Falls back to " + SOFT_LABEL + ".",
    "wrong_signature": "Enforced switch not available on this KiroCrew (its agent refresh takes other arguments). Falls back to " + SOFT_LABEL + ".",
    "refresh_failed": "Enforced switch not available on this KiroCrew (its agent refresh failed). Falls back to " + SOFT_LABEL + ".",
    "refresh_incomplete": "Enforced switch not available on this KiroCrew (its agent refresh did not rebuild every role). Falls back to " + SOFT_LABEL + ".",
}


class SwitchError(Exception):
    """A refusal. Its text is written by this module for the owner and never carries a host path."""


def _bridges():
    return importlib.import_module("kiro_crew.apps.bridges")


#: How Core's module is found. Tests replace it; production imports Core's own bridges module.
default_resolver: Callable[[], Any] = _bridges


# ── where Venture is installed ────────────────────────────────────────────────

def installed_root(ctx: Any = None, *, environ: Any = None, home: Path | None = None) -> Path:
    """Venture's installed folder: Core's app context first, then KIROCREW_HOME, then ~/.kiro/crew."""
    data_dir = getattr(ctx, "data_dir", None) if ctx is not None else None
    if data_dir:
        data = Path(data_dir)
        if data.name != "data":
            raise SwitchError("Core's app context does not name Venture's data folder")
        return data.parent
    environ = os.environ if environ is None else environ
    base = environ.get("KIROCREW_HOME")
    crew = Path(base) if base else (home if home is not None else Path.home()) / ".kiro" / "crew"
    return crew / "apps" / APP


def _is_link(path: Path) -> bool:
    try:
        return path.is_symlink() or path.is_junction()
    except OSError:
        return True


def _plain(path: Path) -> bool:
    """True when this path's LAST component redirects nowhere: not a link, junction or other reparse point.

    Judged against its own resolved parent, so a redirected ancestor above the installed folder
    (a relocated home, say) does not refuse everything; each component below the installed
    folder is checked in turn by its caller.
    """
    if _is_link(path):
        return False
    try:
        real = os.path.realpath(path)
        parent = os.path.realpath(path.parent)
    except (OSError, ValueError):
        return False
    return os.path.normcase(real) == os.path.normcase(os.path.join(parent, path.name))


def _venture(root: Path) -> Path:
    """The installed folder, checked: named exactly venture-control, not redirected, Venture's manifest."""
    if root.name != APP or not root.is_dir() or not _plain(root):
        raise SwitchError("not Venture's installed folder")
    manifest = _read_json(root / "app.json", root)
    if manifest.get("name") != APP:
        raise SwitchError("not Venture's installed folder")
    return root


def _inside(root: Path, rel: str) -> Path:
    """``root/rel`` when rel is relative, has no '..', and no component on the way is a link."""
    if not isinstance(rel, str) or not rel or "\\" in rel or Path(rel).is_absolute() or os.path.isabs(rel):
        raise SwitchError("path escapes Venture's installed folder")
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts) or ":" in rel:
        raise SwitchError("path escapes Venture's installed folder")
    path = root
    for part in parts:
        path = path / part
        if path.exists() or path.is_symlink():
            if not _plain(path):
                raise SwitchError("a link or junction sits on the path; refused")
    if not os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(root)) + os.sep):
        raise SwitchError("path escapes Venture's installed folder")
    return path


def _template(root: Path, role: Any) -> Path:
    if not isinstance(role, str) or role not in ROLES:
        raise SwitchError("unknown role; only the three research roles can be switched")
    rel = ROLES[role]
    folder = rel.rsplit("/", 1)[0] if isinstance(rel, str) and "/" in rel else ""
    if folder not in AGENT_DIRS:
        raise SwitchError("template is outside Venture's agents folders")
    path = _inside(root, rel)
    if not path.is_file():
        raise SwitchError("installed template missing for " + role)
    return path


def _data(root: Path, *parts: str, create: bool) -> Path:
    path = root
    for part in ("data", *parts):
        path = path / part
        if path.exists() or path.is_symlink():
            if not _plain(path) or not path.is_dir():
                raise SwitchError("Venture's data folder is a link or not a folder; refused")
        elif create:
            path.mkdir()
            if not _plain(path):
                raise SwitchError("Venture's data folder is a link; refused")
    return path


# ── reading and writing ───────────────────────────────────────────────────────

def _read_json(path: Path, root: Path, *, default: Any = None) -> Any:
    if not path.exists() and not path.is_symlink():
        if default is not None:
            return copy.deepcopy(default)
        raise SwitchError("required file missing: " + path.name)
    if not _plain(path) or not path.is_file():
        raise SwitchError("refusing a linked or non-regular file: " + path.name)
    raw = path.read_bytes()
    if len(raw) > MAX_JSON:
        raise SwitchError("file exceeds its read budget: " + path.name)
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise SwitchError("unreadable JSON: " + path.name) from None
    if not isinstance(value, dict):
        raise SwitchError("not a JSON object: " + path.name)
    return value


def _atomic_write(path: Path, data: bytes) -> None:
    """Temp file in the same folder, flushed, then os.replace over the target."""
    if path.is_symlink() or (path.exists() and not _plain(path)):
        raise SwitchError("refusing to write through a link: " + path.name)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _dump(value: Any) -> bytes:
    # The shipped templates are this exact format, so "on" restores their bytes.
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _now(now: str | None) -> str:
    return now or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ── the pinned list and the plan ──────────────────────────────────────────────

def _pinned(root: Path, role: str) -> tuple[list[str], str]:
    index = _read_json(_inside(root, INDEX), root)
    rows = [r for r in index.get("agents") or [] if isinstance(r, dict) and r.get("agentId") == role]
    if len(rows) != 1:
        raise SwitchError("the pinned roster has no single row for " + role)
    row = rows[0]
    tools = row.get("declaredToolAccess")
    if row.get("app") != APP or row.get("agentPath") != ROLES[role]:
        raise SwitchError("the pinned row is not Venture's own " + role)
    if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools) or len(set(tools)) != len(tools):
        raise SwitchError("the pinned tool list is malformed for " + role)
    if not set(WEB_TOOLS) <= set(tools):
        raise SwitchError("the pinned list does not ship web tools for " + role)
    return list(tools), str(row.get("sourceSha256") or "")


def _without_web(tools: list[str]) -> list[str]:
    return [t for t in tools if t not in WEB_TOOLS]


def _has_web(tools: Any) -> bool:
    return isinstance(tools, list) and set(WEB_TOOLS) <= set(tools)


class _Role:
    """One role's template, read and checked, with the tools it would carry."""

    def __init__(self, root: Path, role: str):
        self.role = role
        self.path = _template(root, role)
        self.raw = self.path.read_bytes()
        self.spec = _read_json(self.path, root)
        if self.spec.get("name") != role:
            raise SwitchError("the installed template's identity is not exactly " + role)
        tools = self.spec.get("tools")
        if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools):
            raise SwitchError("the installed template's tools are malformed for " + role)
        self.shipped, self.pin = _pinned(root, role)
        if _without_web(tools) != _without_web(self.shipped) or not set(tools) <= set(self.shipped):
            raise SwitchError("the installed template differs from its pin beyond the web tools: " + role)
        self.tools = list(tools)

    def planned(self, web_on: bool) -> bytes:
        new = list(self.shipped) if web_on else _without_web(self.shipped)
        if not set(new) ^ set(self.tools) <= set(WEB_TOOLS):
            raise SwitchError("refused: the change would touch a tool other than web_fetch/web_search")
        if new == self.tools:
            return self.raw
        spec = dict(self.spec)
        spec["tools"] = new
        return _dump(spec)


# ── Core's refresh, by capability ─────────────────────────────────────────────

def core_refresh(resolver: Callable[[], Any] | None = None) -> tuple[Callable | None, str]:
    """(refresh_app_agents, "") when present, callable and accepting (app, io_failures=[]); else (None, why)."""
    try:
        module = (resolver or default_resolver)()
    except Exception:  # noqa: BLE001 - any import failure means "not on this KiroCrew"
        return None, "missing"
    fn = getattr(module, "refresh_app_agents", None) if module is not None else None
    if fn is None:
        return None, "missing"
    if not callable(fn):
        return None, "not_callable"
    try:
        inspect.signature(fn).bind(APP, io_failures=[])
    except (TypeError, ValueError):
        return None, "wrong_signature"
    return fn, ""


def _landed(result: Any, failures: list, roles: list[str]) -> bool:
    if not isinstance(result, list):
        return False
    names = {r for r in result if isinstance(r, str)}
    if any(f"{APP}/{role}" not in names for role in roles):
        return False
    return not any(isinstance(f, str) and role in f for f in failures for role in roles)


# ── state, history, policy ────────────────────────────────────────────────────

def _state(root: Path) -> dict[str, Any]:
    folder = _data(root, STATE_DIR, create=False)
    value = _read_json(folder / "state.json", root, default={"schema": SCHEMA, "roles": {}})
    roles = value.get("roles") if isinstance(value.get("roles"), dict) else {}
    clean = {}
    for role in ROLES:
        entry = roles.get(role) if isinstance(roles.get(role), dict) else {}
        web_on = entry.get("web") if isinstance(entry.get("web"), bool) else True
        mechanism = entry.get("mechanism") if entry.get("mechanism") in (TEMPLATES, SOFT, SHIPPED) else SHIPPED
        clean[role] = {"web": web_on, "mechanism": mechanism}
    return {"schema": SCHEMA, "roles": clean}


def _history(root: Path) -> list[dict[str, str]]:
    folder = _data(root, STATE_DIR, create=False)
    value = _read_json(folder / "history.json", root, default={"schema": SCHEMA, "entries": []})
    entries = value.get("entries") if isinstance(value.get("entries"), list) else []
    keys = ("at", "role", "web", "mechanism", "trigger")
    return [{k: str(e[k]) for k in keys} for e in entries
            if isinstance(e, dict) and all(isinstance(e.get(k), str) for k in keys) and e["role"] in ROLES]


def _policy(root: Path) -> tuple[Path, dict[str, Any], bytes | None]:
    path = _data(root, create=False) / POLICY_FILE
    raw = path.read_bytes() if path.is_file() and _plain(path) else None
    value = _read_json(path, root, default={})
    return path, value, raw


def _prompt_entry(policy: dict[str, Any], role: str) -> str | None:
    agents = policy.get("agents") if isinstance(policy.get("agents"), dict) else {}
    entry = agents.get(role) if isinstance(agents.get(role), dict) else {}
    prompt = entry.get("prompt")
    return prompt if isinstance(prompt, str) else None


def _soft_path(root: Path, role: str) -> Path:
    return _data(root, STATE_DIR, "prompts", create=True) / f"{role}-web-off.md"


def _is_ours(root: Path, prompt: str | None, role: str) -> bool:
    if not prompt or not prompt.startswith("file://"):
        return False
    expected = root / "data" / STATE_DIR / "prompts" / f"{role}-web-off.md"
    try:
        return os.path.normcase(os.path.realpath(prompt[len("file://"):])) == os.path.normcase(os.path.realpath(expected))
    except (OSError, ValueError):
        return False


def _with_soft(root: Path, policy: dict[str, Any], role: str, spec: dict[str, Any] | None) -> dict[str, Any]:
    """policy with this role's soft prompt set (spec given) or removed (None). Other keys untouched."""
    out = copy.deepcopy(policy)
    agents = out.get("agents") if isinstance(out.get("agents"), dict) else {}
    entry = dict(agents.get(role)) if isinstance(agents.get(role), dict) else {}
    if spec is None:
        if _is_ours(root, entry.get("prompt"), role):
            entry.pop("prompt", None)
    else:
        prompt = spec.get("prompt")
        if not isinstance(prompt, str) or not prompt or prompt.startswith("file://"):
            raise SwitchError("the soft fallback needs the role's own inline prompt: " + role)
        path = _soft_path(root, role)
        _atomic_write(path, (prompt.rstrip("\n") + WEB_OFF_TEXT).encode("utf-8"))
        entry["prompt"] = "file://" + str(path.resolve())
    if entry:
        agents[role] = entry
    else:
        agents.pop(role, None)
    if agents:
        out["agents"] = agents
    else:
        out.pop("agents", None)
    return out


# ── the view ──────────────────────────────────────────────────────────────────

def _view(root: Path, reason: str) -> dict[str, Any]:
    state = _state(root)["roles"]
    _path, policy, _raw = _policy(root)
    rows = []
    for role, rel in ROLES.items():
        tools = _read_json(_template(root, role), root).get("tools")
        template_web = _has_web(tools)
        soft = _is_ours(root, _prompt_entry(policy, role), role)
        web_on, mechanism = state[role]["web"], state[role]["mechanism"]
        rows.append({"role": role, "web": web_on, "mechanism": mechanism,
                     "enforced": (not web_on) and (not template_web) and mechanism == TEMPLATES,
                     "template_web": template_web, "soft_prompt": soft})
    return {"schema": SCHEMA, "app": APP, "available": reason == "", "reason": reason,
            "availability": AVAILABILITY.get(reason, AVAILABILITY["missing"]),
            "soft_label": SOFT_LABEL, "session_note": SESSION_NOTE, "web_tools": list(WEB_TOOLS),
            "roles": rows, "history": _history(root)[-HISTORY_SHOWN:]}


def status(root: Path, *, resolver: Callable[[], Any] | None = None) -> dict[str, Any]:
    """The switch's state. Reads only: it never writes and never calls Core's refresh."""
    root = _venture(root)
    for role in ROLES:
        _Role(root, role)
    _fn, reason = core_refresh(resolver)
    return _view(root, reason)


# ── applying ──────────────────────────────────────────────────────────────────

def _restore(written: list[tuple[Path, bytes]]) -> None:
    for path, raw in reversed(written):
        try:
            _atomic_write(path, raw)
        except (OSError, SwitchError):
            logger.error("Venture web switch: could not restore %s", path.name)


def _apply(root: Path, wanted: dict[str, bool], *, trigger: str, resolver, now: str | None) -> dict[str, Any]:
    root = _venture(root)
    roles = {role: _Role(root, role) for role in wanted}  # every check before any write
    state = _state(root)
    policy_path, policy, policy_raw = _policy(root)
    planned = {r: roles[r].planned(w) for r, w in wanted.items()}
    template_changes = {r: raw for r, raw in planned.items() if raw != roles[r].raw}
    fn, reason = core_refresh(resolver)
    stamp = _now(now)
    data = _data(root, STATE_DIR, "backup", create=True)
    mechanism = SOFT
    if fn is not None:
        written: list[tuple[Path, bytes]] = []
        try:
            for role, raw in template_changes.items():
                _atomic_write(data / f"{role}.json", roles[role].raw)
                _atomic_write(roles[role].path, raw)
                written.append((roles[role].path, roles[role].raw))
            cleared = policy
            for role in wanted:
                cleared = _with_soft(root, cleared, role, None)
            if cleared != policy:
                _atomic_write(policy_path, _dump(cleared))
        except (OSError, SwitchError) as exc:
            _restore(written)
            if policy_raw is not None:
                _atomic_write(policy_path, policy_raw)
            raise SwitchError("the switch could not write; nothing was changed") from exc
        failures: list = []
        try:
            result = fn(APP, io_failures=failures)
            landed = _landed(result, failures, list(wanted))
            reason = "" if landed else "refresh_incomplete"
        except Exception:  # noqa: BLE001 - Core's own failure; its text may carry host paths
            logger.exception("Venture web switch: refresh_app_agents raised")
            landed, reason = False, "refresh_failed"
        if landed:
            mechanism, policy = TEMPLATES, cleared
        else:
            _restore(written)
            if cleared != policy:
                _atomic_write(policy_path, policy_raw if policy_raw is not None else _dump(policy))
            for role in roles:
                roles[role] = _Role(root, role)
    if mechanism == SOFT:
        updated = policy
        for role, web_on in wanted.items():
            updated = _with_soft(root, updated, role, None if web_on else roles[role].spec)
            if web_on and not _has_web(roles[role].tools):
                # An earlier enforced "off" left this template without web: put the shipped list back.
                _atomic_write(data / f"{role}.json", roles[role].raw)
                _atomic_write(roles[role].path, roles[role].planned(True))
        if updated != policy:
            _atomic_write(policy_path, _dump(updated))
    for role, web_on in wanted.items():
        state["roles"][role] = {"web": web_on, "mechanism": mechanism}
    folder = _data(root, STATE_DIR, create=True)
    _atomic_write(folder / "state.json", _dump(state))
    entries = _history(root) + [{"at": stamp, "role": r, "web": "on" if w else "off", "mechanism": mechanism,
                                 "trigger": trigger} for r, w in wanted.items()]
    _atomic_write(folder / "history.json", _dump({"schema": SCHEMA, "entries": entries[-HISTORY_MAX:]}))
    return _view(root, reason)


def switch(root: Path, role: Any, web_on: Any, *, trigger: str = "owner",
           resolver: Callable[[], Any] | None = None, now: str | None = None) -> dict[str, Any]:
    """Turn web on or off for one research role, or ``role="all"`` with web off. One code path."""
    if not isinstance(web_on, bool):
        raise SwitchError("web must be true or false")
    if role == ALL:
        if web_on:
            raise SwitchError("only 'turn all web off' is offered; turn each role on by itself")
        wanted = {r: False for r in ROLES}
    elif isinstance(role, str) and role in ROLES:
        wanted = {role: web_on}
    else:
        raise SwitchError("unknown role; only the three research roles can be switched")
    return _apply(root, wanted, trigger=trigger, resolver=resolver, now=now)


def reapply(root: Path, *, resolver: Callable[[], Any] | None = None, now: str | None = None) -> dict[str, Any]:
    """At app start: put the desired setting back on the installed templates (an update resets them)."""
    root = _venture(root)
    state = _state(root)["roles"]
    _path, policy, _raw = _policy(root)
    fn, reason = core_refresh(resolver)
    wanted = {}
    for role in ROLES:
        if state[role]["mechanism"] == SHIPPED:
            continue  # never switched: the shipped template is already right
        desired = state[role]["web"]
        template_web = _has_web(_Role(root, role).tools)
        soft = _is_ours(root, _prompt_entry(policy, role), role)
        if fn is not None:
            stale = template_web != desired or soft  # enforced: the template carries it, no soft copy left
        else:
            stale = (not desired and not soft) or (desired and (soft or not template_web))
        if stale:
            wanted[role] = desired
    if not wanted:
        return _view(root, reason)  # already in force: nothing is written and Core is not asked
    return _apply(root, wanted, trigger="startup", resolver=resolver, now=now)


async def on_startup(ctx: Any) -> None:
    """App start hook. Never raises into the gateway; a refusal is logged."""
    try:
        root = installed_root(ctx)
        await asyncio.to_thread(reapply, root, resolver=default_resolver)
    except (SwitchError, OSError, ValueError, TypeError) as exc:
        logger.warning("Venture web switch: start re-apply skipped: %s", exc)


# ── the owner-only route ──────────────────────────────────────────────────────

async def _admit(request, *, mutation: bool) -> None:
    # Same owner-only admission as Venture's workspace routes.
    if not isinstance(request.get("user"), str) or not request.get("user", "").strip():
        raise web.HTTPUnauthorized(text="sign in through the native dashboard")
    if request.headers.get("X-Session-Key") not in (None, "", "dashboard:ui"):
        raise web.HTTPForbidden(text="the web switch is owner-only; agent sessions cannot use it")
    if request.get("app") or request.get("internal_auth") or "X-Internal-Secret" in request.headers:
        raise web.HTTPForbidden(text="dashboard owner required; this route grants no agent capability")
    from kiro_crew.dashboard.handlers._shared import require_owner_dashboard_request
    denied = await require_owner_dashboard_request(request, "venture_web_switch")
    if denied is not None:
        raise web.HTTPForbidden(text="authenticated native owner required")
    if mutation:
        from kiro_crew.dashboard.origin import check_origin
        if not check_origin(request, require=True, fallback_header="Referer"):
            raise web.HTTPForbidden(text="native origin verification failed")
    from kiro_crew.apps.manager import is_app_enabled
    if not await asyncio.to_thread(is_app_enabled, APP):
        raise web.HTTPForbidden(text="Venture is disabled")


async def _body(request) -> dict[str, Any]:
    if request.content_type != "application/json":
        raise web.HTTPUnsupportedMediaType(text="use application/json")
    raw = bytearray()
    async for chunk in request.content.iter_chunked(1024):
        raw.extend(chunk)
        if len(raw) > MAX_BODY:
            raise web.HTTPRequestEntityTooLarge(max_size=MAX_BODY, actual_size=len(raw))
    try:
        value = json.loads(raw or b"{}")
    except ValueError:
        raise web.HTTPBadRequest(text="send JSON: {\"role\": ..., \"web\": true|false}") from None
    if not isinstance(value, dict) or set(value) != {"role", "web"}:
        raise web.HTTPBadRequest(text="send exactly {\"role\": ..., \"web\": true|false}")
    if not isinstance(value["web"], bool) or not isinstance(value["role"], str):
        raise web.HTTPBadRequest(text="role is a name and web is true or false")
    if value["role"] != ALL and value["role"] not in ROLES:
        raise web.HTTPBadRequest(text="unknown role; only the three research roles can be switched")
    if value["role"] == ALL and value["web"]:
        raise web.HTTPBadRequest(text="only 'turn all web off' is offered")
    return value


def _refused(exc: Exception) -> web.Response:
    message = str(exc) if isinstance(exc, SwitchError) else "the web switch could not be read; nothing was changed"
    return web.json_response({"status": "refused", "error": message}, status=409, headers=NO_STORE)


async def web_switch_get(request, ctx=None):
    await _admit(request, mutation=False)
    try:
        result = await asyncio.to_thread(status, installed_root(ctx), resolver=default_resolver)
    except (SwitchError, OSError, ValueError, TypeError) as exc:
        return _refused(exc)
    return web.json_response(result, headers=NO_STORE)


async def web_switch_post(request, ctx=None):
    await _admit(request, mutation=True)
    body = await _body(request)
    try:
        result = await asyncio.to_thread(switch, installed_root(ctx), body["role"], body["web"],
                                         trigger="owner", resolver=default_resolver)
    except (SwitchError, OSError, ValueError, TypeError) as exc:
        return _refused(exc)
    return web.json_response(result, headers=NO_STORE)


def register_routes(ctx=None):
    from kiro_crew.apps.route_registry import AppRoute
    return [AppRoute("GET", "/web-switch", web_switch_get), AppRoute("POST", "/web-switch", web_switch_post)]
