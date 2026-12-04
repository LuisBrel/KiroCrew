#!/usr/bin/env python3
"""Signed KiroCrew app proxy endpoints for course state and learner confirmation."""
from __future__ import annotations
import hashlib
import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, unquote, parse_qs
sys.path.insert(0, str(Path(__file__).resolve().parent))
from service import load_hub, course_view, course_id, call, ConfigurationError, media_job, course_outline, search_course_guide
from install_state import readiness as install_readiness
from study_routes import dispatch_study
import study_timer
import study_done
import content_routes
import render_bridge
import tutor_routes
from apple_outreach import OutreachBlocked
import assessment
import study_loop
import library
from tutor_engine import STAGES

from media import delete_media, list_jobs, list_media, review_media, video_bytes, video_file
from reviews import list_reviews, record_review

MAX_BODY = 512 * 1024
MAX_LARGE_BODY = 2 * 1024 * 1024
# The Learning Protocol's own assessment vocabulary (tutor_handoff.RESULTS).
RESULTS = ("pass", "partial", "fail", "not-scored")
# What the retired GUI sent (a4 G1); named in the refusal so a stale client is told the fix.
GUI_RESULTS = {"correct": "pass", "incorrect": "fail", "unassessed": "not-scored"}


def check_guide_location(course, location):
    if not isinstance(location, dict) or set(location) != {"unit", "section"}:
        raise ValueError("Invalid guide location")
    unit = next((item for item in course_outline(course).get("units", []) if item["id"] == location["unit"]), None)
    if not unit or (location["section"] is not None and not any(
            item["id"] == location["section"] for item in unit["sections"])):
        raise ValueError("That section is not in this course")


def attempt_payload(payload):
    """G1 server half: a GUI attempt carries a protocol result and a real stage.

    The adapter defaults a missing stage to ``independent-execution``, so an
    unlabelled GUI check would be stored as independent evidence; over HTTP the
    stage is therefore required, and ``correct``/``incorrect``/``unassessed`` are
    refused with the value to send instead."""
    result = payload.get("result")
    if result in GUI_RESULTS:
        raise ValueError(f"Attempt result {result!r} is not an assessment result; send {GUI_RESULTS[result]!r}.")
    if result not in RESULTS:
        raise ValueError("Attempt result must be one of: " + ", ".join(RESULTS))
    if payload.get("stage") not in STAGES:
        raise ValueError("Attempt stage is required: one of " + ", ".join(STAGES))
    return payload


def render_route(parts):
    """Render, Study and scoped lesson-listening routes."""
    return parts == ["render"] or (
        len(parts) >= 4 and parts[0] == "courses" and parts[2] == "study"
        and (len(parts) == 4 or (len(parts) in (6, 7) and parts[4] == "listening"))
    )


def needs_hub(parts):
    """Whether the route requires a configured Learning Protocol."""
    if not parts:
        return False
    if content_routes.handles(parts) or library.handles(parts) or render_route(parts) or (parts and parts[0] == "study-loop"):
        return False
    if parts[0] == "practice":
        return parts == ["practice", "mixed"] or parts[:2] == ["practice", "exam"] or (
            len(parts) >= 3 and parts[:2] == ["practice", "plan"])
    if parts[:2] == ["tutor", "proposals"] or parts in (["tutor", "settings"], ["tutor", "coaching-settings"]):
        return False
    if parts[0] in ("guidelines", "non-exam", "study-plans", "outreach", "bug-reports"):
        return False
    if len(parts) >= 3 and parts[0] == "courses" and parts[2] in ("exam-prep", "booking-gate"):
        return False
    if parts[0] == "courses" and parts[2:] in (["checks", "attempt"], ["worksheet", "run"]):
        return False
    return not (len(parts) == 3 and parts[0] == "courses" and parts[2] in ("practice", "outline", "search-guide", "done-sections", "project-studio"))


def verify_signature(header, method, target, body, secret, now=None):
    if not secret or not header or len(header) > 200:
        return False
    try:
        stamp, digest = header.split(":", 1)
        timestamp = int(stamp)
    except (ValueError, TypeError):
        return False
    if abs((time.time() if now is None else now) - timestamp) > 60:
        return False
    message = f"{stamp}:{method}:{target}:{hashlib.sha256(body).hexdigest()}".encode()
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, digest)


INDEPENDENT_CURRICULUM_COURSES = frozenset({
    "python",
    "communication-business",
    "interdisciplinary-knowledge",
})


def _course_degree_summary(cid: str, course_title: str, degree_modules: list[dict]) -> dict | None:
    """Resolve the primary degree module summary for *cid* from data/degree/progress.json."""
    matches = [m for m in degree_modules if isinstance(m, dict) and m.get("learning_hub_course_id") == cid]
    if not matches:
        return None
    low_course = (course_title or "").lower()
    # Active and remaining exam modules take priority in a shared course workspace;
    # standalone "Project: ..." portfolio modules never mask a passed main exam course.
    def _rank(m: dict) -> tuple[int, int, str]:
        st = str(m.get("status") or "").lower()
        title_l = str(m.get("title") or "").lower()
        is_portfolio_proj = title_l.startswith("project:")
        is_project = any(keyword in title_l for keyword in (
            "project:", "advanced", "inferential", "linear algebra", "cloud programming"))
        title_hit = 1 if (low_course and (low_course in title_l or title_l in low_course)) else 0
        if st == "pending" and is_portfolio_proj:
            st_rank = 0
        else:
            st_rank = {"enrolled": 3, "pending": 2, "passed": 1}.get(st, 0)
        return (-st_rank, is_project - title_hit, str(m.get("code") or ""))

    best = sorted(matches, key=_rank)[0]
    raw_status = str(best.get("status") or "")
    # Custom expanded Learning Hub curricula track their own Study section progress rather
    # than marking the entire app course 100% Passed when an earlier uni module passed.
    effective_status = (
        "in-curriculum"
        if (cid in INDEPENDENT_CURRICULUM_COURSES and raw_status.lower() == "passed")
        else raw_status
    )
    return {
        "degree_status": effective_status,
        "degree_grade": "" if effective_status == "in-curriculum" else str(best.get("grade") or ""),
        "degree_score": "" if effective_status == "in-curriculum" else str(best.get("score") or ""),
        "degree_completed_at": None if effective_status == "in-curriculum" else best.get("completed_at"),
        "degree_module_title": str(best.get("title") or ""),
    }


def _read_degree_modules() -> list[dict]:
    try:
        p = study_timer._app_data() / "degree" / "progress.json"
        if not p.is_file():
            return []
        data = json.loads(p.read_text(encoding="utf-8"))
        mods = data.get("modules")
        return mods if isinstance(mods, list) else []
    except Exception:
        return []


def dispatch(hub, method, target, payload):
    parsed = urlsplit(target)
    parts = [unquote(x) for x in parsed.path.split("/") if x]
    if parts and parts[0] == "api":
        parts.pop(0)
    if parts and parts[0] == "study":
        return dispatch_study(hub, method, parts[1:], payload, parsed.query)
    if parts and parts[0] == "study-loop":
        return study_loop.dispatch(method, parts, payload)
    if parts == ["practice", "assessments", "grade"]:
        if method != "POST":
            raise KeyError("Unknown route")
        if payload is None or set(payload) != {"course_id", "set_id", "card_id", "response"}:
            raise ValueError("An assessment grade request needs course_id, set_id, card_id and response")
        return assessment.grade_and_review(payload["course_id"], payload["set_id"],
                                           payload["card_id"], payload["response"])
    # F7 (PLAN 5.3): each provider's dispatcher validates its own course, body and query.
    if tutor_routes.handles(parts):
        return tutor_routes.dispatch_tutor(hub, method, parts, payload, parsed.query)
    if content_routes.handles(parts):
        return content_routes.dispatch_content(hub, method, parts, payload, parsed.query)
    if library.handles(parts):
        return library.dispatch(method, parts, payload, parsed.query)
    if render_route(parts):
        return render_bridge.dispatch_render(hub, method, parts, payload, parsed.query)
    if parts == ["degree"] and method == "GET":
        # The degree overview is protocol data, not a route: an unguarded index
        # made a catalog without it look like a missing route (404 "Course record
        # or route not found"), which told the reader nothing about what to fix.
        catalog=hub.catalog()
        degree=catalog.get("degree") if isinstance(catalog,dict) else None
        if not isinstance(degree,dict) or not isinstance(degree.get("semesters"),list):
            raise ConfigurationError("This course catalog has no degree overview; the Learning Protocol is not fully configured for it.")
        return {**degree,"semesters":[{**s,"courses":s.get("modules",[])} for s in degree["semesters"] if isinstance(s,dict)]}
    if parts == ["courses"] and method == "GET":
        catalog = hub.catalog()
        rows = catalog.get("courses", []) if isinstance(catalog, dict) else catalog
        degree_modules = _read_degree_modules()
        result = []
        done_statuses = {"done", "complete", "completed", "mastered", "passed"}
        for row in rows:
            cid = row.get("id", row.get("course_id"))
            view = course_view(hub, cid)
            outline = view.get("outline") or {}
            if outline.get("state") != "ready":
                outline = course_outline(cid)
            units = outline.get("units") if isinstance(outline.get("units"), list) else []
            sec_ids = [s.get("id") for u in units if isinstance(u, dict) for s in (u.get("sections") or []) if isinstance(s, dict) and s.get("id")]
            topics_map = view.get("topics") if isinstance(view.get("topics"), dict) else {}
            done_ticks = study_done.read_course(cid)
            if sec_ids:
                sec_total = len(sec_ids)
                sec_done = sum(
                    1 for sid in sec_ids
                    if sid in done_ticks or str((topics_map.get(sid) or {}).get("status") or "").lower() in done_statuses
                )
            else:
                leaf_topics = [t for t in topics_map.values() if isinstance(t, dict) and t.get("kind") != "unit"]
                sec_total = len(leaf_topics)
                sec_done = sum(
                    1 for t in leaf_topics
                    if t.get("id") in done_ticks or str(t.get("status") or "").lower() in done_statuses
                )
            deg = _course_degree_summary(cid, str(row.get("title") or row.get("name") or ""), degree_modules)
            deg_status = (deg or {}).get("degree_status") or ""
            status = "completed" if deg_status == "passed" else ("learning" if (view["sessions"] or sec_done > 0) else "not-started")
            entry = {
                **row,
                "id": cid,
                "checkpoint": view["checkpoint"],
                "current_topic": view["progress"].get("current_topic"),
                "sections_done": sec_done,
                "sections_total": sec_total,
                "study": {k: view["study"][k] for k in ("all_time_minutes", "this_week_minutes", "last_studied_at", "completed_focus_sessions", "unverified_open_sessions", "reviews_overdue")},
                "timer_active": bool(view["study"].get("timer")),
                "source_status": "incomplete" if any(s["status"]=="missing" for s in view["sources"]) else ("available" if any(s["status"]=="registered" for s in view["sources"]) else "not registered"),
                "status": status,
            }
            if deg:
                entry.update(deg)
            result.append(entry)
        return {"courses": result}
    if len(parts) < 2 or parts[0] != "courses":
        raise KeyError("Unknown route")
    cid = course_id(parts[1])
    if len(parts) == 2 and method == "GET":
        return course_view(hub, cid)
    action = parts[2] if len(parts) > 2 else ""
    if action == "done-sections" and len(parts) == 3:
        if method == "GET":
            if parsed.query:
                raise ValueError("The done-sections route takes no query")
            return {"course_id": cid, "done_sections": sorted(study_done.read_course(cid))}
        if method == "POST":
            body = payload or {}
            if not isinstance(body, dict) or set(body) - {"section_ids", "done"}:
                raise ValueError("done-sections expects {section_ids, done}")
            updated = study_done.set_sections(cid, body.get("section_ids"), body.get("done"))
            return {"course_id": cid, "done_sections": updated}
        raise KeyError("Unknown route")
    if method == "GET" and action == "outline" and len(parts) == 3:
        if parsed.query:
            raise ValueError("The outline route takes no query")
        return course_outline(cid)
    if method == "GET" and action == "search-guide" and len(parts) == 3:
        q_params = parse_qs(parsed.query)
        if set(q_params) - {"q", "limit"}:
            raise ValueError("Unknown search query field")
        q_text = q_params.get("q", [""])[0]
        try:
            lim = int(q_params.get("limit", ["12"])[0])
        except (TypeError, ValueError):
            raise ValueError("limit must be an integer")
        return search_course_guide(cid, q_text, limit=lim)
    if method == "POST" and action == "resume" and len(parts) == 3:
        if payload.get("mode", "learn") not in ("learn", "practice", "review"):
            raise ValueError("Unknown learning mode")
        if set(payload)-{"mode","topic_id","session_id","guide_location"}:
            raise ValueError("Unsupported resume field")
        record = call(hub,cid,"resume")
        progress=record["progress"]
        sessions=[row for row in progress.get("sessions",[]) if isinstance(row, dict) and not row.get("archived_at")]
        selected=payload.get("session_id")
        if "topic_id" in payload:
            hub.select_topic(cid,payload["topic_id"],"Continue the selected topic and check prerequisites before advancing.")
        topic = payload.get("topic_id") or progress.get("active_topic_id")
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("Course checkpoint has no active topic; supply topic_id or re-initialize this course")
        if selected:
            session=next((s for s in sessions if s["id"]==selected),None)
            if session is None:raise ValueError("Session does not belong to this course")
        else:
            location = payload.get("guide_location")
            if location is not None:
                check_guide_location(cid, location)
            matching=[s for s in sessions if s["topic_id"]==topic and not s.get("ended_at")
                      and (location is None or s.get("guide_location") in (None, location))]
            # Tutor tools can create a learning session without a native transcript.
            # Prefer an existing bound chat over a newer tool-only session.
            bound = [s for s in matching if s.get("slot_key")]
            existing = bound or matching
            if existing:
                session = existing[-1]
            elif location is not None:
                session = hub.start_session(cid, topic, "Continue learning", guide_location=location)["session"]
            else:
                session = hub.start_session(cid, topic, "Continue learning")["session"]
        return {"session_id":session["id"],"checkpoint":{"exact_next_action":progress.get("exact_next_action")},
                "message":"Learning checkpoint loaded. Tutor connection requires isolation verification."}
    if method == "POST" and action == "sessions" and len(parts) == 3:
        if "guide_location" in payload:
            check_guide_location(cid, payload["guide_location"])
        return call(hub,cid,"start_session",payload)
    if method == "POST" and action == "sessions" and len(parts) == 5 and parts[4] == "title":
        if set(payload) != {"title"} or not isinstance(payload["title"], str):
            raise ValueError("Enter a conversation title")
        return hub.rename_tutor_session(cid, parts[3], " ".join(payload["title"].split()))
    if method == "POST" and action == "sessions" and len(parts) == 5 and parts[4] == "delete":
        if payload:
            raise ValueError("Delete conversation takes no body fields")
        return hub.archive_tutor_session(cid, parts[3])
    if method == "POST" and action == "checkpoint" and len(parts) == 3:
        return call(hub,cid,"checkpoint",payload)
    if method == "POST" and action == "attempts" and len(parts) == 3:
        return call(hub,cid,"record_attempt",attempt_payload(payload))
    if method == "POST" and action == "attempts" and len(parts) == 5 and parts[4] == "confirm":
        if payload:
            raise ValueError("Confirmation has no assessment overrides")
        return call(hub,cid,"confirm_attempt",{"attempt_id":parts[3]})
    if method == "POST" and action == "close" and len(parts) == 3:
        return call(hub, cid, "close_session", payload)
    if method == "POST" and action == "resolve-review" and len(parts) == 3:
        return call(hub, cid, "resolve_review", payload)
    if method == "GET" and action == "artifact-reviews" and len(parts) == 3:
        view = course_view(hub, cid)
        artifacts = view.get("artifacts") if isinstance(view, dict) else None
        return list_reviews(cid, artifacts=artifacts)
    if method == "POST" and action == "artifacts" and len(parts) == 5 and parts[4] == "review":
        # The artifact is looked up in the course record first, so a decision can
        # only ever bind to something that exists in THIS course; the store then
        # binds it to that artifact's content digest.
        view = course_view(hub, cid)
        artifacts = view.get("artifacts") if isinstance(view, dict) else None
        target = next((a for a in artifacts or [] if isinstance(a, dict) and a.get("id") == parts[3]), None)
        if target is None:
            raise KeyError("No such artifact in this course record")
        if set(payload) - {"decision", "note"}:
            raise ValueError("Unsupported review field")
        return record_review(cid, target, parts[3], payload.get("decision"), payload.get("note"))
    if method == "GET" and action == "sources" and len(parts) == 4:
        query=parse_qs(parsed.query)
        if set(query)-{"page","offset","limit"}:raise ValueError("Unknown source query field")
        return hub.read_source(cid,parts[3],page=int(query.get("page",["1"])[0]),offset=int(query.get("offset",["0"])[0]),limit=int(query.get("limit",["4000"])[0]))
    if method == "GET" and action == "search" and len(parts) == 3:
        query = parse_qs(parsed.query).get("q", [""])[0]
        return call(hub,cid,"search_sources",{"query":query})
    raise KeyError("Unknown route")


def range_slice(spec, total):
    """(start, end, partial) for one ``Range: bytes=`` request against *total* bytes.

    Only a single range is honoured. A multi-range request (``bytes=0-9,20-29``) is
    ignored entirely: answering 200 with the whole body is what the RFC permits, and
    hand-rolling a multipart/byteranges answer for a media file nobody requests in
    parts is a poor trade against getting the boundary format subtly wrong.
    """
    if not total:
        return 0, -1, False
    if not isinstance(spec, str) or not spec.startswith("bytes="):
        return 0, total - 1, False
    body = spec[6:].strip()
    if "," in body:
        return 0, total - 1, False
    first, _, last = body.partition("-")
    if not (first.isdigit() or last.isdigit()):
        return 0, total - 1, False
    if first.isdigit():
        start = int(first)
        end = int(last) if last.isdigit() else total - 1
    else:  # suffix range: the last N bytes
        start, end = max(0, total - int(last)), total - 1
    return start, min(end, total - 1), True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Do not log private learner text or query strings.

    def respond(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command == "HEAD":  # headers only: a HEAD must never write a body
            return
        self.wfile.write(data)

    def reply(self, value):
        """JSON, or a content output file (content_routes.FileReply) streamed with fixed headers.

        A single ``Range: bytes=...`` request is answered with 206 and exactly that slice, so a
        browser's media element can load and seek the output; an unsatisfiable range is 416.
        """
        if not isinstance(value, content_routes.FileReply):
            self.respond(200, value)
            return
        with value:
            total = value.size or 0
            start, end, partial = range_slice(self.headers.get("Range") or "", total)
            if partial and start > end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(206 if partial else 200)
            self.send_header("Content-Type", value.content_type)
            self.send_header("Content-Length", str(end - start + 1))
            if partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{total}")
            self.send_header("Content-Disposition", f'inline; filename="{value.name}"')
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            if self.command == "HEAD":
                return
            for chunk in value.chunks(start=start, end=end if partial else None):
                self.wfile.write(chunk)

    def handle_request(self):
        # A HEAD is routed exactly like the GET it mirrors; only the body is withheld
        # (reply() and respond() both return before writing one). The signature still
        # covers the REAL method, so verification below reads self.command.
        method = "GET" if self.command == "HEAD" else self.command
        if method == "GET" and self.path == "/health":
            # The host reads this to decide the backend is alive; the app's own tutor
            # install state rides along so an unprepared tree is visible without a
            # model turn (see install_state.py). Still 200: the backend is healthy.
            self.respond(200, {"ok": True, "service": "learning-hub",
                               "tutor_install": install_readiness(Path(__file__).resolve().parents[1])})
            return
        try:
            parts = [unquote(x) for x in urlsplit(self.path).path.split("/") if x]
            if parts and parts[0] == "api": parts.pop(0)
            large_body = method == "POST" and (parts == ["bug-reports"] or (
                parts[:1] == ["non-exam"] and parts[2:] == ["check-draft"]))
            body_limit = MAX_LARGE_BODY if large_body else MAX_BODY
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > body_limit or self.headers.get("Transfer-Encoding"):
                self.respond(413, {"error": "Request too large or unsupported encoding"}); return
            body = self.rfile.read(length)
            if not verify_signature(self.headers.get("X-KiroCrew-Proxy"), self.command, self.path,
                                    body, os.environ.get("KIROCREW_PROXY_SECRET", "")):
                self.respond(401, {"error": "A signed KiroCrew request is required"}); return
            try: payload = json.loads(body) if body else {}
            except ValueError:
                # json.loads' own message ("Expecting property name enclosed in
                # double quotes...") reached the signed caller as the 400 text;
                # name the fault instead, like every other reader here.
                raise ValueError("The request body is not valid JSON.") from None
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            if not needs_hub(parts):
                self.reply(dispatch(None, method, self.path, payload)); return
            hub, config = load_hub()
            if len(parts) >= 3 and parts[0] == "courses" and parts[2] == "video-jobs":
                cid = course_id(parts[1])
                if urlsplit(self.path).query: raise ValueError("Video-job query parameters are not supported")
                if self.command == "POST" and len(parts) == 3:
                    if set(payload) != {"artifact_id"}: raise ValueError("Expected only artifact_id")
                    self.respond(200, media_job(config, cid, "create", payload["artifact_id"])); return
                if method == "GET" and len(parts) == 4:
                    self.respond(200, media_job(config, cid, "status", parts[3])); return
                raise KeyError("Unknown video-job route")
            if len(parts) >= 3 and parts[0] == "courses" and parts[2] == "media":
                cid = course_id(parts[1])
                if urlsplit(self.path).query: raise ValueError("Media query parameters are not supported")
                if method == "GET" and len(parts) == 3:
                    self.respond(200, list_media(config, cid)); return
                if method == "GET" and len(parts) == 4 and parts[3] == "jobs":
                    self.respond(200, list_jobs(config, cid)); return
                if self.command == "POST" and len(parts) == 5 and parts[4] == "review":
                    # The owner's decision on a candidate video. Field set is
                    # pinned here; the decision itself is validated in media.py,
                    # which also refuses when the bytes no longer match the
                    # registered digest (a review must bind to what was watched)
                    # and keeps a timestamped catalogue backup.
                    if set(payload) - {"decision", "note"}: raise ValueError("Unsupported review field")
                    self.respond(200, review_media(config, cid, parts[3], payload.get("decision"), payload.get("note"))); return
                if self.command == "POST" and len(parts) == 5 and parts[4] == "delete":
                    # Owner action: unregister a video and move its folder to a
                    # recoverable trash directory (see media.delete_media). The
                    # field set is pinned here like every other mutating route.
                    if payload: raise ValueError("Unsupported delete field")
                    self.respond(200, delete_media(config, cid, parts[3])); return
                if method != "GET" or len(parts) != 5 or parts[4] != "video":
                    raise KeyError("Unknown media route")
                # A registered video is a real file a player may seek, so it goes out
                # through the same range-capable reply as every other media output
                # rather than as one unsplittable body.
                handle, size = video_file(config, cid, parts[3])
                self.reply(content_routes.FileReply("video/mp4", f"video-{parts[3]}.mp4",
                                                    handle=handle, size=size))
                return
            self.respond(200, dispatch(hub, method, self.path, payload))
        except study_timer.ActiveTimerError as exc:
            self.respond(409, {"error": str(exc), "status": "blocked",
                               "active_timer": exc.view})
        except study_timer.NoActiveTimerError as exc:
            self.respond(409, {"error": str(exc), "status": "no_timer"})
        except ConfigurationError as exc:
            self.respond(503, {"error": str(exc), "configured": False})
        except OutreachBlocked as exc:
            self.respond(400, exc.as_response())
        except UnicodeError:
            # A body such as {"exact_next_action":"\ud800"} parses, then the state
            # store's UTF-8 encode raised UnicodeEncodeError, whose text reached the
            # caller as "'utf-8' codec can't encode character ... surrogates not
            # allowed". Keep the 400 and refuse with a labelled message instead.
            self.respond(400, {"error": "Text must be UTF-8 encodable; lone surrogates are not allowed."})
        except ValueError as exc:
            self.respond(400, {"error": str(exc)})
        except TypeError as exc:
            # Several routes forward their payload straight to the Learning
            # Protocol, so an unknown field arrives as a TypeError naming the
            # internal method ("LearningHub.checkpoint() got an unexpected
            # keyword argument"). Keep the 400 but refuse with a labelled message
            # instead of leaking the engine's signature. The exception class is
            # kept as `detail` (the same shape _store_unavailable uses) so a
            # genuine internal TypeError stays diagnosable from the response.
            self.respond(400, {"error": "Unsupported field or value for this action.", "detail": type(exc).__name__})
        except KeyError:
            self.respond(404, {"error": "Course record or route not found"})
        except Exception:
            self.respond(503, {"error": "Learning record unavailable; no successful update is claimed"})

    do_GET = handle_request
    do_POST = handle_request
    do_PATCH = handle_request
    do_HEAD = handle_request  # same routing, no body (see handle_request)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8766"))), Handler).serve_forever()
