"""Operator-controlled auto-allow policy for side effects (SI-3).

The agent never writes policy rules. This module only parses the checked-in
``policy.yaml`` and matches exact, top-level payload constraints.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TypeGuard

import yaml

PolicyScalar = str | int | float | bool | None

_POLICY_KEYS = {"rules"}
_RULE_KEYS = {"action_type", "constraints", "note"}


class PolicyError(ValueError):
    """Raised when policy.yaml is malformed and must be rejected fail-closed."""


@dataclass(frozen=True)
class AutoAllowRule:
    action_type: str
    constraints: dict[str, PolicyScalar]
    note: str

    def matches(self, action_type: str, payload: dict[str, object]) -> bool:
        if self.action_type != action_type:
            return False
        for field, expected in self.constraints.items():
            if field not in payload:
                return False
            if not _scalar_matches(payload[field], expected):
                return False
        return True

    def to_audit_dict(self) -> dict[str, object]:
        return {
            "action_type": self.action_type,
            "constraints": dict(self.constraints),
            "note": self.note,
        }


def load_policy(path: Path = Path("policy.yaml")) -> tuple[AutoAllowRule, ...]:
    """Load policy.yaml into typed auto-allow rules.

    Missing or empty files produce no rules. Malformed files raise ``PolicyError``
    so callers can reject the policy loudly and proceed with no auto-allows.
    """
    if not path.exists():
        return ()
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise PolicyError(f"invalid policy YAML: {exc}") from exc
    return parse_policy_document(document)


def parse_policy_document(document: object) -> tuple[AutoAllowRule, ...]:
    if document is None:
        return ()
    if not isinstance(document, dict):
        raise PolicyError("policy root must be a mapping")
    keys = _string_keys(document, "policy root")
    extra = keys - _POLICY_KEYS
    if extra:
        raise PolicyError(f"unknown policy keys: {sorted(extra)}")
    rules_obj = document.get("rules", [])
    if not isinstance(rules_obj, list):
        raise PolicyError("policy.rules must be a list")
    return tuple(_parse_rule(index, item) for index, item in enumerate(rules_obj))


def find_auto_allow_rule(
    rules: tuple[AutoAllowRule, ...], action_type: str, payload: dict[str, object]
) -> AutoAllowRule | None:
    for rule in rules:
        if rule.matches(action_type, payload):
            return rule
    return None


def _parse_rule(index: int, item: object) -> AutoAllowRule:
    if not isinstance(item, dict):
        raise PolicyError(f"policy.rules[{index}] must be a mapping")
    keys = _string_keys(item, f"policy.rules[{index}]")
    extra = keys - _RULE_KEYS
    missing = _RULE_KEYS - keys
    if extra:
        raise PolicyError(f"policy.rules[{index}] has unknown keys: {sorted(extra)}")
    if missing:
        raise PolicyError(f"policy.rules[{index}] missing keys: {sorted(missing)}")

    action_type_obj = item["action_type"]
    if not isinstance(action_type_obj, str) or not action_type_obj.strip():
        raise PolicyError(f"policy.rules[{index}].action_type must be a non-empty string")

    note_obj = item["note"]
    if not isinstance(note_obj, str) or not note_obj.strip():
        raise PolicyError(f"policy.rules[{index}].note must be a non-empty string")

    constraints_obj = item["constraints"]
    if not isinstance(constraints_obj, dict) or not constraints_obj:
        raise PolicyError(f"policy.rules[{index}].constraints must be a non-empty mapping")
    constraint_keys = _string_keys(constraints_obj, f"policy.rules[{index}].constraints")
    constraints: dict[str, PolicyScalar] = {}
    for field in constraint_keys:
        if not field.strip():
            raise PolicyError(f"policy.rules[{index}].constraints field names must be non-empty")
        value = constraints_obj[field]
        if not _is_policy_scalar(value):
            raise PolicyError(
                f"policy.rules[{index}].constraints.{field} must be a scalar exact-match value"
            )
        constraints[field] = value

    return AutoAllowRule(
        action_type=action_type_obj.strip(),
        constraints=constraints,
        note=note_obj.strip(),
    )


def _string_keys(mapping: dict[object, object], location: str) -> set[str]:
    keys: set[str] = set()
    for key in mapping:
        if not isinstance(key, str):
            raise PolicyError(f"{location} keys must be strings")
        keys.add(key)
    return keys


def _is_policy_scalar(value: object) -> TypeGuard[PolicyScalar]:
    return value is None or isinstance(value, str | int | float | bool)


def _scalar_matches(actual: object, expected: PolicyScalar) -> bool:
    if not _is_policy_scalar(actual):
        return False
    return type(actual) is type(expected) and actual == expected
