from __future__ import annotations

from copy import deepcopy
from typing import Any

from .errors import PolicyViolationError

PROTECTED_PATHS = {
    "security.network_default": "deny",
    "security.production_access_default": "deny",
    "security.require_approval_for_destructive_actions": True,
    "agents.implementer_may_self_approve": False,
}


def deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result


def flatten(data: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            result.update(flatten(value, path))
        else:
            result[path] = value
    return result


def effective_policy(base: dict[str, Any], overlay: dict[str, Any], *, weakening_approved: bool = False) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    merged = deep_merge(base, overlay)
    before = flatten(base)
    after = flatten(merged)
    diff = [{"path": path, "before": before.get(path), "after": after.get(path)} for path in sorted(set(before) | set(after)) if before.get(path) != after.get(path)]
    weakening = [change for change in diff if change["path"] in PROTECTED_PATHS and change["after"] != PROTECTED_PATHS[change["path"]]]
    if weakening and not weakening_approved:
        raise PolicyViolationError("POLICY_WEAKENING_REQUIRES_APPROVAL", "Overlay weakens protected policy", {"changes": weakening})
    return merged, diff
