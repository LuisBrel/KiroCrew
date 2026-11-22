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
    POST /practice/exam                     {course_id, n?, minutes?}   (R17 K12 G4: exam.start)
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

from urllib.parse import parse_qs

import exam
import plan
import practice
import session_pack
import tutor_engine
import tutor_settings
import voice_sessions
from course_catalog import COURSES

PRACTICE_FIELDS = ("scope", "kind", "source", "items", "title")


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
    if value not in COURSES:
        raise ValueError("Unknown course")
    return value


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


def handles(parts) -> bool:
    """True when ``/api/<parts>`` is a tutor or practice route."""
    parts = list(parts or [])
    if parts and parts[0] in ("tutor", "practice"):
        return True
    return len(parts) >= 3 and parts[0] == "courses" and parts[2] in (
        "weak-areas", "practice", "live-recommendations", "voice-sessions", "exam-prep"
    )


def dispatch_tutor(hub, method, parts, payload, query):
    """Handle one tutor/practice request. ``parts`` excludes the leading ``api``."""
    parts = list(parts or [])
    params = _query(query)
    if len(parts) >= 3 and parts[0] == "courses" and parts[2] == "exam-prep":
        course = _course(parts[1])
        if method != "GET":
            raise KeyError("Unknown tutor route")
        if len(parts) == 4 and parts[3] == "overview":
            _no_query(params)
            return practice.get_exam_prep_overview(course)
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
            body = _body(payload, ("mode", "raw_text", "report_text", "chat_url"))
            raw = body.get("raw_text") if "raw_text" in body else body.get("report_text")
            return voice_sessions.ingest_session(
                hub,
                course,
                mode=str(body.get("mode") or "auto"),
                raw_text=raw,
                chat_url=body.get("chat_url"),
            )
        raise KeyError("Unknown tutor route")
    if parts == ["tutor", "settings"]:
        _no_query(params)
        if method == "GET":
            return tutor_settings.read()
        if method == "POST":
            return tutor_settings.update(payload)
        raise KeyError("Unknown tutor route")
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
            body = _body(payload, ("course_id", "n", "minutes"), ("course_id",))
            return exam.start(_course(body["course_id"]), body.get("n", exam.SIZE), body.get("minutes"), hub=hub)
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
