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
MAX_MODULES = 128
STATUSES = ("passed", "enrolled", "pending", "deferred", "unknown")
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


def _module(raw: dict, index: int) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"module {index + 1} must be an object")
    unknown = set(raw) - {
        "code", "title", "credits", "status", "semester", "grade", "score",
        "completed_at", "learning_hub_course_id",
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
    return {
        "code": code,
        "title": _text(raw.get("title"), f"modules[{index}].title", 300),
        "credits": _credits(raw.get("credits", 5), f"modules[{index}].credits"),
        "status": status,
        "semester": semester,
        "grade": _text(raw.get("grade"), f"modules[{index}].grade", 32, required=False),
        "score": _text(raw.get("score"), f"modules[{index}].score", 32, required=False),
        "completed_at": completed.isoformat() if completed else None,
        "learning_hub_course_id": course_id,
    }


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
        for key in ("title", "grade", "score", "learning_hub_course_id"):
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
        by_code[row["code"]] = merged
    return sorted(by_code.values(), key=lambda m: (m["semester"], m["code"]))


def validate_record(raw: dict) -> dict:
    if not isinstance(raw, dict):
        raise ValueError("degree progress must be an object")
    unknown = set(raw) - {
        "schema_version", "program", "modules", "later_credits", "evidence",
        "updated_at", "op_id",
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
    }
    declared = sum(m["credits"] for m in clean_modules) + clean["later_credits"]["credits"]
    if declared > total:
        raise ValueError("Module credits exceed the program total")
    return clean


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
                   "credits", "op_id"}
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
        allowed = {"module_code", "status", "grade", "score", "completed_at", "credits", "op_id"}
        if set(payload) - allowed:
            raise ValueError("Unsupported module update field")
        code = _text(payload.get("module_code"), "module_code", 64)
        found = False
        rows = []
        for row in current["modules"]:
            copy = dict(row)
            if copy["code"] == code:
                found = True
                for key in ("status", "grade", "score", "completed_at", "credits"):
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


def _pace(credits: float, days: float) -> dict:
    per_day = credits / max(days, 1)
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
    pending = [m for m in record["modules"] if m["status"] in ("pending", "deferred", "unknown")]
    passed_credits = sum(m["credits"] for m in passed)
    remaining_credits = max(0, program["total_credits"] - passed_credits)
    credit_ratio = passed_credits / program["total_credits"]
    elapsed_ratio = min(1.0, elapsed_days / total_days) if total_days > 0 else 0.0
    gap = credit_ratio - elapsed_ratio
    status = "on-track" if gap >= 0.03 else "watch" if gap >= -0.10 else "behind"
    observed = _pace(passed_credits, elapsed_days)
    required = _pace(remaining_credits, remaining_days)
    base_rate = passed_credits / max(elapsed_days, 1)
    projected_days = program["total_credits"] / base_rate if base_rate > 0 else None
    projected = (start + timedelta(days=projected_days)).isoformat() if projected_days else None
    since_start_credits = sum(
        m["credits"] for m in passed
        if m.get("completed_at") and _as_date(m["completed_at"]) >= start
    )
    since_start = _pace(since_start_credits, elapsed_days)
    since_start_rate = since_start_credits / max(elapsed_days, 1)
    projected_since = (start + timedelta(days=program["total_credits"] / since_start_rate)
                       if since_start_rate > 0 else None)
    weeks_left = remaining_days / 7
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
    }
    semesters = []
    for semester in sorted({m["semester"] for m in record["modules"]}):
        rows = [m for m in record["modules"] if m["semester"] == semester]
        semesters.append({
            "semester": semester,
            "passed_modules": sum(m["status"] == "passed" for m in rows),
            "enrolled_modules": sum(m["status"] == "enrolled" for m in rows),
            "pending_modules": sum(m["status"] != "passed" and m["status"] != "enrolled" for m in rows),
            "passed_credits": sum(m["credits"] for m in rows if m["status"] == "passed"),
            "planned_credits": sum(m["credits"] for m in rows),
        })
    next_actions = []
    if enrolled:
        next_actions.append({
            "kind": "finish-enrolled",
            "module_code": enrolled[0]["code"],
            "text": f"Finish {enrolled[0]['title']} first; it is already on your record.",
        })
    if pending:
        next_actions.append({
            "kind": "start-pending",
            "module_code": pending[0]["code"],
            "text": f"Start {pending[0]['title']} after the enrolled module is secured.",
        })
    next_actions.append({
        "kind": "log-session",
        "text": "Start one focus session from Learning Hub today so the pace uses observed work, not intentions.",
    })
    return {
        "schema_version": SCHEMA,
        "as_of": as_of_date.isoformat(),
        "program": program,
        "source": record.get("evidence", {}),
        "verification": {
            "credits": "Only modules explicitly marked passed count toward completed credits.",
            "curriculum": "The first four semesters use the local IU handbook map; later elective choices require individual verification.",
        },
        "totals": {
            "total_credits": program["total_credits"],
            "passed_credits": passed_credits,
            "remaining_credits": remaining_credits,
            "passed_modules": len(passed),
            "enrolled_modules": len(enrolled),
            "pending_modules": len(pending),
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
                "five_credit_modules_per_day": round(required["credits_per_day"] / 5, 6),
                "five_credit_modules_per_week": round(required["credits_per_week"] / 5, 6),
                "five_credit_modules_per_30_days": round(required["credits_per_30_days"] / 5, 6),
                "basis": "remaining passed credits required by the expected graduation date",
            },
            "pace_gap_multiple": round(required["credits_per_day"] / base_rate, 3) if base_rate > 0 else None,
            "projected_graduation_at_observed_pace": projected,
        },
        "workload": workload,
        "semesters": semesters,
        "modules": {"passed": passed, "enrolled": enrolled, "pending": pending},
        "later_credits": record["later_credits"],
        "next_actions": next_actions,
    }
