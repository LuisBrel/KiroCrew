"""Exam-date planner (R17 K13 G8): an exam date per course and a daily plan from today to the exam day.

Not the session-folders planner of ``mcp/conductor.py``: this one plans study days, nothing else.

Store: ``<app data>/tutor/exam-dates.json`` -- ``{course_id: {exam_date, set_at}}``, atomic writes under
``practice.STORE_LOCK``. Everything else is read, never written:

* units and sections from the course's study guide (``practice.guide``); a section counts as covered once
  it has a practice answer (``practice.card_events``) or a timed study session (``study_timer``), and a
  unit is left while any of its sections is not covered;
* the reviews of each day from the spaced-repetition schedule (``practice.due_forecast``, which replays
  ``practice.sm2``), including the cards of the units the plan schedules; cards already overdue are
  reviewed today and shown as the overdue load;
* the daily budget from ``study_timer`` prefs (weekly target / 7, else ``DEFAULT_DAY_MINUTES``) and the
  minutes per section from the person's own ``plan_minutes_per_topic`` (else ``DEFAULT_SECTION_MINUTES``);
* the topics to review first from ``tutor_engine`` weak scores (the guide's topics scored on practice data,
  plus the learning record when a hub is given).

Spread: the units left go one every ``spacing_days`` days from today, the same step for all, chosen so the
last one lands before the final ``REVIEW_DAYS`` review-only days (the eve and the exam day). More units
than learning days put several on one day and the plan is ``crowded``. A day whose minutes pass the budget
is ``over``; ``overload`` names how many and the worst. Nothing here certifies readiness.
"""
from __future__ import annotations

import re
from datetime import date

import practice
import pz_readiness
import study_timer

SCHEMA = "learning-hub.exam-dates/v1"
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
MAX_DAYS_AHEAD = 366
REVIEW_DAYS = 2                 # the eve and the exam day: review only, no new unit
DEFAULT_DAY_MINUTES = 120       # the budget when no weekly target is set
DEFAULT_SECTION_MINUTES = 25    # one 25-minute focus block per section when no plan minutes are set
REVIEW_MINUTES = 0.5            # per review card
FOCUS_TOPICS = 3
MAX_STORE_BYTES = 64 * 1024
ASSUMPTIONS = (
    "A section counts as covered once it has a quiz or flashcard answer or a timed study session.",
    f"Each review card takes about {REVIEW_MINUTES:g} minute, and every review is answered right on its day "
    f"(the spaced-repetition schedule then moves it further out).",
    f"The last {REVIEW_DAYS} days before the exam, the exam day included, hold reviews only.",
)


def store_path():
    return practice.tutor_root() / "exam-dates.json"


def _read() -> dict:
    with practice.STORE_LOCK:
        data = practice.read_json(store_path(), MAX_STORE_BYTES)
    if data is None:
        return {"schema": SCHEMA, "courses": {}}
    if not isinstance(data, dict) or not isinstance(data.get("courses"), dict):
        raise ValueError(f"{store_path().name} is not an exam-date file")
    return data


def parse_date(value) -> date:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        raise ValueError("exam_date must be a date written YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("exam_date is not a real calendar date") from None


def _today(moment) -> date:
    return practice.local_day(moment.timestamp())


def exam_date(course_id):
    """The stored exam date of a course (``YYYY-MM-DD``), or None."""
    course = practice.check_course(course_id)
    row = _read()["courses"].get(course)
    value = row.get("exam_date") if isinstance(row, dict) else None
    return value if isinstance(value, str) and DATE_RE.fullmatch(value) else None


def set_exam_date(course_id, value, *, now=None) -> dict:
    """Store (or, with None, clear) a course's exam date. A past date or one more than a year out is refused."""
    course = practice.check_course(course_id)
    moment = practice.as_datetime(now)
    day = None
    if value is not None:
        day, today = parse_date(value), _today(moment)
        if day < today:
            raise ValueError("That exam date is in the past. Choose today or a later day.")
        if (day - today).days > MAX_DAYS_AHEAD:
            raise ValueError(f"Choose an exam date at most {MAX_DAYS_AHEAD} days from today.")
    with practice.STORE_LOCK:  # read-modify-write, as practice.save_set
        data = _read()
        if day is None:
            data["courses"].pop(course, None)
        else:
            data["courses"][course] = {"exam_date": day.isoformat(), "set_at": practice.iso(moment)}
        practice.atomic_write_json(store_path(), data)
    return {"status": "cleared" if day is None else "saved", "course_id": course,
            "exam_date": day.isoformat() if day else None}


# ------------------------------------------------------------------ inputs

def _covered(course):
    """(topic ids with a practice answer or a timed study session, notes)."""
    topics = {e.get("topic_id") for e in practice.card_events(course) if e.get("topic_id")}
    notes = []
    try:
        for entry in study_timer.read_entries(course_id=course):
            if entry.get("kind") == "session" and entry.get("topic_id") and (entry.get("counted_seconds") or 0) > 0:
                topics.add(entry["topic_id"])
    except ValueError as exc:  # tutor_engine's rule: a ledger that cannot be read is named, practice still counts
        notes.append(f"Study ledger not read ({exc}); only practice answers count as covered.")
    return topics, notes


def _units_left(course, index, covered) -> list:
    """The guide's units with a section not covered yet, in guide order, with the cards they bring."""
    rows = []
    for unit in index["units"]:
        if pz_readiness.is_foundation_unit(unit):
            continue
        if unit["sections"]:
            sections = [s for s in unit["sections"] if s["topic_id"] not in covered]
            if not sections:
                continue
            items = [i for s in sections for i in s["quiz"] + s["cards"]]
        else:
            if unit["topic_id"] in covered:
                continue
            sections, items = [], []
        items += unit["quiz"] + unit["cards"]
        rows.append({"unit_id": unit["id"], "number": unit["number"], "title": unit["title"],
                     "scope": f"unit:{unit['id']}", "sections_left": max(1, len(sections)),
                     "first_section": {"id": sections[0]["id"], "title": sections[0]["title"]} if sections else None,
                     "cards": sorted({practice.card_id_for(course, i["item_id"]) for i in items})})
    return rows


def _spread(n, window):
    """(day offsets for *n* units over the first *window* days, the step or None when several share a day)."""
    if n == 0:
        return [], None
    if n == 1:
        return [0], None
    if n <= window:
        step = max(1, min(-(-window // n), (window - 1) // (n - 1)))
        return [k * step for k in range(n)], step
    return [k * window // n for k in range(n)], None


def _budget():
    prefs = study_timer.read_prefs()
    weekly, per = prefs.get("weekly_goal_minutes"), prefs.get("plan_minutes_per_topic")
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0  # noqa: E731
    budget = {"minutes": max(1, round(weekly / 7)), "source": "weekly-target"} if number(weekly) \
        else {"minutes": DEFAULT_DAY_MINUTES, "source": "default"}
    section = {"minutes": int(per), "source": "plan"} if number(per) \
        else {"minutes": DEFAULT_SECTION_MINUTES, "source": "default"}
    return budget, section


def _focus(course, index, moment, hub) -> list:
    """The weakest topics (tutor_engine weak scores), for the review days: the guide's topics scored on
    practice data, then the learning record's when *hub* is given, which win (practice.mixed_set's rule)."""
    import tutor_engine  # here, not at the top: tutor_engine imports practice, as practice._mix_scores does
    cfg, _ = tutor_engine.load_config()
    topics = {}
    for unit in index["units"]:
        for section in unit["sections"] or [unit]:
            if section.get("topic_id"):
                topics.setdefault(section["topic_id"], section["title"] or section["number"] or "")
    sources = [practice._GuideTopics([{"id": t, "title": title} for t, title in topics.items()])]
    if hub is not None:
        sources.append(hub)
    rows = {}
    for source in sources:
        for row in tutor_engine.assess_course(source, course, cfg, moment)["topics"]:
            if row["ranked"]:
                rows[row["topic_id"]] = {"topic_id": row["topic_id"], "title": row["title"], "label": row["label"],
                                         "score": row["score"], "practice_scope": row.get("practice_scope")}
            else:
                rows.pop(row["topic_id"], None)
    return sorted(rows.values(), key=lambda r: -r["score"])[:FOCUS_TOPICS]


# -------------------------------------------------------------------- plan

def build(course_id, *, now=None, hub=None, package=None, root=None) -> dict:
    """The daily plan from today to the stored exam date.

    ``status`` is ``ready``, ``no-exam-date``, ``exam-passed`` (the stored date is behind today) or
    ``not-available`` (the course has no study guide). A ready plan has one row per day, today first and the
    exam day last: ``new_units`` (each with its first section and minutes), ``reviews`` (overdue included
    today), ``overdue``, ``minutes``, ``review_only``, ``exam_day`` and ``over`` (minutes > the budget).
    """
    course = practice.check_course(course_id)
    moment = practice.as_datetime(now)
    today = _today(moment)
    stored = exam_date(course)
    base = {"course_id": course, "exam_date": stored, "today": today.isoformat(), "days": []}
    if stored is None:
        return {**base, "status": "no-exam-date"}
    exam = date.fromisoformat(stored)
    if exam < today:
        return {**base, "status": "exam-passed", "days_left": (exam - today).days}
    index = practice.guide(course, package=package, root=root)
    if index["state"] != "ready":
        return {**base, "status": "not-available", "detail": index.get("detail")}
    syllabus_units = [u for u in index["units"] if not pz_readiness.is_foundation_unit(u)]
    if not syllabus_units:
        return {**base, "status": "not-available",
                "detail": "Syllabus units for this course are not available for exam planning yet."}
    covered, notes = _covered(course)
    left = _units_left(course, index, covered)
    n_days = (exam - today).days + 1
    review_days = min(REVIEW_DAYS, n_days - 1) if left else n_days
    window = n_days - review_days
    offsets, step = _spread(len(left), window)
    learn = {}
    for unit, day in zip(left, offsets):
        learn.setdefault(day, []).extend(unit["cards"])
    forecast = practice.due_forecast(course, n_days, now=moment, learn=learn)
    budget, section = _budget()
    days = []
    for day in range(n_days):
        units = [{**{k: v for k, v in unit.items() if k != "cards"}, "cards": len(unit["cards"]),
                  "minutes": unit["sections_left"] * section["minutes"]}
                 for unit, at in zip(left, offsets) if at == day]
        reviews = forecast["days"][day]
        minutes = sum(u["minutes"] for u in units) + round(reviews * REVIEW_MINUTES)
        days.append({"date": date.fromordinal(today.toordinal() + day).isoformat(), "offset": day,
                     "new_units": units, "reviews": reviews, "overdue": forecast["overdue"] if day == 0 else 0,
                     "minutes": minutes, "review_only": day >= window, "exam_day": day == n_days - 1,
                     "over": minutes > budget["minutes"]})
    over = [d for d in days if d["over"]]
    worst = max(over, key=lambda d: (d["minutes"], -d["offset"])) if over else None
    return {**base, "status": "ready", "days_left": n_days - 1,
            "units": {"total": len(syllabus_units), "left": len(left), "covered": len(syllabus_units) - len(left)},
            "spacing_days": step, "review_days": review_days, "crowded": len(left) > window,
            "budget": budget, "section_minutes": section, "review_minutes_per_card": REVIEW_MINUTES,
            "overdue": {"cards": forecast["overdue"]}, "days": days,
            "overload": {"count": len(over), "dates": [d["date"] for d in over], "budget": budget["minutes"],
                         "worst": {"date": worst["date"], "minutes": worst["minutes"]}} if over else None,
            "focus": _focus(course, index, moment, hub), "notes": notes, "assumptions": list(ASSUMPTIONS)}
