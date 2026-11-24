"""Private degree-plan truth and pace calculations for Learning Hub.

The official degree inventory is public planning data. A learner's transcript,
grades and completion dates are private and live only in app-owned data at
``data/degree/progress.json``. Nothing in this module infers credit from course
activity: a module contributes credits only when its status is ``passed`` and it
has an explicit credit value.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

SCHEMA = "learning-hub.degree-progress/v1"
MAX_RECORD_BYTES = 256 * 1024
MAX_HANDBOOK_BYTES = 256 * 1024
MAX_MODULES = 128
STATUSES = ("passed", "enrolled", "pending", "deferred", "unknown")
PRIORITY_TIERS = ("Tier 1", "Tier 2", "Tier 3")
ASSESSMENT_STATES = ("planned", "submitted", "awaiting-correction", "completed", "returned")
_CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_COURSE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_OP_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_UPDATE_LOCK = threading.RLock()


def _app_data() -> Path:
    return Path(__file__).resolve().parents[1] / "data"


def progress_path() -> Path:
    return _app_data() / "degree" / "progress.json"


def template_path() -> Path:
    return Path(__file__).resolve().parents[1] / "setup" / "degree-progress.template.json"


def handbook_path() -> Path:
    return Path(__file__).resolve().parents[1] / "setup" / "baai-handbook-catalog.json"


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _date(value, field: str, *, required: bool = True):
    if value in (None, "") and not required:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError(f"{field} must be an ISO date (YYYY-MM-DD)")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{field} must be a real calendar date") from None


def _text(value, field: str, limit: int, *, required: bool = True):
    if value in (None, "") and not required:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text")
    text = value.strip()
    if required and not text:
        raise ValueError(f"{field} is required")
    if len(text) > limit:
        raise ValueError(f"{field} is longer than {limit} characters")
    return text


def _credits(value, field: str = "credits", *, required: bool = True):
    if value is None and not required:
        return 0
    if type(value) is not int or value < 0 or value > 120:
        raise ValueError(f"{field} must be a whole number from 0 to 120")
    return value


def _instant(value, field: str, *, required: bool = False):
    if value in (None, "") and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be a real ISO-8601 timestamp") from None
    if parsed.tzinfo is None:
        raise ValueError(f"{field} must include a UTC offset")
    return parsed.isoformat()


def _code_list(value, field: str, limit: int = 32) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"{field} must be a list of at most {limit} codes")
    out = []
    for item in value:
        if not isinstance(item, str) or not _CODE.fullmatch(item):
            raise ValueError(f"{field} contains an invalid code")
        if item not in out:
            out.append(item)
    return out


def _assessment(raw, index: int) -> dict | None:
    if raw in (None, {}):
        return None
    if not isinstance(raw, dict):
        raise ValueError(f"modules[{index}].assessment must be an object")
    allowed = {
        "state", "title", "submitted_at", "due_at", "marks_available_at",
        "submission_reference", "source",
    }
    if set(raw) - allowed:
        raise ValueError(
            "Unsupported assessment field: " + ", ".join(sorted(set(raw) - allowed))
        )
    state = raw.get("state")
    if state not in ASSESSMENT_STATES:
        raise ValueError(
            f"modules[{index}].assessment.state must be one of "
            + ", ".join(ASSESSMENT_STATES)
        )
    submitted = _instant(
        raw.get("submitted_at"),
        f"modules[{index}].assessment.submitted_at",
        required=state in {"submitted", "awaiting-correction", "completed", "returned"},
    )
    return {
        "state": state,
        "title": _text(raw.get("title"), f"modules[{index}].assessment.title", 300),
        "submitted_at": submitted,
        "due_at": _instant(raw.get("due_at"), f"modules[{index}].assessment.due_at"),
        "marks_available_at": _instant(
            raw.get("marks_available_at"),
            f"modules[{index}].assessment.marks_available_at",
        ),
        "submission_reference": _text(
            raw.get("submission_reference"),
            f"modules[{index}].assessment.submission_reference",
            128,
            required=False,
        ),
        "source": _text(
            raw.get("source"),
            f"modules[{index}].assessment.source",
            200,
            required=False,
        ),
    }


def _module(raw: dict, index: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"module {index + 1} must be an object")
    unknown = set(raw) - {
        "code", "title", "credits", "status", "semester", "grade", "score",
        "completed_at", "learning_hub_course_id", "course_codes", "workload_hours",
        "exam_type", "prerequisite_codes", "prerequisite_groups", "source_pages", "module_type",
        "assessment", "priority_tier", "priority_rationale",
    }
    if unknown:
        raise ValueError("Unsupported module field: " + ", ".join(sorted(unknown)))
    code = _text(raw.get("code"), f"modules[{index}].code", 64)
    if not _CODE.fullmatch(code):
        raise ValueError(f"modules[{index}].code is not a valid module code")
    status = raw.get("status", "pending")
    if status not in STATUSES:
        raise ValueError(f"modules[{index}].status must be one of " + ", ".join(STATUSES))
    semester = raw.get("semester")
    if type(semester) is not int or not 1 <= semester <= 12:
        raise ValueError(f"modules[{index}].semester must be from 1 to 12")
    completed = _date(raw.get("completed_at"), f"modules[{index}].completed_at", required=False)
    if status == "passed" and completed is None:
        raise ValueError(f"modules[{index}].completed_at is required for a passed module")
    course_id = _text(raw.get("learning_hub_course_id"), f"modules[{index}].learning_hub_course_id",
                      128, required=False)
    if course_id and not _COURSE_ID.fullmatch(course_id):
        raise ValueError(f"modules[{index}].learning_hub_course_id is invalid")
    workload = raw.get("workload_hours")
    if workload is not None and (type(workload) is not int or workload < 1 or workload > 2000):
        raise ValueError(f"modules[{index}].workload_hours must be from 1 to 2000")
    source_pages = raw.get("source_pages", [])
    if not isinstance(source_pages, list) or len(source_pages) > 32 \
            or any(type(page) is not int or page < 1 or page > 2000 for page in source_pages):
        raise ValueError(f"modules[{index}].source_pages must contain page numbers from 1 to 2000")
    prerequisite_groups = raw.get("prerequisite_groups")
    if prerequisite_groups is None:
        prerequisite_groups = [[code] for code in _code_list(
            raw.get("prerequisite_codes"), f"modules[{index}].prerequisite_codes")]
    if not isinstance(prerequisite_groups, list) or len(prerequisite_groups) > 16:
        raise ValueError(f"modules[{index}].prerequisite_groups must be a list")
    clean_groups = [
        _code_list(group, f"modules[{index}].prerequisite_groups[{group_index}]", limit=16)
        for group_index, group in enumerate(prerequisite_groups)
    ]
    if any(not group for group in clean_groups):
        raise ValueError(f"modules[{index}].prerequisite_groups cannot contain an empty group")
    assessment = _assessment(raw.get("assessment"), index)
    if assessment and assessment["state"] in {"submitted", "awaiting-correction"} \
            and status != "enrolled":
        raise ValueError(
            f"modules[{index}].assessment.state {assessment['state']} requires enrolled module status"
        )
    result = {
        "code": code,
        "title": _text(raw.get("title"), f"modules[{index}].title", 300),
        "credits": _credits(raw.get("credits", 5), f"modules[{index}].credits"),
        "status": status,
        "semester": semester,
        "grade": _text(raw.get("grade"), f"modules[{index}].grade", 32, required=False),
        "score": _text(raw.get("score"), f"modules[{index}].score", 32, required=False),
        "completed_at": completed.isoformat() if completed else None,
        "learning_hub_course_id": course_id,
        "course_codes": _code_list(raw.get("course_codes"), f"modules[{index}].course_codes"),
        "workload_hours": workload,
        "exam_type": _text(raw.get("exam_type"), f"modules[{index}].exam_type", 300, required=False),
        "prerequisite_codes": list(dict.fromkeys(code for group in clean_groups for code in group)),
        "prerequisite_groups": clean_groups,
        "source_pages": list(dict.fromkeys(source_pages)),
        "module_type": _text(raw.get("module_type"), f"modules[{index}].module_type", 64, required=False),
    }
    if assessment:
        result["assessment"] = assessment
    priority_tier = _text(raw.get("priority_tier"), f"modules[{index}].priority_tier", 32, required=False)
    if priority_tier:
        if priority_tier not in PRIORITY_TIERS:
            raise ValueError(f"modules[{index}].priority_tier must be one of " + ", ".join(PRIORITY_TIERS))
        result["priority_tier"] = priority_tier
    priority_rationale = _text(raw.get("priority_rationale"), f"modules[{index}].priority_rationale", 400, required=False)
    if priority_rationale:
        result["priority_rationale"] = priority_rationale
    return result


def _dedupe_modules(modules: list[dict]) -> list[dict]:
    """Collapse module/exam duplicates without turning conflicting grades into truth.

    Transcript exports often carry both a module row and an assessment row for the
    same course. They are one credit-bearing module. Identical duplicates collapse;
    a passed row wins over an enrolment row; contradictory non-empty values are
    refused so the app never silently chooses one grade over another.
    """
    by_code: dict[str, dict] = {}
    status_rank = {"passed": 4, "enrolled": 3, "deferred": 2, "pending": 1, "unknown": 0}
    for row in modules:
        old = by_code.get(row["code"])
        if old is None:
            by_code[row["code"]] = dict(row)
            continue
        winner = row if status_rank[row["status"]] > status_rank[old["status"]] else old
        loser = old if winner is row else row
        merged = dict(winner)
        for key in ("title", "grade", "score", "learning_hub_course_id", "exam_type", "module_type"):
            if merged.get(key) and loser.get(key) and merged[key] != loser[key]:
                raise ValueError(f"Conflicting {key} for module {row['code']}")
            merged[key] = merged.get(key) or loser.get(key)
        if merged["credits"] != loser["credits"]:
            raise ValueError(f"Conflicting credits for module {row['code']}")
        if merged["completed_at"] and loser["completed_at"] and merged["completed_at"] != loser["completed_at"]:
            # The later date is the transcript's effective completion date, but a
            # different exam date is evidence, not something to erase silently.
            merged["completed_at"] = max(merged["completed_at"], loser["completed_at"])
        else:
            merged["completed_at"] = merged["completed_at"] or loser["completed_at"]
        for key in ("course_codes", "prerequisite_codes", "source_pages"):
            merged[key] = list(dict.fromkeys((merged.get(key) or []) + (loser.get(key) or [])))
        if not merged.get("prerequisite_groups"):
            merged["prerequisite_groups"] = loser.get("prerequisite_groups", [])
        if merged.get("workload_hours") is None:
            merged["workload_hours"] = loser.get("workload_hours")
        if merged.get("assessment") and loser.get("assessment") \
                and merged["assessment"] != loser["assessment"]:
            raise ValueError(f"Conflicting assessment for module {row['code']}")
        merged["assessment"] = merged.get("assessment") or loser.get("assessment")
        by_code[row["code"]] = merged
    return sorted(by_code.values(), key=lambda m: (m["semester"], m["code"]))


def _recognition(raw: dict, index: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"recognition {index + 1} must be an object")
    allowed = {"code", "title", "satisfies", "status", "credits_applied", "evidence", "note"}
    if set(raw) - allowed:
        raise ValueError("Unsupported recognition field")
    status = raw.get("status")
    if status != "recognized-equivalent":
        raise ValueError("recognition.status must be recognized-equivalent")
    applies = _credits(raw.get("credits_applied", 0), f"recognitions[{index}].credits_applied")
    if applies:
        raise ValueError("A recognized equivalent must not add duplicate credit")
    satisfies = _code_list(raw.get("satisfies"), f"recognitions[{index}].satisfies")
    if not satisfies:
        raise ValueError(f"recognitions[{index}].satisfies must name the required module")
    code = _text(raw.get("code"), f"recognitions[{index}].code", 64)
    if not _CODE.fullmatch(code):
        raise ValueError(f"recognitions[{index}].code is invalid")
    return {
        "code": code,
        "title": _text(raw.get("title"), f"recognitions[{index}].title", 300),
        "satisfies": satisfies,
        "status": status,
        "credits_applied": 0,
        "evidence": _text(raw.get("evidence"), f"recognitions[{index}].evidence", 500),
        "note": _text(raw.get("note"), f"recognitions[{index}].note", 1000, required=False),
    }


def _handbook(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("handbook must be an object")
    allowed = {"title", "institution", "as_of", "program_code", "page_count",
               "file_name", "original_file_sha256", "pdf_body_sha256", "scope"}
    if set(raw) - allowed:
        raise ValueError("Unsupported handbook field")
    page_count = raw.get("page_count")
    if type(page_count) is not int or not 1 <= page_count <= 5000:
        raise ValueError("handbook.page_count must be from 1 to 5000")
    hashes = {}
    for key in ("original_file_sha256", "pdf_body_sha256"):
        value = _text(raw.get(key), f"handbook.{key}", 64)
        if not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError(f"handbook.{key} must be a lowercase SHA-256")
        hashes[key] = value
    scope = _text(raw.get("scope"), "handbook.scope", 500)
    return {
        "title": _text(raw.get("title"), "handbook.title", 300),
        "institution": _text(raw.get("institution"), "handbook.institution", 160, required=False),
        "as_of": _date(raw.get("as_of"), "handbook.as_of").isoformat(),
        "program_code": _text(raw.get("program_code"), "handbook.program_code", 64),
        "page_count": page_count,
        "file_name": _text(raw.get("file_name"), "handbook.file_name", 200),
        **hashes,
        "scope": scope,
    }


def validate_record(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("degree progress must be an object")
    unknown = set(raw) - {
        "schema_version", "program", "modules", "later_credits", "evidence",
        "recognitions", "handbook", "updated_at", "op_id",
    }
    if unknown:
        raise ValueError("Unsupported degree progress field: " + ", ".join(sorted(unknown)))
    program = raw.get("program")
    if not isinstance(program, dict):
        raise ValueError("program must be an object")
    if set(program) - {"id", "title", "code", "total_credits", "start_date", "expected_graduation_date"}:
        raise ValueError("Unsupported program field")
    total = program.get("total_credits")
    if type(total) is not int or not 1 <= total <= 600:
        raise ValueError("program.total_credits must be a whole number from 1 to 600")
    start = _date(program.get("start_date"), "program.start_date")
    expected = _date(program.get("expected_graduation_date"), "program.expected_graduation_date")
    if expected <= start:
        raise ValueError("program.expected_graduation_date must be after the start date")
    modules = raw.get("modules")
    if not isinstance(modules, list) or not modules or len(modules) > MAX_MODULES:
        raise ValueError(f"modules must contain 1 to {MAX_MODULES} entries")
    clean_modules = _dedupe_modules([_module(row, i) for i, row in enumerate(modules)])
    later = raw.get("later_credits", {})
    if not isinstance(later, dict):
        raise ValueError("later_credits must be an object")
    if set(later) - {"credits", "label"}:
        raise ValueError("Unsupported later_credits field")
    later_credits = _credits(later.get("credits", 0), "later_credits.credits", required=False)
    if later_credits and later.get("label") is None:
        raise ValueError("later_credits.label is required when credits are present")
    evidence = raw.get("evidence", {})
    if not isinstance(evidence, dict):
        raise ValueError("evidence must be an object")
    if set(evidence) - {"kind", "source", "source_date"}:
        raise ValueError("Unsupported evidence field")
    recognitions = raw.get("recognitions", [])
    if not isinstance(recognitions, list) or len(recognitions) > 64:
        raise ValueError("recognitions must be a list of at most 64 entries")
    clean_recognitions = [_recognition(row, i) for i, row in enumerate(recognitions)]
    recognition_codes = [row["code"] for row in clean_recognitions]
    if len(recognition_codes) != len(set(recognition_codes)):
        raise ValueError("recognition codes must be unique")
    clean = {
        "schema_version": SCHEMA,
        "program": {
            "id": _text(program.get("id"), "program.id", 64),
            "title": _text(program.get("title"), "program.title", 300),
            "code": _text(program.get("code"), "program.code", 64, required=False),
            "total_credits": total,
            "start_date": start.isoformat(),
            "expected_graduation_date": expected.isoformat(),
        },
        "modules": clean_modules,
        "later_credits": {
            "credits": later_credits,
            "label": _text(later.get("label"), "later_credits.label", 300, required=False),
        },
        "evidence": {
            "kind": _text(evidence.get("kind"), "evidence.kind", 80, required=False),
            "source": _text(evidence.get("source"), "evidence.source", 300, required=False),
            "source_date": (_date(evidence.get("source_date"), "evidence.source_date", required=False) or "").isoformat()
            if _date(evidence.get("source_date"), "evidence.source_date", required=False) else "",
        },
        "recognitions": clean_recognitions,
        "handbook": _handbook(raw["handbook"]) if raw.get("handbook") else None,
    }
    declared = sum(m["credits"] for m in clean_modules) + clean["later_credits"]["credits"]
    if declared > total:
        raise ValueError("Module credits exceed the program total")
    return clean


def handbook_catalog() -> dict:
    path = handbook_path()
    raw = path.read_bytes()
    if len(raw) > MAX_HANDBOOK_BYTES:
        raise ValueError("handbook catalog is larger than expected")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("schema_version") != "learning-hub.baai-handbook-catalog/v1":
        raise ValueError("handbook catalog has an unsupported schema")
    modules = data.get("modules")
    groups = data.get("semester_groups")
    if not isinstance(modules, list) or not modules or len(modules) > 128:
        raise ValueError("handbook catalog modules are missing")
    if not isinstance(groups, dict):
        raise ValueError("handbook catalog semester groups are missing")
    return data


def template() -> dict:
    raw = json.loads(template_path().read_text(encoding="utf-8"))
    return validate_record(raw)


def _atomic_write(record: dict) -> None:
    path = progress_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        backup = path.with_name(f"{path.name}.bak-{int(time.time())}")
        try:
            shutil.copy2(path, backup)
        except OSError:
            pass
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def load() -> dict:
    path = progress_path()
    if not path.is_file():
        return template()
    raw = path.read_bytes()
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("degree progress is larger than expected; refusing to read it")
    try:
        data = json.loads(raw)
    except ValueError:
        raise ValueError("degree progress contains malformed JSON") from None
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA:
        raise ValueError("degree progress has an unsupported schema")
    return validate_record(data)


def _canonical(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k != "op_id"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def update(payload: dict, *, as_of: str | None = None) -> dict:
    """Replace the plan or update one module, with a small duplicate-op guard."""
    with _UPDATE_LOCK:
        return _update_locked(payload, as_of=as_of)


def _update_locked(payload: dict, *, as_of: str | None = None) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("degree update must be an object")
    allowed_top = {"plan", "module_code", "status", "grade", "score", "completed_at",
                   "credits", "assessment", "op_id"}
    if set(payload) - allowed_top:
        raise ValueError("Unsupported degree update field: " + ", ".join(sorted(set(payload) - allowed_top)))
    op_id = payload.get("op_id")
    if op_id not in (None, "") and (not isinstance(op_id, str) or not _OP_ID.fullmatch(op_id)):
        raise ValueError("op_id is invalid")
    digest = _canonical(payload)
    current = load()
    metadata = _read_meta()
    if op_id and metadata.get("op_id") == op_id:
        if metadata.get("digest") != digest:
            raise ValueError("op_id was already used for a different degree update")
        result = view(current, as_of=as_of)
        result["replayed"] = True
        return result

    if "plan" in payload:
        if set(payload) - {"plan", "op_id"}:
            raise ValueError("a full plan update accepts only plan and op_id")
        next_record = validate_record(payload["plan"])
    elif "module_code" in payload:
        allowed = {"module_code", "status", "grade", "score", "completed_at", "credits",
                   "assessment", "op_id"}
        if set(payload) - allowed:
            raise ValueError("Unsupported module update field")
        code = _text(payload.get("module_code"), "module_code", 64)
        found = False
        rows = []
        for row in current["modules"]:
            copy = dict(row)
            if copy["code"] == code:
                found = True
                for key in ("status", "grade", "score", "completed_at", "credits", "assessment"):
                    if key in payload:
                        copy[key] = payload[key]
            rows.append(copy)
        if not found:
            raise KeyError("No such degree module")
        next_record = validate_record({
            "program": current["program"],
            "modules": rows,
            "later_credits": current["later_credits"],
            "evidence": current["evidence"],
            "recognitions": current.get("recognitions", []),
            "handbook": current.get("handbook"),
        })
    else:
        raise ValueError("send plan or module_code")

    next_record["updated_at"] = now_utc()
    _atomic_write(next_record)
    _write_meta({"op_id": op_id, "digest": digest, "updated_at": next_record["updated_at"]})
    return view(next_record, as_of=as_of)


def _meta_path() -> Path:
    return progress_path().with_name("last-update.json")


def _read_meta() -> dict:
    path = _meta_path()
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_meta(value: dict) -> None:
    path = _meta_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _as_date(value: str) -> date:
    return datetime.fromisoformat(value).date()


def _grade_value(text):
    """Parse a German-scale grade such as ``3,7`` or ``2.3``; None if not numeric (1.0-5.0)."""
    try:
        value = float(str(text or "").strip().replace(",", "."))
    except ValueError:
        return None
    return value if 1.0 <= value <= 5.0 else None


def grade_summary(passed: list) -> dict:
    """Credit-weighted average over passed modules that carry a numeric grade."""
    rows = [(m, _grade_value(m.get("grade"))) for m in passed]
    graded = [(m, g) for m, g in rows if g is not None and m["credits"] > 0]
    credits = sum(m["credits"] for m, _ in graded)
    average = round(sum(m["credits"] * g for m, g in graded) / credits, 2) if credits else None
    return {
        "weighted_average": average,
        "graded_modules": len(graded),
        "graded_credits": credits,
        "ungraded_passed_modules": len(passed) - len(graded),
        "scale": "German 1.0 (best) to 4.0 pass; weighted by ECTS credits",
    }


def _pace(credits: float, days: float) -> dict:
    if days <= 0:
        per_day = 0.0 if credits == 0 else None
    else:
        per_day = credits / days
    if per_day is None:
        return {
            "credits_per_day": None,
            "credits_per_week": None,
            "credits_per_30_days": None,
            "credits_per_year": None,
        }
    return {
        "credits_per_day": round(per_day, 6),
        "credits_per_week": round(per_day * 7, 6),
        "credits_per_30_days": round(per_day * 30, 6),
        "credits_per_year": round(per_day * 365, 6),
    }


def view(record: dict | None = None, *, as_of: str | None = None) -> dict:
    record = validate_record(record) if record is not None else load()
    as_of_date = _date(as_of, "as_of") if as_of else datetime.now(timezone.utc).date()
    program = record["program"]
    start = _as_date(program["start_date"])
    expected = _as_date(program["expected_graduation_date"])
    total_days = (expected - start).days
    elapsed_days = max(0, (as_of_date - start).days)
    remaining_days = max(0, (expected - as_of_date).days)
    passed = [m for m in record["modules"] if m["status"] == "passed"]
    enrolled = [m for m in record["modules"] if m["status"] == "enrolled"]
    pending = [m for m in record["modules"] if m["status"] == "pending"]
    deferred = [m for m in record["modules"] if m["status"] == "deferred"]
    unknown = [m for m in record["modules"] if m["status"] == "unknown"]
    passed_credits = sum(m["credits"] for m in passed)
    enrolled_credits = sum(m["credits"] for m in enrolled)
    pending_credits = sum(m["credits"] for m in pending)
    deferred_credits = sum(m["credits"] for m in deferred)
    unknown_credits = sum(m["credits"] for m in unknown)
    remaining_credits = max(0, program["total_credits"] - passed_credits)
    credit_ratio = passed_credits / program["total_credits"]
    elapsed_ratio = min(1.0, elapsed_days / total_days) if total_days > 0 else 0.0
    gap = credit_ratio - elapsed_ratio
    status = "on-track" if gap >= 0.03 else "watch" if gap >= -0.10 else "behind"
    observed = _pace(passed_credits, elapsed_days)
    required = _pace(remaining_credits, remaining_days)
    raw_base_rate = passed_credits / elapsed_days if elapsed_days > 0 else None
    base_rate = raw_base_rate if raw_base_rate is not None and raw_base_rate > 0 else None
    projected_days = program["total_credits"] / base_rate if base_rate is not None else None
    projected = (start + timedelta(days=projected_days)).isoformat() if projected_days else None
    since_start_credits = sum(
        m["credits"] for m in passed
        if m.get("completed_at") and _as_date(m["completed_at"]) >= start
    )
    since_start = _pace(since_start_credits, elapsed_days)
    raw_since_start_rate = since_start_credits / elapsed_days if elapsed_days > 0 else None
    since_start_rate = raw_since_start_rate if raw_since_start_rate is not None and raw_since_start_rate > 0 else None
    projected_since = (start + timedelta(days=program["total_credits"] / since_start_rate)
                       if since_start_rate is not None else None)
    projected_date = _as_date(projected) if projected else None
    projected_since_date = projected_since
    days_after_expected = (projected_date - expected).days if projected_date else None
    weeks_left = remaining_days / 7

    def required_minutes(hours_per_credit, period_days):
        if remaining_credits == 0:
            return 0
        if remaining_days <= 0:
            return None
        return round(remaining_credits * hours_per_credit * 60 * period_days / remaining_days)

    required_periods = {
        "day": {"calendar_days": 1},
        "week": {"calendar_days": 7},
        "30_days": {"calendar_days": 30},
        "year": {"calendar_days": 365},
    }
    for row in required_periods.values():
        row["at_25_minutes"] = required_minutes(25, row["calendar_days"])
        row["at_30_minutes"] = required_minutes(30, row["calendar_days"])
    workload = {
        "basis": "planning estimate: 25 and 30 workload hours per ECTS credit",
        "remaining_credits": remaining_credits,
        "at_25_hours_per_credit": {
            "hours": remaining_credits * 25,
            "hours_per_week_needed": round(remaining_credits * 25 / weeks_left, 1) if weeks_left > 0 else None,
        },
        "at_30_hours_per_credit": {
            "hours": remaining_credits * 30,
            "hours_per_week_needed": round(remaining_credits * 30 / weeks_left, 1) if weeks_left > 0 else None,
        },
        "required_time": {
            "basis": "planning estimate: 25-30 workload hours per ECTS credit, spread evenly over the remaining days",
            "periods": required_periods,
        },
    }
    semesters = []
    for semester in sorted({m["semester"] for m in record["modules"]}):
        rows = [m for m in record["modules"] if m["semester"] == semester]
        semesters.append({
            "semester": semester,
            "passed_modules": sum(m["status"] == "passed" for m in rows),
            "enrolled_modules": sum(m["status"] == "enrolled" for m in rows),
            "pending_modules": sum(m["status"] == "pending" for m in rows),
            "deferred_modules": sum(m["status"] == "deferred" for m in rows),
            "unknown_modules": sum(m["status"] == "unknown" for m in rows),
            "passed_credits": sum(m["credits"] for m in rows if m["status"] == "passed"),
            "planned_credits": sum(m["credits"] for m in rows),
        })
    passed_refs = {code for m in passed for code in [m["code"], *m.get("course_codes", [])]}
    for row in pending:
        groups = row.get("prerequisite_groups") or [[code] for code in row.get("prerequisite_codes", [])]
        row["actionable"] = all(any(code in passed_refs for code in group) for group in groups)
    available = [m for m in pending if m["actionable"]]
    next_actions = []
    awaiting = [
        module for module in enrolled
        if (module.get("assessment") or {}).get("state") == "awaiting-correction"
    ]
    if awaiting:
        module = awaiting[0]
        assessment = module["assessment"]
        marks_by = (assessment.get("marks_available_at") or "")[:10]
        next_actions.append({
            "kind": "await-assessment",
            "module_code": module["code"],
            "text": (
                f"{module['title']} is submitted and awaiting correction"
                + (f"; marks are expected by {marks_by}." if marks_by else ".")
            ),
        })
    elif enrolled:
        next_actions.append({
            "kind": "finish-enrolled",
            "module_code": enrolled[0]["code"],
            "text": f"Finish {enrolled[0]['title']} first; it is already on your record.",
        })
    if available:
        transition = (
            f"while {awaiting[0]['title']} is awaiting correction"
            if awaiting else "after the enrolled module is secured"
        )
        next_actions.append({
            "kind": "start-pending",
            "module_code": available[0]["code"],
            "text": f"Start {available[0]['title']} {transition}.",
        })
    next_actions.append({
        "kind": "log-session",
        "text": "Start one focus session from Learning Hub today so the pace uses observed work, not intentions.",
    })
    handbook = record.get("handbook")
    handbook_view = {"state": "not-recorded", "catalog": None}
    if handbook:
        try:
            catalog = handbook_catalog()
            meta = catalog.get("handbook", {})
            for key in ("page_count", "original_file_sha256", "pdf_body_sha256"):
                if meta.get(key) != handbook.get(key):
                    raise ValueError(f"handbook catalog {key} does not match the recorded source")
            handbook_view = {"state": "ready", **handbook, "catalog": catalog}
        except (OSError, ValueError, TypeError) as exc:
            handbook_view = {"state": "unavailable", **handbook, "catalog": None,
                             "detail": f"The recorded handbook catalog could not be read ({type(exc).__name__})."}
    return {
        "schema_version": SCHEMA,
        "as_of": as_of_date.isoformat(),
        "program": program,
        "source": record.get("evidence", {}),
        "verification": {
            "credits": "Only modules explicitly marked passed count toward completed credits.",
            "curriculum": "The supplied IU handbook fixes semesters 1-4 but does not identify the selected semester-5/6 modules or the learner's individualized curriculum.",
        },
        "grades": grade_summary(passed),
        "totals": {
            "total_credits": program["total_credits"],
            "passed_credits": passed_credits,
            "remaining_credits": remaining_credits,
            "enrolled_credits": enrolled_credits,
            "pending_credits": pending_credits,
            "deferred_credits": deferred_credits,
            "unknown_credits": unknown_credits,
            "later_credits": record["later_credits"]["credits"],
            "passed_modules": len(passed),
            "enrolled_modules": len(enrolled),
            "pending_modules": len(pending),
            "deferred_modules": len(deferred),
            "unknown_modules": len(unknown),
            "credit_ratio": round(credit_ratio, 6),
            "elapsed_days": elapsed_days,
            "remaining_days": remaining_days,
            "total_days": total_days,
            "elapsed_ratio": round(elapsed_ratio, 6),
            "pace_gap_ratio": round(gap, 6),
            "status": status,
        },
        "pace": {
            "observed": {
                **observed,
                "basis": "all passed transcript credits, including recognised pre-start work, divided by elapsed days since the program start",
            },
            "observed_since_start": {
                **since_start,
                "credits": since_start_credits,
                "basis": "passed modules completed on or after the program start; excludes pre-start recognition",
                "projected_graduation": projected_since.isoformat() if projected_since else None,
            },
            "required": {
                **required,
                "five_credit_modules_per_day": (
                    round(required["credits_per_day"] / 5, 6)
                    if required["credits_per_day"] is not None else None),
                "five_credit_modules_per_week": (
                    round(required["credits_per_week"] / 5, 6)
                    if required["credits_per_week"] is not None else None),
                "five_credit_modules_per_30_days": (
                    round(required["credits_per_30_days"] / 5, 6)
                    if required["credits_per_30_days"] is not None else None),
                "basis": "remaining passed credits required by the expected graduation date",
            },
            "pace_gap_multiple": (
                round(required["credits_per_day"] / base_rate, 3)
                if required["credits_per_day"] is not None and base_rate is not None and base_rate > 0 else None),
            "projected_graduation_at_observed_pace": projected,
        },
        "scenarios": {
            "scheduled": {
                "label": "Scheduled completion",
                "projected_graduation_date": expected.isoformat(),
                "condition": f"Only if the remaining {remaining_credits} credits follow the plan.",
            },
            "no_planned_change": {
                "label": "No planned change",
                "basis": "Continues the average credited pace since programme start.",
                "projected_graduation_date": projected,
                "days_after_expected": days_after_expected,
                "projected_graduation_excluding_prestart": projected_since_date.isoformat() if projected_since_date else None,
                "days_after_expected_excluding_prestart": (
                    (projected_since_date - expected).days if projected_since_date else None
                ),
                "warning": "This is a deterrent projection from the old pace, not a proposed plan.",
            },
            "paused": {
                "label": "No further credit",
                "projected_graduation_date": None,
                "condition": "No graduation date can be projected while credit remains at its current total.",
            },
        },
        "workload": workload,
        "semesters": semesters,
        "modules": {"passed": passed, "enrolled": enrolled, "pending": pending,
                    "deferred": deferred, "unknown": unknown},
        "recognitions": record.get("recognitions", []),
        "available_modules": available,
        "handbook": handbook_view,
        "plan_completeness": {
            "fixed_core_modules": sum(m["semester"] <= 4 for m in record["modules"]),
            "fixed_core_credits": sum(m["credits"] for m in record["modules"] if m["semester"] <= 4),
            "later_credit_selection_known": False,
            "note": "The supplied handbook identifies the core and catalog options but not the individual semester-5/6 selection.",
        },
        "later_credits": record["later_credits"],
        "next_actions": next_actions,
    }
