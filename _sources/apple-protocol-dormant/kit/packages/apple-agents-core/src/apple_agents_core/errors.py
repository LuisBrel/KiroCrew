from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class AgentSystemError(Exception):
    code: str
    message: str
    details: dict[str, Any] | None = None

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"

    def as_dict(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message, "details": self.details or {}}}


class InvalidTransitionError(AgentSystemError):
    def __init__(self, entity: str, current: str, requested: str) -> None:
        super().__init__(
            "INVALID_TRANSITION",
            f"Cannot transition {entity} from {current} to {requested}",
            {"entity": entity, "current": current, "requested": requested},
        )


class PolicyViolationError(AgentSystemError):
    pass


class NotConfiguredError(AgentSystemError):
    def __init__(self, component: str, guidance: str) -> None:
        super().__init__("NOT_CONFIGURED", f"{component} is not configured", {"guidance": guidance})
