"""The trip workspace on disk, and the checker that gates it.

`check` is deliberately literal. It can prove a plan is *complete, cited and
labelled*; it cannot prove a single fact is true. Its own output says so, because a
green check being mistaken for verification is the one failure mode that costs a
traveller money.

What it refuses (an error, not a warning):

* an intake missing the fields that decide the search;
* a destination profile with a missing category, an undated entry, or a stale
  entry-rule / money / FX category;
* a skeleton that breaks the nights, travel-day, open-jaw or arrival-day rules;
* an evidence line with no link or no read date, or a price with no currency or no
  `as_of`;
* an option with no total price, no terms, or no resolvable evidence;
* a day with no chill/active variant or no weather alternate, an item with no
  evidence id, an inter-city leg with no time zone offset or arrival date, and a
  budget with no unknown-spend line.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from . import profile as profile_mod
from . import skeleton as skeleton_mod
from . import full_comparison
from .limits import envelope_problems
from .evidence import FRESHNESS_HOURS, EvidenceLog, is_fresh
from .paths import trip_dir

JSON_FILES = ("request.json", "profile.json", "skeleton.json", "options.json", "plan.json")
FINAL_APPROVAL = "final-approval.json"
FINAL_APPROVAL_INPUTS = JSON_FILES + ("sources.jsonl", "stays.json")
VARIANT_KEYS = ("chill", "balanced", "active")
PERIODS = ("morning", "midday", "afternoon", "evening", "night")
DAY_TYPES = ("arrival", "full", "transfer", "departure", "flex")
EFFORT_KINDS = {"hike", "trail", "mountain", "nature", "walk", "shrine", "garden"}
REQUIRED_REQUEST = (
    "departure",
    "date_kind",
    "party",
    "budget",
    "destination_kind",
    "destination",
    "route_shape",
    "vibe",
)
REQUIRED_PRICE = ("amount", "currency", "as_of", "terms", "total_included")


def _no_non_finite(name: str):
    """`json.loads` accepts NaN and Infinity; every other JSON reader rejects them."""
    raise ValueError(f"{name} is not a number JSON can carry")


def dir_for(slug: str) -> Path:
    return trip_dir(slug)


def _read(path: Path, default=None):
    if not path.is_file():
        return default
    try:
        # `parse_constant` refuses NaN and Infinity, which Python's json writes and every
        # other reader rejects: a budget line of `NaN` passed the gate and the page printed
        # "nan EUR".
        loaded = json.loads(path.read_text(encoding="utf-8"), parse_constant=_no_non_finite)
    except (OSError, ValueError):
        # `OSError` too: a file that exists but cannot be *read* (a permission change, an
        # ACL, a sync fault) raised `PermissionError` straight out of the gate, so `check`
        # printed a stack trace instead of its verdict.
        return default
    # Every workspace file is an object. A hand-edited or half-written list used to reach
    # the checker as a `list` and die inside it with an AttributeError, which is a
    # traceback where the plan promised a named refusal.
    return loaded if isinstance(loaded, dict) else default


def unreadable_files(slug: str) -> list[str]:
    """Workspace files that exist but cannot be read as the object they are.

    `_read` returns the default for both "absent" and "corrupt", and the gate reported the
    second as the first: an unreadable `profile.json` came back as "profile.json is
    missing", which points a repairer at `init` instead of at the file that is broken.
    """
    base = dir_for(slug)
    out = []
    for name in JSON_FILES:
        path = base / name
        if not path.is_file():
            continue
        try:
            # The same reader as `_read`: plain `json.loads` accepted a `NaN` that `_read`
            # refuses, so a file the gate could not read was not on this list either.
            loaded = json.loads(path.read_text(encoding="utf-8"), parse_constant=_no_non_finite)
        except (OSError, ValueError):
            out.append(name)
            continue
        if not isinstance(loaded, dict):
            out.append(name)
    return out


def write(slug: str, name: str, data) -> Path:
    if name not in JSON_FILES:
        raise ValueError(f"{name} is not a workspace file")
    target = dir_for(slug) / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def request_problems(request: dict) -> list[str]:
    """Intake fields the search needs, before any network research starts.

    `init` and `check` share this contract. A research-first budget is the one
    explicit exception to a numeric amount: it records that the owner wants
    price bands before choosing a budget, rather than silently inventing one.
    """
    errors: list[str] = []
    for key in REQUIRED_REQUEST:
        if request.get(key) in (None, "", [], {}):
            errors.append(f"request.json: {key} is missing")

    party = request.get("party")
    if not isinstance(party, list) or not party:
        errors.append("request.json: party must be a non-empty list of travellers")
    elif not all(isinstance(person, dict) for person in party):
        errors.append("request.json: every traveller in party must be an object")

    budget = request.get("budget")
    if not isinstance(budget, dict):
        if budget not in (None, "", {}, []):
            errors.append("request.json: budget must be an object")
        budget = {}
    for key in ("currency", "basis"):
        if budget.get(key) in (None, ""):
            errors.append(f"request.json: budget.{key} is missing")
    if (
        budget.get("amount") in (None, "")
        and budget.get("basis") != "research_first"
    ):
        errors.append("request.json: budget.amount is missing")

    date_kind = request.get("date_kind")
    if date_kind not in ("fixed", "window"):
        errors.append(f"request.json: date_kind must be fixed or window, got {date_kind!r}")
    elif date_kind == "fixed" and not (request.get("date_start") and request.get("date_end")):
        errors.append("request.json: fixed dates need date_start and date_end")
    elif date_kind == "window" and not (request.get("window_earliest") and request.get("window_latest")):
        errors.append("request.json: a window needs window_earliest and window_latest")

    for key in ("date_start", "date_end", "window_earliest", "window_latest"):
        value = request.get(key)
        if value in (None, ""):
            continue
        try:
            datetime.strptime(str(value)[:10], "%Y-%m-%d")
        except ValueError:
            errors.append(f"request.json: {key} must be an ISO date (YYYY-MM-DD), got {value!r}")
    return errors


def _final_input_hashes(base: Path) -> dict[str, str | None]:
    return {
        name: hashlib.sha256((base / name).read_bytes()).hexdigest()
        if (base / name).is_file() else None
        for name in FINAL_APPROVAL_INPUTS
    }


def _stale_evidence_warnings(verdict: dict) -> list[str]:
    """Freshness warnings that must stop a final edition from claiming current facts."""
    stale = []
    for warning in verdict.get("warnings") or []:
        text = str(warning)
        price_stale = "past 24 h" in text or "past 72 h" in text
        fact_stale = "past its " in text and " bound" in text
        if price_stale or fact_stale:
            stale.append(text)
    return stale


def _unresolved_final_warnings(verdict: dict) -> list[str]:
    """Current blocked reads and inline unverified facts cannot enter a final plan."""
    return [
        str(warning)
        for warning in verdict.get("warnings") or []
        if (
            "blocked read" in str(warning)
            or "unverified —" in str(warning)
            or "culture guide missing for" in str(warning)
        )
    ]


def _customization_choices(plan: dict) -> list[dict]:
    customization = plan.get("customization")
    if not isinstance(customization, dict):
        return []
    return [
        choice
        for choice in customization.get("choices") or []
        if isinstance(choice, dict)
    ]


def _final_customization_problem(data: dict) -> str:
    if not full_comparison.is_full(data["options"] or {}, data["plan"] or {}, data["request"] or {}):
        return ""
    count = len(_customization_choices(data["plan"] or {}))
    if not 3 <= count <= 6:
        return (
            "a full-route holiday needs three to six research-informed customization "
            f"choices before final approval; found {count}"
        )
    return ""


def _public_https_problem(url: str) -> str:
    """Why a dependency link is not a safe public HTTPS URL, or ``''``."""
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        return "must be a valid HTTPS URL"
    if parsed.scheme != "https":
        return "must use HTTPS"
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        return "must name a public host without credentials"
    host = parsed.hostname.rstrip(".").casefold()
    if (
        host == "localhost"
        or host.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".arpa"))
    ):
        return "must not use a local hostname"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        return "must not use a private, loopback or link-local address"
    if port is not None and port <= 0:
        return "must use a valid public port"
    return ""


def _place_key(value: object) -> str:
    return " ".join(str(value or "").split()).casefold()


def _expected_culture_places(skeleton: dict) -> list[str]:
    expected: dict[str, str] = {}
    for stop in _list(skeleton.get("stops")):
        if not isinstance(stop, dict):
            continue
        place = " ".join(str(stop.get("place") or "").split())
        if place:
            expected.setdefault(_place_key(place), place)
        for day_trip in _list(stop.get("day_trips")):
            name = " ".join(str(day_trip or "").split())
            if name:
                expected.setdefault(_place_key(name), name)
    return list(expected.values())


def _check_culture_guides(
    plan: dict,
    skeleton: dict,
    *,
    full_mode: bool,
    resolve,
    errors: list[str],
    warnings: list[str],
) -> None:
    """Validate sourced on-location cultural notes for selected stops and day trips."""
    guides = plan.get("culture_guides")
    if guides is None:
        guides = []
    if _wrong_type(guides, list, "plan: culture_guides", errors):
        guides = []
    if len(guides) > 50:
        errors.append("plan: culture_guides has more than 50 entries")
    seen: set[str] = set()
    required_text = (
        "place",
        "intro",
        "history",
        "people_and_customs",
        "daily_life",
        "food_and_craft",
        "tell_it_in_60_seconds",
    )
    for index, guide in enumerate(guides):
        if not isinstance(guide, dict):
            errors.append(f"culture guide {index + 1}: must be an object")
            continue
        place = " ".join(str(guide.get("place") or "").split())
        where = f"culture guide {place or index + 1}"
        for key in required_text:
            if not str(guide.get(key) or "").strip():
                errors.append(f"{where}: {key} is required")
        key = _place_key(place)
        if key and key in seen:
            errors.append(f"{where}: duplicate place")
        elif key:
            seen.add(key)
        kind = str(guide.get("kind") or "place")
        if kind not in {
            "city",
            "town",
            "neighbourhood",
            "site",
            "island",
            "day_trip",
            "region",
            "place",
        }:
            errors.append(f"{where}: kind is not recognised")
        for list_key, minimum, maximum in (
            ("small_details", 2, 16),
            ("talking_points", 2, 12),
            ("respect", 1, 12),
        ):
            values = [str(value).strip() for value in _list(guide.get(list_key)) if str(value).strip()]
            if len(values) < minimum:
                errors.append(f"{where}: record at least {minimum} {list_key.replace('_', ' ')}")
            if len(values) > maximum:
                errors.append(f"{where}: {list_key} has more than {maximum} entries")
        url = str(guide.get("url") or "")
        if url:
            problem = _public_https_problem(url)
            if problem:
                errors.append(f"{where}: url {problem}")
        resolve(guide, where)
        stories = _list(guide.get("stories"))
        if len(stories) > 8:
            errors.append(f"{where}: stories has more than 8 entries")
        for story_index, story in enumerate(stories):
            if not isinstance(story, dict):
                errors.append(f"{where}/story {story_index + 1}: must be an object")
                continue
            story_where = f"{where}/story {story.get('title') or story_index + 1}"
            for field in ("title", "text"):
                if not str(story.get(field) or "").strip():
                    errors.append(f"{story_where}: {field} is required")
            if str(story.get("type") or "fact") not in {
                "fact",
                "legend",
                "local_story",
                "interpretation",
            }:
                errors.append(
                    f"{story_where}: type must be fact, legend, local_story or interpretation"
                )
            resolve(story, story_where)
        phrases = _list(guide.get("phrases"))
        if len(phrases) > 8:
            errors.append(f"{where}: phrases has more than 8 entries")
        for phrase_index, phrase in enumerate(phrases):
            if not isinstance(phrase, dict):
                errors.append(f"{where}/phrase {phrase_index + 1}: must be an object")
                continue
            for field in ("phrase", "meaning"):
                if not str(phrase.get(field) or "").strip():
                    errors.append(f"{where}/phrase {phrase_index + 1}: {field} is required")
        micro_places = _list(guide.get("micro_places"))
        if len(micro_places) > 12:
            errors.append(f"{where}: micro_places has more than 12 entries")
        for micro_index, micro in enumerate(micro_places):
            if not isinstance(micro, dict):
                errors.append(f"{where}/micro-place {micro_index + 1}: must be an object")
                continue
            micro_where = f"{where}/micro-place {micro.get('name') or micro_index + 1}"
            for field in ("name", "why"):
                if not str(micro.get(field) or "").strip():
                    errors.append(f"{micro_where}: {field} is required")
            url = str(micro.get("url") or "")
            if url:
                problem = _public_https_problem(url)
                if problem:
                    errors.append(f"{micro_where}: url {problem}")
            resolve(micro, micro_where)
    if full_mode:
        missing = [
            place for place in _expected_culture_places(skeleton)
            if _place_key(place) not in seen
        ]
        if missing:
            warnings.append(
                "culture guide missing for " + ", ".join(missing)
                + " — add sourced on-location context before final approval"
            )
def approve_final(slug: str, approved_text: str) -> dict:
    """Record the owner's explicit approval for the immutable full-edition inputs."""
    text = " ".join(str(approved_text or "").split())
    if len(text) < 3 or len(text) > 500:
        raise ValueError("the owner's approval wording must be 3 to 500 characters")
    verdict = check(slug)
    if not verdict.get("ok"):
        raise ValueError("the trip gate must pass before final approval")
    stale = _stale_evidence_warnings(verdict)
    if stale:
        raise ValueError(
            "refresh price, venue or advisory evidence before final approval: "
            + "; ".join(stale[:4])
        )
    base = dir_for(slug)
    data = load(slug)
    customization = _final_customization_problem(data)
    if customization:
        raise ValueError(customization)
    unresolved = _unresolved_final_warnings(verdict)
    if unresolved:
        raise ValueError(
            "resolve blocked or unverified facts before final approval: "
            + "; ".join(unresolved[:4])
        )
    request = data["request"] or {}
    skeleton = data["skeleton"] or {}
    plan = data["plan"] or {}
    hashes = _final_input_hashes(base)
    stops = [
        f"{stop.get('place')} {stop.get('nights')}n"
        for stop in (skeleton.get("stops") or [])
        if isinstance(stop, dict) and stop.get("place")
    ]
    budget = (plan.get("budget") or {}).get("total") or {}
    payload = {
        "schema": 1,
        "approved_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "approved_text": text,
        "destination": request.get("destination") or slug,
        "route": stops,
        "total": budget,
        "input_sha256": hashes,
    }
    target = base / FINAL_APPROVAL
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)
    return payload


def final_approval_problem(slug: str) -> str:
    """Why the full edition is not approved for the current workspace, or ``''``."""
    base = dir_for(slug)
    path = base / FINAL_APPROVAL
    if not path.is_file():
        return ("full edition requires `trip.py approve-final <slug> --approved "
                "\"<the owner's exact approval>\"` after reviewing route, prices and locations")
    try:
        approval = json.loads(path.read_text(encoding="utf-8"), parse_constant=_no_non_finite)
    except (OSError, ValueError):
        return "final-approval.json is unreadable; record owner approval again"
    if not isinstance(approval, dict):
        return "final-approval.json must be an object; record owner approval again"
    expected = approval.get("input_sha256")
    if not isinstance(expected, dict):
        return "final approval has no input hashes; record owner approval again"
    current = _final_input_hashes(base)
    for name in FINAL_APPROVAL_INPUTS:
        if expected.get(name) != current[name]:
            if not (base / name).is_file():
                return f"{name} is missing after final approval; approve the updated plan again"
            return f"{name} changed after final approval; review and approve the updated plan again"
    if not str(approval.get("approved_text") or "").strip():
        return "final approval has no owner wording; record it again"
    verdict = check(slug)
    if not verdict.get("ok"):
        return (
            "the plan no longer passes its gate; fix the gate errors and approve "
            "the updated plan again"
        )
    stale = _stale_evidence_warnings(verdict)
    if stale:
        return (
            "final edition refused: refresh stale price, venue or advisory evidence: "
            + "; ".join(stale[:4])
        )
    data = load(slug)
    customization = _final_customization_problem(data)
    if customization:
        return "final edition refused: " + customization
    unresolved = _unresolved_final_warnings(verdict)
    if unresolved:
        return (
            "final edition refused: resolve blocked or unverified facts: "
            + "; ".join(unresolved[:4])
        )
    return ""


def load(slug: str) -> dict:
    base = dir_for(slug)
    return {
        "slug": slug,
        "dir": base,
        "request": _read(base / "request.json"),
        "profile": _read(base / "profile.json"),
        "skeleton": _read(base / "skeleton.json"),
        "options": _read(base / "options.json"),
        "plan": _read(base / "plan.json"),
        "evidence": EvidenceLog(base / "sources.jsonl"),
    }


def _ids(entry: dict | None) -> list[str]:
    if not isinstance(entry, dict):
        return []
    found = entry.get("evidence") or entry.get("sources") or []
    if isinstance(found, str):
        return [found]
    if not isinstance(found, list):
        # A number, a dict or a bool where a list of ids belongs: no ids, not a crash.
        return []
    return [str(x) for x in found]


def _dict(value) -> dict:
    """A value used as an object, or `{}` — and the caller reports the type it was not.

    A workspace file is a thing a person edits by hand and a host tool writes, so a wrong
    type is the normal way it goes wrong. 6,312 single-fault mutations of a passing
    workspace produced 1,849 Python tracebacks before these guards existed — a stack trace
    where the CLI promises a named refusal.
    """
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


def _wrong_type(value, expected: type, where: str, errors: list[str]) -> bool:
    """Report a value of the wrong shape, once, with the shape it should have."""
    if value is None or isinstance(value, expected):
        return False
    errors.append(f"{where} must be {'an object' if expected is dict else 'a list'}")
    return True


def _check_price(price: dict | None, where: str, errors: list[str]) -> None:
    if not isinstance(price, dict):
        errors.append(f"{where}: no price")
        return
    for key in REQUIRED_PRICE:
        if price.get(key) in (None, ""):
            errors.append(f"{where}: price is missing {key}")
    # A price read on a day that has not happened is the same defect as a profile entry read
    # in the future, and this field is the one the page prints: it used to pass, and the
    # artifact said a fare was read in 2031.
    stamp = str(price.get("as_of") or "")
    if stamp:
        try:
            read_at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"{where}: price as_of is not a date — {stamp!r}")
        else:
            if read_at.tzinfo is None:
                read_at = read_at.replace(tzinfo=UTC)
            if read_at > datetime.now(UTC) + timedelta(minutes=5):
                errors.append(f"{where}: price as_of is in the future ({stamp}) — a read that has not happened")


def _number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) and math.isfinite(value):
        return float(value)
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _clock_minutes(value) -> int | None:
    """Minutes since midnight for a strict HH:MM value, or None."""
    text = str(value or "").strip()
    try:
        parsed = datetime.strptime(text, "%H:%M")
    except ValueError:
        return None
    return parsed.hour * 60 + parsed.minute


def _clock_label(minutes: int) -> str:
    if minutes >= 24 * 60:
        return f"{minutes // (24 * 60)}d {(minutes % (24 * 60)) // 60:02d}:{minutes % 60:02d}"
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _check_rich_schedule(plan: dict, request: dict, days: list[dict], resolve, errors: list[str],
                         warnings: list[str]) -> None:
    """Validate the optional structured day planner.

    Legacy workspaces keep their existing contract. A workspace that opts into
    `schedule_schema: 2` must carry an executable daily programme rather than a list
    of loose ideas: periods, real start times, alternatives and effort facts for
    walks or hikes. Constraints in the request are hard filters for that schedule.
    """
    if plan.get("schedule_schema") is None:
        return
    if plan.get("schedule_schema") != 2:
        errors.append("plan: schedule_schema must be 2 when present")
        return
    parameters = _dict(request.get("parameters") or request.get("preferences"))
    max_ascent = _number(parameters.get("max_ascent_m"))
    max_gradient = _number(parameters.get("max_gradient_percent"))
    required_alternatives = _number(parameters.get("alternatives_per_day")) or 0

    def check_effort(item: dict, where: str) -> None:
        kind = str(item.get("kind") or "").lower()
        effort = item.get("effort")
        if kind in EFFORT_KINDS and not isinstance(effort, dict):
            errors.append(f"{where}: walks and hikes need an effort object")
        if not isinstance(effort, dict):
            return
        level = str(effort.get("level") or "").lower()
        if level not in {"low", "moderate", "high"}:
            errors.append(f"{where}: effort.level must be low, moderate or high")
        ascent = _number(effort.get("ascent_m"))
        gradient = _number(effort.get("gradient_percent"))
        if max_ascent is not None and ascent is not None and ascent > max_ascent:
            errors.append(
                f"{where}: {ascent:g} m ascent exceeds the trip limit of {max_ascent:g} m"
            )
        if max_gradient is not None and gradient is not None and gradient > max_gradient:
            errors.append(
                f"{where}: {gradient:g}% gradient exceeds the trip limit of {max_gradient:g}%"
            )

    def check_swap_item(item: dict, where: str) -> tuple[str, bool]:
        """Check one item in a complete replacement day."""
        period = str(item.get("period") or "").strip().lower()
        if period not in PERIODS:
            errors.append(f"{where}: period must be one of {', '.join(PERIODS)}")
        start = str(item.get("start") or "").strip()
        try:
            datetime.strptime(start, "%H:%M")
        except ValueError:
            errors.append(f"{where}: start must be HH:MM")
        minutes = _number(item.get("minutes"))
        if minutes is None or minutes <= 0:
            errors.append(f"{where}: minutes must be a positive number")
        check_effort(item, where)
        resolve(item, where)
        local = item.get("local") is True or str(item.get("kind") or "").lower() in {
            "market", "craft", "workshop", "food", "neighborhood", "festival",
        }
        return period, local

    def add_timed(
        items: list[tuple[int, int, str, bool]],
        item: dict,
        where: str,
        day_date: str,
    ) -> None:
        """Validate one interval's boundary and retain it for overlap checks."""
        start = _clock_minutes(item.get("start"))
        minutes = _number(item.get("minutes"))
        if start is None or minutes is None or minutes <= 0:
            return
        end = start + int(math.ceil(minutes))
        arrival_date = str(item.get("arrival_date") or "").strip()
        overnight = item.get("overnight") is True or bool(arrival_date and arrival_date != day_date)
        items.append((start, end, where, overnight))
        if end > 24 * 60 and not overnight:
            errors.append(
                f"{where}: runs past midnight — add overnight: true only when the "
                "travel or activity really continues to the next day"
            )

    def check_overlap(items: list[tuple[int, int, str, bool]], hard_end: int | None) -> None:
        """A day is executable only when its intervals do not collide or overrun."""
        for start, end, where, overnight in items:
            if hard_end is not None and not overnight and end > hard_end:
                errors.append(
                    f"{where}: ends at {_clock_label(end)}, after the day's hard_end "
                    f"{_clock_label(hard_end)}"
                )
        ordered = sorted(items, key=lambda row: (row[0], row[1]))
        for prior, current in zip(ordered, ordered[1:]):
            if prior[2] == current[2]:
                continue
            if prior[1] > current[0]:
                errors.append(
                    f"{current[2]}: overlaps {prior[2]} (ends at {_clock_label(prior[1])}, "
                    f"next starts at {_clock_label(current[0])})"
                )

    for day in days:
        where = f"day {day.get('date')}"
        if not str(day.get("title") or "").strip():
            errors.append(f"{where}: schedule_schema 2 needs a short title")
        if not str(day.get("summary") or "").strip():
            errors.append(f"{where}: schedule_schema 2 needs a one-block summary")
        day_type = str(day.get("day_type") or "").strip().lower()
        if day_type not in DAY_TYPES:
            errors.append(f"{where}: day_type must be one of {', '.join(DAY_TYPES)}")
        hard_end_raw = str(day.get("hard_end") or "").strip()
        hard_end = _clock_minutes(hard_end_raw)
        if hard_end_raw and hard_end is None:
            errors.append(f"{where}: hard_end must be HH:MM")
        variants = _dict(day.get("variants"))
        balanced = [
            item for item in _list(_dict(variants.get("balanced")).get("items"))
            if isinstance(item, dict)
        ]
        periods: set[str] = set()
        day_alternatives = 0
        local_items = 0
        for variant_name in ("balanced", "chill", "active"):
            items = [
                item for item in _list(_dict(variants.get(variant_name)).get("items"))
                if isinstance(item, dict)
            ]
            timed: list[tuple[int, int, str, bool]] = []
            alternative_intervals: list[tuple[int, int, str, str, bool]] = []
            prior_start = ""
            for item in items:
                item_where = f"{where}/{variant_name}/{item.get('name') or '?'}"
                period = str(item.get("period") or "").strip().lower()
                if period not in PERIODS:
                    errors.append(f"{item_where}: period must be one of {', '.join(PERIODS)}")
                elif variant_name == "balanced":
                    periods.add(period)
                start = str(item.get("start") or "").strip()
                try:
                    datetime.strptime(start, "%H:%M")
                except ValueError:
                    errors.append(f"{item_where}: start must be HH:MM")
                else:
                    if prior_start and start < prior_start:
                        warnings.append(f"{item_where}: starts before the preceding {variant_name} item")
                    prior_start = start
                minutes = _number(item.get("minutes"))
                if minutes is None or minutes <= 0:
                    errors.append(f"{item_where}: minutes must be a positive number")
                else:
                    add_timed(timed, item, item_where, str(day.get("date") or ""))
                alternatives = item.get("alternatives")
                if alternatives is not None and not isinstance(alternatives, list):
                    errors.append(f"{item_where}: alternatives must be a list")
                    alternatives = []
                for alt_index, alternative in enumerate(alternatives or []):
                    alt_where = f"{item_where}/alternative {alt_index + 1}"
                    if not isinstance(alternative, dict):
                        errors.append(f"{alt_where}: must be an object")
                        continue
                    if variant_name == "balanced":
                        day_alternatives += 1
                    if not str(alternative.get("name") or "").strip():
                        errors.append(f"{alt_where}: no name")
                    if not str(alternative.get("why") or "").strip():
                        errors.append(f"{alt_where}: no reason to choose it")
                    alt_start = str(alternative.get("start") or "").strip()
                    if alt_start:
                        try:
                            datetime.strptime(alt_start, "%H:%M")
                        except ValueError:
                            errors.append(f"{alt_where}: start must be HH:MM")
                    alt_minutes = alternative.get("minutes")
                    if alt_minutes is not None:
                        parsed = _number(alt_minutes)
                        if parsed is None or parsed <= 0:
                            errors.append(f"{alt_where}: minutes must be a positive number")
                        elif alt_start:
                            alt_start_min = _clock_minutes(alt_start)
                            if alt_start_min is not None:
                                arrival_date = str(
                                    alternative.get("arrival_date") or ""
                                ).strip()
                                overnight = (
                                    alternative.get("overnight") is True
                                    or bool(
                                        arrival_date
                                        and arrival_date != str(day.get("date") or "")
                                    )
                                )
                                alternative_intervals.append((
                                    alt_start_min,
                                    alt_start_min + int(math.ceil(parsed)),
                                    alt_where,
                                    item_where,
                                    overnight,
                                ))
                    check_effort(alternative, alt_where)
                    resolve(alternative, alt_where)
                if variant_name == "balanced" and (
                    item.get("local") is True or str(item.get("kind") or "").lower() in {
                        "market", "craft", "workshop", "food", "neighborhood", "festival",
                    }
                ):
                    local_items += 1
                check_effort(item, item_where)
            check_overlap(timed, hard_end)
            for start, end, alt_where, parent_where, overnight in alternative_intervals:
                if end > 24 * 60 and not overnight:
                    errors.append(
                        f"{alt_where}: runs past midnight — add overnight: true only when "
                        "the alternative really continues to the next day"
                    )
                if hard_end is not None and not overnight and end > hard_end:
                    errors.append(
                        f"{alt_where}: ends at {_clock_label(end)}, after the day's hard_end "
                        f"{_clock_label(hard_end)}"
                    )
                for other_start, other_end, other_where, other_overnight in timed:
                    if other_where == parent_where:
                        continue
                    if not other_overnight and end > other_start and other_end > start:
                        errors.append(f"{alt_where}: overlaps {other_where}")
        alternate_days = day.get("alternate_days")
        if alternate_days is not None and not isinstance(alternate_days, list):
            errors.append(f"{where}: alternate_days must be a list")
            alternate_days = []
        for swap_index, swap in enumerate(alternate_days or []):
            swap_where = f"{where}/whole-day alternative {swap_index + 1}"
            if not isinstance(swap, dict):
                errors.append(f"{swap_where}: must be an object")
                continue
            if not str(swap.get("title") or "").strip():
                errors.append(f"{swap_where}: no title")
            if not str(swap.get("place") or "").strip():
                errors.append(f"{swap_where}: no place")
            if not str(swap.get("summary") or "").strip():
                errors.append(f"{swap_where}: no one-block summary")
            resolve(swap, swap_where)
            swap_items = [
                item for item in _list(swap.get("items")) if isinstance(item, dict)
            ]
            if not swap_items:
                errors.append(f"{swap_where}: no timed items")
                continue
            swap_periods: set[str] = set()
            swap_has_local = False
            swap_timed: list[tuple[int, int, str, bool]] = []
            prior_start = ""
            for item_index, item in enumerate(swap_items):
                item_where = f"{swap_where}/item {item_index + 1}"
                period, local = check_swap_item(item, item_where)
                swap_periods.add(period)
                swap_has_local = swap_has_local or local
                start = str(item.get("start") or "").strip()
                if prior_start and start < prior_start:
                    warnings.append(f"{item_where}: starts before the preceding swap item")
                prior_start = start
                minutes = _number(item.get("minutes"))
                if start and minutes is not None and minutes > 0:
                    add_timed(swap_timed, item, item_where, str(day.get("date") or ""))
            check_overlap(swap_timed, hard_end)
            if day_type in {"full", "flex"}:
                if not ({"midday", "afternoon"} & swap_periods):
                    errors.append(
                        f"{swap_where}: a full-day swap needs a midday or afternoon block"
                    )
                if not swap_has_local:
                    errors.append(
                        f"{swap_where}: add at least one local food, craft or neighbourhood item"
                    )
        if day_type in {"full", "flex"}:
            for needed in ("morning", "afternoon"):
                if needed not in periods:
                    article = "an" if needed[0] in "aeiou" else "a"
                    errors.append(f"{where}: a {day_type} day needs {article} {needed} option")
            if not ({"evening", "night"} & periods):
                errors.append(f"{where}: a {day_type} day needs an evening or night option")
            if required_alternatives and day_alternatives < required_alternatives:
                errors.append(
                    f"{where}: {day_alternatives} day alternatives; "
                    f"{required_alternatives:g} requested"
                )
            if not local_items:
                errors.append(f"{where}: add at least one local food, craft or neighbourhood item")


def check(slug: str) -> dict:
    """Return {ok, errors, warnings, counts}. `ok` means complete, cited, labelled."""
    data = load(slug)
    errors: list[str] = []
    warnings: list[str] = []

    request = data["request"]
    if not isinstance(request, dict):
        errors.append("request.json is present but not readable as an intake"
                      if "request.json" in unreadable_files(slug) else "request.json is missing")
    else:
        errors.extend(request_problems(request))

    if not data["profile"]:
        broken = "profile.json" in unreadable_files(slug)
        errors.append("profile.json is present but not readable as a destination profile — "
                      "repair it or re-record it" if broken else "profile.json is missing")
        completion = {"missing": list(profile_mod.REQUIRED_CATEGORIES), "undated": [], "stale": {},
                      "stale_critical": [], "unknown": [], "unparsable": [], "dated_in_the_future": []}
    else:
        completion = profile_mod.completeness(data["profile"])
        for name in completion["missing"]:
            errors.append(f"profile: required category {name} is missing")
        for name in completion["undated"]:
            errors.append(f"profile: {name} has no source or no read date")
        for name in completion.get("unparsable") or []:
            errors.append(f"profile: {name} has a read date nobody can parse — re-read it")
        for name in completion.get("dated_in_the_future") or []:
            errors.append(
                f"profile: {name} is dated in the future — a read that has not happened is not "
                "a fresh read")
        for name in completion["stale_critical"]:
            if name in (completion.get("dated_in_the_future") or []):
                continue  # already reported, and there is no age to print for it
            errors.append(
                f"profile: {name} is past its bound ({completion['stale'].get(name)} days) — re-read it, it decides what the traveller can do"
            )
        for name in completion["unknown"]:
            warnings.append(f"profile: {name} is recorded as unknown — the plan must label it")
        for name, age in completion["stale"].items():
            if name not in completion["stale_critical"]:
                warnings.append(f"profile: {name} is {age} days old — label it in the plan")

    if not data["skeleton"]:
        errors.append("skeleton.json is present but not readable as a skeleton"
                      if "skeleton.json" in unreadable_files(slug) else "skeleton.json is missing")
    else:
        errors.extend(f"skeleton: {p}" for p in skeleton_mod.validate(data["skeleton"]))

    errors.extend(envelope_problems(data["request"], data["options"], data["skeleton"]))

    log: EvidenceLog = data["evidence"]
    if log.broken:
        errors.append(
            f"sources.jsonl has {len(log.broken)} line(s) that are not evidence "
            f"(lines {', '.join(str(n) for n in log.broken[:5])}) — repair the spine before trusting it")
    duplicates = log.duplicate_ids()
    if duplicates:
        # Two lines with one id mean a citation resolves to whichever the reader kept, and
        # the appendix — the section that is complete by construction — is short a line.
        errors.append(
            f"sources.jsonl reuses {len(duplicates)} id(s): {', '.join(duplicates[:5])} — every "
            "fact needs its own line")
    for record in log.all():
        where = f"evidence {record.get('id')}"
        if not record.get("url") and not record.get("source"):
            errors.append(f"{where}: no url and no source — it cannot be cited")
        if not record.get("retrieved_at"):
            errors.append(f"{where}: no retrieved_at")
        else:
            # The references are flat about this ("a stamp dated in the future is an error
            # rather than a fresh read"), and the spine was the one place that never asked:
            # a line read "in 2031" passed a green gate as a fresh fact.
            try:
                read_at = datetime.fromisoformat(str(record["retrieved_at"]).replace("Z", "+00:00"))
            except ValueError:
                errors.append(f"{where}: retrieved_at is not a date — {record['retrieved_at']!r}")
            else:
                if read_at.tzinfo is None:
                    read_at = read_at.replace(tzinfo=UTC)
                if read_at > datetime.now(UTC) + timedelta(minutes=5):
                    errors.append(f"{where}: retrieved_at is in the future "
                                  f"({record['retrieved_at']}) — a read that has not happened")
        historical = bool(record.get("superseded_by") or record.get("superseded_reason"))
        price = record.get("price")
        if price:
            if record.get("status") != "read":
                errors.append(f"{where}: a {record.get('status')} source cannot carry a price")
            for key in ("currency", "as_of"):
                if not price.get(key):
                    errors.append(f"{where}: price is missing {key}")
            for key, value in price.items():
                if isinstance(value, float) and not math.isfinite(value):
                    errors.append(f"{where}: price {key} is not a finite number")
            if not price.get("total_included"):
                # provenance.md rule 5: a price line carries what it includes, or it is
                # labelled as not comparable. The comparison tables are held to this, and
                # so is the spine the tables are built from.
                warnings.append(f"{where}: the price does not say what it includes — label it as not comparable")
            if historical:
                pass
            elif record.get("kind") == "fetched" and not is_fresh(record, "price-fetched"):
                warnings.append(f"{where}: fetched price is past 24 h — re-read or label it")
            elif record.get("kind") == "owner-read" and not is_fresh(record, "price-owner-read"):
                warnings.append(f"{where}: owner-read price is past 72 h — ask for a fresh read")
        else:
            fact = str(record.get("fact") or "").lower()
            # A stamp in the future is an error above; saying it is "past its bound" as well
            # would send the writer to re-read a fact instead of to fix the date.
            ahead = False
            try:
                read_at = datetime.fromisoformat(str(record.get("retrieved_at") or "").replace("Z", "+00:00"))
                ahead = read_at.replace(tzinfo=read_at.tzinfo or UTC) > datetime.now(UTC) + timedelta(minutes=5)
            except ValueError:
                ahead = False
            if (
                not historical
                and fact in ("venue", "advisory", "background")
                and not ahead
                and not is_fresh(record, fact)
            ):
                bound_days = FRESHNESS_HOURS[fact] // 24
                warnings.append(
                    f"{where}: this {fact} fact is past its {bound_days}-day bound — re-read it or label it")
        if record.get("status") == "blocked" and not historical:
            warnings.append(f"{where}: blocked read ({record.get('source')}) — the plan must show it as blocked")

    known_ids = {r["id"] for r in log.all()}
    referenced: set[str] = set()

    def resolve(entry: dict | None, where: str) -> None:
        ids = _ids(entry)
        if not ids:
            errors.append(f"{where}: no evidence id")
            return
        for rid in ids:
            referenced.add(rid)
            if rid not in known_ids:
                errors.append(f"{where}: evidence id {rid} does not exist")

    options = data["options"]
    alternatives = _list(_dict(options).get("alternatives"))
    if not isinstance(options, dict) or not alternatives:
        errors.append("options.json is present but not readable as a shortlist"
                      if "options.json" in unreadable_files(slug)
                      else "options.json: no alternatives recorded")
    elif not all(isinstance(alt, dict) for alt in alternatives):
        errors.append("options.json: every alternative must be an object")
    elif len(alternatives) < 2:
        # Two to four alternatives is the checkpoint the intake promises: one option is a
        # decision already taken, and `compare` refuses to rank it.
        errors.append(
            "options.json: a shortlist of one is not a choice — record 2 to 4 alternatives "
            "(references/intake.md)"
        )
    else:
        for index, alt in enumerate(alternatives):
            where = f"option {alt.get('id') or index}"
            total = alt.get("total")
            if not total:
                errors.append(f"{where}: no total cost")
            _check_price((total or {}).get("price") if isinstance(total, dict) else total, where, errors)
            resolve(alt, where)

    plan = data["plan"]
    if not isinstance(plan, dict):
        errors.append("plan.json is present but not readable as a plan"
                      if "plan.json" in unreadable_files(slug) else "plan.json is missing")
    else:
        days = plan.get("days")
        if _wrong_type(days, list, "plan: days", errors):
            days = []
        days = _list(days)
        if not days:
            errors.append("plan: no days")
        if not all(isinstance(day, dict) for day in days):
            errors.append("plan: every day must be an object")
            days = [day for day in days if isinstance(day, dict)]
        dates = {str(d.get("date")) for d in days}
        for day in days:
            where = f"day {day.get('date')}"
            variants = day.get("variants")
            if _wrong_type(variants, dict, f"{where}: variants", errors):
                variants = {}
            variants = _dict(variants)
            for key in VARIANT_KEYS:
                if not _list(_dict(variants.get(key)).get("items")):
                    errors.append(f"{where}: no {key} variant")
            alternate = day.get("weather_alternate")
            if _wrong_type(alternate, dict, f"{where}: weather_alternate", errors):
                alternate = {}
            alternate = _dict(alternate)
            if not alternate:
                errors.append(f"{where}: no weather alternate")
            else:
                swap = alternate.get("swaps_with")
                if swap and str(swap) not in dates:
                    errors.append(f"{where}: weather alternate swaps with {swap}, which is not a day in the plan")
            for key in VARIANT_KEYS:
                for item in _list(_dict(variants.get(key)).get("items")):
                    if not isinstance(item, dict):
                        errors.append(f"{where}/{key}: every item must be an object")
                        continue
                    name = item.get("name", "?")
                    resolve(item, f"{where}/{key}/{name}")
                    cost = item.get("cost")
                    if _wrong_type(cost, dict, f"{where}/{key}/{name}: cost", errors):
                        cost = {}
                    cost = _dict(cost)
                    if cost and not (cost.get("currency") and cost.get("as_of")):
                        errors.append(f"{where}/{key}/{name}: cost needs currency and as_of")
                    if not isinstance(item.get("booking", {}), dict):
                        errors.append(f"{where}/{key}/{name}: booking must be an object, not prose")
                    if item.get("unverified"):
                        warnings.append(f"{where}/{key}/{name}: unverified — the artifact must carry the label")
        _check_rich_schedule(plan, request or {}, days, resolve, errors, warnings)
        legs = plan.get("legs")
        if _wrong_type(legs, list, "plan: legs", errors):
            legs = []
        for leg in _list(legs):
            if not isinstance(leg, dict):
                errors.append("plan: every leg must be an object")
                continue
            where = f"leg {leg.get('from')} -> {leg.get('to')}"
            if not leg.get("tz_offset"):
                errors.append(f"{where}: no time zone offset")
            if not leg.get("arrival_date"):
                errors.append(f"{where}: no arrival date (an overnight leg lands on a different day)")
            if leg.get("price"):
                _check_price(leg["price"], where, errors)
        budget = plan.get("budget")
        if _wrong_type(budget, dict, "plan: budget", errors):
            budget = {}
        budget = _dict(budget)
        budget_total = budget.get("total")
        # _check_price is applied to option totals and leg prices; the headline total of
        # the whole plan was checked for truthiness alone, so a string passed the gate and
        # then crashed the renderer, and a currency-less total printed as a bare number.
        if not isinstance(budget_total, dict) or not budget_total:
            errors.append("plan: the budget total must be an object with an amount and a currency")
        else:
            for key in ("amount", "currency"):
                if budget_total.get(key) in (None, ""):
                    errors.append(f"plan: the budget total is missing {key}")
            # The line branch has always refused a non-number; the total — the number every
            # other line is read against — was checked for presence only, so prose (and a
            # boolean) passed and the page printed it as a sum of the lines.
            amount = budget_total.get("amount")
            if not isinstance(amount, (int, float)) or isinstance(amount, bool):
                errors.append("plan: the budget total amount must be a number")
            elif isinstance(amount, float) and not math.isfinite(amount):
                errors.append("plan: the budget total amount is not a finite number")
        chosen = plan.get("chosen")
        if _wrong_type(chosen, dict, "plan: chosen", errors):
            chosen = {}
        chosen = _dict(chosen)
        if len(alternatives) >= 2 and not chosen:
            errors.append(
                "plan: no chosen alternative is recorded — a shortlist is a checkpoint, not "
                "decoration (trip.py compare <slug> --choose <id> --why \"...\")")
        if chosen:
            # Ids are stringified: a list where an id belongs is unhashable, and building a
            # set of them raised `TypeError: unhashable type: 'list'` out of the gate.
            known = {str(alt.get("id")) for alt in alternatives if isinstance(alt, dict)}
            if str(chosen.get("id")) not in known:
                errors.append(f"plan: the chosen alternative {chosen.get('id')!r} is not in options.json")
            if not str(chosen.get("why") or "").strip():
                errors.append("plan: the chosen alternative says nothing about why")
            if not chosen.get("total"):
                errors.append("plan: the chosen alternative has no total recorded")
        if not str(budget.get("unknown_spend") or "").strip():
            errors.append("plan: budget has no unknown_spend line — state what cannot be known")
        lines = budget.get("lines")
        if _wrong_type(lines, list, "plan: budget lines", errors):
            lines = []
        for index, line in enumerate(_list(lines)):
            if not isinstance(line, dict):
                errors.append(f"budget line {index + 1}: must be an object")
                continue
            where = f"budget line {index + 1} ({line.get('category')})"
            if not line.get("category"):
                errors.append(f"{where}: no category")
            if not line.get("currency"):
                errors.append(f"{where}: no currency")
            # One number per line, and the number is the point: a line with a label and no
            # amount used to pass, and printed in the artifact as a bare currency code.
            if not isinstance(line.get("amount"), (int, float)) or isinstance(line.get("amount"), bool):
                errors.append(f"{where}: no amount — a budget line is a number with a label")
            elif isinstance(line["amount"], float) and not math.isfinite(line["amount"]):
                errors.append(f"{where}: the amount is not a finite number")
            total_currency = budget_total.get("currency") if isinstance(budget_total, dict) else None
            if total_currency and line.get("currency") and line["currency"] != total_currency:
                # budget.md: never mix currencies in one total. A JPY line inside a EUR
                # total adds yen to euros and reports a number that means nothing.
                errors.append(
                    f"{where}: {line['currency']} inside a {total_currency} total — convert it and "
                    "record the rate, or state the line in the trip's own currency")
            ids = _ids(line)
            if ids:
                resolve(line, where)
            elif not line.get("estimate"):
                errors.append(f"{where}: needs evidence ids, or estimate: true with a basis")
            elif not str(line.get("basis") or "").strip():
                errors.append(f"{where}: an estimate needs a basis")
        for index, pitch_entry in enumerate(_list(plan.get("pitch"))):
            if not isinstance(pitch_entry, dict):
                errors.append(f"pitch {index + 1}: must be an object")
                continue
            where = f"pitch {index + 1}"
            if not str(pitch_entry.get("sentence") or "").strip():
                errors.append(f"{where}: empty sentence")
            resolve(pitch_entry, where)
        customization = plan.get("customization")
        if customization is not None:
            if _wrong_type(customization, dict, "plan: customization", errors):
                customization = {}
            choices = _list(_dict(customization).get("choices"))
            if len(choices) > 6:
                errors.append("plan: customization has more than 6 choices")
            for index, choice in enumerate(choices):
                if not isinstance(choice, dict):
                    errors.append(f"customization choice {index + 1}: must be an object")
                    continue
                where = f"customization choice {index + 1}"
                for key in ("topic", "choice", "why"):
                    if not str(choice.get(key) or "").strip():
                        errors.append(f"{where}: {key} is required")
        dependencies = plan.get("dependencies")
        if dependencies is not None:
            if _wrong_type(dependencies, list, "plan: dependencies", errors):
                dependencies = []
            if len(dependencies) > 32:
                errors.append("plan: dependencies has more than 32 entries")
            for index, dependency in enumerate(dependencies):
                if not isinstance(dependency, dict):
                    errors.append(f"dependency {index + 1}: must be an object")
                    continue
                where = f"dependency {index + 1} ({dependency.get('name') or '?'})"
                for key in ("name", "provider", "why", "next_action"):
                    if not str(dependency.get(key) or "").strip():
                        errors.append(f"{where}: {key} is required")
                for key, allowed in (
                    ("kind", {"account", "registration", "contact", "booking", "support"}),
                    ("status", {"not_needed", "needed", "registered", "verified", "blocked"}),
                    ("owner", {"traveller", "agent"}),
                ):
                    value = str(dependency.get(key) or "")
                    if value not in allowed:
                        errors.append(f"{where}: {key} must be one of {sorted(allowed)}")
                url = str(dependency.get("url") or "")
                if url:
                    problem = _public_https_problem(url)
                    if problem:
                        errors.append(f"{where}: url {problem}")
                if _ids(dependency):
                    resolve(dependency, where)

    full_mode = full_comparison.is_full(options, plan, request)
    _check_culture_guides(
        plan or {},
        data["skeleton"] or {},
        full_mode=full_mode,
        resolve=resolve,
        errors=errors,
        warnings=warnings,
    )
    stays_path = dir_for(slug) / "stays.json"
    stays_data = None
    if full_mode and not stays_path.is_file():
        errors.append(
            "stays.json is missing — complete trip plans need one or more city stay "
            "comparisons with hotel, rental, hostel or other available types"
        )
    if stays_path.is_file():
        try:
            stays_data = json.loads(stays_path.read_text(encoding="utf-8"), parse_constant=_no_non_finite)
        except (OSError, ValueError):
            errors.append("stays.json exists but is not readable JSON — repair it or re-run `trip.py stay`")
            stays_data = None
        if stays_data is not None and not isinstance(stays_data, dict):
            errors.append("stays.json must be a JSON object")
        elif isinstance(stays_data, dict):
            versioned = (
                stays_data.get("stays") if isinstance(stays_data.get("stays"), list)
                else stays_data.get("groups") if isinstance(stays_data.get("groups"), list)
                else None
            )
            groups = versioned if versioned is not None else [stays_data]
            if versioned is not None and not groups:
                errors.append("stays.json has no city stay comparisons")
            seen_stay_groups: set[tuple[str, str, int]] = set()
            for group_index, group in enumerate(groups):
                if not isinstance(group, dict):
                    errors.append(f"stays[{group_index}] must be an object")
                    continue
                group_where = f"stays[{group_index}]" if versioned is not None else "stays"
                city = str(group.get("city") or group.get("place") or "").strip()
                if versioned is not None and not city:
                    errors.append(f"{group_where}: city is missing")
                nights = group.get("nights")
                if versioned is not None and (not isinstance(nights, int) or isinstance(nights, bool) or nights < 1):
                    errors.append(f"{group_where}: nights must be a positive whole number")
                if city and isinstance(nights, int):
                    signature = (str(group.get("plan_id") or ""), city.casefold(), nights)
                    if signature in seen_stay_groups:
                        errors.append(
                            f"{group_where}: duplicate stay comparison for "
                            f"{group.get('plan_id') or 'any plan'} / {city} / {nights} nights"
                        )
                    seen_stay_groups.add(signature)
                candidates = _list(group.get("candidates"))
                if not candidates:
                    errors.append(f"{group_where}: no candidates")
                elif versioned is not None:
                    if len(candidates) < 3:
                        errors.append(
                            f"{group_where}: compare at least three accommodation options"
                        )
                    kinds = {
                        str(_dict(candidate).get("kind") or "").strip()
                        for candidate in candidates if isinstance(candidate, dict)
                    }
                    kinds.discard("")
                    if len(kinds) < 2:
                        errors.append(
                            f"{group_where}: compare at least two accommodation types — "
                            "for example a hotel, rental/private room and hostel"
                        )
                for candidate_index, candidate in enumerate(candidates):
                    candidate_where = f"{group_where}/candidate {candidate_index + 1}"
                    if not isinstance(candidate, dict):
                        errors.append(f"{candidate_where}: must be an object")
                        continue
                    total = candidate.get("total")
                    if not isinstance(total, (int, float)) or isinstance(total, bool):
                        errors.append(f"{candidate_where}: total must be a number")
                    resolve(candidate, candidate_where)
                    for key in ("url", "book_url", "terms_url"):
                        value = candidate.get(key)
                        if value and not str(value).startswith(("http://", "https://")):
                            errors.append(f"{candidate_where}: {key} must be public http(s)")
                    if candidate.get("image"):
                        image = _dict(candidate.get("image"))
                        if not isinstance(candidate.get("image"), dict):
                            errors.append(f"{candidate_where}: image must be an object")
                        elif not str(image.get("url") or image.get("source_url") or "").startswith(
                            ("http://", "https://")
                        ):
                            errors.append(
                                f"{candidate_where}: image needs a public http(s) listing link"
                            )
                        elif not str(image.get("alt") or "").strip():
                            errors.append(f"{candidate_where}: image needs alt text")
                choice = _dict(group.get("choice"))
                if choice:
                    resolve(choice, f"{group_where}/choice")
            if full_mode and versioned is not None and groups:
                alternatives = [
                    alt for alt in _list(_dict(options).get("alternatives"))
                    if isinstance(alt, dict)
                ]
                use_plan_ids = all(str(group.get("plan_id") or "").strip() for group in groups)
                provided = {
                    (
                        str(group.get("plan_id") or "") if use_plan_ids else "",
                        str(group.get("city") or group.get("place") or "").casefold(),
                        int(group.get("nights") or 0),
                    )
                    for group in groups if isinstance(group, dict)
                }
                required: set[tuple[str, str, int]] = set()
                for alt in alternatives:
                    plan_id = str(alt.get("id") or "")
                    route = _dict(alt.get("route"))
                    for stop in _list(route.get("stops")):
                        if not isinstance(stop, dict):
                            continue
                        required.add((
                            plan_id if use_plan_ids else "",
                            str(stop.get("place") or "").casefold(),
                            int(stop.get("nights") or 0),
                        ))
                missing = sorted(required - provided)
                if missing:
                    formatted = ", ".join(
                        f"{plan_id + ' / ' if plan_id else ''}{city} / {nights}n"
                        for plan_id, city, nights in missing
                    )
                    errors.append(
                        f"stays.json: missing accommodation comparisons for {formatted}"
                    )

    if full_mode:
        for alt in _list(_dict(options).get("alternatives")):
            if not isinstance(alt, dict):
                continue
            referenced.update(_ids(alt))
            for key in ("highlights", "providers"):
                for entry in _list(alt.get(key)):
                    if isinstance(entry, dict):
                        referenced.update(_ids(entry))
            for city in _list(alt.get("cities")):
                if not isinstance(city, dict):
                    continue
                referenced.update(_ids(city))
                for nearby in _list(city.get("nearby")):
                    if isinstance(nearby, dict):
                        referenced.update(_ids(nearby))
                for activity in _list(city.get("activities")):
                    if isinstance(activity, dict):
                        referenced.update(_ids(activity))
        research = _dict(_dict(plan).get("research"))
        for entry in _dict(research.get("coverage")).values():
            if isinstance(entry, dict):
                referenced.update(_ids(entry))
        for provider in _list(research.get("providers")):
            if isinstance(provider, dict):
                referenced.update(_ids(provider))

    # The destination profile cites a source URL in each category rather than carrying
    # evidence ids. Those are still citations: a plug, visa, emergency-number or climate
    # line used by the profile must not be reported as an uncited current fact.
    profile_urls = {
        str(entry.get("url") or "").strip()
        for entry in _dict(_dict(data["profile"]).get("categories")).values()
        if isinstance(entry, dict) and str(entry.get("url") or "").strip()
    }
    if profile_urls:
        for record in data["evidence"].all():
            if str(record.get("url") or "").strip() in profile_urls:
                referenced.add(str(record.get("id")))

    errors.extend(full_comparison.problems(options, plan, request, known_ids))

    unused = sorted(known_ids - referenced)
    historical_unused = {
        str(record.get("id"))
        for record in data["evidence"].all()
        if record.get("superseded_by") or record.get("superseded_reason")
    }
    current_unused = [rid for rid in unused if rid not in historical_unused]
    if current_unused:
        warnings.append(
            f"{len(current_unused)} evidence line(s) are not referenced: "
            f"{', '.join(current_unused[:5])}"
        )

    if (dir_for(slug) / "PARTIAL.md").is_file():
        # A partial record left by an earlier run is not this plan's state, and nothing used
        # to say so: `retention` reported it, and a reader saw "stopped at its limit" over a
        # plan that had since finished.
        warnings.append(
            "a PARTIAL.md is in the workspace — some earlier run stopped at its wall-clock "
            "limit; `trip.py clock <slug> --new-run` starts a fresh window and keeps the old "
            "record as PARTIAL-<date>.md")

    return {
        "slug": slug,
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "counts": {
            "evidence": len(known_ids),
            "alternatives": len(_list(_dict(options).get("alternatives"))),
            "days": len(_list(_dict(plan).get("days"))),
            "nights": skeleton_mod.nights_total(data["skeleton"] or {}),
            "comparison_mode": _dict(_dict(options).get("comparison")).get("mode", "totals"),
            "historical_evidence": len(historical_unused),
            "current_unused_evidence": current_unused,
        },
        "note": "ok means complete, cited and labelled — not that any fact is true.",
    }


def status(slug: str) -> dict:
    data = load(slug)
    base = data["dir"]
    return {
        "slug": slug,
        "dir": str(base),
        "files": {name: (base / name).is_file() for name in JSON_FILES},
        "profile_ok": bool(data["profile"]) and profile_mod.completeness(data["profile"])["ok"],
        "skeleton": skeleton_mod.summary(data["skeleton"] or {}),
        "evidence": len(data["evidence"].all()),
        "cards": len(list((base / "cards").glob("*.json"))) if (base / "cards").is_dir() else 0,
    }
