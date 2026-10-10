"""Source health across runs: a source that fails 3 runs in a row is flagged.

Each run reports one outcome per source (`LiveBriefInputs.source_outcomes`):
``"ok"`` or ``"error:<reason>"``. An empty result is ``ok`` (the source answered;
`source_empty:` already warns about it). This module keeps a small state file,
``<app>/data/briefing/source-health.json``, and after each run:

* resets the counter of every source that answered;
* counts a consecutive failure for every source that errored;
* marks a source ``unavailable`` at ``FAIL_LIMIT`` failures in a row and, from
  then on, adds ``source_unavailable:<source>:<n>_runs_failed`` to the brief's
  warnings on every run until it answers again (then ``source_recovered:``).

A flagged source is **never silently dropped**: it is still fetched every run,
so it recovers by itself, and the warning reaches the brief JSON and the gap
line of the composed markdown. Changing its status in
``config/source-registry.yaml`` stays Luis's decision.

A source that was not attempted this run (switched off, or not configured) is
left as it was: absence of an outcome is not a failure.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

FAIL_LIMIT = 3
SCHEMA_VERSION = 1


def _empty() -> dict[str, Any]:
    return {"schema": SCHEMA_VERSION, "sources": {}}


def load_health(path: Path) -> dict[str, Any]:
    """The state file, or a fresh one when it is missing or unreadable."""
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _empty()
    if not isinstance(doc, dict) or not isinstance(doc.get("sources"), dict):
        return _empty()
    return doc


def _write_atomic(path: Path, doc: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def apply_outcomes(doc: dict[str, Any], outcomes: dict[str, str], *,
                   now: datetime | None = None) -> list[str]:
    """Fold one run's outcomes into ``doc`` in place; return the warnings to surface."""
    stamp = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
    sources: dict[str, Any] = doc.setdefault("sources", {})
    warnings: list[str] = []
    for source, outcome in sorted(outcomes.items()):
        record = sources.setdefault(source, {"consecutive_failures": 0, "status": "ok"})
        if outcome == "ok":
            if record.get("status") == "unavailable":
                warnings.append(f"source_recovered:{source}")
            record.update(consecutive_failures=0, status="ok", last_ok=stamp)
            continue
        failures = int(record.get("consecutive_failures") or 0) + 1
        record.update(consecutive_failures=failures, last_error=str(outcome)[:120], last_failed=stamp)
        if failures >= FAIL_LIMIT:
            record["status"] = "unavailable"
            warnings.append(f"source_unavailable:{source}:{failures}_runs_failed")
    return warnings


def update_health(path: Path, outcomes: dict[str, str], *, now: datetime | None = None) -> list[str]:
    """Load, apply this run's outcomes, write atomically; return the warnings.

    A state file that cannot be written costs the counter, not the brief: the
    warning ``source_health_not_written`` says so.
    """
    doc = load_health(path)
    warnings = apply_outcomes(doc, outcomes, now=now)
    try:
        _write_atomic(path, doc)
    except OSError as exc:
        warnings.append(f"source_health_not_written:{type(exc).__name__}")
    return warnings


def unavailable_sources(warnings: list[str]) -> list[str]:
    """Source names from ``source_unavailable:`` warnings, for the gap line."""
    prefix = "source_unavailable:"
    out = []
    for warning in warnings:
        text = str(warning)
        if text.startswith(prefix):
            # source names can hold colons ("rss:Ars Technica"), so cut the count off the right
            out.append(text[len(prefix):].rsplit(":", 1)[0])
    return out
