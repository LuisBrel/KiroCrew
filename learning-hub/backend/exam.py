"""Timed mock exams (R17 K12, gap G4): an exam-shaped paper, a server-held deadline, a per-unit report.

The paper is the accepted mixed draw (``practice.mixed_set``, K10 G3): quiz items across the topics the
learner has already practised on their own, interleaved, leaning on the weak ones. It is laid out as a
blueprint shaped like ``learning-protocol/templates/assessment-blueprint.json`` (read-only; a built-in
copy of its shape is used when the template is absent), with ``assessment_type`` "mock-exam".

Rules this module keeps:

* The deadline is the server's. ``start`` stamps ``started_at``/``deadline_at`` from its own clock and no
  route takes a time field. ``submit`` is accepted up to ``deadline + GRACE_SECONDS`` (the auto-submit's
  round trip) and refused after it; a paper never handed in closes as ``expired`` on its next read.
* Before the hand-in the client gets the prompts and the choices only: no answer, no correct choice, no
  hint (hint policy "none during scored attempt") and no topic (telling the topics apart is part of the
  practice, interleaving-policy.md "require identification").
* Grading: a choice item with a known correct choice is marked by the server; a blank is a miss; any other
  typed answer waits to be marked with ``mark``. The UI checks a typed number with quiz.mjs's one number
  parser (``by="number"``) and the learner marks the rest against the model answer (``by="self"``).
* Every graded answer is ``practice.review(card_id, grade, set_id=<the paper's mix set>)``: a quiz review
  of the item's own topic (K5 B8). A miss is a review fail, so the card comes back sooner (SM-2) and the
  topic's ``miss_rate`` in tutor_engine rises.
* A handed-in paper counts as study (``study_timer.record_exam``, reason ``exam``). An expired paper files
  nothing and counts nothing.

Store: ``<app data>/tutor/exams/<course_id>.json``, written atomically under ``practice.STORE_LOCK``; the
newest ``KEEP`` papers per course are kept.
"""
from __future__ import annotations

import copy
import hashlib
import logging
import math
import re
import sqlite3
import uuid
from datetime import timedelta
from pathlib import Path

import practice
import study_timer
import tutor_decisions
from course_catalog import COURSES

EXAM_SCHEMA = "learning-hub.mock-exam/v1"
EXAM_RE = re.compile(r"^ex-[0-9a-f]{20}$")
TITLE = "Mock exam"
SIZE = 10
MINUTES_PER_ITEM = 2
MINUTES_MIN, MINUTES_MAX = 1, 180
GRACE_SECONDS = 30
KEEP = 20
_LOGGER = logging.getLogger(__name__)
MAX_EXAMS_BYTES = 8 * 1024 * 1024
MAX_RESPONSE = 4000
RIGHT, MISS = 4, 1                                   # the grades a server-marked answer files
MARKS = {"right": 4, "partly": 2, "wrong": 1}        # the grades a learner or the number check gives
MARKED_BY = ("number", "self")
HINT_POLICY = "none during scored attempt"
#: The shape of learning-protocol/templates/assessment-blueprint.json, used when the template is absent.
BLUEPRINT_SHAPE = {
    "schema_version": "1.0", "assessment_id": "replace-me", "assessment_type": "mastery", "topic_ids": [],
    "outcomes": [], "permitted_support": [], "time_limit_minutes": None,
    "items": [{"id": "item-1", "outcome_id": "", "evidence_stage": "independent-execution", "prompt": "",
               "answer_or_rubric": {}, "hint_policy": HINT_POLICY, "source_locators": [], "exposure_count": 0}],
    "decision_rule": {"critical_errors_block": True, "minimum_dimensions": {}}, "retention_delay_days": 7,
}


# ------------------------------------------------------------------ storage

def exams_path(course: str) -> Path:
    return practice.tutor_root() / "exams" / f"{course}.json"


def _read(course):
    data = practice.read_json(exams_path(course), MAX_EXAMS_BYTES)
    if data is None:
        return {"schema": EXAM_SCHEMA, "course_id": course, "exams": {}}
    if not isinstance(data, dict) or not isinstance(data.get("exams"), dict):
        raise ValueError(f"{exams_path(course).name} is not a mock-exam file")
    return data


def _write(course, data) -> None:
    practice.atomic_write_json(exams_path(course), data)


def _check_id(exam_id) -> str:
    if not isinstance(exam_id, str) or not EXAM_RE.fullmatch(exam_id):
        raise ValueError("Invalid exam id")
    return exam_id


def _locate(exam_id):
    """(course, store, record) holding *exam_id*; call with STORE_LOCK held."""
    for course in COURSES:
        if exams_path(course).is_file():
            data = _read(course)
            if exam_id in data["exams"]:
                return course, data, data["exams"][exam_id]
    raise KeyError("Unknown mock exam")


def find(exam_id):
    """(course, stored record) of a mock exam, answers included -- server side only."""
    with practice.STORE_LOCK:
        course, _, record = _locate(_check_id(exam_id))
    return course, copy.deepcopy(record)


def _deadline(record) -> float:
    return study_timer.parse_iso(record["deadline_at"])


def _close_expired(record, moment) -> bool:
    """A running paper past its deadline plus the grace closes as expired. True when it changed."""
    if record.get("status") == "running" and moment.timestamp() > _deadline(record) + record["grace_seconds"]:
        record["status"] = "expired"
        record["closed_at"] = practice.iso(moment)
        return True
    return False


def _running(data, moment):
    """(the course's running paper or None, whether any paper was closed as expired)."""
    changed, running = False, None
    for record in data["exams"].values():
        changed = _close_expired(record, moment) or changed
        if record.get("status") == "running":
            running = record
    return running, changed


# ---------------------------------------------------------------- blueprint

def blueprint_template(root=None) -> dict:
    """learning-protocol/templates/assessment-blueprint.json (read-only), else BLUEPRINT_SHAPE."""
    root = practice.protocol_root(root)
    path = Path(root) / "templates" / "assessment-blueprint.json" if root is not None else None
    try:
        data = practice.read_json(path, 256 * 1024) if path is not None else None
    except (ValueError, OSError):
        data = None
    usable = isinstance(data, dict) and isinstance(data.get("items"), list) and data["items"] \
        and isinstance(data["items"][0], dict)
    return copy.deepcopy(data if usable else BLUEPRINT_SHAPE)


def _blueprint(template, exam_id, items, minutes, exposures) -> dict:
    shape = template["items"][0]
    blueprint = {key: value for key, value in template.items() if key != "items"}
    blueprint.update(assessment_id=exam_id, assessment_type="mock-exam", outcomes=[], permitted_support=[],
                     topic_ids=list(dict.fromkeys(i["topic_id"] for i in items if i.get("topic_id"))),
                     time_limit_minutes=minutes)
    rows = []
    for item in items:
        rubric = {"answer": item.get("answer") or ""}
        choices = item.get("choices")
        correct = item.get("correct")
        asm = item.get("assessment")
        if not choices and isinstance(asm, dict) and asm.get("type") == "single_choice":
            opts = asm.get("options")
            if isinstance(opts, list):
                choices = [o.get("text", "") if isinstance(o, dict) else str(o) for o in opts]
            correct = asm.get("correct")
        if choices and type(correct) is int and 0 <= correct < len(choices):
            rubric["choices"] = list(choices)
            rubric["correct"] = correct
        rows.append({**copy.deepcopy(shape), "id": item["card_id"], "outcome_id": item.get("topic_id") or "",
                     "evidence_stage": shape.get("evidence_stage") or "independent-execution",
                     "prompt": item["prompt"], "answer_or_rubric": rubric, "hint_policy": HINT_POLICY,
                     "source_locators": [item["item_id"]], "exposure_count": exposures.get(item["card_id"], 0)})
    blueprint["items"] = rows
    return blueprint


def _rubric(record) -> dict:
    return {row["id"]: row for row in record["blueprint"]["items"]}


# --------------------------------------------------------------- the views

def public(record, moment) -> dict:
    """What the client may see. While the paper runs: prompts and choices only, never an answer."""
    view = {key: record[key] for key in ("exam_id", "course_id", "status", "title", "started_at", "deadline_at",
                                         "time_limit_minutes", "grace_seconds", "count")}
    view["source"] = record.get("source") or "mixed"
    if view["source"] == "syntea":
        view["max_points"] = sum(int(row.get("max_points") or 0) for row in record["paper"])
    left = _deadline(record) - moment.timestamp()
    view.update(server_now=practice.iso(moment), hint_policy=HINT_POLICY, permitted_support=[],
                remaining_seconds=max(0, math.ceil(left)) if record["status"] == "running" else 0)
    if record["status"] == "running":
        view["saved_answers"] = copy.deepcopy(record.get("responses") or {})
        view["saved_flagged"] = list(record.get("flagged") or [])
    rubric = _rubric(record)
    if record["status"] == "running":
        view["items"] = []
        for row in record["paper"]:
            entry = rubric[row["card_id"]]
            item = {"card_id": row["card_id"], "number": row["number"], "prompt": entry["prompt"]}
            if row.get("max_points"):
                item["points"] = int(row["max_points"])
            if entry["answer_or_rubric"].get("choices"):
                item["choices"] = list(entry["answer_or_rubric"]["choices"])
            view["items"].append(item)
    else:
        view["result"] = _result(record)
    return view


def _tally(rows) -> dict:
    out = {"total": len(rows), "right": 0, "partly": 0, "wrong": 0, "blank": 0, "to_mark": 0}
    for row in rows:
        key = {"to-mark": "to_mark", "not-handed-in": "blank"}.get(row["verdict"], row["verdict"])
        out[key] += 1
    out["points"] = out["right"] + 0.5 * out["partly"]
    # Of the whole paper: an answer still to mark has earned nothing yet ("1 of 10 right" reads 10%).
    out["percent"] = int(100 * out["points"] / out["total"] + 0.5) if out["total"] else None
    return out


def _result(record) -> dict:
    """The per-item and per-unit report, answers included (only once the paper is in or closed)."""
    rubric, handed_in = _rubric(record), record["status"] == "submitted"
    responses, marks, flagged = record.get("responses") or {}, record.get("marks") or {}, set(record.get("flagged") or [])
    items = []
    for row in record["paper"]:
        card, entry = row["card_id"], rubric[row["card_id"]]["answer_or_rubric"]
        given, mark = responses.get(card), marks.get(card)
        verdict = mark["verdict"] if mark else ("to-mark" if handed_in and given else ("blank" if handed_in else "not-handed-in"))
        item = {"card_id": card, "number": row["number"], "prompt": rubric[card]["prompt"], "answer": entry.get("answer", ""),
                "response": None, "verdict": verdict, "grade": mark["grade"] if mark else None,
                "marked_by": mark["by"] if mark else None, "flagged": card in flagged,
                **{key: row.get(key) for key in ("unit_id", "unit_number", "unit_title", "topic_id", "topic_title")}}
        if entry.get("choices"):
            item["choices"] = list(entry["choices"])
            if "correct" in entry:
                item["correct"] = entry["correct"]
        if given:
            item["response"] = given["choice"] if "choice" in given else given["text"]
        if row.get("max_points"):
            item["points"] = int(row["max_points"])
            item["points_earned"] = _points_earned(item["verdict"], item["points"])
        items.append(item)
    units, order = {}, []
    for row, item in zip(record["paper"], items):
        key = row.get("unit_id") or ""
        if key not in units:
            units[key] = {"unit_id": row.get("unit_id"), "number": row.get("unit_number"),
                          "title": row.get("unit_title") or "Other questions", "pos": row.get("unit_pos", 999), "rows": []}
            order.append(key)
        units[key]["rows"].append(item)
    unit_rows = [{**{k: units[key][k] for k in ("unit_id", "number", "title")}, **_tally(units[key]["rows"])}
                 for key in sorted(order, key=lambda k: (units[k]["pos"], order.index(k)))]
    study = record.get("study") or {"counted": False, "seconds": 0.0, "why": "This paper was not handed in."}
    score = _tally(items)
    if record.get("source") == "syntea":
        for unit_row in unit_rows:
            rows = units[unit_row["unit_id"] or ""]["rows"]
            unit_row.update(points_max=sum(r.get("points", 0) for r in rows),
                            points_earned=sum(r.get("points_earned", 0) for r in rows))
        score.update(points_max=sum(i.get("points", 0) for i in items),
                     points_earned=sum(i.get("points_earned", 0) for i in items))
    return {"handed_in": handed_in, "late": bool(record.get("late")), "auto": bool(record.get("auto")),
            "submitted_at": record.get("submitted_at"), "closed_at": record.get("closed_at"),
            "source": record.get("source") or "mixed",
            "score": score, "units": unit_rows, "items": items, "study": study}


def _points_earned(verdict, points) -> float:
    """Exam points for one answer: full for right, half for partly (a self-mark), nothing otherwise."""
    return float(points) if verdict == "right" else (points / 2 if verdict == "partly" else 0.0)


# ---------------------------------------------------------------- actions

def _minutes(minutes, n) -> int:
    if minutes is None:
        minutes = min(MINUTES_MAX, MINUTES_PER_ITEM * n)
    if type(minutes) is not int or not MINUTES_MIN <= minutes <= MINUTES_MAX:
        raise ValueError(f"minutes must be a whole number from {MINUTES_MIN} to {MINUTES_MAX}")
    return minutes


def _reconcile_handoff(record):
    if not record.get("tutor_handoff") or record.get("status") != "submitted" or record.get("late"):
        return
    responses = record.get("responses") or {}
    if not record["paper"] or any(row["card_id"] not in responses for row in record["paper"]):
        return
    try:
        tutor_decisions.complete_activity("exam", record["exam_id"])
    except (OSError, sqlite3.Error):
        # The returned paper stays authoritative. A later read or duplicate submit can reconcile it.
        _LOGGER.warning("Could not record Tutor mock-exam completion", exc_info=True)


def _started_paper(data, running, exam_id, moment):
    prior = data["exams"].get(exam_id) if exam_id else None
    if prior is not None:
        _reconcile_handoff(prior)
        status = "running" if prior["status"] == "running" else "finished"
        return {"status": status, "exam": public(prior, moment)}
    if running is not None:
        return {"status": "running", "exam": public(running, moment)}
    return None


# ------------------------------------------------------- Syntea-format paper
SOURCES = ("mixed", "syntea")
SYNTEA_TITLE = "Syntea-format mock exam"
#: Minutes offered by default for a Syntea-format paper. A default the learner can change, not an official limit.
SYNTEA_DEFAULT_MINUTES = 90
#: Paper shape used when the import recorded none: 14 single-choice + 6 open questions (2 per difficulty).
SYNTEA_DEFAULT_SHAPE = (("mcq", "easy", 6), ("mcq", "medium", 4), ("mcq", "hard", 4),
                        ("open_ended", "easy", 2), ("open_ended", "medium", 2), ("open_ended", "hard", 2))
_OPEN_POINTS_TIER = {6: "easy", 8: "medium", 10: "hard"}


def _syntea_shape(meta) -> tuple:
    """(question_type, difficulty, count) slots from the graded attempts the import observed, else the default."""
    observed = ((meta or {}).get("evaluation_and_portfolio") or {}).get("mock_exam_shape_observed") or {}
    counts = observed.get("per_exam_type_difficulty_points") if isinstance(observed, dict) else None
    slots = {}
    if isinstance(counts, dict):
        for key, value in counts.items():
            parts = str(key).split("/")
            if len(parts) < 2 or not isinstance(value, (int, float)) or value <= 0:
                continue
            kind = "mcq" if parts[0] == "single_choice" else "open_ended" if parts[0] == "open_question" else None
            if kind and parts[1] in ("easy", "medium", "hard"):
                slots[(kind, parts[1])] = slots.get((kind, parts[1]), 0) + int(round(value))
    if not slots or not 4 <= sum(slots.values()) <= practice.MIX_MAX:
        return SYNTEA_DEFAULT_SHAPE
    order = {"mcq": 0, "open_ended": 1, "easy": 0, "medium": 1, "hard": 2}
    return tuple((k, d, c) for (k, d), c in sorted(slots.items(), key=lambda kv: (order[kv[0][0]], order[kv[0][1]])))


def _syntea_tier(item) -> str:
    """The Syntea difficulty of a bank item: open questions by their points (6/8/10), the rest by score."""
    if item.get("question_type") == "open_ended":
        tier = _OPEN_POINTS_TIER.get(int(item.get("max_points") or 0))
        if tier:
            return tier
        score = float(item.get("difficulty_score") or 0.5) - 0.10
    else:
        score = float(item.get("difficulty_score") or 0.5)
    return "easy" if score < 0.42 else ("medium" if score < 0.70 else "hard")


def _syntea_draw(course, data, rng, *, package=None, root=None):
    """Draw a paper from the course's Syntea exam-prep bank in the recorded shape.

    Questions that were on the course's recent Syntea papers are used last; among the rest, a question is
    picked with a weight that grows with how often Syntea served it. Returns (items, paper-row extras)."""
    store = practice._read_exam_prep(course)
    if not store.get("has_syntea_data"):
        return None
    bank = [it for it in (store.get("items") or {}).values() if isinstance(it, dict)
            and practice.CARD_RE.fullmatch(str(it.get("card_id") or "")) and str(it.get("stem") or "").strip()]
    recent = {row["card_id"] for rec in data["exams"].values() if rec.get("source") == "syntea"
              for row in rec.get("paper") or []}
    index = practice.guide(course, package=package, root=root)
    by_number = {str(u.get("number")): (pos, u) for pos, u in enumerate(index.get("units") or [])}
    picked, used = [], set()
    for kind, tier, count in _syntea_shape(store.get("meta")):
        pool = [it for it in bank if it.get("question_type") == kind and _syntea_tier(it) == tier
                and it["card_id"] not in used]
        if kind == "mcq":
            pool = [it for it in pool if isinstance(it.get("options"), list) and len(it["options"]) >= 2
                    and it.get("correct_answer") in it["options"]]
        for _ in range(min(count, len(pool))):
            fresh = [it for it in pool if it["card_id"] not in recent] or pool
            weights = [1.0 + math.log1p(max(0, int(it.get("appearance_count") or 0))) for it in fresh]
            choice = rng.choices(fresh, weights=weights, k=1)[0]
            pool.remove(choice)
            used.add(choice["card_id"])
            picked.append(choice)
    if len(picked) < 4:
        return None
    items, extras = [], []
    for it in picked:
        unit_number = str(it.get("unit_id") or "").replace("Unit", "").strip()
        pos, unit = by_number.get(unit_number, (999, None))
        mcq = it.get("question_type") == "mcq"
        model = (it.get("open_ended_rubric") or {}).get("model_answer") if not mcq else None
        items.append({"card_id": it["card_id"], "item_id": it["id"], "topic_id": None, "prompt": it["stem"],
                      "choices": list(it["options"]) if mcq else None,
                      "correct": it["options"].index(it["correct_answer"]) if mcq else None,
                      "answer": (it.get("correct_answer") if mcq else (model or it.get("correct_answer"))) or ""})
        extras.append({"unit_id": unit["id"] if unit else None, "unit_pos": pos,
                       "unit_number": unit["number"] if unit else None, "unit_title": unit["title"] if unit else "",
                       "section_id": f"s-{str(it.get('cycle_id') or '').replace('.', '-')}" if it.get("cycle_id") else None,
                       "topic_title": str(it.get("guide_section_title") or it.get("coursebook_section") or ""),
                       "max_points": int(it.get("max_points") or (3 if mcq else 6)),
                       "difficulty": _syntea_tier(it)})
    return items, extras


def start(course_id, n=SIZE, minutes=None, *, now=None, hub=None, package=None, root=None, handoff=None,
          source="mixed", rng=None) -> dict:
    """Start a timed paper. ``source="mixed"`` (default): *n* questions (4..30) from the mixed practice draw.
    ``source="syntea"``: a paper in the course's recorded Syntea mock-exam shape, drawn from its exam-prep
    bank; *n* is ignored, answers are never filed as reviews, and the result also counts exam points."""
    if source not in SOURCES:
        raise ValueError(f"source must be one of {', '.join(SOURCES)}")
    if source == "syntea":
        if handoff:
            raise ValueError("A Tutor activity starts a mixed-practice paper, not a Syntea-format one")
        return _start_syntea(course_id, minutes, now=now, package=package, root=root, rng=rng)
    return _start_mixed(course_id, n, minutes, now=now, hub=hub, package=package, root=root, handoff=handoff)


def _start_syntea(course_id, minutes, *, now=None, package=None, root=None, rng=None) -> dict:
    import random
    course = practice.check_course(course_id)
    minutes = _minutes(SYNTEA_DEFAULT_MINUTES if minutes is None else minutes, 1)
    moment = practice.as_datetime(now)
    with practice.STORE_LOCK:
        data = _read(course)
        running, changed = _running(data, moment)
        if changed:
            _write(course, data)
        existing = _started_paper(data, running, None, moment)
        if existing:
            return existing
        drawn = _syntea_draw(course, data, rng or random.SystemRandom(), package=package, root=root)
    if drawn is None:
        return {"status": "no-syntea-bank", "exam": None}
    items, extras = drawn
    exposures = {}
    for event in practice.card_events(course):
        exposures[event["card_id"]] = exposures.get(event["card_id"], 0) + 1
    paper = [{"card_id": item["card_id"], "item_id": item["item_id"], "number": number, "topic_id": None, **extra}
             for number, (item, extra) in enumerate(zip(items, extras), 1)]
    exam_id = "ex-" + uuid.uuid4().hex[:20]
    record = {"schema": EXAM_SCHEMA, "exam_id": exam_id, "course_id": course, "set_id": None, "source": "syntea",
              "title": SYNTEA_TITLE, "status": "running", "started_at": practice.iso(moment),
              "deadline_at": practice.iso(moment + timedelta(minutes=minutes)), "time_limit_minutes": minutes,
              "grace_seconds": GRACE_SECONDS, "count": len(paper), "paper": paper,
              "blueprint": _blueprint(blueprint_template(root), exam_id, items, minutes, exposures),
              "responses": {}, "flagged": [], "marks": {}, "submitted_at": None, "closed_at": None,
              "late": False, "auto": False, "study": None}
    with practice.STORE_LOCK:  # read-modify-write; a paper started meanwhile wins
        data = _read(course)
        running, changed = _running(data, moment)
        existing = _started_paper(data, running, None, moment)
        if existing:
            if changed:
                _write(course, data)
            return existing
        old = sorted((r for r in data["exams"].values() if r.get("status") != "running"),
                     key=lambda r: (r.get("started_at") or "", r.get("exam_id") or ""))
        for stale in old[:max(0, len(old) - KEEP + 1)]:
            del data["exams"][stale["exam_id"]]
        data["exams"][exam_id] = record
        _write(course, data)
    return {"status": "started", "exam": public(record, moment)}


def _start_mixed(course_id, n=SIZE, minutes=None, *, now=None, hub=None, package=None, root=None, handoff=None) -> dict:
    """Start a timed paper of *n* questions (4..30) for *minutes* (default 2 per question).

    Answers ``{"status": "started", "exam": <view>}``; ``"running"`` with the running paper when this course
    already has one (one paper at a time); ``"not-enough-practice"`` (``exam: None``, nothing saved) when the
    mixed draw needs more topics practised on their own first."""
    course = practice.check_course(course_id)
    if type(n) is not int or not practice.MIX_MIN <= n <= practice.MIX_MAX:
        raise ValueError(f"n must be a whole number from {practice.MIX_MIN} to {practice.MIX_MAX}")
    minutes = _minutes(minutes, n)
    moment = practice.as_datetime(now)
    linked_id = None
    if handoff:
        slot, suggestion, attempt = handoff
        # The attempt always names the same paper, including after a lost start response.
        identity = "\0".join((course, slot, suggestion, str(attempt)))
        linked_id = "ex-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        binding = {"slot_key": slot, "suggestion_id": suggestion, "attempt": attempt}
        if (not tutor_decisions.eligible_activity(slot, suggestion, attempt, "exam")
                and tutor_decisions.activity_for("exam", linked_id) != binding):
            raise ValueError("That Tutor activity is no longer available.")
    with practice.STORE_LOCK:
        data = _read(course)
        running, changed = _running(data, moment)
        if changed:
            _write(course, data)
        existing = _started_paper(data, running, linked_id, moment)
        if existing:
            return existing
    draw = practice.mixed_set(course, n, moment, hub=hub, package=package, root=root, syllabus_only=True)
    if draw.get("set") is None:
        return {"status": "not-enough-practice", "exam": None, "practised_topics": draw.get("practised_topics", 0),
                "needed": draw.get("needed", 2)}
    items = draw["set"]["items"]
    index = practice.guide(course, package=package, root=root)
    units = {u["id"]: (pos, u) for pos, u in enumerate(index.get("units") or [])}
    # A tutor-written item carries its topic but no unit: the unit is the one that holds the topic.
    topic_unit = {}
    for unit in index.get("units") or []:
        for topic in [unit.get("topic_id")] + [s.get("topic_id") for s in unit.get("sections") or []]:
            if topic:
                topic_unit.setdefault(topic, unit["id"])
    exposures = {}
    for event in practice.card_events(course):
        exposures[event["card_id"]] = exposures.get(event["card_id"], 0) + 1
    paper = []
    for number, item in enumerate(items, 1):
        unit_id = item.get("unit_id") or topic_unit.get(item.get("topic_id"))
        pos, unit = units.get(unit_id, (999, None))
        paper.append({"card_id": item["card_id"], "item_id": item["item_id"], "number": number,
                      "unit_id": unit_id, "unit_pos": pos, "unit_number": unit["number"] if unit else None,
                      "unit_title": unit["title"] if unit else "", "section_id": item.get("section_id"),
                      "topic_id": item.get("topic_id"), "topic_title": item.get("topic_title") or ""})
    exam_id = linked_id or "ex-" + uuid.uuid4().hex[:20]
    record = {"schema": EXAM_SCHEMA, "exam_id": exam_id, "course_id": course, "set_id": draw["set"]["set_id"],
              "title": TITLE, "status": "running", "started_at": practice.iso(moment),
              "deadline_at": practice.iso(moment + timedelta(minutes=minutes)), "time_limit_minutes": minutes,
              "grace_seconds": GRACE_SECONDS, "count": len(paper), "paper": paper,
              "blueprint": _blueprint(blueprint_template(root), exam_id, items, minutes, exposures),
              "responses": {}, "flagged": [], "marks": {}, "submitted_at": None, "closed_at": None,
              "late": False, "auto": False, "study": None}
    with practice.STORE_LOCK:  # read-modify-write; a paper started meanwhile wins
        data = _read(course)
        running, changed = _running(data, moment)
        existing = _started_paper(data, running, linked_id, moment)
        if existing:
            if changed:
                _write(course, data)
            return existing
        if handoff:
            if not tutor_decisions.bind_activity(slot, suggestion, attempt, "exam", exam_id):
                raise ValueError("That Tutor activity is no longer available.")
            record["tutor_handoff"] = True
        old = sorted((r for r in data["exams"].values() if r.get("status") != "running"),
                     key=lambda r: (r.get("started_at") or "", r.get("exam_id") or ""))
        for stale in old[:max(0, len(old) - KEEP + 1)]:
            del data["exams"][stale["exam_id"]]
        data["exams"][exam_id] = record
        _write(course, data)
    return {"status": "started", "exam": public(record, moment)}


def read(exam_id, *, now=None) -> dict:
    """The paper as the client may see it; a running paper past its deadline plus the grace closes now."""
    exam_id, moment = _check_id(exam_id), practice.as_datetime(now)
    with practice.STORE_LOCK:
        course, data, record = _locate(exam_id)
        if _close_expired(record, moment):
            _write(course, data)
        _reconcile_handoff(record)
        return {"status": record["status"], "exam": public(record, moment)}


def latest(course_id, *, now=None) -> dict:
    """The course's running paper, else its newest finished paper, for reload restoration."""
    course, moment = practice.check_course(course_id), practice.as_datetime(now)
    with practice.STORE_LOCK:
        data = _read(course)
        running, changed = _running(data, moment)
        if changed:
            _write(course, data)
        if running is not None:
            return {"status": "running", "exam": public(running, moment)}
        finished = sorted(data["exams"].values(), key=lambda row: row.get("started_at") or "", reverse=True)
        if finished:
            _reconcile_handoff(finished[0])
            return {"status": "finished", "exam": public(finished[0], moment)}
        return {"status": "none", "exam": None}


def _responses(record, answers) -> dict:
    if answers is None:
        answers = {}
    if not isinstance(answers, dict):
        raise ValueError("answers must be an object of question card id -> answer")
    rubric, out = _rubric(record), {}
    for card, value in answers.items():
        if card not in rubric:
            raise ValueError("An answer names a question that is not on this paper")
        if value is None:
            continue
        if not isinstance(value, dict) or len(value) != 1 or next(iter(value)) not in ("choice", "text"):
            raise ValueError('Each answer is {"choice": <index>} or {"text": "..."}')
        choices = rubric[card]["answer_or_rubric"].get("choices")
        if "choice" in value:
            pick = value["choice"]
            if not choices or type(pick) is not int or not 0 <= pick < len(choices):
                raise ValueError("choice must index one of the question's choices")
            out[card] = {"choice": pick}
        else:
            text = value["text"]
            if not isinstance(text, str) or len(text) > MAX_RESPONSE:
                raise ValueError(f"A written answer is text of at most {MAX_RESPONSE} characters")
            if choices:
                raise ValueError("A multiple-choice question takes a choice, not text")
            if text.strip():
                out[card] = {"text": text}
    return out


def _flags(record, flagged) -> list:
    if flagged is None:
        return []
    cards = {row["card_id"] for row in record["paper"]}
    if not isinstance(flagged, list) or any(c not in cards for c in flagged) or len(set(flagged)) != len(flagged):
        raise ValueError("flagged must list questions on this paper, each once")
    return list(flagged)


def save_answers(exam_id, answers=None, flagged=None, *, now=None) -> dict:
    """Persist the current draft without judging it. The running public view restores it on reload."""
    exam_id, moment = _check_id(exam_id), practice.as_datetime(now)
    with practice.STORE_LOCK:
        course, data, record = _locate(exam_id)
        if _close_expired(record, moment):
            _write(course, data)
        if record["status"] != "running":
            raise ValueError("Only a running mock exam can save a draft")
        record["responses"] = _responses(record, answers)
        record["flagged"] = _flags(record, flagged)
        record["draft_saved_at"] = practice.iso(moment)
        _write(course, data)
        return {"status": "saved", "exam": public(record, moment)}


def _file(record, card, grade, moment) -> str:
    """One quiz review under the paper's mix set (K5 B8); the first saved set if that round was pruned.
    A Syntea-format paper's questions belong to the exam-prep bank, not a practice set: nothing is filed."""
    if record.get("source") == "syntea":
        return None
    try:
        out = practice.review(card, grade, set_id=record["set_id"], now=moment)
    except KeyError:
        out = practice.review(card, grade, now=moment)
    return out["event_id"]


def submit(exam_id, answers=None, flagged=None, *, auto=False, now=None) -> dict:
    """Hand the paper in: grade what the server can, file every graded answer as a review, count the study.

    Refused (ValueError "Time is up ...") after the deadline plus GRACE_SECONDS; a second hand-in answers
    ``already-submitted`` and changes nothing."""
    exam_id, moment = _check_id(exam_id), practice.as_datetime(now)
    if not isinstance(auto, bool):
        raise ValueError("auto must be true or false")
    with practice.STORE_LOCK:
        course, data, record = _locate(exam_id)
        if record["status"] == "submitted":
            _reconcile_handoff(record)
            return {"status": "already-submitted", "exam": public(record, moment)}
        if record["status"] == "expired" or _close_expired(record, moment):
            _write(course, data)
            raise ValueError(f"Time is up: this exam closed at {record['deadline_at']} (plus {record['grace_seconds']} s), "
                             "so answers sent after that are not accepted.")
        responses, flags = _responses(record, answers), _flags(record, flagged)
        rubric, marks = _rubric(record), {}
        for row in record["paper"]:
            card = row["card_id"]
            entry, given = rubric[card]["answer_or_rubric"], responses.get(card)
            if given is None:
                verdict, grade, by = "blank", MISS, "blank"
            elif "choice" in given and "correct" in entry:
                verdict = "right" if given["choice"] == entry["correct"] else "wrong"
                grade, by = (RIGHT if verdict == "right" else MISS), "choice"
            else:
                continue                                    # a written answer: marked later
            marks[card] = {"verdict": verdict, "grade": grade, "by": by, "at": practice.iso(moment),
                           "event_id": _file(record, card, grade, moment)}
        ended_at = practice.iso(min(moment, practice.as_datetime(record["deadline_at"])))
        try:
            study = study_timer.record_exam(course_id=course, exam_id=exam_id, started_at=record["started_at"],
                                            ended_at=ended_at)
            study = {key: study[key] for key in ("counted", "seconds", "why") if key in study}
        except (ValueError, OSError) as exc:     # the paper is graded either way; say why no time was added
            study = {"counted": False, "seconds": 0.0, "why": f"The study ledger was not written: {exc}"[:300]}
        record.update(status="submitted", submitted_at=practice.iso(moment), late=moment.timestamp() > _deadline(record),
                      auto=auto, responses=responses, flagged=flags, marks=marks, study=study)
        _write(course, data)
        _reconcile_handoff(record)
        return {"status": "submitted", "exam": public(record, moment)}


def mark(exam_id, card_id, mark_as, *, by="self", now=None) -> dict:
    """Mark one written answer of a handed-in paper (right | partly | wrong) and file it as a review."""
    exam_id, moment = _check_id(exam_id), practice.as_datetime(now)
    if not isinstance(card_id, str) or not practice.CARD_RE.fullmatch(card_id):
        raise ValueError("Invalid card id")
    if mark_as not in MARKS:
        raise ValueError("mark must be right, partly or wrong")
    if by not in MARKED_BY:
        raise ValueError("by must be number or self")
    with practice.STORE_LOCK:
        course, data, record = _locate(exam_id)
        if record["status"] != "submitted":
            raise ValueError("Answers are marked once the paper is handed in")
        if card_id not in _rubric(record):
            raise ValueError("That question is not on this paper")
        if card_id in record["marks"]:
            raise ValueError("This answer is already marked")
        grade = MARKS[mark_as]
        record["marks"][card_id] = {"verdict": mark_as, "grade": grade, "by": by, "at": practice.iso(moment),
                                    "event_id": _file(record, card_id, grade, moment)}
        _write(course, data)
        return {"status": "marked", "exam": public(record, moment)}
