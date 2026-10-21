"""HTTP surface for local content generation (F7) over the F6 ``content.api`` only.

``dispatch_content(hub, method, parts, payload, query)`` takes the path segments after
``/api``, in ``study_routes.dispatch_study``'s shape, and serves::

    GET  /content/backends                 -> {"backends": [BackendStatus, ...]}
    GET  /content/jobs/<job_id>            -> the job view (outputs relative to data/content/)
                                              + transcript, transcript_source
    GET  /content/jobs/<job_id>/files/<role>
                                           -> a FileReply: the bytes of one output; subtitles
                                              as text/vtt (SRT converted at serve time)
    POST /content/jobs/<job_id>/review     {decision: accept|reject}
                                           -> the job view, review reviewed|rejected
    GET  /content/feedback                 -> {entries: [judgement, ...]}, newest first
    POST /content/feedback                 {course_id, kind, target_id, title, verdict, comment}
                                           -> the stored judgement, or {removed: true, target_id}
    GET  /courses/<id>/content             -> {course_id, jobs, scripts, variants}
                                           (each job row also carries "scope": the part of the
                                            course its script came from, "course" when it has none)
    GET  /courses/<id>/content/scope       -> {course_id, state: ready|unavailable, detail, fix,
                                               units: [{id, label, sections: [{id, label}]}]}
                                              the guide's own unit/section tree, or an "unavailable"
                                              answer (never an error) when the guide is not built
    GET  /courses/<id>/content/scripts/<sid> -> one saved script with its words ({script_id,
                                               course_id, kind, title, created_at, scope, payload}),
                                               so the studio can show what the tutor wrote before
                                               anything is rendered
    POST /courses/<id>/content/jobs        {script_id, backend}
                                           -> the job view + "started": true, or
                                              {"started": false, backend, state, detail, fix}
    POST /courses/<id>/content/jobs/<job_id>/delete
                                           {} -> the delete receipt; the job folder moves to
                                              <course>/.trash-<utc>/ and one "deleted" line is
                                              appended to data/content/jobs.jsonl
    POST /courses/<id>/content/create      {slot, kind, topic, prompt?, section_id?}   (R16 H2)
                                           -> one creation view (create_resources.view)
    GET  /courses/<id>/content/creations/<slot>
                                           -> {course_id, slot, items: [creation view]}
    POST /courses/<id>/content/creations/<cid>/visual {slot, text}
                                           -> the diagram creation's view
    POST /courses/<id>/content/creations/<cid>/video {slot}
                                           -> the finished explainer encoded from its own authored
                                              frames into an mp4 under its own folder, with the
                                              manifest that says what the file is
    GET  /courses/<id>/content/creations/<cid>/video
                                           -> a FileReply: the bytes of that mp4; 404 until one
                                              has been rendered

``handles(parts)`` tells ``server.dispatch`` whether a path belongs here. None of these
routes reads the Learning Protocol, so ``hub`` is accepted for the dispatcher shape and
never used. Course, script, backend, role and decision come from the route and a pinned
body; a path, workspace or second course can never be supplied. File roles come from
``content.api.OUTPUT_ROLES``; the file must be a regular file inside its own job folder
whose bytes still match the digest recorded at render time. Bad input, including an
unknown job, script id or role, raises ValueError (400; ``content.base.ContentError`` is
one); an unknown route, or a role the job did not render, raises KeyError (404).
A backend that is not ready is an answer, not an error.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs

from course_catalog import COURSES

JOB_FIELDS = ("script_id", "backend")
MEDIA_TYPES = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".mp4": "video/mp4",
               ".png": "image/png", ".json": "application/json; charset=utf-8",
               ".md": "text/markdown; charset=utf-8", ".txt": "text/plain; charset=utf-8",
               ".vtt": "text/vtt; charset=utf-8", ".srt": "text/vtt; charset=utf-8"}
MAX_SUBTITLE_BYTES = 4 * 1024 * 1024
_SRT_TIME = re.compile(r"^\s*(\d{1,3}:\d{2}:\d{2})[,.](\d{3})\s*-->\s*(\d{1,3}:\d{2}:\d{2})[,.](\d{3})(.*)$")


class FileReply:
    """One output file for ``server.Handler`` to stream. Owns an open handle (or bytes); close it."""

    def __init__(self, content_type, name, *, handle=None, data=None, size=None):
        self.content_type, self.name = content_type, name
        self.handle, self.data = handle, data
        self.size = len(data) if data is not None else size

    def chunks(self, block=1024 * 1024, start=0, end=None):
        """Bytes of the output from ``start`` to ``end`` inclusive (whole file when end is None).

        A browser's media element loads audio/video as one or more ranged requests, so the
        caller needs a slice of the file without buffering the rest of it.
        """
        if self.data is not None:
            yield self.data[start:(None if end is None else end + 1)]
            return
        if start:
            self.handle.seek(start)  # the handle is opened at 0 by _open_verified
        remaining = None if end is None else end - start + 1
        while remaining is None or remaining > 0:
            piece = self.handle.read(block if remaining is None else min(block, remaining))
            if not piece:
                break
            yield piece
            if remaining is not None:
                remaining -= len(piece)

    def body(self) -> bytes:
        return b"".join(self.chunks())

    def close(self):
        if self.handle is not None:
            self.handle.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def srt_to_vtt(text: str) -> str:
    """WebVTT from SRT (or VTT passed through): ``,`` -> ``.`` in cue timings; cue text escaped."""
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[0].startswith("WEBVTT"):
        return "\n".join(lines).rstrip("\n") + "\n"
    out = ["WEBVTT", ""]
    for line in lines:
        timing = _SRT_TIME.match(line)
        if timing:
            out.append(f"{timing[1]}.{timing[2]} --> {timing[3]}.{timing[4]}")
        else:  # text and cue numbers; VTT parses "<" and "&" as markup and "-->" as a timing
            out.append(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return "\n".join(out).rstrip("\n") + "\n"


def _api():
    # Imported on use so a broken content package can only fail its own routes.
    from content import api
    return api


def _course(value) -> str:
    if value not in COURSES:
        raise ValueError("Unknown course")
    return value


def _no_query(query) -> None:
    if isinstance(query, dict):
        params = query
    else:
        params = parse_qs(query or "", keep_blank_values=True)
    if params:
        raise ValueError("This content route takes no query fields")


def _body(payload, allowed=(), required=()) -> dict:
    payload = {} if payload is None else payload
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    if set(payload) - set(allowed):
        raise ValueError("Unsupported content field")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"Missing field: {missing[0]}")
    for key in required:
        if not isinstance(payload[key], str):
            raise ValueError(f"{key} must be text")
    return payload


def serve_file(job_id, role) -> FileReply:
    """One output of a finished job; every subtitle track leaves as WebVTT."""
    opened = _api().open_output(job_id, role)
    handle, name = opened["handle"], opened["name"]
    suffix = name[name.rfind("."):].lower()
    try:
        if role in ("subtitles", "captions_srt"):
            if opened["size"] > MAX_SUBTITLE_BYTES:
                raise ValueError("These subtitles are too large to serve")
            text = handle.read().decode("utf-8")
            handle.close()
            return FileReply(MEDIA_TYPES[".vtt"], name[: -len(suffix)] + ".vtt",
                             data=srt_to_vtt(text).encode("utf-8"))
        return FileReply(MEDIA_TYPES[suffix], name, handle=handle, size=opened["size"])
    except BaseException:
        handle.close()
        raise


def handles(parts) -> bool:
    """True when ``/api/<parts>`` is a content route (``content/...`` or ``courses/<id>/content...``)."""
    parts = list(parts or [])
    if parts and parts[0] == "content":
        return True
    return len(parts) >= 3 and parts[0] == "courses" and parts[2] == "content"


def dispatch_content(hub, method, parts, payload, query):
    """Handle one content request. ``parts`` excludes the leading ``api``."""
    parts = list(parts or [])
    if parts == ["content", "backends"] and method == "GET":
        _no_query(query)
        _body(payload)
        return {"backends": list(_api().list_backends())}
    # The voice-settings GUI reads the effective settings, writes back the two
    # sections it owns, and auditions a line before committing to a full job.
    if parts == ["content", "settings"]:
        _no_query(query)
        if method == "GET":
            _body(payload)
            return _api().settings()
        if method == "POST":
            return _api().save_settings(_body(payload, ("narration", "podcast", "create", "captions")))
    if parts == ["content", "preview"] and method == "POST":
        _no_query(query)
        sample = _api().preview(_body(payload, ("engine", "voice", "language", "text")))
        return FileReply(sample["content_type"], sample["name"], data=sample["data"])
    # The GUI's audition path: queue it, poll the record, play the URL. A cold model
    # load outlives a proxied request, so the render never happens inside this request.
    if parts == ["content", "previews"] and method == "POST":
        _no_query(query)
        return _api().start_preview(_body(payload, ("engine", "voice", "language", "text")))
    if len(parts) == 3 and parts[:2] == ["content", "previews"] and method == "GET":
        _no_query(query)
        _body(payload)
        return _api().preview_status(parts[2])
    if len(parts) == 4 and parts[:2] == ["content", "previews"] and parts[3] == "audio" and method == "GET":
        _no_query(query)
        _body(payload)
        sample = _api().preview_audio(parts[2])
        return FileReply(sample["content_type"], sample["name"], data=sample["data"])
    # What the learner thought of each artifact, and why: one app-level list the improvement
    # agents read whole. POST records or replaces one judgement; a cleared one (no verdict, no
    # comment) removes the row. content.feedback owns every field rule.
    if parts == ["content", "feedback"]:
        _no_query(query)
        if method == "GET":
            _body(payload)
            return _feedback().list_all()
        if method == "POST":
            return _feedback().record(_body(payload, ("course_id", "kind", "target_id", "title",
                                                      "verdict", "comment")))
    if len(parts) >= 3 and parts[:2] == ["content", "jobs"]:
        _no_query(query)
        if len(parts) == 3 and method == "GET":
            _body(payload)
            return _api().job_view(parts[2])  # an unknown job is a labelled ContentError (400)
        if len(parts) == 5 and parts[3] == "files" and method == "GET":
            _body(payload)
            return serve_file(parts[2], parts[4])
        if len(parts) == 4 and parts[3] == "review" and method == "POST":
            body = _body(payload, ("decision",), ("decision",))
            return _api().review_job(parts[2], body["decision"])
    if len(parts) >= 3 and parts[0] == "courses" and parts[2] == "content":
        course = _course(parts[1])
        _no_query(query)
        if len(parts) == 3 and method == "GET":
            _body(payload)
            return _api().list_content(course)
        # Which part of the course content can come from: the guide's own unit/section tree, so
        # the Create picker and the Library group by the same vocabulary the practice scopes use.
        # A course whose guide is not built answers "unavailable" with the guide's own plain
        # detail and no units: a state, never an error.
        if len(parts) == 4 and parts[3] == "scope" and method == "GET":
            _body(payload)
            return _api().content_scope(course)
        # The words the tutor saved, for the studio's own review step. Read-only, bounded by
        # content.scripts.MAX_PAYLOAD_BYTES, and the id must be this course's own script.
        if len(parts) == 5 and parts[3] == "scripts" and method == "GET":
            _body(payload)
            return _api().read_script(course, parts[4])
        if len(parts) == 4 and parts[3] == "jobs" and method == "POST":
            body = _body(payload, JOB_FIELDS, JOB_FIELDS)
            started = _api().request(course, body["script_id"], body["backend"])
            if started.get("started"):
                return {**_api().job_view(started["job_id"]), "started": True}
            return started
        # The owner's recoverable delete of one finished job: exact-key empty body only.
        if len(parts) == 6 and parts[3] == "jobs" and parts[5] == "delete" and method == "POST":
            _body(payload)
            return _api().delete_job(course, parts[4])
        # What the audio actually says: a caption check writes words + timings into the job, so the
        # Library can offer word-level subtitles and say how much of the script was heard. Exact-key
        # empty body only, like delete.
        if len(parts) == 6 and parts[3] == "jobs" and parts[5] == "captions" and method == "POST":
            _body(payload)
            return _captions().check(course, parts[4])
        # R16 H2: the tutor chat's Create button (create_resources validates every field).
        if len(parts) == 4 and parts[3] == "create" and method == "POST":
            return _creations().create(course, payload)
        if len(parts) == 5 and parts[3] == "creations" and method == "GET":
            _body(payload)
            return _creations().list_for_slot(course, parts[4])
        if len(parts) == 6 and parts[3] == "creations" and parts[5] == "visual" and method == "POST":
            return _creations().submit_visual(course, parts[4], payload)
        # The explainer's own frames, encoded into a file the learner can keep. Rendering is an
        # explicit POST because it runs sips and ffmpeg; the GET only serves what that produced.
        if len(parts) == 6 and parts[3] == "creations" and parts[5] == "video":
            _no_query(query)
            if method == "POST":
                body = _body(payload, ("slot",), ("slot",))
                return _creations().render_explainer_video(course, body["slot"], parts[4])
            if method == "GET":
                _body(payload)
                opened = _creations().open_video(course, parts[4])
                return FileReply(MEDIA_TYPES[".mp4"], opened["name"], handle=opened["handle"],
                                 size=opened["size"])
    raise KeyError("Unknown content route")


def _captions():
    # Imported on use, like _api(): a broken module can only fail its own routes.
    from content import captions
    return captions


def _feedback():
    # Imported on use, like _api(): a broken module can only fail its own routes.
    from content import feedback
    return feedback


def _creations():
    # Imported on use, like _api(): a broken module can only fail its own routes.
    import create_resources
    return create_resources
