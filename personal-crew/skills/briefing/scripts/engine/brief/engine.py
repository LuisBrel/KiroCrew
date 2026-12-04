"""Bundled Briefings engine glue.

Single source of the brief pipeline invocation, run by the skill's
``scripts/run_brief.py`` entry point — no duplicate ``HeuristicQuarClient`` /
collect / assemble logic. Imports the app's shared ``lib/agent-core`` (core.*,
quarantine.*); does not fork it.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from core.config import Settings
from core.llm import ChatClient, Completion
from engine.brief.live import collect_live_brief_inputs
from engine.brief.pipeline import run_brief_pipeline


class HeuristicQuarClient(ChatClient):
    """Deterministic fallback: heuristics already ran first in run_quarantine;
    this client returns a clean model verdict so heuristic flags still surface
    without requiring the QUAR LLM slot."""

    def complete(self, *, messages, tools=None) -> Completion:  # noqa: ANN001
        return Completion(content=json.dumps({
            "risk_flags": [], "summary": "", "key_facts": [], "links": [],
            "decision": "clean", "category": "safe",
        }))

    def close(self) -> None:
        return None


def run_brief_payload(settings: Settings, interests_path: Path, *,
                      youtube_channels_path: Path | None = None,
                      source_overrides_path: Path | None = None,
                      include_youtube: bool = True) -> dict[str, Any]:
    """Collect + run the brief pipeline; return the structured result dict.

    ``source_outcomes`` (one "ok" / "error:<reason>" per source attempted) feeds
    run_brief's source-health rule.
    """
    inputs = asyncio.run(collect_live_brief_inputs(
        settings=settings, interests_path=interests_path,
        youtube_channels_path=youtube_channels_path,
        source_overrides_path=source_overrides_path, include_youtube=include_youtube))
    output = run_brief_pipeline(
        quar_client=HeuristicQuarClient(),
        interests_path=interests_path,
        fetched_items=inputs.items,
        weather_report=inputs.weather,
        weather_reports=inputs.weather_reports,
        source_counts=inputs.source_counts,
        initial_warnings=inputs.warnings,
        initial_errors=inputs.errors,
        verified_only=True,
    )
    return {
        "ok": True,
        "errors": output.errors,
        "news_count": len(output.news),
        "source_outcomes": dict(inputs.source_outcomes),
        "brief": json.loads(output.to_json()),
    }
