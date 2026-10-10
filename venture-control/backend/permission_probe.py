"""Does KiroCrew ask before each web call? A per-kind yes / no / unknown for the Venture page.

PURE EVALUATION. This module never calls KiroCrew's permission gate, never loads config,
never imports a module, never writes, and never touches a session. It reads two values the
gate itself reads, as plain attributes, and derives the answer from them:

1. ``kiro_crew.hooks._READ_ONLY_TOOL_KINDS`` -- the ACP tool kinds the gate auto-approves
   for a non-shell call (``hooks.py:1639``, consulted at ``hooks.py:1556``). Taken from the
   already-loaded module in ``sys.modules``; if Core is not loaded the answer is unknown.
2. The live gate's operator rules, ``state.context_builder.hooks._config``
   (``auto_approve_tools`` looped at ``hooks.py:1485``, ``auto_approve_subagent_tools``).
   The live object is read, so a hooks reload is seen on the next read.

Why the gate is not called: ``HookManager.on_tool_call`` is not pure in Core 0.8.0.6. Its
governance tier writes a ``governance_degraded`` SEL record on an evaluation error
(``hooks.py:1956``) even inside ``uncounted_gate``, and ``KiroCrewConfig.load`` can persist a
config migration (``config/loader.py:906``).

Both values are private Core names; there is no documented app surface for this answer.
Anything missing, of the wrong type or ambiguous answers "unknown". There is no version check,
so a Core that changes either value changes the answer with no Venture change.

KIND RULE (VW ruling, R20 W3). The gate decides a non-shell call on the ACP ``kind`` kiro-cli
stamps on it, and with NO kind it falls back to a title heuristic (``hooks.py``
``_is_read_only_tool``). So a tool's answer is yes or no only when it holds for EVERY kind that
tool could carry. Core documents one: ``"fetch" (web_fetch)`` (``platform/governance.py:482-483``).
It documents none for web_search, so web_search may carry any kind or none and answers
"unknown" here; the Venture page may still show what OBSERVED calls did, labelled as observed.
"""
from __future__ import annotations

import asyncio
import sys
import time
from collections.abc import Mapping
from typing import Any

from aiohttp import web

APP = "venture-control"
SCHEMA = "venture.web-permission-probe.v1"
SOURCE = ("KiroCrew's read-only tool kinds and its live auto-approve rules, read as values; "
          "the permission gate itself is never called")
# The two web call kinds Luis asked about, with the built-in tool each one names.
KINDS = (("fetch", "web_fetch"), ("search", "web_search"))
# Every ACP kind kiro-cli may stamp on each tool, as Core documents it. None = undocumented, so
# any kind or none is possible. An empty string would mean "may carry no kind" (title heuristic).
STAMPED_KINDS: dict[str, tuple[str, ...] | None] = {"web_fetch": ("fetch",), "web_search": None}
NO_STORE = {"Cache-Control": "no-store"}


def _kinds(core: Any) -> tuple[frozenset[str] | None, str]:
    """Core's read-only kind allow-list, or (None, reason). A bare string is refused."""
    if core is None or not hasattr(core, "_READ_ONLY_TOOL_KINDS"):
        return None, "kinds_unavailable"
    value = getattr(core, "_READ_ONLY_TOOL_KINDS")
    if not isinstance(value, (frozenset, set, tuple, list)) or not all(isinstance(k, str) for k in value):
        return None, "kinds_malformed"
    # Kept exactly as Core holds it: the gate compares its own lowercased kind against
    # this set as-is (hooks.py:1556), so normalising here could claim a match it never makes.
    return frozenset(value), ""


def _rules(app: Any) -> tuple[bool | None, str]:
    """(True when no operator rule can auto-approve a call, reason). None means unprovable."""
    state = app.get("state") if isinstance(app, Mapping) else None
    builder = getattr(state, "context_builder", None) if state is not None else None
    manager = getattr(builder, "hooks", None) if builder is not None else None
    config = getattr(manager, "_config", None) if manager is not None else None
    if config is None:
        return None, "rules_unavailable"
    globs = getattr(config, "auto_approve_tools", None)
    subagents = getattr(config, "auto_approve_subagent_tools", None)
    if not isinstance(globs, (list, tuple)) or not all(isinstance(g, str) for g in globs):
        return None, "rules_malformed"
    if not isinstance(subagents, bool):
        return None, "rules_malformed"
    if globs:
        # The gate matches these against a model-authored title; which title a web call
        # carries is not knowable here, so any rule at all makes "asks" unprovable.
        return None, "rules_present"
    if subagents:
        return None, "subagent_auto_approve_on"
    return True, ""


def _kind_answer(kind: str, kinds: frozenset[str], clear: bool | None,
                 rules_reason: str) -> tuple[str, str]:
    if not kind:
        # No kind: the gate decides on the model-authored title, which is not knowable here.
        return "unknown", "kind_unproven"
    if kind in kinds:
        return "no", "kind_auto_approved"
    # A non-empty kind outside the list falls through to interactive approval
    # (hooks.py:1586-1587) unless an operator grant tier approved it first.
    if clear is True:
        return "yes", "kind_asks"
    return "unknown", rules_reason


def _answer(tool: str, kinds: frozenset[str] | None, kinds_reason: str,
            clear: bool | None, rules_reason: str) -> tuple[str, str]:
    if kinds is None:
        return "unknown", kinds_reason
    stamped = STAMPED_KINDS.get(tool)
    if not stamped:
        return "unknown", "kind_unproven"
    found = {_kind_answer(kind, kinds, clear, rules_reason) for kind in stamped}
    if len(found) != 1:
        # The answer depends on which kind kiro-cli stamps, so no single answer holds.
        return "unknown", "kind_unproven"
    return found.pop()


def probe(app: Any) -> dict[str, Any]:
    """The per-kind answer. Reads values only; see the module docstring for what it never does."""
    kinds, kinds_reason = _kinds(sys.modules.get("kiro_crew.hooks"))
    clear, rules_reason = _rules(app)
    rows = []
    for kind, tool in KINDS:
        asks, reason = _answer(tool, kinds, kinds_reason, clear, rules_reason)
        rows.append({"kind": kind, "tool": tool, "asks": asks, "reason": reason})
    return {"schema": SCHEMA, "app": APP, "source": SOURCE,
            "observed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kinds": rows}


async def _admit(request) -> None:
    # Same owner-only admission as Venture's records and workspace routes.
    if not isinstance(request.get("user"), str) or not request.get("user", "").strip():
        raise web.HTTPUnauthorized(text="sign in through the native dashboard")
    if request.headers.get("X-Session-Key") not in (None, "", "dashboard:ui"):
        raise web.HTTPForbidden(text="open this owner-only view in the dashboard, not an agent session")
    if request.get("app") or request.get("internal_auth") or "X-Internal-Secret" in request.headers:
        raise web.HTTPForbidden(text="dashboard owner required; this route grants no agent capability")
    from kiro_crew.dashboard.handlers._shared import require_owner_dashboard_request
    denied = await require_owner_dashboard_request(request, "venture_permission_probe")
    if denied is not None:
        raise web.HTTPForbidden(text="authenticated native owner required")
    from kiro_crew.apps.manager import is_app_enabled
    if not await asyncio.to_thread(is_app_enabled, APP):
        raise web.HTTPForbidden(text="Venture is disabled")


async def permission_probe(request, ctx=None):
    await _admit(request)
    return web.json_response(probe(request.app), headers=NO_STORE)


def register_routes(ctx=None):
    from kiro_crew.apps.route_registry import AppRoute
    return [AppRoute("GET", "/permission-probe", permission_probe)]
