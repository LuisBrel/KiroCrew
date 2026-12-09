"""HTTP surface for the weak-areas engine and the practice store (F7), in study_routes' shape.

``dispatch_tutor(hub, method, parts, payload, query)`` takes the path segments after
``/api`` (``["courses", "<id>", "weak-areas"]``) and serves::

    GET  /courses/<id>/weak-areas
    GET  /tutor/proposals[?course_id=<id>&status=open|accepted|dismissed|all]
    POST /tutor/proposals/<pid>/accept      {}
    POST /tutor/proposals/<pid>/dismiss     {}
    GET  /courses/<id>/practice[?scope=course|unit:u<n>|section:s-<n>]
    POST /courses/<id>/practice             {scope, kind, source?, items?, title?}
    POST /practice/cards/<cid>/review       {grade, set_id?}
    POST /practice/mixed                    {course_id, n?}   (R17 K10 G3: practice.mixed_set)
    GET  /practice/exam?course_id=<id>      (running or newest finished paper for reload restoration)
    POST /practice/exam                     {course_id, n?, minutes?, source?}   (R17 K12 G4: exam.start;
                                            source "syntea" = a paper in the Syntea mock-exam shape)
    GET  /practice/exam/<eid>               (exam.read: a paper past its deadline + grace closes here)
    POST /practice/exam/<eid>/answers        {answers, flagged}  (autosave a running draft)
    POST /practice/exam/<eid>/submit        {answers?, flagged?, auto?}  (refused after the deadline + grace)
    POST /practice/exam/<eid>/mark          {card_id, mark, by?}         (a written answer, once handed in)
    POST /practice/steps                    {course_id, section_id}   (R17 K11 G6: practice.start_steps)
    POST /practice/steps/<sid>/answer       {card_id, grade}          (R17 K11 G6: practice.answer_step)
    GET  /practice/plan/<id>                (R17 K13 G8: plan.build, the daily plan up to the exam date)
    POST /practice/plan/<id>                {exam_date: YYYY-MM-DD | null}   (plan.set_exam_date, then the plan)
    GET  /tutor/settings                    (R16 hook contract; tutor_settings)
    POST /tutor/settings                    {offers?, pack?, pack_on_idle?, idle_minutes?}
    POST /courses/<id>/practice/pack        {session_id?, section_id?, section_title?, turns?}  (R16 H4 preview)
    POST /courses/<id>/practice/pack/save   {session_id?, section_id?, cards, questions}        (R16 H4 save)

``handles(parts)`` tells ``server.dispatch`` whether a path belongs here, so it can
route before its own ``courses`` branch. ``query`` is the raw query string (as
``dispatch_study`` receives it) or an already-parsed ``parse_qs`` dict. Unknown
routes raise KeyError (404) and bad input ValueError (400), as in the rest of the
backend. Course, path and workspace are bound by the route, never by the body.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

import apple_outreach
import bug_reports
import catchup_scheduler
import coaching_engine
import exam
import guidelines_store
import library
import metrics_store
import non_exam_engine
import non_exam_store
import plan
import practice
import project_studio
import pz_readiness
import spanish_practice


def _opt_int(value, default: int, field: str) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an integer") from exc
import session_pack
import tutor_engine
import tutor_modes
import tutor_settings
import unit_slides
import voice_sessions
from course_catalog import COURSES

PRACTICE_FIELDS = ("scope", "kind", "source", "items", "title")
ALLOWED_PROJECT_FIELDS = frozenset({"working_title", "status"})
IU_GUIDELINE_HOSTS = frozenset({"mycampus-classic.iu.org", "mycampus.iu.org", "syntea.com", "iu.org", "iu.de"})
MAX_DRAFT_CHARS = 250_000


def _query(query) -> dict:
    if query is None or query == "":
        return {}
    if isinstance(query, dict):
        params = query
    elif isinstance(query, str):
        params = parse_qs(query, keep_blank_values=True)
    else:
        raise ValueError("Invalid query")
    out = {}
    for key, value in params.items():
        values = value if isinstance(value, list) else [value]
        if len(values) != 1 or not isinstance(values[0], str):
            raise ValueError(f"Query field {key} must appear once")
        out[key] = values[0]
    return out


def _course(value) -> str:
    if not isinstance(value, str) or value not in COURSES:
        raise ValueError("Unknown course")
    return value


def _coaching_session(hub, course, session_id):
    if not session_id:
        return None, None
    if not isinstance(session_id, str) or len(session_id) > 128:
        raise ValueError("Invalid Tutor session")
    record = hub.resume(course)
    selected = next((row for row in (record.get("progress") or {}).get("sessions", []) if
                     isinstance(row, dict) and row.get("id") == session_id and not row.get("archived_at")), None)
    if not selected:
        raise ValueError("Unknown Tutor session for this course")
    return record, selected


def _bound_activity_slot(course, selected, *, required=True):
    slot = (selected or {}).get("slot_key")
    if not isinstance(slot, str) or not slot.startswith(f"learning-{course}-") or len(slot) > 200:
        if required:
            raise ValueError("Open the Tutor conversation before using its activity.")
        return None
    return slot


def _body(payload, allowed, required=()) -> dict:
    payload = {} if payload is None else payload
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    if set(payload) - set(allowed):
        raise ValueError("Unsupported field")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"Missing field: {missing[0]}")
    return payload


def _no_query(params) -> None:
    if params:
        raise ValueError("This route takes no query fields")


def _validate_strings(body, fields) -> None:
    for field in fields:
        if field in body and not isinstance(body[field], str):
            raise ValueError(f"{field} must be a string")


def _outreach_result(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except apple_outreach.OutreachBlocked as exc:
        if exc.fix_hint:
            return exc.as_response()
        raise


def handles(parts) -> bool:
    """True when ``/api/<parts>`` is a tutor or practice route."""
    parts = list(parts or [])
    if parts and parts[0] in ("tutor", "practice", "analytics", "outreach", "guidelines", "non-exam", "study-plans", "bug-reports"):
        return True
    return len(parts) >= 3 and parts[0] == "courses" and parts[2] in (
        "weak-areas", "practice", "live-recommendations", "voice-sessions", "exam-prep",
        "coaching-state", "coaching-plan", "checks", "worksheet", "gemini-live-prompt", "booking-gate",
        "project-studio",
    )


def _guideline_detail(slug):
    guidelines_store.validate_slug(slug)
    guideline = guidelines_store.get_guideline(slug)
    if guideline is None:
        raise KeyError("Unknown guideline")
    return {**guideline, "staleness": guidelines_store.check_staleness(slug)}


def _dispatch_guidelines(method, parts, payload, params, fetcher):
    _no_query(params)
    if parts == ["guidelines", "status"] and method == "GET":
        return guidelines_store.check_staleness()
    if len(parts) == 2 and method == "GET":
        return _guideline_detail(parts[1])
    if parts == ["guidelines", "refresh"] and method == "POST":
        body = _body(payload, ("slug",), ("slug",))
        slug = body["slug"]
        detail = _guideline_detail(slug)
        url = guidelines_store.official_source_url(detail)
        if fetcher is None:
            return {"status": "browser_required", "source_url": url}
        guidelines_store.refresh_from_url(slug, fetcher)
        return _guideline_detail(slug)
    if parts == ["guidelines", "import"] and method == "POST":
        fields = ("slug", "upload_path", "source_url")
        body = _body(payload, fields, fields)
        guidelines_store.validate_slug(body["slug"])
        _validate_strings(body, ("upload_path", "source_url"))
        source_url = body["source_url"]
        if any(ord(char) <= 32 or char == "\\" for char in source_url):
            raise ValueError("Invalid guideline source_url")
        try:
            source = urlsplit(source_url)
            port = source.port
        except ValueError:
            raise ValueError("Invalid guideline source_url") from None
        if (source.scheme != "https" or source.hostname not in IU_GUIDELINE_HOSTS
                or source.username is not None or port == 0):
            raise ValueError("source_url must be an HTTPS URL on an allowed IU domain")
        filename, content = library.read_uploaded_pdf(body["upload_path"])
        guideline = guidelines_store.import_guideline_file(body["slug"], filename, content, source_url)
        return {**guideline, "staleness": guidelines_store.check_staleness(guideline["slug"])}
    raise KeyError("Unknown guidelines route")


def _non_exam_workspace(definition, workspace):
    slug = definition["guideline_slug"]
    try:
        guideline = _guideline_detail(slug)
    except KeyError:
        guideline = None
    return {**workspace, **definition, "guideline": guideline,
            "rubric_weights": non_exam_engine.RUBRIC_WEIGHTS[slug]}


def _dispatch_non_exam(method, parts, payload, params):
    _no_query(params)
    if parts == ["non-exam", "modules"] and method == "GET":
        return {"modules": non_exam_engine.list_non_exam_modules()}
    if len(parts) < 2:
        raise KeyError("Unknown non-exam route")
    code = parts[1].upper()
    definition = non_exam_engine.NON_EXAM_MODULES.get(code)
    if definition is None:
        raise KeyError("Unknown non-exam module")
    if len(parts) == 2 and method == "GET":
        non_exam_engine.prepare_workspace(code)
        return _non_exam_workspace(definition, non_exam_store.get_workspace(code))
    if method not in ("POST", "PATCH"):
        raise KeyError("Unknown non-exam route")
    if len(parts) == 2:
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")
        if payload.keys() - ALLOWED_PROJECT_FIELDS:
            raise ValueError("Only project fields can be updated")
        _validate_strings(payload, payload)
        non_exam_engine.prepare_workspace(code)
        return non_exam_store.update_project(code, payload)
    if method != "POST":
        raise KeyError("Unknown non-exam route")
    if len(parts) == 5 and parts[4] == "toggle":
        if parts[2] == "milestones":
            body = _body(payload, ("step_id",))
            _validate_strings(body, ("step_id",))
            non_exam_engine.prepare_workspace(code)
            return non_exam_store.toggle_milestone(code, parts[3], **body)
        if parts[2] == "checklist":
            body = _body(payload, ("evidence_note",))
            _validate_strings(body, ("evidence_note",))
            non_exam_engine.prepare_workspace(code)
            return non_exam_store.toggle_checklist_item(code, parts[3], **body)
    if parts[2:] == ["check-draft"]:
        body = _body(payload, ("draft_text",), ("draft_text",))
        draft = body["draft_text"]
        if not isinstance(draft, str):
            raise ValueError("Enter draft text to check")
        if len(draft) > MAX_DRAFT_CHARS:
            raise ValueError("Draft text must be at most 250,000 characters")
        if not draft.strip():
            raise ValueError("Enter draft text to check")
        return non_exam_engine.run_structure_citation_check(code, draft)
    if parts[2:] == ["rubric"]:
        body = _body(payload, ("evaluator", "criterion_scores", "feedback_md"), ("evaluator", "criterion_scores"))
        if body["evaluator"] not in ("self", "tutor") or not isinstance(body["criterion_scores"], dict):
            raise ValueError("Choose self or tutor and supply criterion scores")
        _validate_strings(body, ("feedback_md",))
        non_exam_engine.prepare_workspace(code)
        return non_exam_engine.score_rubric(code, **body)
    if parts[2:] == ["oral-rehearsals"] and definition["oral_timer_enabled"]:
        body = _body(payload, ("duration_seconds", "target_seconds", "notes", "prompts", "started_at"), ("duration_seconds",))
        duration, target = body["duration_seconds"], body.get("target_seconds", 900)
        if type(duration) is not int or not 0 < duration <= 7200:
            raise ValueError("duration_seconds must be an integer between 1 and 7200")
        if type(target) is not int or target != 900:
            raise ValueError("target_seconds must be the integer 900")
        _validate_strings(body, ("notes", "started_at"))
        prompts = body.get("prompts", [])
        if not isinstance(prompts, list) or any(not isinstance(prompt, str) for prompt in prompts):
            raise ValueError("Rehearsal prompts must be a list of strings")
        non_exam_engine.prepare_workspace(code)
        return non_exam_store.save_oral_rehearsal(code, **body)
    raise KeyError("Unknown non-exam route")


def _dispatch_study_plans(method, parts, payload, params):
    if parts == ["study-plans"] and method == "GET":
        if set(params) - {"course_id", "limit"}:
            raise ValueError("Unknown study-plans query field")
        course = _course(params["course_id"]) if "course_id" in params else None
        return {"plans": metrics_store.list_all_study_plans(
            course_id=course, limit=_opt_int(params.get("limit"), 20, "limit"))}
    _no_query(params)
    if method != "POST":
        raise KeyError("Unknown study-plans route")
    if parts == ["study-plans"]:
        required = ("course_id", "module_code", "target_exam_date")
        body = _body(payload, (*required, "weekly_hours_budget"), required)
        _course(body["course_id"])
        plan_data = catchup_scheduler.build_catchup_plan(**body)
        return metrics_store.save_study_plan(plan_data["course_id"], plan_data, source="auto",
                                             horizon_days=plan_data["horizon_days"])
    if parts == ["study-plans", "bootstrap-bottlenecks"]:
        body = _body(payload, ("dlbdsmfc_date", "dlbdsspds_date"))
        return {"plans": catchup_scheduler.bootstrap_bottlenecks(**body)}
    if len(parts) == 3 and parts[2] == "rebalance":
        _body(payload, ())
        return catchup_scheduler.rebalance_plan(parts[1])
    raise KeyError("Unknown study-plans route")


def dispatch_tutor(hub, method, parts, payload, query, *, guideline_fetcher=None):
    """Handle one tutor/practice request. ``parts`` excludes the leading ``api``."""
    parts = list(parts or [])
    params = _query(query)
    if parts[:1] == ["bug-reports"]:
        _no_query(params)
        if len(parts) == 1 and method == "GET":
            return {"reports": bug_reports.list_bug_reports()}
        if len(parts) == 1 and method == "POST":
            return bug_reports.save_bug_report(payload)
        if len(parts) == 2 and method == "PATCH":
            body = _body(payload, ("status",), ("status",))
            return bug_reports.update_bug_report_status(parts[1], body["status"])
        raise KeyError("Unknown bug report route")
    if parts[:1] == ["guidelines"]:
        return _dispatch_guidelines(method, parts, payload, params, guideline_fetcher)
    if parts[:1] == ["non-exam"]:
        return _dispatch_non_exam(method, parts, payload, params)
    if parts[:1] == ["study-plans"]:
        return _dispatch_study_plans(method, parts, payload, params)
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "booking-gate" and method == "GET":
        _no_query(params)
        return pz_readiness.evaluate_exam_booking_gate(_course(parts[1]))
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "project-studio":
        return project_studio.dispatch(_course(parts[1]), method, payload, params)
    if len(parts) >= 3 and parts[0] == "courses" and parts[2] == "exam-prep":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        if len(parts) == 4 and parts[3] == "overview":
            _no_query(params)
            return practice.get_exam_prep_overview(course)
        if len(parts) == 4 and parts[3] == "readiness":
            _no_query(params)
            return pz_readiness.unit_readiness(course)
        if len(parts) == 4 and parts[3] == "questions":
            if set(params) - {"mode", "unit", "section", "limit"}:
                raise ValueError("Unknown exam-prep query field")
            lim = int(params["limit"]) if "limit" in params else 50
            return {
                "course_id": course,
                "questions": practice.query_exam_prep_questions(
                    course,
                    mode=params.get("mode", "high_frequency"),
                    unit_id=params.get("unit"),
                    section_id=params.get("section"),
                    limit=lim,
                ),
            }
        if len(parts) == 4 and parts[3] == "materials":
            _no_query(params)
            return practice.list_exam_prep_materials(course)
        if len(parts) == 5 and parts[3] == "materials" and parts[4] == "file":
            if set(params) - {"path"} or not params.get("path"):
                raise ValueError("Missing material path")
            return practice.open_exam_prep_material(course, params["path"])
        if len(parts) in (5, 6) and parts[3] == "unit-slides":
            _no_query(params)
            if payload:
                raise ValueError("Slide reads take no body")
            if len(parts) == 5:
                return unit_slides.list_decks(course, parts[4])
            return unit_slides.open_deck(course, parts[4], parts[5])
        if len(parts) == 5 and parts[3] == "podcasts":
            _no_query(params)
            try:
                ep_num = int(parts[4])
            except ValueError:
                raise ValueError("Invalid episode number")
            ep = practice.get_exam_prep_podcast(course, ep_num)
            if ep is None:
                raise KeyError("Exam-prep podcast not found")
            return ep
        if len(parts) == 5 and parts[3] == "rubrics":
            _no_query(params)
            rubric = practice.get_open_ended_rubric(course, parts[4])
            if rubric is None:
                raise KeyError("Exam-prep rubric not found")
            return rubric
        raise KeyError("Unknown tutor route")
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "weak-areas":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        _no_query(params)
        return tutor_engine.weak_areas(hub, course_id=course)
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "live-recommendations":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        if set(params) - {"limit"}:
            raise ValueError("Unknown live-recommendations query field")
        lim = int(params["limit"]) if "limit" in params else 10
        if not 1 <= lim <= 25:
            raise ValueError("limit must be 1..25")
        return voice_sessions.recommend_focus(hub, course, limit=lim)
    if len(parts) in (3, 4) and parts[0] == "courses" and parts[2] == "voice-sessions":
        course = _course(parts[1])
        _no_query(params)
        if len(parts) == 3 and method == "GET":
            return {"course_id": course, "sessions": voice_sessions.recommend_focus(hub, course)["recent_sessions"],
                    "tutor_context": voice_sessions.recent_for_tutor(course)}
        if len(parts) == 4 and parts[3] == "ingest" and method == "POST":
            body = _body(payload, ("mode", "raw_text", "report_text", "chat_url", "session_id"))
            raw = body.get("raw_text") if "raw_text" in body else body.get("report_text")
            _, selected = _coaching_session(hub, course, body.get("session_id"))
            return voice_sessions.ingest_session(
                hub,
                course,
                mode=str(body.get("mode") or "auto"),
                raw_text=raw,
                chat_url=body.get("chat_url"),
                tutor_slot=_bound_activity_slot(course, selected, required=False),
                include_history=(selected or {}).get("carry_context") is not False,
            )
        raise KeyError("Unknown tutor route")
    if parts == ["tutor", "settings"]:
        _no_query(params)
        if method == "GET":
            return tutor_settings.read()
        if method == "POST":
            return tutor_settings.update(payload)
        raise KeyError("Unknown tutor route")
    if parts == ["tutor", "coaching-settings"]:
        _no_query(params)
        if method == "GET":
            return coaching_engine.read_coaching_settings()
        if method == "POST":
            return coaching_engine.update_coaching_settings(payload)
        raise KeyError("Unknown tutor route")
    if parts == ["analytics", "overview"]:
        if method != "GET":
            raise KeyError("Unknown tutor route")
        _no_query(params)
        return coaching_engine.build_cross_course_brief(hub)
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "coaching-state":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        if set(params) - {"section_id", "mode", "session_id"}:
            raise ValueError("Unknown coaching-state query field")
        cur_mode = params.get("mode", "default")
        if not tutor_modes.is_mode(cur_mode):
            cur_mode = "default"
        record, selected = _coaching_session(hub, course, params.get("session_id"))
        if not selected:
            return coaching_engine.build_course_brief(hub, course, section_id=params.get("section_id"), current_mode=cur_mode)
        location = selected.get("guide_location") or {}
        return coaching_engine.build_course_brief(hub, course, section_id=location.get("section"), current_mode=cur_mode,
            topic_id=selected.get("topic_id"), slot_key=selected.get("slot_key"), session_id=selected["id"],
            history=selected.get("carry_context") is not False, record=record)
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "coaching-plan":
        course = _course(parts[1])
        _no_query(params)
        if method == "GET":
            return {"course_id": course, "plans": metrics_store.list_study_plans(course)}
        if method == "POST":
            body = _body(payload, ("section_id", "horizon_days", "source"))
            brief = coaching_engine.build_course_brief(hub, course, section_id=body.get("section_id"))
            plan_obj = {"section_id": body.get("section_id"), "steps": brief.get("timed_steps") or [], "recommended_mode": brief.get("recommended_mode")}
            return metrics_store.save_study_plan(
                course, plan_obj, source=body.get("source", "coach"), horizon_days=_opt_int(body.get("horizon_days"), 1, "horizon_days")
            )
        raise KeyError("Unknown tutor route")
    if len(parts) == 4 and parts[0] == "courses" and parts[2] == "checks" and parts[3] == "attempt":
        course = _course(parts[1])
        if method != "POST":
            raise KeyError("Unknown tutor route")
        _no_query(params)
        body = _body(payload, ("check_id", "kind", "correct", "attempts_count", "hint_used", "section_id", "topic_id", "slot_key", "concept_tag", "event_id"), ("check_id", "kind", "correct"))
        if type(body["correct"]) is not bool:
            raise ValueError("correct must be a boolean")
        return metrics_store.record_check_attempt(
            course,
            check_id=str(body["check_id"]),
            kind=str(body["kind"]),
            correct=body["correct"],
            attempts_count=_opt_int(body.get("attempts_count"), 1, "attempts_count"),
            hint_used=bool(body.get("hint_used", False)),
            section_id=body.get("section_id"),
            topic_id=body.get("topic_id"),
            slot_key=body.get("slot_key"),
            concept_tag=body.get("concept_tag"),
            event_id=body.get("event_id"),
        )
    if len(parts) == 4 and parts[0] == "courses" and parts[2] == "worksheet" and parts[3] == "run":
        course = _course(parts[1])
        if method != "POST":
            raise KeyError("Unknown tutor route")
        _no_query(params)
        body = _body(payload, ("language", "ok", "duration_ms", "section_id", "error_kind", "slot_key"), ("language", "ok"))
        if type(body["ok"]) is not bool:
            raise ValueError("ok must be a boolean")
        return metrics_store.record_worksheet_run(
            course,
            language=str(body["language"]),
            ok=body["ok"],
            duration_ms=_opt_int(body.get("duration_ms"), 0, "duration_ms"),
            section_id=body.get("section_id"),
            slot_key=body.get("slot_key"),
            error_kind=body.get("error_kind"),
        )
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "gemini-live-prompt":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        if set(params) - {"section_id", "topic_id", "session_id"}:
            raise ValueError("Unknown gemini-live-prompt query field")
        record, selected = _coaching_session(hub, course, params.get("session_id"))
        location = (selected or {}).get("guide_location") or {}
        section_id = location.get("section") if selected else params.get("section_id")
        brief = coaching_engine.build_course_brief(hub, course, section_id=section_id,
            topic_id=(selected or {}).get("topic_id") or params.get("topic_id"),
            history=(selected or {}).get("carry_context") is not False, record=record)
        sec_title = brief.get("section_title") or params.get("section_id") or brief["course_title"]
        doubts = "; ".join((brief.get("voice_signals") or {}).get("unresolved_doubts") or [])
        prompt = (
            f"Practice {brief['course_title']} ({sec_title}) orally for 10-15 minutes. "
            + (f"Unresolved voice doubts: {doubts}. " if doubts else "")
            + "Ask me one diagnostic question at a time, wait for my spoken answer, "
            "and end with the <<<LEARNING_HUB_SESSION_REPORT_START>>> JSON report."
        )
        return {"course_id": course, "section_id": section_id, "prompt": prompt}
    if parts and parts[0] == "outreach":
        _no_query(params)
        if parts == ["outreach", "status"] and method == "GET":
            return {**apple_outreach.check_support(), "settings": apple_outreach.load_settings()}
        if parts == ["outreach", "settings"]:
            if method == "GET":
                return apple_outreach.load_settings()
            if method == "POST":
                return apple_outreach.save_settings(payload)
        if parts == ["outreach", "reminders", "preview"] and method == "POST":
            body = _body(payload, ("course_id", "plan_id", "list_name"), ("course_id",))
            return apple_outreach.create_reminders_preview(
                _course(body["course_id"]), plan_id=body.get("plan_id"), list_name=body.get("list_name")
            )
        if parts == ["outreach", "reminders", "commit"] and method == "POST":
            body = _body(payload, ("preview_token",), ("preview_token",))
            return _outreach_result(apple_outreach.commit_reminders, str(body["preview_token"]))
        if parts == ["outreach", "imessage", "preview"] and method == "POST":
            body = _body(payload, ("course_id",))
            cid = _course(body["course_id"]) if body.get("course_id") else None
            return apple_outreach.create_imessage_preview(hub=hub, course_id=cid)
        if parts == ["outreach", "imessage", "send"] and method == "POST":
            body = _body(payload, ("preview_token", "scheduled_digest", "course_id"))
            cid = _course(body["course_id"]) if body.get("course_id") else None
            return _outreach_result(
                apple_outreach.send_imessage,
                preview_token=body.get("preview_token"),
                scheduled_digest=bool(body.get("scheduled_digest", False)),
                course_id=cid,
                hub=hub,
            )
        raise KeyError("Unknown outreach route")
    if len(parts) in (4, 5) and parts[0] == "courses" and parts[2] == "practice" and parts[3] == "pack":
        course = _course(parts[1])
        if method != "POST" or (len(parts) == 5 and parts[4] != "save"):
            raise KeyError("Unknown tutor route")
        _no_query(params)
        if len(parts) == 4:
            return session_pack.build(hub, course, _body(payload, session_pack.BUILD_FIELDS))
        return session_pack.save(course, _body(payload, session_pack.SAVE_FIELDS, ("cards", "questions")))
    if parts[:2] == ["tutor", "proposals"]:
        if len(parts) == 2 and method == "GET":
            if set(params) - {"course_id", "status"}:
                raise ValueError("Unknown proposals query field")
            course = params.get("course_id")
            return tutor_engine.list_proposals(course_id=_course(course) if course is not None else None,
                                               status=params.get("status", "open"))
        if len(parts) == 4 and method == "POST" and parts[3] in ("accept", "dismiss"):
            _no_query(params)
            _body(payload, ())
            return tutor_engine.decide(parts[2], parts[3])
        raise KeyError("Unknown tutor route")
    if len(parts) == 3 and parts[0] == "courses" and parts[2] == "practice":
        course = _course(parts[1])
        if method == "GET":
            if set(params) - {"scope"}:
                raise ValueError("Unknown practice query field")
            return practice.list_sets(course, params.get("scope"))
        if method == "POST":
            _no_query(params)
            body = _body(payload, PRACTICE_FIELDS, ("scope", "kind"))
            return practice.save_set(course, body["scope"], body["kind"], body.get("items"),
                                     body.get("source", "guide"), title=body.get("title"))
        raise KeyError("Unknown tutor route")
    if len(parts) == 4 and parts[0] == "courses" and parts[2:] == ["practice", "tense-contrast"]:
        course = _course(parts[1])
        if method == "GET" and set(params) == {"section_id"}:
            return spanish_practice.exercises(course, params["section_id"])
        if method == "POST":
            _no_query(params)
            fields = ("section_id", "activity_id", "response_type", "answers")
            body = _body(payload, fields, fields)
            return spanish_practice.check(course, body["section_id"], body["activity_id"], body["response_type"], body["answers"])
        raise KeyError("Unknown practice route")
    if parts == ["practice", "mixed"]:
        if method != "POST":
            raise KeyError("Unknown tutor route")
        _no_query(params)
        body = _body(payload, ("course_id", "n"), ("course_id",))
        return practice.mixed_set(_course(body["course_id"]), body.get("n", practice.MIX_SIZE), hub=hub)
    if parts[:2] == ["practice", "exam"]:
        # R17 K12 G4: the deadline is the server's; no route takes a time field.
        if len(parts) == 2 and method == "GET":
            if set(params) != {"course_id"}:
                raise ValueError("A course_id query field is required")
            return exam.latest(_course(params["course_id"]))
        _no_query(params)
        if len(parts) == 2 and method == "POST":
            body = _body(payload, ("course_id", "n", "minutes", "handoff", "source"), ("course_id",))
            course = _course(body["course_id"])
            source = body.get("source", "mixed")
            if source == "syntea":
                if "handoff" in body:
                    raise ValueError("A Tutor activity starts a mixed-practice paper, not a Syntea-format one")
                return exam.start(course, minutes=body.get("minutes"), source="syntea")
            if source != "mixed":
                raise ValueError("source must be mixed or syntea")
            handoff = None
            if "handoff" in body:
                ref = _body(body["handoff"], ("session_id", "id", "attempt"), ("session_id", "id", "attempt"))
                if (not isinstance(ref["id"], str) or not re.fullmatch(r"sg-[0-9a-f]{24}", ref["id"])
                        or type(ref["attempt"]) is not int or not 1 <= ref["attempt"] < 2 ** 31):
                    raise ValueError("Invalid Tutor activity reference")
                _, selected = _coaching_session(hub, course, ref["session_id"])
                handoff = (_bound_activity_slot(course, selected), ref["id"], ref["attempt"])
            return exam.start(course, body.get("n", exam.SIZE), body.get("minutes"), hub=hub, handoff=handoff)
        if len(parts) == 3 and method == "GET":
            return exam.read(parts[2])
        if len(parts) == 4 and method == "POST" and parts[3] == "answers":
            body = _body(payload, ("answers", "flagged"))
            return exam.save_answers(parts[2], body.get("answers"), body.get("flagged"))
        if len(parts) == 4 and method == "POST" and parts[3] == "submit":
            body = _body(payload, ("answers", "flagged", "auto"))
            return exam.submit(parts[2], body.get("answers"), body.get("flagged"), auto=body.get("auto", False))
        if len(parts) == 4 and method == "POST" and parts[3] == "mark":
            body = _body(payload, ("card_id", "mark", "by"), ("card_id", "mark"))
            return exam.mark(parts[2], body["card_id"], body["mark"], by=body.get("by", "self"))
        raise KeyError("Unknown tutor route")
    if parts[:2] == ["practice", "steps"] and len(parts) in (2, 4):
        if method != "POST" or (len(parts) == 4 and parts[3] != "answer"):
            raise KeyError("Unknown tutor route")
        _no_query(params)
        if len(parts) == 2:
            body = _body(payload, ("course_id", "section_id"), ("course_id", "section_id"))
            return practice.start_steps(_course(body["course_id"]), body["section_id"])
        body = _body(payload, ("card_id", "grade"), ("card_id", "grade"))
        return practice.answer_step(parts[2], body["card_id"], body["grade"])
    if len(parts) == 3 and parts[:2] == ["practice", "plan"]:
        # R17 K13 G8: the course is the path's; the exam date is the body's only field.
        course = _course(parts[2])
        _no_query(params)
        if method == "GET":
            return plan.build(course, hub=hub)
        if method == "POST":
            body = _body(payload, ("exam_date",), ("exam_date",))
            saved = plan.set_exam_date(course, body["exam_date"])
            return {**plan.build(course, hub=hub), "saved": "set" if saved["exam_date"] else "cleared"}
        raise KeyError("Unknown tutor route")
    if len(parts) == 4 and parts[:2] == ["practice", "cards"] and parts[3] == "review" and method == "POST":
        _no_query(params)
        body = _body(payload, ("grade", "set_id"), ("grade",))
        return practice.review(parts[2], body["grade"], set_id=body.get("set_id"))
    raise KeyError("Unknown tutor route")
