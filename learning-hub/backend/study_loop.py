"""Persisted five-phase guided Study Loop.

The server owns the state machine. The GUI may ask for a transition, but it cannot
write ``phase`` directly and every transition is guarded by evidence from the phase
that came before it:

    warm_up -> reading -> deep_dive -> quiz -> summary -> completed

Study Loops live in ``<app data>/tutor/study-loops/<course>.json``. They contain no
chat transcript and no hidden model reasoning: only the learner's own warm-up result,
Deep Dive exchanges, linked quiz set and result, timestamps, and the derived summary.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
import uuid

import practice

SCHEMA = "learning-hub.study-loop/v1"
PHASES = ("warm_up", "reading", "deep_dive", "quiz", "summary", "completed")
LOOP_RE = re.compile(r"^loop-[0-9a-f]{16}$")
MAX_LOOPS = 30
MAX_TURNS = 8
MAX_TEXT = 8000
MAX_STORE = 4 * 1024 * 1024


def _path(course):
    return practice.tutor_root() / "study-loops" / f"{practice.check_course(course)}.json"


def _read(course):
    data = practice.read_json(_path(course), MAX_STORE)
    if data is None:
        return {"schema": SCHEMA, "course_id": course, "active_id": None, "loops": {}}
    if not isinstance(data, dict) or not isinstance(data.get("loops"), dict):
        raise ValueError(f"{_path(course).name} is not a Study Loop store")
    return data


def _text(value, name, cap=MAX_TEXT):
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        raise ValueError(f"{name} must be non-empty text of at most {cap} characters")
    return value.strip()


def _public_loop(record):
    """Return learner state without the server-only warm-up answer key."""
    loop = dict(record)
    warmup = dict(record.get("warmup") or {})
    exercise = dict(warmup.get("exercise") or {})
    exercise.pop("correct", None)
    warmup["exercise"] = exercise
    loop["warmup"] = warmup
    return loop


def latest(course_id, loop_id=None):
    course = practice.check_course(course_id)
    data = _read(course)
    ident = loop_id or data.get("active_id")
    if not ident:
        return {"course_id": course, "status": "no-loop", "loop": None}
    if ident not in data["loops"]:
        raise KeyError("Unknown Study Loop")
    return {"course_id": course, "status": "ready", "loop": _public_loop(data["loops"][ident])}


def _match_text(value):
    return unicodedata.normalize("NFC", " ".join(value.split()))


def _warmup(course, scope, index):
    """A deterministic matching warm-up made from this scope's guide atoms."""
    rows = []
    prompts, answers = set(), set()
    for kind in ("flashcards", "quiz"):
        for item in practice.scope_items(index, scope, kind)[0]:
            left = str(item.get("prompt") or "").strip()
            right = str(item.get("answer") or "").strip()
            prompt, answer = _match_text(left), _match_text(right)
            if prompt and answer and len(left) <= 300 and len(right) <= 500 and prompt not in prompts and answer not in answers:
                prompts.add(prompt)
                answers.add(answer)
                rows.append((left, right))
            if len(rows) == 4:
                break
        if len(rows) == 4:
            break
    if not rows:
        raise ValueError("This part of the course has no recall facts for a warm-up")
    digest = hashlib.sha256((course + "|" + scope).encode("utf-8")).hexdigest()
    left = [{"id": f"l{i + 1}", "text": pair[0]} for i, pair in enumerate(rows)]
    right = [{"id": f"r{i + 1}", "text": pair[1]} for i, pair in enumerate(rows)]
    shift = int(digest[:2], 16) % len(right)
    right = right[shift:] + right[:shift]
    return {"left": left, "right": right,
            "mode": "recall" if len(rows) == 1 else "matching",
            "correct": {f"l{i + 1}": f"r{i + 1}" for i in range(len(rows))}}


def start(course_id, scope, title, *, confidence=None, now=None):
    course = practice.check_course(course_id)
    scope = practice.check_scope(scope)
    title = _text(title, "title", 300)
    confidence = confidence if type(confidence) is int and 1 <= confidence <= 5 else None
    moment = practice.as_datetime(now)
    index = practice.guide(course)
    if index.get("state") != "ready":
        raise ValueError(index.get("detail") or "This course has no study guide")
    warm = _warmup(course, scope, index)
    ident = "loop-" + uuid.uuid4().hex[:16]
    stamp = practice.iso(moment)
    record = {
        "loop_id": ident, "course_id": course, "scope": scope, "title": title,
        "phase": "warm_up", "entered_at": stamp, "created_at": stamp, "updated_at": stamp,
        "confidence": confidence, "events": [{"type": "loop.started", "at": stamp}],
        "warmup": {"completed": False, "checked": False, "correct": 0,
                   "total": len(warm["left"]), "answers": {}, "feedback": {},
                   "checked_at": None, "exercise": warm},
        "reading": {"completed": False, "completed_at": None},
        "deep_dive": {"turns": [], "completed": False, "completed_at": None},
        "quiz": {"set_id": None, "completed": False, "correct": None, "total": None,
                 "percent": None, "completed_at": None},
        "summary": None,
    }
    with practice.STORE_LOCK:
        data = _read(course)
        loops = data["loops"]
        loops[ident] = record
        if len(loops) > MAX_LOOPS:
            keep = sorted(loops.values(), key=lambda row: row.get("updated_at", ""), reverse=True)[:MAX_LOOPS]
            data["loops"] = {row["loop_id"]: row for row in keep}
        data["active_id"] = ident
        practice.atomic_write_json(_path(course), data)
    return {"status": "started", "loop": _public_loop(record)}


def _record_event(record, name, moment):
    record["events"].append({"type": name, "at": practice.iso(moment)})


def _move(record, phase, moment):
    record["phase"] = phase
    record["entered_at"] = practice.iso(moment)


def _elapsed_minutes(record, moment):
    started = practice.as_datetime(record["created_at"])
    return max(0, int(round((moment - started).total_seconds() / 60)))


def _warmup_check(record, answers):
    """Validate a complete answer set and derive per-pair feedback on the server."""
    exercise = record["warmup"]["exercise"]
    left_ids = {row["id"] for row in exercise.get("left", [])}
    right_ids = {row["id"] for row in exercise.get("right", [])}
    if not isinstance(answers, dict) or set(answers) != left_ids \
            or any(not isinstance(value, str) or value not in right_ids for value in answers.values()):
        raise ValueError("Choose one valid match for every warm-up item")
    correct = exercise["correct"]
    right_text = {row["id"]: row["text"] for row in exercise.get("right", [])}
    match_text = {ident: _match_text(value) for ident, value in right_text.items()}
    feedback = {}
    for left in exercise.get("left", []):
        left_id = left["id"]
        correct_id = correct[left_id]
        feedback[left_id] = {
            "correct": match_text[answers[left_id]] == match_text[correct_id],
            "selected_id": answers[left_id],
            "correct_id": correct_id,
            "correct_text": right_text.get(correct_id, ""),
        }
    score = sum(1 for row in feedback.values() if row["correct"])
    return dict(answers), feedback, score


def _summary(record, moment):
    warm = record["warmup"]
    dive = record["deep_dive"]
    quiz = record["quiz"]
    percent = quiz.get("percent")
    strengths, gaps = [], []
    if "recalled" in warm:
        (strengths if warm["recalled"] else gaps).append(
            "Warm up self-check: recalled before revealing the answer." if warm["recalled"]
            else "Warm up self-check: review the answer again later.")
    elif warm.get("total"):
        ratio = warm["correct"] / warm["total"]
        (strengths if ratio >= 0.8 else gaps).append(
            f"Warm-up recall: {warm['correct']} of {warm['total']} pairs matched.")
    if dive.get("completed"):
        strengths.append(f"Deep Dive completed across {len(dive['turns'])} exchange(s).")
    else:
        gaps.append("Deep Dive has no recorded completion.")
    if percent is not None:
        line = f"Quiz result: {quiz['correct']} of {quiz['total']} ({percent}%)."
        (strengths if percent >= 70 else gaps).append(line)
    topics = quiz.get("topics") if isinstance(quiz.get("topics"), list) else []
    if topics:
        strengths.append("Quiz covered: " + ", ".join(topics[:5]) + ".")
    return {
        "elapsed_minutes": _elapsed_minutes(record, moment),
        "warmup": ({"recalled": warm["recalled"]} if "recalled" in warm
                   else {"correct": warm["correct"], "total": warm["total"]}),
        "deep_dive_turns": len(dive["turns"]),
        "quiz": {"set_id": quiz.get("set_id"), "correct": quiz.get("correct"),
                 "total": quiz.get("total"), "percent": percent},
        "observed_strengths": strengths or ["No strength can be concluded from the recorded evidence."],
        "observed_gaps": gaps or ["No gap is supported by the recorded evidence."],
        "next_action": ("Review the missed quiz items first, then repeat the loop after a delay."
                        if percent is not None and percent < 70 else
                        "Keep the quiz reviews due and return to the next section."),
        "limitations": "One loop is practice evidence, not a durable mastery verdict.",
        "completed_at": practice.iso(moment),
    }


def _quiz_evidence(course, saved, card_ids, attempt_ids):
    """Validate a finished quiz against the server review ledger and derive its score."""
    if not isinstance(card_ids, list) or not card_ids or len(card_ids) > 100 \
            or any(not isinstance(item, str) or not practice.CARD_RE.fullmatch(item) for item in card_ids) \
            or len(set(card_ids)) != len(card_ids):
        raise ValueError("quiz.completed requires unique card_ids from the linked quiz")
    if not isinstance(attempt_ids, list) or len(attempt_ids) != len(card_ids) \
            or any(not isinstance(item, str) or not re.fullmatch(r"cr-[0-9a-f]{16}", item)
                   for item in attempt_ids) or len(set(attempt_ids)) != len(attempt_ids):
        raise ValueError("quiz.completed requires one review event id per card")
    stored = {row.get("card_id"): row for row in saved.get("items", [])}
    if any(card not in stored for card in card_ids):
        raise ValueError("A completed quiz card does not belong to the linked set")
    events = {row.get("event_id"): row for row in practice.card_events(course)}
    reviewed = []
    for card, event_id in zip(card_ids, attempt_ids):
        event = events.get(event_id)
        if event is None:
            raise ValueError("A quiz review event was not found")
        if event.get("set_id") != saved["set_id"] or event.get("kind") != "quiz" \
                or event.get("card_id") != card:
            raise ValueError("A quiz review does not match the linked set and card")
        reviewed.append(event)
    correct = sum(1 for event in reviewed if int(event.get("grade", 0)) >= 3)
    topic_ids = {stored[card].get("topic_id") for card in card_ids if stored[card].get("topic_id")}
    topics = []
    index = practice.guide(course)
    for unit in index.get("units") or []:
        for row in [unit, *(unit.get("sections") or [])]:
            if row.get("topic_id") in topic_ids and row.get("title"):
                title = str(row["title"]).strip()
                if title and title not in topics:
                    topics.append(title)
    return correct, len(card_ids), topics[:20]


def apply_event(course_id, loop_id, event, payload, *, now=None):
    course = practice.check_course(course_id)
    if not isinstance(loop_id, str) or not LOOP_RE.fullmatch(loop_id):
        raise ValueError("Invalid Study Loop id")
    if not isinstance(event, str):
        raise ValueError("event must be text")
    payload = payload if isinstance(payload, dict) else {}
    moment = practice.as_datetime(now)
    with practice.STORE_LOCK:
        data = _read(course)
        record = data["loops"].get(loop_id)
        if record is None:
            raise KeyError("Unknown Study Loop")
        if record["phase"] in ("summary", "completed") and event != "summary.completed":
            raise ValueError("This Study Loop is already at its summary")
        if event == "warmup.recalled":
            warm = record["warmup"]
            if record["phase"] != "warm_up" or warm["exercise"].get("mode") != "recall":
                raise ValueError("Recall self-check is not the current phase")
            recalled = payload.get("recalled")
            if type(recalled) is not bool:
                raise ValueError("Choose whether you recalled the answer")
            warm.update(completed=True, recalled=recalled)
            _record_event(record, event, moment)
            _move(record, "reading", moment)
        elif event == "warmup.checked":
            if record["phase"] != "warm_up" or record["warmup"]["exercise"].get("mode") == "recall":
                raise ValueError("The warm-up is not the current phase")
            answers, feedback, score = _warmup_check(record, payload.get("answers"))
            record["warmup"].update(checked=True, answers=answers, feedback=feedback,
                                    correct=score, checked_at=practice.iso(moment))
            _record_event(record, event, moment)
        elif event == "warmup.completed":
            if record["phase"] != "warm_up":
                raise ValueError("The warm-up is not the current phase")
            answers, feedback, score = _warmup_check(record, payload.get("answers"))
            warm = record["warmup"]
            if not warm.get("checked") or warm.get("answers") != answers:
                raise ValueError("Check the warm-up matches before continuing")
            record["warmup"].update(completed=True, correct=score)
            _record_event(record, event, moment)
            _move(record, "reading", moment)
        elif event == "reading.opened":
            if record["phase"] != "reading":
                raise ValueError("Reading is not the current phase")
            record["reading"]["opened_at"] = record["reading"].get("opened_at") or practice.iso(moment)
            _record_event(record, event, moment)
        elif event == "reading.completed":
            if record["phase"] != "reading":
                raise ValueError("Reading is not the current phase")
            record["reading"].update(completed=True, completed_at=practice.iso(moment))
            _record_event(record, event, moment)
            _move(record, "deep_dive", moment)
        elif event == "discussion.started":
            if record["phase"] != "deep_dive":
                raise ValueError("Deep Dive is not the current phase")
            record["deep_dive"]["started_at"] = record["deep_dive"].get("started_at") or practice.iso(moment)
            _record_event(record, event, moment)
        elif event == "discussion.turn":
            if record["phase"] != "deep_dive":
                raise ValueError("Deep Dive is not the current phase")
            turns = record["deep_dive"]["turns"]
            if len(turns) >= MAX_TURNS:
                raise ValueError(f"A Deep Dive holds at most {MAX_TURNS} exchanges")
            question = _text(payload.get("question"), "question", 3000)
            answer = _text(payload.get("answer"), "answer", MAX_TEXT)
            feedback = payload.get("feedback")
            if feedback is not None:
                feedback = _text(feedback, "feedback", MAX_TEXT)
            turns.append({"question": question, "answer": answer, "feedback": feedback,
                          "at": practice.iso(moment)})
            _record_event(record, event, moment)
        elif event == "discussion.completed":
            if record["phase"] != "deep_dive":
                raise ValueError("Deep Dive is not the current phase")
            if not record["deep_dive"]["turns"]:
                raise ValueError("Record at least one Deep Dive exchange before completing it")
            record["deep_dive"].update(completed=True, completed_at=practice.iso(moment))
            _record_event(record, event, moment)
            _move(record, "quiz", moment)
        elif event == "quiz.completed":
            if record["phase"] != "quiz":
                raise ValueError("Quiz is not the current phase")
            set_id = payload.get("set_id")
            if not isinstance(set_id, str) or not practice.SET_RE.fullmatch(set_id):
                raise ValueError("quiz.completed requires a saved quiz set")
            saved = next((row for row in practice.list_sets(course)["sets"]
                          if row.get("set_id") == set_id and row.get("kind") == "quiz"), None)
            if saved is None:
                raise ValueError("The linked quiz does not belong to this course")
            if saved.get("scope") != record.get("scope"):
                raise ValueError("The linked quiz does not match this Study Loop’s scope")
            attempt_ids = payload.get("attempt_ids", [])
            correct, total, topics = _quiz_evidence(
                course, saved, payload.get("card_ids"), attempt_ids)
            if "correct" in payload and payload["correct"] != correct:
                raise ValueError("quiz correct count does not match the saved reviews")
            if "total" in payload and payload["total"] != total:
                raise ValueError("quiz total does not match the submitted cards")
            record["quiz"].update(set_id=set_id, completed=True, correct=correct, total=total,
                                  percent=int(round(100 * correct / total)),
                                  topics=topics[:20], attempt_ids=attempt_ids,
                                  completed_at=practice.iso(moment))
            record["summary"] = _summary(record, moment)
            _record_event(record, event, moment)
            _move(record, "summary", moment)
        elif event == "summary.completed":
            if record["phase"] not in ("summary", "completed"):
                raise ValueError("The quiz must be complete before the summary")
            record["phase"] = "completed"
            record["entered_at"] = practice.iso(moment)
            _record_event(record, event, moment)
        else:
            raise ValueError("Unknown Study Loop event")
        record["updated_at"] = practice.iso(moment)
        data["active_id"] = record["loop_id"]
        practice.atomic_write_json(_path(course), data)
    return {"status": "updated", "loop": _public_loop(record)}


def dispatch(method, parts, payload):
    """HTTP-shaped dispatcher for ``/study-loop/...`` parts after ``api``."""
    if not parts or parts[0] != "study-loop" or len(parts) < 2:
        raise KeyError("Unknown route")
    course = parts[1]
    if len(parts) == 2 and method == "GET":
        if payload:
            raise ValueError("Study Loop reads take no body")
        return latest(course)
    if len(parts) == 2 and method == "POST":
        if not isinstance(payload, dict) or set(payload) != {"scope", "title", "confidence"}:
            raise ValueError("Starting a Study Loop needs scope, title and confidence")
        return start(course, payload["scope"], payload["title"], confidence=payload["confidence"])
    if len(parts) == 3 and method == "GET":
        if payload:
            raise ValueError("Study Loop reads take no body")
        return latest(course, parts[2])
    if len(parts) == 4 and parts[3] == "event" and method == "POST":
        if not isinstance(payload, dict) or "event" not in payload:
            raise ValueError("A Study Loop event is required")
        return apply_event(course, parts[2], payload["event"],
                           {key: value for key, value in payload.items() if key != "event"})
    raise KeyError("Unknown route")
