from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from .errors import NotConfiguredError, PolicyViolationError
from .models import ToolUsage


@dataclass(slots=True)
class AgentRequest:
    task_id: str
    role: str
    prompt: str
    workspace: Path
    allowed_paths: list[str] = field(default_factory=list)


@dataclass(slots=True)
class AgentResponse:
    text: str
    changed_files: list[str]
    usage: ToolUsage
    raw: dict[str, object] = field(default_factory=dict)


class AgentProvider(Protocol):
    name: str

    def execute(self, request: AgentRequest) -> AgentResponse: ...


class MockAgentProvider:
    name = "mock"

    def execute(self, request: AgentRequest) -> AgentResponse:
        digest = sum(ord(ch) for ch in f"{request.task_id}:{request.role}:{request.prompt}") % 10000
        changed = [request.allowed_paths[0].replace("**", "mock-output.md")] if request.allowed_paths else []
        return AgentResponse(
            text=f"Deterministic mock result {digest:04d} for {request.task_id}",
            changed_files=changed,
            usage=ToolUsage(input_tokens=None, output_tokens=None, cost_amount=None, wall_seconds=0, tool_calls=1),
            raw={"deterministic_digest": digest},
        )


class OpenAIProvider:
    """Reserved adapter. Disabled until a separately reviewed execution integration."""
    name = "openai"

    def __init__(self, model: str | None = None) -> None:
        self.model = model

    def execute(self, request: AgentRequest) -> AgentResponse:
        raise NotConfiguredError("OpenAIProvider", "Live network execution is disabled in the simulation package; use a separately approved supervised coding client")


class CodexCLIProvider:
    """Reserved adapter; merely naming a scope does not enforce it."""
    name = "codex-cli"

    def __init__(self, executable: str = "codex", timeout: float = 300) -> None:
        self.executable = executable
        self.timeout = timeout

    def execute(self, request: AgentRequest) -> AgentResponse:
        raise NotConfiguredError("CodexCLIProvider", "Live delegation is disabled until sandbox enforcement and independent evidence are configured; generated .codex profiles remain available to a supervised client")


class ProcessAgentProvider:
    name = "process"

    def __init__(self, allowlisted_commands: dict[str, list[str]] | None = None) -> None:
        self.allowlisted_commands = allowlisted_commands or {}

    def execute(self, request: AgentRequest) -> AgentResponse:
        raise NotConfiguredError("ProcessAgentProvider", "A command allowlist is not a filesystem sandbox; this adapter is disabled")


def parse_codex_jsonl(text: str, maximum_bytes: int = 2_000_000) -> dict[str, object]:
    """Validate recorded client events without executing a process or trusting prose.

    This pure parser is available for future adapters; it is not live integration.
    """
    if len(text.encode("utf-8")) > maximum_bytes:
        raise PolicyViolationError("OUTPUT_LIMIT", "Recorded event stream exceeds its size limit")
    messages: list[str] = []
    completed = False
    usage: dict[str, object] = {}
    events = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise PolicyViolationError("CODEX_INVALID_JSONL", "Malformed JSONL event") from exc
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            raise PolicyViolationError("CODEX_INVALID_JSONL", "Each event requires a type")
        events += 1
        if event["type"] in {"error", "turn.failed"}:
            raise PolicyViolationError("CODEX_TURN_FAILED", "Recorded client turn failed")
        if event["type"] == "turn.completed":
            if completed:
                raise PolicyViolationError("CODEX_INVALID_JSONL", "Multiple completed turns are ambiguous")
            completed = True
            usage = event.get("usage") or {}
            if not isinstance(usage, dict):
                raise PolicyViolationError("CODEX_INVALID_JSONL", "Invalid usage record")
        elif completed:
            raise PolicyViolationError("CODEX_INVALID_JSONL", "Events after completion are not accepted")
        if event["type"] == "item.completed":
            item = event.get("item") or {}
            if not isinstance(item, dict):
                raise PolicyViolationError("CODEX_INVALID_JSONL", "Invalid completed item")
            if item.get("type") == "agent_message":
                if not isinstance(item.get("text"), str):
                    raise PolicyViolationError("CODEX_INVALID_JSONL", "Agent message must be text")
                messages.append(item["text"])
    if not completed:
        raise PolicyViolationError("CODEX_INCOMPLETE", "No completed client turn was recorded")
    return {"text": "\n".join(messages), "usage": usage, "events_observed": events, "scope": "recorded_events_not_test_evidence"}
