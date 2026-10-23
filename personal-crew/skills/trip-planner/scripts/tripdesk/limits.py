"""The search envelope and the run clock.

A trip plan can absorb unlimited work: every extra date, city and site multiplies.
The envelope is the declared ceiling, and it is enforced rather than advised —
`workspace.check` refuses a plan that blew past it, so a run cannot quietly turn
into an all-day sweep.

The clock is the other half. A run that hits the wall-clock limit stops and writes a
labelled partial plan: the stages that finished, the stages that did not, and what a
resume would do next. A silent timeout that leaves nothing behind is the failure this
prevents.
"""

from __future__ import annotations

from datetime import UTC, datetime

MAX_STOPS = 6
MAX_STOPS_LONG_ROUTE = 8
MAX_ALTERNATIVES = 4
MAX_TRANSPORT_MODES = 3
MAX_DATE_WINDOWS = 6
MAX_LODGING_CANDIDATES_PER_STOP = 5
DEFAULT_LIMIT_MINUTES = 60

STAGES = ("intake", "profile", "skeleton", "shortlist", "research", "compose", "check", "present")


class EnvelopeError(ValueError):
    """A plan that exceeds the declared envelope."""


def _count(value) -> int:
    return len(value) if isinstance(value, (list, tuple, dict, set)) else 0


def envelope_problems(request: dict | None, options: dict | None, skeleton: dict | None) -> list[str]:
    """Every way the plan exceeds the envelope. Empty means inside it."""
    request = request or {}
    options = options or {}
    skeleton = skeleton or {}
    problems: list[str] = []

    stops = _count((skeleton if isinstance(skeleton, dict) else {}).get("stops"))
    parameters = request.get("parameters")
    parameters = parameters if isinstance(parameters, dict) else {}
    declared_stop_limit = parameters.get("max_overnight_bases")
    if (
        isinstance(declared_stop_limit, int)
        and not isinstance(declared_stop_limit, bool)
        and MAX_STOPS <= declared_stop_limit <= MAX_STOPS_LONG_ROUTE
    ):
        stop_limit = declared_stop_limit
    else:
        stop_limit = MAX_STOPS
    if stops > stop_limit:
        problems.append(
            f"envelope: {stops} stops exceeds the {stop_limit} the search covers"
        )

    alternatives = _count((options if isinstance(options, dict) else {}).get("alternatives"))
    if alternatives > MAX_ALTERNATIVES:
        problems.append(f"envelope: {alternatives} alternatives exceeds {MAX_ALTERNATIVES}")

    skeleton = skeleton if isinstance(skeleton, dict) else {}
    legs = skeleton.get("legs")
    modes = {
        str(leg.get("mode"))
        for leg in (legs if isinstance(legs, list) else [])
        if isinstance(leg, dict) and leg.get("mode")
    }
    if len(modes) > MAX_TRANSPORT_MODES:
        problems.append(f"envelope: {len(modes)} transport modes exceeds {MAX_TRANSPORT_MODES}")

    windows = _count(request.get("window_candidates"))
    if windows > MAX_DATE_WINDOWS:
        problems.append(f"envelope: {windows} date windows exceeds {MAX_DATE_WINDOWS}")

    for stop, candidates in (request.get("lodging_candidates") or {}).items():
        if _count(candidates) > MAX_LODGING_CANDIDATES_PER_STOP:
            problems.append(
                f"envelope: {_count(candidates)} lodging candidates for {stop} exceeds "
                f"{MAX_LODGING_CANDIDATES_PER_STOP}"
            )
    return problems


def parse_stamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def clock(started_at: str | None, *, limit_minutes: int = DEFAULT_LIMIT_MINUTES,
          now: datetime | None = None, stages_done: list[str] | None = None) -> dict:
    """Where a run is against its wall-clock limit, and what remains."""
    now = now or datetime.now(UTC)
    started = parse_stamp(started_at)
    if started is None:
        return {
            "started_at": None,
            "elapsed_minutes": None,
            "remaining_minutes": limit_minutes,
            "over_limit": False,
            "limit_minutes": limit_minutes,
            "stages_done": list(stages_done or []),
            "stages_remaining": [s for s in STAGES if s not in (stages_done or [])],
            "note": "no started_at recorded — the clock cannot judge this run",
        }
    elapsed = (now - started).total_seconds() / 60.0
    ahead = elapsed < 0
    if ahead:
        # A stamp in the future is not a run that has already overrun. The clock used to
        # report `over_limit: true` with `elapsed: 0.0` and write a PARTIAL.md saying the run
        # stopped at its limit — a document that contradicted its own JSON.
        elapsed = 0.0
    done = list(stages_done or [])
    result = {
        "started_at": started.isoformat(),
        "elapsed_minutes": round(elapsed, 1),
        "remaining_minutes": round(limit_minutes - elapsed, 1),
        # Compared raw: a run that has used a fraction more than its limit is over it. The
        # earlier contradiction came from a *limit of zero* ("0.0 minutes of 0"), which the
        # CLI now refuses — there is no such thing as a run allowed no time at all.
        "over_limit": (not ahead) and elapsed > limit_minutes,
        "limit_minutes": limit_minutes,
        "stages_done": done,
        "stages_remaining": [s for s in STAGES if s not in done],
    }
    if ahead:
        # A start stamp in the future is a data error, not a run that began early: report
        # zero elapsed, no overrun, and say what to fix rather than showing a negative clock.
        result["elapsed_minutes"] = 0.0
        result["remaining_minutes"] = float(limit_minutes)
        result["note"] = ("started_at is in the future — the clock cannot judge this run; "
                          "correct the stamp with `clock --new-run`")
    return result


def partial_plan(slug: str, clock_result: dict, *, reason: str = "the run hit its wall-clock limit") -> str:
    """The labelled partial plan written when a run stops early."""
    done = clock_result.get("stages_done") or []
    remaining = clock_result.get("stages_remaining") or []
    lines = [
        f"# Partial plan — {slug}",
        "",
        f"This run stopped because {reason}. It is a labelled partial plan, not a finished one:",
        "anything not listed as done below has not been researched, priced or verified.",
        "",
        f"- Elapsed: {clock_result.get('elapsed_minutes')} minutes of {clock_result.get('limit_minutes')}",
        f"- Stages finished: {', '.join(done) if done else 'none'}",
        f"- Stages not reached: {', '.join(remaining) if remaining else 'none'}",
        "",
        "Resume by re-running from the first unfinished stage; the pages already read stay",
        "cached, and re-running does not duplicate the citation spine.",
    ]
    return "\n".join(lines) + "\n"
