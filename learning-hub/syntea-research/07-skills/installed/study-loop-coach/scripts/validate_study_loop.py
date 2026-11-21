#!/usr/bin/env python3
"""Validate ordered Study Loop events and required summary evidence."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


PHASE_ORDER = [
    ("warmup.completed", "Activation"),
    ("reading.completed", "Absorption"),
    ("discussion.completed", "Discussion"),
    ("quiz.completed", "Practise"),
    ("summary.completed", "Summary"),
]


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def validate(events: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    if not isinstance(events, list) or not events:
        return ["events must be a non-empty array"]

    names = [event.get("event") for event in events if isinstance(event, dict)]
    positions: list[int] = []
    for required, phase in PHASE_ORDER:
        count = names.count(required)
        if count != 1:
            errors.append(f"{phase} requires exactly one {required} event; found {count}")
        if required in names:
            positions.append(names.index(required))

    if positions != sorted(positions):
        errors.append("phase completion events are out of order")

    previous_time: datetime | None = None
    for index, event in enumerate(events):
        prefix = f"events[{index}]"
        if not isinstance(event, dict):
            errors.append(f"{prefix} must be an object")
            continue
        if not isinstance(event.get("event"), str) or not event["event"]:
            errors.append(f"{prefix}.event must be a non-empty string")
        event_time = parse_time(event.get("at"))
        if event_time is None:
            errors.append(f"{prefix}.at must be an ISO-8601 timestamp")
        elif previous_time and event_time < previous_time:
            errors.append(f"{prefix}.at is earlier than the preceding event")
        else:
            previous_time = event_time

        if event.get("event") == "quiz.completed":
            score = event.get("result")
            if not isinstance(score, dict):
                errors.append(f"{prefix}.result is required for quiz.completed")
            else:
                for key in ("correct", "total"):
                    value = score.get(key)
                    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                        errors.append(f"{prefix}.result.{key} must be a non-negative integer")
                if (
                    isinstance(score.get("correct"), int)
                    and isinstance(score.get("total"), int)
                    and score["correct"] > score["total"]
                ):
                    errors.append(f"{prefix}.result.correct exceeds total")

        if event.get("event") == "summary.completed":
            summary = event.get("summary")
            if not isinstance(summary, dict):
                errors.append(f"{prefix}.summary is required for summary.completed")
            else:
                for key in ("elapsed_minutes", "strengths", "improvement_areas"):
                    if key not in summary:
                        errors.append(f"{prefix}.summary.{key} is required")
                elapsed = summary.get("elapsed_minutes")
                if not isinstance(elapsed, (int, float)) or isinstance(elapsed, bool) or elapsed < 0:
                    errors.append(f"{prefix}.summary.elapsed_minutes must be non-negative")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, indent=2))
        return 2
    events = data.get("events") if isinstance(data, dict) else data
    errors = validate(events)
    print(json.dumps({"ok": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
