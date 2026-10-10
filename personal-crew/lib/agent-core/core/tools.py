"""Tool registry: JSON-schema tools the ORCH model can call (PLAN §8).

Tool descriptions are written for a local model that needs more hand-holding than
frontier models: one-line summary + concrete arg schema. ``side_effect=True`` marks
tools whose execution is gated by the executor (dry-run / approvals, SI-3/SI-9).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

ToolHandler = Callable[[dict[str, Any]], Any]


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema for the arguments object
    handler: ToolHandler
    side_effect: bool = False
    # Server-owned values merged by Executor after rejecting model input with
    # the reserved prefix. They are intentionally absent from the LLM schema.
    trusted_payload: dict[str, Any] = field(default_factory=dict)
    forbidden_payload_keys: frozenset[str] = field(default_factory=frozenset)
    # MCP-facing tool annotations are kept separate from the OpenAI function
    # schema.  A missing value is intentionally omitted from ``tools/list``;
    # callers that require a strict read-only surface must reject it.
    annotations: dict[str, Any] | None = None

    def spec(self) -> dict[str, Any]:
        """OpenAI ``tools`` entry for this tool."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def with_replacement(self, tool: Tool) -> ToolRegistry:
        """Return a shallow registry copy with one trusted tool replaced."""
        if tool.name not in self._tools:
            raise ValueError(f"cannot replace unknown tool: {tool.name}")
        copied = ToolRegistry()
        copied._tools = {**self._tools, tool.name: tool}
        return copied

    def specs(self) -> list[dict[str, Any]]:
        return [tool.spec() for tool in self._tools.values()]

    def __len__(self) -> int:
        return len(self._tools)
