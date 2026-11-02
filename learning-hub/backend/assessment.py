"""Validated assessment types and server-side grading for Learning Hub.

The practice store predates richer item formats and therefore keeps its legacy
``choices``/``correct`` fields.  This module adds an optional ``assessment`` object
without changing those items.  It is deliberately independent of ``practice.py`` so
the store can validate an item before writing it; the one operation that also records
an SM-2 review imports the store lazily.

Supported contracts:

* ``single_choice`` -- one option index;
* ``multiple_select`` -- a set of option indexes, proportionally scored;
* ``matching`` -- stable pair ids, one point per correct pair;
* ``ordering`` -- stable step ids, adjacent-pair credit;
* ``numeric`` -- a finite target and an explicit tolerance;
* ``open_response`` -- weighted rubric criteria with observable evidence terms.

The server grades the submitted response and returns criterion-level feedback.  The
client never decides correctness for an extended item.
"""
from __future__ import annotations

import math
import re
from decimal import Decimal, InvalidOperation

TYPES = (
    "single_choice",
    "multiple_select",
    "matching",
    "ordering",
    "numeric",
    "open_response",
)
ALIASES = {
    "single": "single_choice",
    "single-choice": "single_choice",
    "multiple": "multiple_select",
    "multi_select": "multiple_select",
    "multiple-select": "multiple_select",
    "match": "matching",
    "order": "ordering",
    "numeric_response": "numeric",
    "open": "open_response",
    "open-response": "open_response",
}
MAX_OPTIONS = 10
MAX_PAIRS = 8
MAX_STEPS = 12
MAX_CRITERIA = 8
MAX_TEXT = 4000
MAX_EVIDENCE = 12
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,79}$")
QUALITY = {"right": 4, "partly": 2, "wrong": 1}


def _text(value, name, *, cap=MAX_TEXT):
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        raise ValueError(f"{name} must be non-empty text of at most {cap} characters")
    return value.strip()


def _id(value, name):
    if not isinstance(value, str) or not ID_RE.fullmatch(value):
        raise ValueError(f"{name} must be a stable identifier")
    return value


def _number(value, name):
    if type(value) not in (int, float) or not math.isfinite(float(value)):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def canonical_type(value):
    if not isinstance(value, str):
        raise ValueError("assessment.type must be text")
    kind = ALIASES.get(value.strip().lower(), value.strip().lower())
    if kind not in TYPES:
        raise ValueError("assessment.type must be one of " + ", ".join(TYPES))
    return kind


def _rows(value, name, *, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{name} must contain {minimum} to {maximum} entries")
    return value


def _option_rows(value, name):
    rows, ids = [], set()
    for index, row in enumerate(_rows(value, name, minimum=2, maximum=MAX_OPTIONS)):
        if not isinstance(row, dict) or set(row) != {"id", "text"}:
            raise ValueError(f"{name} entries require exactly id and text")
        ident = _id(row["id"], f"{name} id")
        if ident in ids:
            raise ValueError(f"{name} ids must be unique")
        ids.add(ident)
        rows.append({"id": ident, "text": _text(row["text"], f"{name} text", cap=1000)})
    return rows


def _rubric(value):
    rows, ids = [], set()
    for index, row in enumerate(_rows(value, "rubric", minimum=1, maximum=MAX_CRITERIA)):
        if not isinstance(row, dict) or set(row) - {"id", "label", "weight", "evidence"} \
                or not {"id", "label", "weight"} <= set(row):
            raise ValueError("Each rubric criterion requires id, label, weight and optional evidence")
        ident = _id(row["id"], "rubric id")
        if ident in ids:
            raise ValueError("Rubric ids must be unique")
        ids.add(ident)
        evidence = row.get("evidence", [])
        if not isinstance(evidence, list) or len(evidence) > MAX_EVIDENCE \
                or any(not isinstance(item, str) or not item.strip() or len(item) > 200 for item in evidence):
            raise ValueError("rubric evidence must be a list of up to 12 short strings")
        rows.append({"id": ident, "label": _text(row["label"], "rubric label", cap=300),
                     "weight": max(0.01, _number(row["weight"], "rubric weight")),
                     "evidence": list(dict.fromkeys(item.strip() for item in evidence))})
    return rows


def clean_definition(raw, *, answer=None):
    """Validate and canonicalise one optional extended assessment definition."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError("assessment must be an object")
    kind = canonical_type(raw.get("type"))
    if kind == "single_choice":
        allowed = {"type", "options", "correct"}
        if set(raw) - allowed or not {"options", "correct"} <= set(raw):
            raise ValueError("single_choice requires options and correct")
        options = _option_rows(raw["options"], "options")
        if type(raw["correct"]) is not int or not 0 <= raw["correct"] < len(options):
            raise ValueError("single_choice correct must index one option")
        return {"type": kind, "options": options, "correct": raw["correct"]}
    if kind == "multiple_select":
        allowed = {"type", "options", "correct", "partial_credit"}
        if set(raw) - allowed or not {"options", "correct"} <= set(raw):
            raise ValueError("multiple_select requires options and correct")
        options = _option_rows(raw["options"], "options")
        correct = raw["correct"]
        if not isinstance(correct, list) or not correct or any(type(i) is not int for i in correct) \
                or len(set(correct)) != len(correct) or any(not 0 <= i < len(options) for i in correct):
            raise ValueError("multiple_select correct must be unique option indexes")
        return {"type": kind, "options": options, "correct": sorted(correct),
                "partial_credit": "proportional"}
    if kind == "matching":
        allowed = {"type", "left", "right", "correct", "partial_credit"}
        if set(raw) - allowed or not {"type", "left", "right", "correct"} <= set(raw):
            raise ValueError("matching requires left, right and correct")
        left = _option_rows(raw["left"], "left")
        right = _option_rows(raw["right"], "right")
        correct = raw["correct"]
        left_ids, right_ids = {row["id"] for row in left}, {row["id"] for row in right}
        if not isinstance(correct, dict) or set(correct) != left_ids \
                or any(not isinstance(v, str) or v not in right_ids for v in correct.values()) \
                or len(set(correct.values())) != len(correct):
            raise ValueError("matching correct must map every left id to one unique right id")
        return {"type": kind, "left": left, "right": right, "correct": dict(correct),
                "partial_credit": "one point per pair"}
    if kind == "ordering":
        allowed = {"type", "steps", "correct_order", "partial_credit"}
        if set(raw) - allowed or not {"type", "steps", "correct_order"} <= set(raw):
            raise ValueError("ordering requires steps and correct_order")
        steps = _option_rows(raw["steps"], "steps")
        order = raw["correct_order"]
        ids = [row["id"] for row in steps]
        if not isinstance(order, list) or len(order) != len(ids) \
                or any(not isinstance(item, str) for item in order) or sorted(order) != sorted(ids):
            raise ValueError("ordering correct_order must contain every step id once")
        return {"type": kind, "steps": steps, "correct_order": order,
                "partial_credit": "adjacent pair credit"}
    if kind == "numeric":
        allowed = {"type", "target", "tolerance", "unit"}
        if set(raw) - allowed or "target" not in raw:
            raise ValueError("numeric requires target and may carry tolerance and unit")
        target = _number(raw["target"], "numeric target")
        tolerance = _number(raw.get("tolerance", 0), "numeric tolerance")
        if tolerance < 0:
            raise ValueError("numeric tolerance cannot be negative")
        unit = raw.get("unit", "")
        if not isinstance(unit, str) or len(unit) > 40:
            raise ValueError("numeric unit must be short text")
        return {"type": kind, "target": target, "tolerance": tolerance, "unit": unit.strip()}
    allowed = {"type", "rubric", "model_answer"}
    if set(raw) - allowed or "rubric" not in raw:
        raise ValueError("open_response requires rubric and may carry model_answer")
    return {"type": kind, "rubric": _rubric(raw["rubric"]),
            "model_answer": _text(raw.get("model_answer") or answer or "", "model_answer", cap=8000)}


def _fraction_or_decimal(value) -> float | None:
    raw = " ".join(str(value or "").strip().replace("−", "-").split())
    if not raw or len(raw) > 80:
        return None
    raw = (raw.replace("\\frac", "").replace("\\times", "*").replace("\\cdot", "*")
           .replace("^{", "^").replace("{", "").replace("}", "").replace("$", "").replace(" ", ""))
    try:
        scientific = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)\*10\^([+-]?\d{1,3})", raw)
        if scientific:
            return float(Decimal(scientific[1]) * (Decimal(10) ** int(scientific[2])))
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?/[+-]?\d+(?:\.\d+)?", raw):
            top, bottom = raw.split("/", 1)
            denominator = Decimal(bottom)
            return None if denominator == 0 else float(Decimal(top) / denominator)
        percent = raw.endswith("%")
        if percent:
            raw = raw[:-1].strip()
        result = Decimal(raw)
        return float(result / 100 if percent else result)
    except (InvalidOperation, ValueError, ZeroDivisionError):
        return None


def infer(item):
    """The item's extended definition, or the legacy equivalent inferred from its fields."""
    explicit = clean_definition(item.get("assessment"), answer=item.get("answer"))
    if explicit is not None:
        return explicit
    choices = item.get("choices") if isinstance(item.get("choices"), list) else []
    if len(choices) >= 2:
        options = [{"id": f"o{index + 1}", "text": str(value)} for index, value in enumerate(choices)]
        correct = item.get("correct")
        if type(correct) is int and 0 <= correct < len(options):
            return {"type": "single_choice", "options": options, "correct": correct}
    target = _fraction_or_decimal(item.get("answer"))
    if target is not None:
        return {"type": "numeric", "target": target, "tolerance": 0.0, "unit": ""}
    return {"type": "open_response", "rubric": [],
            "model_answer": str(item.get("answer") or "")[:8000]}


def public(item):
    """The safe display contract. Practice answers are released only after checking."""
    definition = infer(item)
    if definition["type"] == "single_choice":
        return {"type": "single_choice", "options": definition["options"],
                "select_all": False, "partial_credit": "all or nothing"}
    if definition["type"] == "multiple_select":
        return {"type": "multiple_select", "options": definition["options"], "select_all": True,
                "partial_credit": definition["partial_credit"]}
    if definition["type"] == "matching":
        return {"type": "matching", "left": definition["left"], "right": definition["right"],
                "partial_credit": definition["partial_credit"]}
    if definition["type"] == "ordering":
        return {"type": "ordering", "steps": definition["steps"],
                "partial_credit": definition["partial_credit"]}
    if definition["type"] == "numeric":
        return {"type": "numeric", "unit": definition["unit"]}
    return {"type": "open_response",
            "rubric": [{key: row[key] for key in ("id", "label", "weight")}
                       for row in definition["rubric"]]}


def _result(earned, total, *, feedback, correct=None, criteria=None, correct_ids=None):
    total = float(total)
    earned = max(0.0, min(total, float(earned)))
    ratio = 1.0 if total == 0 else earned / total
    verdict = "right" if ratio >= 0.999 else ("partly" if ratio > 0 else "wrong")
    return {"status": "graded", "score": {"earned": round(earned, 3), "total": round(total, 3),
                                         "percent": int(round(ratio * 100)), "verdict": verdict},
            "feedback": list(feedback), "correct": correct, "correct_ids": correct_ids,
            "criteria": criteria or [], "quality": QUALITY[verdict]}


def grade(definition, response):
    """Grade one response against a cleaned definition."""
    kind = definition["type"]
    if kind == "single_choice":
        picked = response.get("choice") if isinstance(response, dict) else None
        correct = type(picked) is int and picked == definition["correct"]
        return _result(1 if correct else 0, 1,
                       feedback=["Correct." if correct else "That choice is not the keyed answer."],
                       correct=definition["options"][definition["correct"]]["text"],
                       correct_ids=[definition["options"][definition["correct"]]["id"]])
    if kind == "multiple_select":
        picked = response.get("choices") if isinstance(response, dict) else None
        if not isinstance(picked, list) or any(type(i) is not int for i in picked):
            raise ValueError("multiple_select response requires choices")
        wanted = set(definition["correct"])
        got = set(picked)
        hits = len(wanted & got)
        misses = len(got - wanted)
        # Each keyed choice earns an equal share, while each distractor cancels one
        # share. Without that penalty, selecting every option would score 100%.
        earned = max(0, hits - misses)
        feedback = [f"{hits} of {len(wanted)} keyed choices selected."]
        if misses:
            feedback.append(f"{misses} selected choice(s) do not belong to the keyed set.")
        return _result(earned, len(wanted), feedback=feedback,
                       correct=[definition["options"][i]["text"] for i in definition["correct"]],
                       correct_ids=[definition["options"][i]["id"] for i in definition["correct"]])
    if kind == "matching":
        picked = response.get("pairs") if isinstance(response, dict) else None
        if not isinstance(picked, dict):
            raise ValueError("matching response requires pairs")
        correct = definition["correct"]
        hits = sum(1 for left, right in correct.items() if picked.get(left) == right)
        feedback = [f"{hits} of {len(correct)} pairs match."]
        return _result(hits, len(correct), feedback=feedback, correct=correct)
    if kind == "ordering":
        picked = response.get("order") if isinstance(response, dict) else None
        wanted = definition["correct_order"]
        if not isinstance(picked, list) or any(not isinstance(item, str) for item in picked) \
                or sorted(picked) != sorted(wanted):
            raise ValueError("ordering response must contain every step id once")
        hits = sum(1 for left, right in zip(picked, picked[1:])
                   for want_left, want_right in zip(wanted, wanted[1:])
                   if left == want_left and right == want_right)
        feedback = [f"{hits} of {max(0, len(wanted) - 1)} adjacent pairs are in order."]
        return _result(hits, max(1, len(wanted) - 1), feedback=feedback, correct=list(wanted))
    if kind == "numeric":
        value = _fraction_or_decimal(response.get("value") if isinstance(response, dict) else response)
        if value is None:
            return _result(0, 1, feedback=["That answer is not a number this check can read."],
                           correct=definition["target"])
        correct = abs(value - definition["target"]) <= definition["tolerance"] + 1e-12
        return _result(1 if correct else 0, 1,
                       feedback=["Your value matches the target." if correct else
                                 "Your value is outside the accepted tolerance."],
                       correct={"target": definition["target"], "tolerance": definition["tolerance"],
                                "unit": definition["unit"]})
    text = response.get("text") if isinstance(response, dict) else response
    if not isinstance(text, str) or len(text) > 8000:
        raise ValueError("open_response response requires bounded text")
    words = set(re.findall(r"[a-z0-9]+", text.lower()))
    criteria = []
    earned = total = 0.0
    for row in definition["rubric"]:
        weight = row["weight"]
        total += weight
        if row["evidence"]:
            terms = [set(re.findall(r"[a-z0-9]+", item.lower())) for item in row["evidence"]]
            matched = any(term and term <= words for term in terms)
        else:
            anchor = set(re.findall(r"[a-z0-9]+", row["label"].lower()))
            stop = {"the", "and", "for", "with", "from", "into", "that", "this", "your", "their"}
            matched = len((anchor - stop) & words) >= min(2, max(1, len(anchor - stop)))
        if matched:
            earned += weight
        criteria.append({"id": row["id"], "label": row["label"], "weight": weight,
                         "met": matched})
    if total == 0:
        model = set(re.findall(r"[a-z0-9]+", definition["model_answer"].lower()))
        overlap = len(model & words) / max(1, len(model))
        earned = 1 if overlap >= 0.35 else 0
        total = 1
    feedback = [("Met: " if row["met"] else "Needs evidence: ") + row["label"] for row in criteria]
    return _result(earned, total, feedback=feedback, criteria=criteria,
                   correct=definition["model_answer"])


def grade_and_review(course_id, set_id, card_id, response):
    """Grade one answer and append its review to the existing SM-2 ledger."""
    import practice

    course = practice.check_course(course_id)
    found_course, pset, item = practice.find_card(card_id, set_id)
    if found_course != course or pset.get("set_id") != set_id:
        raise ValueError("That question does not belong to this course and set")
    result = grade(infer(item), response)
    reviewed = practice.review(card_id, result["quality"], set_id=set_id)
    result["schedule"] = reviewed["schedule"]
    result["event_id"] = reviewed["event_id"]
    return result
