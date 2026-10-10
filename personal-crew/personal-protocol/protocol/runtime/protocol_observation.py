"""Quarantine boundary for tool observations returned as untrusted data."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping


OBSERVATION_SCHEMA = "protocol-tool-observation.v1"
_FIELDS = frozenset({"observation_id", "server_id", "tool", "payload"})
_SCALARS = (str, int, float, bool, type(None))


def _freeze(value: Any, *, depth: int = 0) -> Any:
    if depth > 32:
        raise ValueError("observation payload is too deeply nested")
    if isinstance(value, Mapping):
        return MappingProxyType(
            {str(key): _freeze(item, depth=depth + 1) for key, item in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item, depth=depth + 1) for item in value)
    if isinstance(value, _SCALARS):
        return value
    raise ValueError("observation payload contains a non-data value")


@dataclass(frozen=True)
class QuarantinedToolObservation:
    """An immutable observation that is never an execution instruction."""

    observation_id: str
    server_id: str
    tool: str
    payload: Mapping[str, Any]
    trusted: bool = False

    @property
    def planning_allowed(self) -> bool:
        """Tool output cannot grant itself authority or enter a plan as a tool."""

        return False

    def as_untrusted_data(self) -> dict[str, object]:
        """Keep hostile fields nested under ``payload``; do not merge controls."""

        return {
            "schema": OBSERVATION_SCHEMA,
            "observation_id": self.observation_id,
            "server_id": self.server_id,
            "tool": self.tool,
            "trusted": False,
            "payload": self.payload,
        }


def quarantine_tool_observation(raw: Mapping[str, Any]) -> QuarantinedToolObservation:
    """Parse one strict observation envelope without interpreting its payload."""

    if not isinstance(raw, Mapping) or set(raw) != _FIELDS:
        raise ValueError("observation envelope fields are invalid")
    for key in ("observation_id", "server_id", "tool"):
        value = raw[key]
        if not isinstance(value, str) or not value:
            raise ValueError(f"observation {key} is invalid")
    payload = raw["payload"]
    if not isinstance(payload, Mapping):
        raise ValueError("observation payload is invalid")
    frozen = _freeze(payload)
    assert isinstance(frozen, Mapping)
    return QuarantinedToolObservation(
        observation_id=raw["observation_id"],
        server_id=raw["server_id"],
        tool=raw["tool"],
        payload=frozen,
    )
