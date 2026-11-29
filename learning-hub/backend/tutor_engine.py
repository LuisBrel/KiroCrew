"""Adaptive weak-areas engine (A4 audit section 3.3): ranks topics by evidence and proposes practice.

Reads only: ``hub.resume`` / ``hub.catalog`` (the Learning Protocol, never written),
the app's study ledger (``study_timer.read_entries``) and the practice store
(``practice.topic_summary``). Writes only app-owned files under ``<app data>/tutor/``:

* ``config.json`` -- the score weights (defaults written once when absent);
* ``weak-areas.json`` -- the latest snapshot, atomic write, only when an assessment changed;
* ``proposals.jsonl`` -- append-only ``proposed`` / ``accepted`` / ``dismissed`` events.

Per topic every term is bounded 0..1 (0 = solid, 1 = weakest) and shown with its
numbers. A term with no data is left out and the weights of the remaining terms are
renormalised, so a topic is never weaker for lacking, say, flashcard reviews.
Fewer than ``min_scored_attempts`` (2) scored attempts plus practice reviews is
``insufficient evidence``, never ``weak``. Unconfirmed attempts weigh 0.5 (G6);
confidence is normalised to 0..1 on read from either the 1..5 or the 0..1 scale (G5);
an attempt or practice review that carries ``artifact_id``/``item_id`` counts repeated
misses of the same question (G3). Nothing here certifies mastery.
"""
from __future__ import annotations

from content import styles
import hashlib
import json
import re

import guidelines_store
import non_exam_engine
import practice
import study_timer
from course_catalog import COURSE_TITLES, COURSES
from practice import as_datetime, atomic_write_json, append_jsonl, iso, read_json, read_jsonl

if __package__:
    from . import tutor_modes
else:
    import tutor_modes

SNAPSHOT_SCHEMA = "learning-hub.weak-areas/v1"
PROPOSAL_SCHEMA = "learning-hub.tutor-proposal/v1"
STAGES = ("recognition", "recall", "explanation", "guided-execution", "independent-execution",
          "transfer", "delayed-retention")
INDEPENDENT_FROM = STAGES.index("independent-execution")
SCORED = {"pass": 0.0, "partial": 0.5, "fail": 1.0}
READINESS_TARGET = 0.90
RETENTION_DELAY_DAYS = 7
TERMS = ("miss_rate", "assisted_share", "stage_gap", "open_items", "overdue", "staleness",
         "low_confidence", "card_lapse_rate")
PROPOSAL_TYPES = ("retrieval-drill", "worked-example-then-try", "stage-up", "review-now",
                  "misconception-fix", "explain-differently", "flashcards-due")
DECISIONS = {"accept": "accepted", "accepted": "accepted", "dismiss": "dismissed", "dismissed": "dismissed"}
DEFAULT_CONFIG = {
    "weights": {"miss_rate": 0.25, "assisted_share": 0.10, "stage_gap": 0.15, "open_items": 0.15,
                "overdue": 0.10, "staleness": 0.10, "low_confidence": 0.05, "card_lapse_rate": 0.10},
    "min_scored_attempts": 2, "recent_attempts": 10, "unconfirmed_weight": 0.5, "staleness_days": 14,
    "open_items_cap": 3, "label_weak": 0.4, "label_watch": 0.25, "max_proposals": 3,
    "assisted_threshold": 0.5, "stage_up_max_miss": 0.34, "repeat_miss_count": 2,
}
MAX_PROPOSALS_BYTES = 8 * 1024 * 1024
POLICY = {"writes_protocol_state": False, "mastery_automatic": False, "mastery_certified": False}

_IU_ASSESSMENT = re.compile(
    r"\b(?:iu|mycampus|pebblepad|portfolio|(?:oral |written )?project report|case study|research essay|"
    r"oral (?:assignment|defen[cs]e|presentation)|affidavit|submission|citations?|rubric|exam admission|book(?:ing)? (?:an? )?exam)\b",
    re.IGNORECASE,
)
_GUIDELINE_WARNINGS = {
    "stale_warn": "The IU copy was checked at least 28 days ago. Verify current requirements in myCampus.",
    "stale_expired": "The IU copy was checked at least 42 days ago. Verify the current revision before relying on it.",
    "unverified_seed": "This copy has no verified current IU provenance. Confirm requirements in myCampus.",
}
_GENERAL_GUIDELINES = {"academic-formatting", "citation-guidelines", "plagiarism-guidelines", "ai-usage-guidelines"}


_READINESS_ALIAS_INDEX = {}


def _readiness_alias_index(course_id):
    """Index only the identifiers registered for this course's foundations."""
    from render_bridge import _load_unit0_rich, _u0_micro_steps, _u0_items, SAFE_ID
    rich = _load_unit0_rich(course=course_id)
    cached = _READINESS_ALIAS_INDEX.get(course_id)
    if cached and cached[0] is rich:
        return cached[1]
    groups = []
    for canonical, topic in rich.items():
        ids = {canonical}
        for field in ("aliases", "legacy_ids"):
            ids.update(a for a in _u0_items(topic.get(field)) if isinstance(a, str) and SAFE_ID.fullmatch(a))
        for step_id, step in _u0_micro_steps(topic):
            ids.add(step_id)
            ids.update(a for a in _u0_items(step.get("aliases")) if isinstance(a, str) and SAFE_ID.fullmatch(a))
        groups.append(ids)
    index = {}
    for ids in groups:
        for identifier in ids:
            index.setdefault(identifier, []).append(ids)
    ambiguous = frozenset(identifier for identifier, rows in index.items() if len(rows) > 1)
    index = {identifier: frozenset(rows[0] - ambiguous) for identifier, rows in index.items()
             if identifier not in ambiguous}
    result = (index, ambiguous)
    _READINESS_ALIAS_INDEX[course_id] = (rich, result)
    return result



_NON_SUPPORT_LABELS = frozenset({
    "none", "no help", "no assistance", "no support", "unaided", "unassisted", "unknown", "not provided",
    "keine", "keine hilfe", "ohne hilfe", "unbekannt", "ninguna", "sin ayuda", "desconocido",
})


def concrete_support(label):
    """A recorded description of help, rather than a missing or negative marker."""
    if not isinstance(label, str):
        return False
    normalized = " ".join(label.casefold().split()).strip(".")
    return bool(normalized) and normalized not in _NON_SUPPORT_LABELS


def retention_interval_days(attempt):
    days = attempt.get("review_days")
    return days if type(days) is int and 1 <= days <= 365 else RETENTION_DELAY_DAYS


def delayed_retention_ids(ordered_attempts):
    """Delayed attempts require a prior independent success and a later session after its review interval."""
    ready, seen, practice_by_topic = set(), set(), {}
    for created, identifier, attempt in ordered_attempts:
        if identifier in seen:
            continue
        seen.add(identifier)
        session = attempt.get("session_id")
        support = attempt.get("support_used")
        if not session or not isinstance(support, list) or support:
            continue
        topic = attempt.get("topic_id")
        prior = practice_by_topic.setdefault(topic, {})
        stage = attempt.get("stage")
        if stage == "delayed-retention" and any(origin != session and created >= due for origin, due in prior.items()):
            ready.add(identifier)
        if stage in ("independent-execution", "transfer") and attempt.get("result") == "pass":
            due = created + retention_interval_days(attempt) * 86400
            prior[session] = min(due, prior.get(session, due))
    return ready


def topic_readiness(attempts, *, topic_id=None, course_id: str | None = None) -> dict:
    """Report confirmed stages and independent accuracy from distinct recent attempts."""
    highest = None
    independent = []
    matching_ids = {topic_id}
    ambiguous = frozenset()
    if course_id is not None:
        index, ambiguous = _readiness_alias_index(course_id)
        if topic_id in ambiguous:
            matching_ids = set()
        elif topic_id is not None:
            matching_ids = index.get(topic_id, matching_ids)
    eligible = []
    for attempt in attempts or ():
        if not isinstance(attempt, dict) or attempt.get("confirmed") is not True:
            continue
        identifier = attempt.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            continue
        identifier = identifier.strip()
        if course_id is not None and attempt.get("course_id") != course_id:
            continue
        attempt_topic = attempt.get("topic_id")
        if not isinstance(attempt_topic, str) or not attempt_topic.strip():
            continue
        attempt_topic = attempt_topic.strip()
        if attempt_topic in ambiguous:
            continue
        if topic_id is not None and attempt_topic not in matching_ids:
            continue
        if attempt.get("stage") not in STAGES or attempt.get("result") not in (*SCORED, "not_passed"):
            continue
        created = study_timer.parse_iso(attempt.get("created_at"))
        if created is not None:
            eligible.append((created, identifier, attempt))
    seen = set()
    eligible.sort(key=lambda item: (item[0], item[1]))
    retention_ids = delayed_retention_ids(eligible)
    retention_passed = 0
    for _, identifier, attempt in eligible:
        if identifier in seen:
            continue
        seen.add(identifier)
        stage, result = attempt["stage"], attempt["result"]
        if stage == "delayed-retention":
            if identifier not in retention_ids:
                stage = "independent-execution"
            else:
                retention_passed += int(result == "pass")
        rank = STAGES.index(stage)
        unassisted = isinstance(attempt.get("support_used"), list) and len(attempt["support_used"]) == 0
        observed = rank if unassisted else min(rank, INDEPENDENT_FROM - 1)
        if result == "pass":
            highest = observed if highest is None else max(highest, observed)
        if rank >= INDEPENDENT_FROM and unassisted:
            score = attempt.get("score")
            if type(score) not in (int, float) or not 0 <= score <= 1:
                score = 1.0 - SCORED.get(result, 1.0)
            independent.append((score, result == "pass"))
    independent = independent[-5:]
    accuracy = sum(score for score, _ in independent) / len(independent) if independent else None
    status = ("needs_independent_check" if accuracy is None else
              "ready" if accuracy >= READINESS_TARGET and sum(passed for _, passed in independent) >= 2 else "in_progress")
    return {"stage": STAGES[highest] if highest is not None else None,
            "independent_accuracy": accuracy, "target_accuracy": READINESS_TARGET, "status": status,
            "retention_status": "observed" if retention_passed else "pending"}


def iu_guideline_context(course_id: str, message: str, *, mode: str | None = None) -> dict | None:
    """Attach guideline data for assessment turns, without reading workspace drafts."""
    assessment_slug = tutor_modes.ASSESSMENT_MODE_TO_SLUG.get(mode or "")
    module_codes = non_exam_engine.course_assessments(course_id)
    if not (assessment_slug or _IU_ASSESSMENT.search(message) or any(code in message.upper() for code in module_codes)):
        return None
    statuses = guidelines_store.check_staleness()
    assessments, relevant = [], set(_GENERAL_GUIDELINES)
    default_status = "unverified_seed"
    matching_slugs = set()
    rules = {}
    if assessment_slug:
        matching_slugs.add(assessment_slug)
        if mode == "oral_defense":
            matching_slugs.add("oral-project-report")
            relevant.add("online-presentations")
        relevant.update(matching_slugs)
    for code in module_codes:
        definition = non_exam_engine.NON_EXAM_MODULES[code]
        slug = definition["guideline_slug"]
        if matching_slugs and slug not in matching_slugs:
            continue
        relevant.add(slug)
        if definition["oral_timer_enabled"]:
            relevant.add("online-presentations")
    if assessment_slug:
        rules = {slug: (guidelines_store.get_guideline(slug) or {}).get("rules") for slug in sorted(relevant)}
    for code in module_codes:
        definition = non_exam_engine.NON_EXAM_MODULES[code]
        slug = definition["guideline_slug"]
        if matching_slugs and slug not in matching_slugs:
            continue
        module_rules = rules.get(slug) if assessment_slug else (guidelines_store.get_guideline(slug) or {}).get("rules")
        assessments.append({"module_code": code, "assessment_type": definition["assessment_type"],
                            "guideline_slug": slug, "staleness": statuses.get(slug, default_status),
                            "rules": module_rules})
    warnings = {}
    for slug in sorted(relevant):
        status = statuses.get(slug, default_status)
        if status in _GUIDELINE_WARNINGS:
            warnings[slug] = {"staleness": status, "message": _GUIDELINE_WARNINGS[status]}
        elif assessment_slug and not rules.get(slug):
            warnings[slug] = {"staleness": status, "message": "Reviewed rules are unavailable. Check the current requirements in myCampus."}
    if assessment_slug:
        return {"active_assessment_mode": mode, "rules": rules, "warnings": warnings, "non_exam_assessments": assessments}
    if not warnings and not assessments:
        return None
    return {"warnings": warnings, "non_exam_assessments": assessments}


def tutor_root():
    return practice.tutor_root()


def config_path():
    return tutor_root() / "config.json"


def weak_areas_path():
    return tutor_root() / "weak-areas.json"


def proposals_path():
    return tutor_root() / "proposals.jsonl"


def load_config(*, write_defaults=False):
    """(config, note): ``config.json`` merged over the defaults; invalid values fall back to the defaults."""
    problems = []
    with practice.STORE_LOCK:  # the first concurrent reads race to write the defaults
        try:
            raw = read_json(config_path(), 64 * 1024) if config_path().is_file() else None
        except ValueError as exc:
            raw = None
            problems.append(str(exc))
        if raw is None and write_defaults and not config_path().exists():
            atomic_write_json(config_path(), DEFAULT_CONFIG)
    config = {**DEFAULT_CONFIG, "weights": dict(DEFAULT_CONFIG["weights"])}
    if isinstance(raw, dict):
        for key, value in raw.items():
            if key == "weights" and isinstance(value, dict):
                for term, weight in value.items():
                    if term in TERMS and isinstance(weight, (int, float)) and not isinstance(weight, bool) and weight >= 0:
                        config["weights"][term] = float(weight)
                    else:
                        problems.append(f"weights.{term}")
            elif key in DEFAULT_CONFIG and key != "weights" and isinstance(value, (int, float)) \
                    and not isinstance(value, bool) and value >= 0:
                config[key] = value
            else:
                problems.append(key)
    elif raw is not None:
        problems.append("config.json is not an object")
    if sum(config["weights"].values()) <= 0:
        config["weights"] = dict(DEFAULT_CONFIG["weights"])
        problems.append("weights sum to zero")
    note = ("defaults used for: " + ", ".join(problems)) if problems else "ok"
    return config, note


def normalise_confidence(value):
    """Confidence on 0..1 from the app's 1..5 int or the protocol schemas' 0..1 float (G5)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and 0.0 <= value <= 1.0:
        return float(value)
    if value == 0:
        return 0.0
    if 1 <= value <= 5:
        return (float(value) - 1.0) / 4.0
    return None


def _rows(block, key="items"):
    value = block.get(key) if isinstance(block, dict) else None
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


# ------------------------------------------------------------ topic score

def _weight(attempt, cfg):
    return 1.0 if attempt.get("confirmed") else float(cfg["unconfirmed_weight"])


def score_topic(*, attempts, answers, topic_state, reviews, misconceptions, flashcards, last_studied, cfg, now_epoch,
                topic_id=None, course_id=None):
    """One topic's terms, score, label and evidence. Pure: everything it needs is passed in.

    attempts: protocol ``progress.attempts`` rows for this topic.
    answers: quiz answers from the practice store, as attempt-like rows (confirmed, item_id).
    flashcards: ``practice.topic_summary(kind="flashcards")`` row for this topic, or None.
    """
    ordered = sorted(attempts, key=lambda a: str(a.get("created_at") or ""))
    scored = sorted([a for a in ordered if a.get("result") in SCORED] + list(answers),
                    key=lambda a: str(a.get("created_at") or ""))
    recent = scored[-int(cfg["recent_attempts"]):]
    terms, ids = {}, []
    if recent:
        total = sum(_weight(a, cfg) for a in recent)
        fails = sum(1 for a in recent if a["result"] == "fail")
        partials = sum(1 for a in recent if a["result"] == "partial")
        unconfirmed = sum(1 for a in recent if not a.get("confirmed"))
        terms["miss_rate"] = (sum(_weight(a, cfg) * SCORED[a["result"]] for a in recent) / total,
                              f"{fails} fail + {partials} partial of the last {len(recent)} scored "
                              f"({unconfirmed} unconfirmed at weight {cfg['unconfirmed_weight']})")
        ids += [a["id"] for a in recent if a.get("id")]
    if ordered:
        total = sum(_weight(a, cfg) for a in ordered)
        helped = [a for a in ordered if a.get("support_used")]
        terms["assisted_share"] = (sum(_weight(a, cfg) for a in helped) / total,
                                   f"{len(helped)} of {len(ordered)} attempts used support")
        passes = [STAGES.index(a["stage"]) for a in ordered if a.get("confirmed") and a.get("result") == "pass"
                  and a.get("stage") in STAGES]
        independent = [i for a, i in ((a, STAGES.index(a["stage"])) for a in ordered
                                      if a.get("confirmed") and a.get("result") == "pass" and a.get("stage") in STAGES)
                       if i >= INDEPENDENT_FROM and not a.get("support_used")]
        best = max(independent) if independent else None
        terms["stage_gap"] = (1.0 - best / (len(STAGES) - 1) if best is not None else 1.0,
                              f"highest confirmed independent pass: {STAGES[best]}" if best is not None
                              else "no confirmed independent pass yet")
    else:
        passes = []
    pending = [r for r in reviews if r.get("status") == "pending"]
    high = [r for r in pending if r.get("priority") == "high"]
    open_mis = [m for m in misconceptions if m.get("status") == "needs-review"]
    terms["open_items"] = (min(1.0, (len(high) + len(open_mis)) / float(cfg["open_items_cap"])),
                           f"{len(high)} high-priority reviews + {len(open_mis)} misconceptions open")
    overdue = [r for r in pending if (study_timer.parse_iso(r.get("due_at")) or now_epoch + 1) < now_epoch]
    terms["overdue"] = (1.0 if overdue else 0.0,
                        f"{len(overdue)} review(s) overdue" + (f" since {min(r['due_at'] for r in overdue)}" if overdue else ""))
    stamps = [(topic_state.get("last_practiced_at"), "last practised"),
              (ordered[-1].get("created_at") if ordered else None, "last attempt"),
              (max((a.get("created_at") or "" for a in answers), default=None), "last quiz answer"),
              ((flashcards or {}).get("last_reviewed_at"), "last flashcard review"),
              (last_studied, "last timed study")]
    known = [(study_timer.parse_iso(s), label) for s, label in stamps if isinstance(s, str) and s]
    known = [(e, label) for e, label in known if e is not None]
    if known:
        epoch, source = max(known)
        days = max(0.0, (now_epoch - epoch) / 86400.0)
        terms["staleness"] = (min(1.0, days / float(cfg["staleness_days"])), f"{days:.1f} days since {source}")
    else:
        terms["staleness"] = (1.0, "never practised")
    confidence = topic_state.get("confidence")
    if confidence is None:
        confidence = next((a.get("confidence") for a in reversed(ordered) if a.get("confidence") is not None), None)
    norm = normalise_confidence(confidence)
    terms["low_confidence"] = (1.0 - norm, f"confidence {confidence} (normalised {norm:.2f})") if norm is not None \
        else (0.5, "no confidence recorded")
    if flashcards and flashcards.get("reviews"):
        terms["card_lapse_rate"] = (flashcards["lapses"] / flashcards["reviews"],
                                    f"{flashcards['lapses']} lapses in {flashcards['reviews']} flashcard reviews")
        ids += [e for e in flashcards.get("event_ids", []) if e]
    weights = cfg["weights"]
    present = {t: v for t, v in terms.items() if weights.get(t, 0) > 0}
    total_weight = sum(weights[t] for t in present)
    score = sum(weights[t] * v for t, (v, _) in present.items()) / total_weight if total_weight else 0.0
    evidence = len(scored) + int((flashcards or {}).get("reviews", 0))
    if evidence < int(cfg["min_scored_attempts"]):
        label = "insufficient evidence"
    elif score >= cfg["label_weak"]:
        label = "weak"
    elif score >= cfg["label_watch"]:
        label = "watch"
    else:
        label = "on track"
    misses = {}
    for a in scored:
        key = a.get("item_id") or a.get("artifact_id")
        if key and a["result"] in ("fail", "partial"):
            misses[key] = misses.get(key, 0) + 1
    for key, count in ((flashcards or {}).get("misses") or {}).items():
        misses[key] = misses.get(key, 0) + count
    repeat = sorted(k for k, n in misses.items() if n >= int(cfg["repeat_miss_count"]))
    best_any = max(passes) if passes else None
    ids += [r["id"] for r in pending if r.get("id")] + [m["id"] for m in open_mis if m.get("id")]
    return {
        "label": label, "score": round(score, 3), "ranked": label in ("weak", "watch"),
        "terms": {t: {"value": round(v, 3), "weight": weights.get(t, 0), "detail": d} for t, (v, d) in terms.items()},
        "evidence": {"scored": len(scored), "protocol_attempts": len(ordered), "quiz_answers": len(answers),
                     "unconfirmed": sum(1 for a in ordered if not a.get("confirmed")),
                     "flashcard_reviews": int((flashcards or {}).get("reviews", 0)),
                     "open_reviews": len(pending), "open_misconceptions": len(open_mis)},
        "evidence_ids": list(dict.fromkeys(ids)),
        "readiness": topic_readiness(ordered, topic_id=topic_id, course_id=course_id),
        "signals": {"overdue_reviews": [{"id": r.get("id"), "due_at": r.get("due_at"), "reason": r.get("reason")}
                                        for r in overdue],
                    "misconceptions": [{"id": m.get("id"), "description": m.get("description")} for m in open_mis],
                    "due_cards": list((flashcards or {}).get("due_cards", [])), "repeat_misses": repeat,
                    "best_stage": STAGES[best_any] if best_any is not None else None,
                    "next_stage": STAGES[min(best_any + 1, len(STAGES) - 1)] if best_any is not None else STAGES[1]},
    }


# ---------------------------------------------------------- course block

def _touched(row):
    e = row["evidence"]
    return bool(e["scored"] or e["protocol_attempts"] or e["flashcard_reviews"] or e["open_reviews"]
                or e["open_misconceptions"])


def assess_course(hub, course, cfg, moment) -> dict:
    """Score every topic of one course. Reads only; a course without state scores from practice data alone."""
    block = {"course_id": course, "title": COURSE_TITLES.get(course, course), "state": "ok", "detail": None}
    try:
        data = hub.resume(course)
        data = data if isinstance(data, dict) else {}
    except Exception as exc:  # an uninitialised course is a state, not an error
        data, block["state"], block["detail"] = {}, "no-learning-record", str(exc)[:300]
    topics = (data.get("course") or {}).get("topics") if isinstance(data.get("course"), dict) else None
    if not isinstance(topics, list):
        try:
            catalog = hub.catalog()
            rows = catalog.get("courses", []) if isinstance(catalog, dict) else []
            topics = next((r.get("topics") for r in rows if isinstance(r, dict) and r.get("id") == course), [])
        except Exception:
            topics = []
    topics = [t for t in topics or [] if isinstance(t, dict) and isinstance(t.get("id"), str)]
    progress = data.get("progress") if isinstance(data.get("progress"), dict) else {}
    attempts = [{**a, "course_id": course} if a.get("course_id") is None else a
                for a in progress.get("attempts", []) if isinstance(a, dict)
                and (a.get("course_id") is None or a.get("course_id") == course)] \
        if isinstance(progress.get("attempts"), list) else []
    topic_states = progress.get("topics") if isinstance(progress.get("topics"), dict) else {}
    reviews, misconceptions = _rows(data.get("reviews")), _rows(data.get("misconceptions"))
    studied = {}
    try:
        for entry in study_timer.read_entries(course_id=course):
            if entry.get("kind") == "session" and entry.get("topic_id") and (entry.get("counted_seconds") or 0) > 0:
                tid = entry["topic_id"]
                studied[tid] = max(studied.get(tid) or "", entry.get("ended_at") or "") or None
    except ValueError as exc:
        block["ledger"] = f"study ledger not read: {exc}"
    flash = practice.topic_summary(course, now=moment, kind="flashcards")
    answers = {}
    for event in practice.card_events(course):
        if event.get("kind") == "quiz":
            answers.setdefault(event.get("topic_id"), []).append(
                {"id": event.get("event_id"), "result": event.get("result"), "confirmed": True,
                 "created_at": event.get("reviewed_at"), "item_id": event.get("item_id"),
                 "artifact_id": event.get("artifact_id"), "source": "practice"})
    known = {t["id"] for t in topics}
    block["unmapped_practice_reviews"] = sum(len(v) for k, v in answers.items() if k not in known) + \
        sum(v["reviews"] for k, v in flash.items() if k not in known)
    now_epoch = moment.timestamp()
    rows, untouched = [], []
    alias_index, ambiguous = _readiness_alias_index(course)
    for position, topic in enumerate(topics):
        tid = topic["id"]
        state = topic_states.get(tid) if isinstance(topic_states.get(tid), dict) else {}
        matching_ids = alias_index.get(tid, {tid}) if tid not in ambiguous else set()
        row = score_topic(attempts=[a for a in attempts if isinstance(a.get("topic_id"), str)
                                    and a["topic_id"].strip() in matching_ids
                                    and a["topic_id"].strip() not in ambiguous], answers=answers.get(tid, []),
                          topic_state=state, reviews=[r for r in reviews if r.get("topic_id") == tid],
                          misconceptions=[m for m in misconceptions if m.get("topic_id") == tid],
                          flashcards=flash.get(tid), last_studied=studied.get(tid), cfg=cfg, now_epoch=now_epoch,
                          topic_id=tid, course_id=course)
        if _touched(row):
            rows.append({"topic_id": tid, "title": topic.get("title") or tid, "position": position, **row})
        else:
            untouched.append(tid)
    order = {"weak": 0, "watch": 0, "on track": 1, "insufficient evidence": 2}
    rows.sort(key=lambda r: (order[r["label"]], -r["score"] if r["ranked"] else 0, r["position"]))
    try:
        index = practice.guide(course)
    except (ValueError, OSError):
        index = None
    for row in rows:
        row["practice_scope"] = practice.scope_for_topic(index, row["topic_id"])
        row.pop("position")
    block.update({"topics": rows, "untouched": {"label": "insufficient evidence", "count": len(untouched),
                                                "topic_ids": untouched},
                  "counts": {label: sum(1 for r in rows if r["label"] == label) for label in order}})
    block["counts"]["insufficient evidence"] += len(untouched)
    return block


# -------------------------------------------------------------- proposals

STYLES = styles.VARIANT_KEYS          # the one style table, content/styles.py
_TRIGGERS = ("misconception-fix", "review-now")


def proposal_type(row, cfg):
    """The one practice type a topic row calls for, or None. Factual triggers first, then weakness."""
    signals, terms = row["signals"], row["terms"]
    if signals["misconceptions"]:
        return "misconception-fix"
    if signals["overdue_reviews"]:
        return "review-now"
    if signals["due_cards"]:
        return "flashcards-due"
    if signals["repeat_misses"]:
        return "explain-differently"
    if not row["ranked"]:
        return None
    if terms.get("assisted_share", {}).get("value", 0) >= cfg["assisted_threshold"]:
        return "worked-example-then-try"
    miss = terms.get("miss_rate", {}).get("value")
    best = signals["best_stage"]
    if miss is not None and miss < cfg["stage_up_max_miss"] and (best is None or STAGES.index(best) < INDEPENDENT_FROM):
        return "stage-up"
    return "retrieval-drill"


def _why(kind, row, cfg):
    signals, terms = row["signals"], row["terms"]
    lead = {
        "misconception-fix": lambda: f"open misconception: {(signals['misconceptions'][0]['description'] or '')[:160]}",
        "review-now": lambda: f"review overdue since {signals['overdue_reviews'][0]['due_at']}",
        "flashcards-due": lambda: f"{len(signals['due_cards'])} flashcard(s) due",
        "explain-differently": lambda: f"{len(signals['repeat_misses'])} question(s) missed {cfg['repeat_miss_count']}+ times",
        "worked-example-then-try": lambda: f"assisted share {terms['assisted_share']['value']:.2f}: {terms['assisted_share']['detail']}",
        "stage-up": lambda: f"miss rate {terms['miss_rate']['value']:.2f} but best stage {signals['best_stage'] or 'none'}",
        "retrieval-drill": lambda: f"score {row['score']:.2f} ({row['label']})",
    }[kind]()
    top = sorted(((t["value"] * t["weight"], name, t) for name, t in terms.items() if t["value"] > 0), reverse=True)[:3]
    rest = "; ".join(f"{name.replace('_', ' ')} {t['value']:.2f} ({t['detail']})" for _, name, t in top)
    return f"{lead}. Score {row['score']:.2f}, label {row['label']}. {rest}".strip()


def _action(kind, row):
    signals = row["signals"]
    action = {"practice_scope": row.get("practice_scope")}
    if kind == "retrieval-drill":
        action["questions"] = 3
    elif kind == "review-now":
        action["review_id"] = signals["overdue_reviews"][0]["id"]
    elif kind == "misconception-fix":
        action.update(misconception_id=signals["misconceptions"][0]["id"],
                      description=signals["misconceptions"][0]["description"])
    elif kind == "flashcards-due":
        action["card_ids"] = signals["due_cards"][:50]
    elif kind == "explain-differently":
        action.update(item_ids=signals["repeat_misses"][:20], styles=list(STYLES))
    elif kind == "stage-up":
        action.update(from_stage=signals["best_stage"], to_stage=signals["next_stage"])
    elif kind == "worked-example-then-try":
        action["steps"] = ["study one worked example", "try a fresh problem without support"]
    return action


def proposal_states() -> dict:
    """{proposal_id: proposal with its current status}, replayed from proposals.jsonl."""
    out = {}
    for event in read_jsonl(proposals_path(), MAX_PROPOSALS_BYTES):
        if not isinstance(event, dict) or event.get("schema") != PROPOSAL_SCHEMA:
            raise ValueError("proposals.jsonl contains an unsupported record")
        pid = event.get("proposal_id")
        if event.get("event") == "proposed" and isinstance(event.get("proposal"), dict):
            out[pid] = {**event["proposal"], "status": "open"}
        elif event.get("event") in ("accepted", "dismissed") and pid in out:
            out[pid].update(status=event["event"], decided_at=event.get("at"))
    return out


def _propose(block, cfg, moment, states):
    """Up to ``max_proposals`` proposals for a course: at most one per topic per day, appended once."""
    day = moment.date().isoformat()
    taken = {(p["course_id"], p["topic_id"]): p for p in states.values() if p.get("date") == day}
    candidates = []
    for rank, row in enumerate(block.get("topics", [])):
        kind = proposal_type(row, cfg)
        if kind:
            candidates.append((0 if kind in _TRIGGERS else 1, rank, kind, row))
    out = []
    for _, _, kind, row in sorted(candidates, key=lambda c: c[:2]):
        if len(out) >= int(cfg["max_proposals"]):
            break
        existing = taken.get((block["course_id"], row["topic_id"]))
        if existing is not None:
            if existing["status"] != "dismissed":
                out.append(existing)
            continue
        pid = "tp-" + hashlib.sha256(f"{block['course_id']}|{row['topic_id']}|{kind}|{day}".encode()).hexdigest()[:16]
        proposal = {"proposal_id": pid, "type": kind, "course_id": block["course_id"], "topic_id": row["topic_id"],
                    "topic_title": row["title"], "date": day, "created_at": iso(moment), "label": row["label"],
                    "score": row["score"], "why": _why(kind, row, cfg),
                    "why_terms": {name: t["value"] for name, t in row["terms"].items()},
                    "evidence_ids": row["evidence_ids"][:40], "action": _action(kind, row),
                    "mastery_certified": False}
        append_jsonl(proposals_path(), {"schema": PROPOSAL_SCHEMA, "event": "proposed", "proposal_id": pid,
                                        "at": proposal["created_at"], "proposal": proposal})
        states[pid] = taken[(block["course_id"], row["topic_id"])] = {**proposal, "status": "open"}
        out.append(states[pid])
    return out


# ------------------------------------------------------------- public API

def _same_assessment(stored, block) -> bool:
    """True when a stored course entry already says what *block* says (``generated_at`` aside)."""
    if not isinstance(stored, dict):
        return False
    fresh = json.loads(json.dumps(block, ensure_ascii=False))  # tuples -> lists, as stored
    return {k: v for k, v in stored.items() if k != "generated_at"} == fresh


def _store_snapshot(blocks, generated) -> bool:
    """Merge *blocks* into ``weak-areas.json``; replace the file only when an assessment changed.

    The caller holds ``practice.STORE_LOCK``. A course entry's ``generated_at`` is when its
    assessment last changed, so a read that changes nothing writes nothing.
    """
    snapshot = read_json(weak_areas_path(), 16 * 1024 * 1024) if weak_areas_path().is_file() else None
    stored = snapshot.get("courses") if isinstance(snapshot, dict) and isinstance(snapshot.get("courses"), dict) else None
    courses = dict(stored or {})
    changed = stored is None or snapshot.get("schema") != SNAPSHOT_SCHEMA
    for block in blocks:
        if not _same_assessment(courses.get(block["course_id"]), block):
            courses[block["course_id"]] = {**block, "generated_at": generated}
            changed = True
    if changed:
        atomic_write_json(weak_areas_path(), {"schema": SNAPSHOT_SCHEMA, "generated_at": generated, "courses": courses})
    return changed


def weak_areas(hub, course_id=None, *, now=None) -> dict:
    """F6: weak areas for one course, or every course when *course_id* is None.

    Merges into ``weak-areas.json`` only when an assessment changed, and appends any
    new proposals to ``proposals.jsonl``, both under ``practice.STORE_LOCK``: the GUI
    reads this several times at once. Never writes the Learning Protocol state.
    """
    if course_id is not None and course_id not in COURSES:
        raise ValueError("Unknown course")
    moment = as_datetime(now)
    cfg, note = load_config(write_defaults=True)
    blocks = [assess_course(hub, course, cfg, moment) for course in ([course_id] if course_id else COURSES)]
    generated = iso(moment)
    with practice.STORE_LOCK:  # read-decide-append: one proposal per topic per day, never two
        states = proposal_states()
        for block in blocks:
            block["proposals"] = _propose(block, cfg, moment, states)
        _store_snapshot(blocks, generated)
    return {"schema": SNAPSHOT_SCHEMA, "generated_at": generated, "config": note, "weights": cfg["weights"],
            "policy": {**POLICY, "min_scored_attempts": cfg["min_scored_attempts"],
                       "unconfirmed_weight": cfg["unconfirmed_weight"],
                       "labels": ["weak", "watch", "on track", "insufficient evidence"]},
            "courses": blocks, "proposals": [p for block in blocks for p in block["proposals"]]}


def list_proposals(course_id=None, status="open") -> dict:
    """Proposals by status (open | accepted | dismissed | all), newest first."""
    if course_id is not None and course_id not in COURSES:
        raise ValueError("Unknown course")
    if status not in ("open", "accepted", "dismissed", "all"):
        raise ValueError("status must be open, accepted, dismissed or all")
    states = proposal_states()
    # One proposal per topic per day, but an open one was never retired: from day two the open list held
    # one per day for the same topic, and a dismissed newest let yesterday's come back. Only the newest
    # proposal of a topic can be open; older ones stay in the history (status "all") (R17 K5).
    newest = {}
    for p in states.values():
        key, stamp = (p.get("course_id"), p.get("topic_id")), (p.get("created_at") or "", p["proposal_id"])
        if key not in newest or stamp > newest[key][0]:
            newest[key] = (stamp, p["proposal_id"])
    superseded = {pid for pid, p in states.items() if newest[(p.get("course_id"), p.get("topic_id"))][1] != pid}
    rows = [p for p in states.values()
            if (course_id is None or p.get("course_id") == course_id) and (status == "all" or p["status"] == status)
            and not (status == "open" and p["proposal_id"] in superseded)]
    rows.sort(key=lambda p: (p.get("created_at") or "", p["proposal_id"]), reverse=True)
    return {"proposals": rows, "count": len(rows), "status": status, "course_id": course_id}


def decide(pid, decision, *, now=None) -> dict:
    """F6: the learner's accept or dismiss of one proposal, appended to proposals.jsonl. Idempotent."""
    status = DECISIONS.get(decision) if isinstance(decision, str) else None
    if status is None:
        raise ValueError("decision must be accept or dismiss")
    if not isinstance(pid, str) or not pid.startswith("tp-") or len(pid) != 19:
        raise ValueError("Invalid proposal id")
    with practice.STORE_LOCK:  # check-then-append: two decisions at once must not both land
        proposal = proposal_states().get(pid)
        if proposal is None:
            raise KeyError("Unknown proposal")
        if proposal["status"] == status:
            return {"status": f"already-{status}", "proposal_id": pid, "proposal": proposal}
        if proposal["status"] != "open":
            raise ValueError(f"Proposal was already {proposal['status']}")
        at = iso(as_datetime(now))
        append_jsonl(proposals_path(), {"schema": PROPOSAL_SCHEMA, "event": status, "proposal_id": pid, "at": at})
    return {"status": status, "proposal_id": pid, "decided_at": at,
            "proposal": {**proposal, "status": status, "decided_at": at}}
