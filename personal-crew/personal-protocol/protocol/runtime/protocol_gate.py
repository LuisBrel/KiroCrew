"""Protocol-only identity, channel, and capability admission.

This module is deliberately not connected to a harness or MCP transport yet.
It is the narrow contract that a future Buzz adapter must call before any
execution. The current manifest disables all tools, so every tool request is
expected to be denied. Missing or malformed configuration must fail closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml


class ProtocolConfigError(ValueError):
    """The Protocol configuration cannot safely be used for admission."""


@dataclass(frozen=True)
class Decision:
    allowed: bool
    code: str
    community: str
    agent_id: str | None = None
    channel_id: str | None = None
    capability_id: str | None = None
    server_id: str | None = None
    tool: str | None = None


class ProtocolGate:
    """Fail-closed admission for the personal ``protocol`` community only."""

    _CHANNEL_OPERATIONS = frozenset({"read", "post"})

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        self.manifest = _load_mapping(self.root / "manifest.yaml")
        self.agents = _indexed(_load_list(self.root / "agents.yaml", "agents"), "agent_id")
        self.bindings = _indexed(_load_list(self.root / "bindings.yaml", "bindings"), "agent_id")
        self.profiles = _indexed(_load_list(self.root / "capabilities.yaml", "profiles"), "agent_id")

        channels = _load_list(self.root / "channels.yaml", "channels")
        self.channels = {str(row["channel_id"]) for row in channels}
        if len(self.channels) != len(channels):
            raise ProtocolConfigError("duplicate Protocol channel ID")

        community = self.manifest.get("community", {}).get("stable_name")
        if community != "protocol":
            raise ProtocolConfigError("Protocol gate requires community stable_name=protocol")
        if self.manifest.get("activation", {}).get("community_mutations") is not False:
            raise ProtocolConfigError("Protocol community mutations must remain disabled")

    @property
    def community(self) -> str:
        return "protocol"

    def check_channel(
        self,
        community: str,
        agent_id: str,
        channel_id: str,
        operation: str,
    ) -> Decision:
        """Check only Protocol channel scope; no tool is invoked here."""

        base = dict(community=community, agent_id=agent_id, channel_id=channel_id)
        if community != self.community:
            return Decision(False, "COMMUNITY_NOT_ALLOWED", **base)
        if agent_id not in self.agents:
            return Decision(False, "AGENT_UNKNOWN", **base)
        if operation not in self._CHANNEL_OPERATIONS:
            return Decision(False, "OPERATION_NOT_ALLOWED", **base)
        if channel_id not in self.channels:
            return Decision(False, "CHANNEL_UNKNOWN", **base)

        allowed_channels = self.bindings.get(agent_id, {}).get(operation, [])
        if channel_id not in allowed_channels:
            return Decision(False, "CHANNEL_NOT_ALLOWED_FOR_AGENT", **base)
        return Decision(True, "CHANNEL_ALLOWED", **base)

    def admit_tool(
        self,
        community: str,
        agent_id: str,
        channel_id: str,
        capability_id: str,
        server_id: str,
        tool: str,
    ) -> Decision:
        """Admit an exact tool only after Protocol identity and channel checks.

        The current Protocol manifest has ``tools_enabled: false``. That check
        intentionally occurs before future-candidate lookup, so a hostile or
        unknown tool name cannot probe an inactive capability profile.
        """

        channel = self.check_channel(community, agent_id, channel_id, "post")
        if not channel.allowed:
            return Decision(
                False,
                channel.code,
                community,
                agent_id,
                channel_id,
                capability_id,
                server_id,
                tool,
            )

        if self.manifest.get("activation", {}).get("tools_enabled") is not True:
            return Decision(
                False,
                "PROTOCOL_TOOLS_DISABLED",
                community,
                agent_id,
                channel_id,
                capability_id,
                server_id,
                tool,
            )

        profile = self.profiles.get(agent_id)
        if profile is None:
            return Decision(False, "AGENT_CAPABILITY_PROFILE_MISSING", community, agent_id, channel_id, capability_id, server_id, tool)

        candidates = profile.get("future_candidates", [])
        candidate = next((item for item in candidates if item.get("capability") == capability_id), None)
        if candidate is None:
            return Decision(False, "CAPABILITY_NOT_DECLARED", community, agent_id, channel_id, capability_id, server_id, tool)
        if candidate.get("state") != "enabled":
            return Decision(False, "CAPABILITY_DISABLED", community, agent_id, channel_id, capability_id, server_id, tool)

        # Side-effect classification belongs to the reviewed capability
        # manifest, never to model-supplied arguments.  Keep writes and other
        # effects denied until a separate activation explicitly enables them.
        side_effect = candidate.get("side_effect")
        if not isinstance(side_effect, bool):
            return Decision(False, "CAPABILITY_SIDE_EFFECT_UNCLASSIFIED", community, agent_id, channel_id, capability_id, server_id, tool)
        if side_effect and self.manifest.get("activation", {}).get("side_effects_enabled") is not True:
            return Decision(False, "SIDE_EFFECTS_DISABLED", community, agent_id, channel_id, capability_id, server_id, tool)

        exact_ref = f"{server_id}:{tool}"
        if exact_ref not in {str(value) for value in candidate.get("exact_mcp_tools", [])}:
            return Decision(False, "TOOL_NOT_ALLOWLISTED", community, agent_id, channel_id, capability_id, server_id, tool)

        return Decision(True, "PROTOCOL_CAPABILITY_ADMITTED", community, agent_id, channel_id, capability_id, server_id, tool)


def _load_mapping(path: Path) -> dict[str, Any]:
    value = _load_yaml(path)
    if not isinstance(value, dict):
        raise ProtocolConfigError(f"{path.name} must contain a mapping")
    return value


def _load_list(path: Path, key: str) -> list[dict[str, Any]]:
    document = _load_mapping(path)
    value = document.get(key)
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ProtocolConfigError(f"{path.name}:{key} must be a list of mappings")
    return value


def _load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ProtocolConfigError(f"cannot load {path}: {exc}") from exc


def _indexed(rows: list[dict[str, Any]], key: str) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in rows:
        value = row.get(key)
        if not isinstance(value, str) or not value:
            raise ProtocolConfigError(f"missing {key}")
        if value in indexed:
            raise ProtocolConfigError(f"duplicate {key}: {value}")
        indexed[value] = row
    return indexed
