"""OpenAI-compatible chat client for local model slots (LM Studio, D-003).

Kept deliberately thin (httpx, not the openai SDK — D-007) so the agent loop can
run against a scripted fake in tests. One client instance = one model slot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Completion:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    finish_reason: str | None = None

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


class ChatClient(Protocol):
    """Structural interface the agent loop depends on (real client or a fake)."""

    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> Completion: ...

    def close(self) -> None: ...


def _loads_object(raw: object) -> dict[str, Any]:
    """Parse a tool-call ``arguments`` JSON string; never raise, never return non-dict."""
    if not isinstance(raw, str) or not raw.strip():
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def parse_completion(data: dict[str, Any]) -> Completion:
    """Turn a raw chat-completions response into a typed Completion."""
    choices = data.get("choices") or []
    if not choices:
        return Completion(content=None)
    message = choices[0].get("message") or {}
    tool_calls: list[ToolCall] = []
    for raw in message.get("tool_calls") or []:
        function = raw.get("function") or {}
        tool_calls.append(
            ToolCall(
                id=str(raw.get("id", "")),
                name=str(function.get("name", "")),
                arguments=_loads_object(function.get("arguments")),
            )
        )
    usage = data.get("usage") or {}
    return Completion(
        content=message.get("content"),
        tool_calls=tool_calls,
        prompt_tokens=int(usage.get("prompt_tokens", 0)),
        completion_tokens=int(usage.get("completion_tokens", 0)),
        finish_reason=choices[0].get("finish_reason"),
    )


class OpenAICompatClient:
    """Chat client for a single OpenAI-compatible endpoint + model."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        api_key: str = "not-needed",
        timeout: float = 120.0,
        trust_env: bool = True,
    ) -> None:
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._client = httpx.Client(timeout=timeout, headers={"Authorization": f"Bearer {api_key}"},
                                     trust_env=trust_env)

    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> Completion:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        response = self._client.post(self._url, json=payload)
        response.raise_for_status()
        return parse_completion(response.json())

    def close(self) -> None:
        self._client.close()
