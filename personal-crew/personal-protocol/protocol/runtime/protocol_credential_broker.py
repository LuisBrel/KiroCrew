"""Fail-closed, per-agent credential authorization for future Protocol tools.

This module is intentionally an authorization broker, not a secret store. It
never reads a credential file and never returns a credential value. A future
provider-owned tool server may exchange an approved metadata decision for a
secret inside its own protected process. Protocol agents themselves receive
neither the value nor a general credential lookup interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml


@dataclass(frozen=True)
class CredentialBinding:
    agent_id: str
    capability_id: str
    server_id: str
    allowed_keys: frozenset[str]
    enabled: bool = False
    side_effect: bool = False


@dataclass(frozen=True)
class CredentialAccessDecision:
    allowed: bool
    code: str
    agent_id: str
    capability_id: str
    server_id: str
    credential_id: str


class ProtocolCredentialBroker:
    """Exact-scope authorization with no secret retrieval API."""

    def __init__(
        self,
        bindings: tuple[CredentialBinding, ...] = (),
        *,
        enabled: bool = False,
        side_effects_enabled: bool = False,
    ) -> None:
        self.enabled = enabled
        self.side_effects_enabled = side_effects_enabled
        self._bindings = {
            (binding.agent_id, binding.capability_id, binding.server_id): binding
            for binding in bindings
        }
        if len(self._bindings) != len(bindings):
            raise ValueError("duplicate credential binding")

    @classmethod
    def from_yaml(cls, path: Path, *, enabled: bool = False) -> "ProtocolCredentialBroker":
        document = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        if not isinstance(document, Mapping):
            raise ValueError("credential bindings must be a mapping")
        rows = document.get("bindings", [])
        if not isinstance(rows, list):
            raise ValueError("credential bindings must be a list")
        bindings: list[CredentialBinding] = []
        for row in rows:
            if not isinstance(row, Mapping):
                raise ValueError("credential binding must be a mapping")
            required = {"agent_id", "capability_id", "server_id", "allowed_keys"}
            if not required.issubset(row):
                raise ValueError("credential binding is incomplete")
            keys = row["allowed_keys"]
            if not isinstance(keys, list) or not all(isinstance(key, str) and key for key in keys):
                raise ValueError("credential allowed_keys must be non-empty strings")
            values = [row[name] for name in ("agent_id", "capability_id", "server_id")]
            if not all(isinstance(value, str) and value for value in values):
                raise ValueError("credential binding identity is invalid")
            bindings.append(
                CredentialBinding(
                    agent_id=values[0],
                    capability_id=values[1],
                    server_id=values[2],
                    allowed_keys=frozenset(keys),
                    enabled=row.get("enabled", False) is True,
                    side_effect=row.get("side_effect", False) is True,
                )
            )
        return cls(tuple(bindings), enabled=enabled)

    def authorize(
        self,
        *,
        agent_id: str,
        capability_id: str,
        server_id: str,
        credential_id: str,
    ) -> CredentialAccessDecision:
        """Authorize metadata only; this method cannot return a secret."""

        base = dict(
            agent_id=agent_id,
            capability_id=capability_id,
            server_id=server_id,
            credential_id=credential_id,
        )
        if not self.enabled:
            return CredentialAccessDecision(False, "CREDENTIAL_BROKER_DISABLED", **base)
        binding = self._bindings.get((agent_id, capability_id, server_id))
        if binding is None:
            return CredentialAccessDecision(False, "CREDENTIAL_SCOPE_NOT_DECLARED", **base)
        if not binding.enabled:
            return CredentialAccessDecision(False, "CREDENTIAL_BINDING_DISABLED", **base)
        if credential_id not in binding.allowed_keys:
            return CredentialAccessDecision(False, "CREDENTIAL_NOT_ALLOWLISTED", **base)
        if binding.side_effect and not self.side_effects_enabled:
            return CredentialAccessDecision(False, "CREDENTIAL_SIDE_EFFECTS_DISABLED", **base)
        return CredentialAccessDecision(True, "CREDENTIAL_ACCESS_AUTHORIZED", **base)
