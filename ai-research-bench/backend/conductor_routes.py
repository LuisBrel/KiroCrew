"""Bench Conductor bindings on the host's App Kit chat-slot service."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from aiohttp import web

APP = "ai-research-bench"
AGENT = "ai-research-bench-conductor"
BACKEND = "antigravity"
MODEL = "gemini-4-neon-low"
_CAMPAIGN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
_SEND_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}")


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    handler: Callable[[web.Request, Any], Awaitable[web.Response]]


def _failure(error: str, *, status: int = 409, code: str | None = None) -> web.Response:
    result = {"ok": False, "available": False, "error": error}
    if code is not None:
        result["code"] = code
    return web.json_response(result, status=status)


def _key(campaign: Any) -> str:
    if not isinstance(campaign, str) or not _CAMPAIGN.fullmatch(campaign):
        raise ValueError("Select a research campaign.")
    return f"{APP}-conductor-{campaign}"


def _route_available() -> str | None:
    # Read the same launch and failover policy that the native host will use.
    try:
        from kiro_crew.acp_failover import failover_policy
        from kiro_crew.acp.harness.antigravity import resolve_antigravity_runtime
        from kiro_crew.agent_sdk.backends import resolve_selected_backend
        from kiro_crew.config.loader import KiroCrewConfig

        config = KiroCrewConfig.load()
        if resolve_selected_backend(BACKEND) != BACKEND:
            return "The host cannot start the pinned Antigravity backend."
        if failover_policy(config.agent.acp_failover).enabled:
            return "The Conductor requires backend failover to be disabled for its pinned route."
        runtime = resolve_antigravity_runtime()
        if not (runtime.server and runtime.helper):
            return "KiroCrew's Antigravity runtime is unavailable."
    except (ImportError, AttributeError, OSError, TypeError, ValueError):
        return "This host cannot verify the Conductor's provider policy."
    return None


def _matches(slot: Any, key: str) -> bool:
    return (slot.key == key and slot.agent == AGENT and slot.backend == BACKEND and slot.model == MODEL
            and slot.agent_kind == "template" and not slot.memory_store and not slot.linked_session_key
            and not slot.app_agent_owner and getattr(slot, "executor", "") != "remote")


async def _admit(request: web.Request, ctx: Any, operation: str) -> web.Response | None:
    if denial := await ctx.require_owner(request, operation):
        return denial
    if ctx.chat_slots is None:
        return _failure(
            "KiroCrew has not granted the Bench native chat slots.",
            status=403,
            code="app_permissions_pending",
        )
    return None


async def status(request: web.Request, ctx: Any) -> web.Response:
    if denial := await _admit(request, ctx, "conductor_status"):
        return denial
    try:
        key = _key(request.query.get("experiment_id"))
        state = request.app["state"]
        slot = ctx.chat_slots.get(state, key)
        if slot is not None and not _matches(slot, key):
            return _failure("This campaign's existing chat does not match the pinned Conductor identity.")
        error = await asyncio.to_thread(_route_available)
        return web.json_response({"ok": True, "available": error is None, "model": MODEL, "backend": BACKEND,
                                  "slot_key": slot.key if slot is not None else None, "error": error})
    except (ValueError, PermissionError):
        return _failure("The campaign could not be matched to an owned Conductor conversation.", status=400)


async def session(request: web.Request, ctx: Any) -> web.Response:
    if denial := await _admit(request, ctx, "conductor_session"):
        return denial
    try:
        body = await request.json()
        if not isinstance(body, dict) or set(body) != {"experiment_id"}:
            return _failure("Provide a campaign identifier.", status=400)
        key = _key(body["experiment_id"])
        if error := await asyncio.to_thread(_route_available):
            return _failure(error)
        state = request.app["state"]
        sdk = ctx.chat_slots
        slot = await sdk.restore(state, key, adopt_closed=True)
        if slot is None:
            # Opening and stamping a slot starts no turn. A competing opener
            # can only reuse the slot after verifying the same identity below.
            slot, created = await sdk.open(state, key)
            if created:
                slot.agent = AGENT
                slot.agent_kind = "template"
                slot.backend = BACKEND
                slot.model = MODEL
                sdk.set_title(state, slot, f"Bench Conductor · {body['experiment_id']}")
        if not _matches(slot, key):
            return _failure("The saved conversation belongs to a different Conductor configuration.")
        return web.json_response({"ok": True, "slot_key": slot.key, "model": MODEL, "backend": BACKEND})
    except (ValueError, PermissionError, OSError, RuntimeError):
        return _failure("Unable to open the campaign's Conductor conversation.")


async def messages(request: web.Request, ctx: Any) -> web.Response:
    if denial := await _admit(request, ctx, "conductor_send"):
        return denial
    try:
        body = await request.json()
        if not isinstance(body, dict) or set(body) - {"experiment_id", "slot_key", "message", "meta"}:
            return _failure("Provide a Conductor conversation and a text message.", status=400)
        key = _key(body.get("experiment_id"))
        message = body.get("message")
        meta = body.get("meta", {})
        if key != body.get("slot_key") or not isinstance(message, str) or not 1 <= len(message.strip()) <= 16000:
            return _failure("The message or campaign conversation is invalid.", status=400)
        if message.lstrip().startswith("/"):
            return _failure("Use a plain-language message in the Conductor.", status=400)
        if not isinstance(meta, dict) or set(meta) - {"sendId", "files", "pastes"} or meta.get("files") or meta.get("pastes"):
            return _failure("This Conductor accepts text messages only.", status=400)
        send_id = meta.get("sendId")
        if send_id is not None and (not isinstance(send_id, str) or not _SEND_ID.fullmatch(send_id)):
            return _failure("The message identifier is invalid.", status=400)
        if error := await asyncio.to_thread(_route_available):
            return _failure(error)
        state = request.app["state"]
        sdk = ctx.chat_slots
        slot = sdk.get(state, key)
        if slot is None or not _matches(slot, key):
            return _failure("Open this campaign's pinned Conductor conversation first.")
        if send_id and any(isinstance(row.get("meta"), dict) and row["meta"].get("sendId") == send_id
                           for row in slot.messages if isinstance(row, dict) and row.get("role") == "user"):
            return web.json_response({"ok": True, "status": "already_received", "slot_key": slot.key})
        provider = state.sessions.get_provider(key)
        if provider is not None:
            if getattr(getattr(provider, "capabilities", None), "backend", None) != BACKEND:
                return _failure("The live Conductor is using a different backend. End that session before sending.")
            if getattr(provider, "served_model", None) not in (None, "", MODEL):
                return _failure("The live Conductor is using a different model. End that session before sending.")
        if slot.running or (slot.task is not None and not slot.task.done()):
            return _failure("The Conductor is still working. Wait or stop the current turn.")
        sdk.send(state, slot, message.strip(), meta={"sendId": send_id} if send_id else None)
        return web.json_response({"ok": True, "status": "started", "slot_key": slot.key}, status=202)
    except (ValueError, PermissionError, OSError, RuntimeError):
        return _failure("The host could not start this Conductor turn.")


def register_routes(ctx: Any) -> list[Route]:
    if ctx.name != APP:
        raise ValueError("Wrong app context")
    return [Route("GET", "/conductor", status), Route("POST", "/conductor/session", session),
            Route("POST", "/conductor/messages", messages)]
