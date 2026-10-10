"""Tool executor: the single choke point where tool calls run.

Responsibilities:
- Gate side effects: every side-effecting tool requires a resolved approval
  object or matching auto-allow policy before dry/live execution (SI-3).
- In ``SEND_MODE=dry`` an approved side effect is rendered, not actually sent
  (SI-9).
- Audit every call (SI-4).
- Retry idempotent reads once; never retry side effects (PLAN §8).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import datetime, timezone
from typing import Any

from core.approvals import Approval, ApprovalStore, format_approval_request
from core.audit import record, result_hash
from core.config import SendMode, Settings, get_settings
from core.policy import AutoAllowRule, find_auto_allow_rule, load_policy
from core.tools import Tool

_APPROVAL_ARG = "approval_id"
_TRUSTED_PAYLOAD_PREFIX = "_trusted_"


class Executor:
    def __init__(
        self,
        *,
        send_mode: SendMode = SendMode.DRY,
        conn: sqlite3.Connection | None = None,
        actor: str = "agent",
        approval_store: ApprovalStore | None = None,
        user_id: int = 1,
        approval_ttl_seconds: int = 3600,
        auto_allow_rules: tuple[AutoAllowRule, ...] = (),
        live_action_types: Iterable[str] = (),
    ) -> None:
        self._send_mode = send_mode
        self._conn = conn
        self._actor = actor
        self._approval_store = approval_store
        self._user_id = user_id
        self._approval_ttl_seconds = approval_ttl_seconds
        self._auto_allow_rules = auto_allow_rules
        self._live_action_types = frozenset(live_action_types)

    @classmethod
    def from_settings(
        cls,
        *,
        settings: Settings | None = None,
        conn: sqlite3.Connection | None = None,
        actor: str = "agent",
        approval_store: ApprovalStore | None = None,
        user_id: int = 1,
        approval_ttl_seconds: int = 3600,
    ) -> Executor:
        resolved = settings if settings is not None else get_settings()
        return cls(
            send_mode=resolved.send_mode,
            conn=conn,
            actor=actor,
            approval_store=approval_store,
            user_id=user_id,
            approval_ttl_seconds=approval_ttl_seconds,
            auto_allow_rules=load_policy(resolved.policy_path),
            live_action_types=resolved.live_action_type_list,
        )

    def run(
        self, tool: Tool, args: dict[str, Any], *, conv_id: str | None = None
    ) -> dict[str, Any]:
        try:
            payload = _payload_args(tool, args)
        except ValueError as exc:
            payload = {}
            result = {"ok": False, "executed": False, "error": str(exc)}
            if self._conn is not None:
                record(
                    self._conn,
                    actor=self._actor,
                    tool=tool.name,
                    args=_audit_args(tool, args, payload),
                    result=result,
                    conv_id=conv_id,
                )
            return result
        if tool.side_effect:
            result = self._run_side_effect(tool, args, payload)
        else:
            result = self._invoke(tool, args)
        if self._conn is not None:
            record(
                self._conn,
                actor=self._actor,
                tool=tool.name,
                args=_audit_args(tool, args, payload),
                result=result,
                conv_id=conv_id,
            )
        return result

    def _run_side_effect(
        self, tool: Tool, args: dict[str, Any], payload: dict[str, Any]
    ) -> dict[str, Any]:
        auto_allow_rule = find_auto_allow_rule(self._auto_allow_rules, tool.name, payload)
        if auto_allow_rule is not None:
            return self._run_authorized_side_effect(
                tool,
                payload,
                approval=None,
                auto_allow_rule=auto_allow_rule,
            )

        if self._approval_store is None:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "action": tool.name,
                "error": "approval store unavailable; side effect held (SI-3)",
            }

        self._approval_store.expire_stale()
        approval_id = _approval_id(args)
        if approval_id is None:
            pending_approval = self._approval_store.create_approval(
                self._user_id,
                tool.name,
                payload,
                self._approval_ttl_seconds,
            )
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": pending_approval.id,
                "approval_status": pending_approval.status,
                "request": format_approval_request(pending_approval),
            }

        stored_approval = self._approval_store.get(approval_id)
        if stored_approval is None:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": approval_id,
                "error": "unknown approval id; side effect held (SI-3)",
            }
        if stored_approval.action_type != tool.name:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval action_type does not match tool; side effect held (SI-3)",
            }
        if stored_approval.user_id != self._user_id:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval belongs to a different user; side effect held (SI-3)",
            }
        if stored_approval.payload != payload:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval payload does not match requested action; side effect held (SI-3)",
            }
        if stored_approval.status != "approved":
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": f"approval is {stored_approval.status}; side effect held (SI-3)",
            }
        if stored_approval.decided_by_user_id != stored_approval.user_id:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval decision is not bound to its user; side effect held (SI-3)",
            }
        if stored_approval.executed_at is not None:
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval already executed; side effect held (SI-3)",
            }
        if _approval_is_expired(stored_approval):
            return {
                "ok": False,
                "approval_required": True,
                "executed": False,
                "approval_id": stored_approval.id,
                "approval_status": stored_approval.status,
                "error": "approval expired before execution; side effect held (SI-3)",
            }
        return self._run_authorized_side_effect(
            tool,
            payload,
            approval=stored_approval,
            auto_allow_rule=None,
        )

    def _run_authorized_side_effect(
        self,
        tool: Tool,
        payload: dict[str, Any],
        *,
        approval: Approval | None,
        auto_allow_rule: AutoAllowRule | None,
    ) -> dict[str, Any]:
        if auto_allow_rule is not None:
            self._audit_auto_allow(tool.name, payload, auto_allow_rule)
        if self._send_mode is SendMode.DRY:
            return _dry_authorized_result(
                tool.name,
                payload,
                approval=approval,
                auto_allow_rule=auto_allow_rule,
                note="authorized; SEND_MODE=dry — rendered as sent, not executed (SI-9)",
            )
        if tool.name not in self._live_action_types:
            return _dry_authorized_result(
                tool.name,
                payload,
                approval=approval,
                auto_allow_rule=auto_allow_rule,
                note=(
                    "authorized; SEND_MODE=live but action_type is not in "
                    "LIVE_ACTION_TYPES — rendered as sent, not executed (SI-9)"
                ),
                live_action_allowed=False,
            )
        if approval is not None:
            assert self._approval_store is not None
            claimed = self._approval_store.claim_for_execution(
                approval.id,
                user_id=self._user_id,
                action_type=tool.name,
                payload=payload,
            )
            if claimed is None:
                return {
                    "ok": False,
                    "approval_required": True,
                    "executed": False,
                    "approval_id": approval.id,
                    "approval_status": approval.status,
                    "error": "approval could not be atomically claimed; side effect held (SI-3)",
                }
            approval = claimed
        # Handlers may need to correlate an external side effect with the
        # approval that authorized it.  This is executor-owned context: it is
        # added after model payload validation and is never accepted from the
        # caller's tool arguments.
        invoke_payload = (
            {**payload, "_trusted_approval_id": approval.id}
            if approval is not None
            else payload
        )
        result = self._invoke(tool, invoke_payload)
        if approval is not None:
            result["approval_id"] = approval.id
            if not result.get("ok"):
                assert self._approval_store is not None
                failed = self._approval_store.fail_execution(approval.id)
                result["approval_claimed"] = False
                result["approval_execution_failed"] = True
                if failed is not None:
                    result["approval_status"] = failed.status
        if auto_allow_rule is not None:
            result["auto_allowed"] = True
            result["policy_rule"] = auto_allow_rule.to_audit_dict()
        result["executed"] = bool(result.get("ok"))
        if approval is not None and result.get("ok"):
            result["approval_claimed"] = True
        return result

    def _audit_auto_allow(
        self, action_type: str, payload: dict[str, Any], rule: AutoAllowRule
    ) -> None:
        if self._conn is None:
            return
        record(
            self._conn,
            actor=self._actor,
            tool="policy.auto_allow",
            args={
                "action_type": action_type,
                "payload_hash": record_payload_hash(payload),
                "rule": rule.to_audit_dict(),
            },
            result={"allowed": True},
        )

    @staticmethod
    def _sanitize_invoke_error(exc: Exception) -> str:
        """Return a safe error category for handler exceptions.

        This is a defence-in-depth safety net — well-written handlers catch
        and sanitise their own errors before returning.  When a handler
        misses an exception, we categorise it here rather than leaking raw
        exception text into the ORCH context.
        """
        if isinstance(exc, (ValueError, TypeError)):
            return "validation_error"
        msg = str(exc).lower()
        if "timeout" in msg:
            return "timeout_error"
        if "connection" in msg or "refused" in msg or "network" in msg:
            return "connection_error"
        if "auth" in msg or "login" in msg or "credential" in msg:
            return "auth_error"
        return "internal_error"

    def _invoke(self, tool: Tool, args: dict[str, Any]) -> dict[str, Any]:
        try:
            handler_result = tool.handler(args)
            # A side-effect handler may fail closed without raising (for
            # example an AppleScript delivery returning ``sent: false``).
            # Preserve that failure at the executor boundary so it cannot be
            # audited or surfaced as an executed success.
            if isinstance(handler_result, dict) and handler_result.get("ok") is False:
                return dict(handler_result)
            return {"ok": True, "result": handler_result}
        except Exception as exc:
            if not tool.side_effect:
                # idempotent read: one retry before giving up
                try:
                    return {"ok": True, "result": tool.handler(args)}
                except Exception as retry_exc:
                    return {"ok": False, "error": self._sanitize_invoke_error(retry_exc)}
            return {"ok": False, "error": self._sanitize_invoke_error(exc)}


def _payload_args(tool: Tool, args: dict[str, Any]) -> dict[str, Any]:
    payload = {key: value for key, value in args.items() if key != _APPROVAL_ARG}
    forbidden = sorted(set(payload).intersection(tool.forbidden_payload_keys))
    if forbidden:
        raise ValueError(f"forbidden model-supplied action field: {forbidden[0]}; side effect held")
    supplied_trusted = {
        key: value for key, value in payload.items() if key.startswith(_TRUSTED_PAYLOAD_PREFIX)
    }
    if supplied_trusted:
        expected = {
            key: tool.trusted_payload[key]
            for key in supplied_trusted
            if key in tool.trusted_payload
        }
        if supplied_trusted != expected:
            raise ValueError("reserved trusted context is executor-owned; side effect held")
        payload = {
            key: value
            for key, value in payload.items()
            if not key.startswith(_TRUSTED_PAYLOAD_PREFIX)
        }
    # Static tool context is supplied only by trusted application code and wins
    # over all model arguments because the reserved keys above are rejected.
    return {**payload, **tool.trusted_payload}


def _approval_id(args: dict[str, Any]) -> int | None:
    raw = args.get(_APPROVAL_ARG)
    if raw is None:
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str) and raw.isdecimal():
        return int(raw)
    return None


def _audit_args(tool: Tool, args: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    if not tool.side_effect:
        return args
    return {
        "approval_id": _approval_id(args),
        "action_type": tool.name,
        "payload_hash": record_payload_hash(payload),
    }


def record_payload_hash(payload: dict[str, Any]) -> str:
    return result_hash(payload)


def _dry_authorized_result(
    action: str,
    payload: dict[str, Any],
    *,
    approval: Approval | None,
    auto_allow_rule: AutoAllowRule | None,
    note: str,
    live_action_allowed: bool | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": True,
        "dry_run": True,
        "executed": False,
        "action": action,
        "payload": payload,
        "rendered": "sent",
        "note": note,
    }
    if approval is not None:
        result["approval_id"] = approval.id
    if auto_allow_rule is not None:
        result["approval_required"] = False
        result["auto_allowed"] = True
        result["policy_rule"] = auto_allow_rule.to_audit_dict()
    if live_action_allowed is not None:
        result["live_action_allowed"] = live_action_allowed
    return result


def _approval_is_expired(approval: Approval) -> bool:
    if approval.expires_at is None:
        return False
    return approval.expires_at <= datetime.now(timezone.utc)
