"""What the learner thought of each generated artifact, and why: one app-level list.

Every artifact the app makes -- a picture, a diagram, a narration, a podcast, a
narrated-slides explainer, a deck, an explain-it-differently variant -- can be judged
"liked" or "didn't like" with a sentence saying why. The judgements live together in
``data/content/feedback.json`` rather than beside each course's jobs, because the
reader is a later improvement agent: it wants the whole picture in one read, with the
learner's own words, instead of hunting through per-course folders.

A row is keyed by ``(course_id, target_id)`` -- the artifact's own id, whether that is a
content job (``cg-``) or a tutor creation (``cc-``). A second judgement of the same
artifact updates that row rather than appending another, so the file holds one current
verdict per artifact and ``created_at`` still says when the person first formed it.
Clearing a judgement is a real edit, not an empty row: a patch with no verdict and no
comment deletes the row, because an empty husk would read back as a preference nobody
holds.

Nothing here renders, loads a backend or touches the network: it validates one patch and
writes one file, so reading every verdict later costs no more than reading the file.
"""
from __future__ import annotations

import threading

from . import config, jobs
from .base import ID_PATTERN, ContentError, check_course, check_id, now_iso

#: The artifact kinds the Create cards, the render jobs and the variant links produce.
KINDS = ("image", "diagram", "narration", "podcast", "video", "explainer", "flashcards", "quiz", "variant")
#: "" is a held judgement with a comment but no thumbs; the comment is what keeps it.
VERDICTS = ("like", "dislike", "")
FIELDS = ("course_id", "kind", "target_id", "title", "verdict", "comment")
#: Everything but the words is required; title and comment may be left out (they read as empty).
REQUIRED = ("course_id", "kind", "target_id", "verdict")
MAX_TITLE = 300
MAX_COMMENT = 1000
MAX_ENTRIES = 5000
MAX_FILE_BYTES = 16 * 1024 * 1024
_LOCK = threading.Lock()


def path():
    return config.content_root() / "feedback.json"


def _read():
    target = path()
    if not target.is_file():
        return {"schema_version": 1, "entries": []}
    data = jobs.read_json(target, limit=MAX_FILE_BYTES)
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list) \
            or any(not isinstance(row, dict) for row in data["entries"]):
        raise ContentError("data/content/feedback.json is not a feedback file")
    return data


def _text(value, what, high, *, required):
    """Trimmed text within bounds; a field left out of the patch reads as empty.

    Only the ends are trimmed: a comment is the person's own words and keeps its own
    line breaks, unlike the single-line text the Create cards take.
    """
    if value is None and not required:
        return ""
    if not isinstance(value, str):
        raise ContentError(f"{what} must be text")
    text = value.strip()
    if required and not text:
        raise ContentError(f"{what} is required")
    if len(text) > high:
        raise ContentError(f"{what} must be at most {high} characters")
    return text


def record(patch):
    """Store one judgement for ``(course_id, target_id)`` and return the row now kept.

    The patch is exactly the six fields the panel holds; any other key is refused, so a
    typo cannot survive as a key nothing reads. A second judgement keeps ``created_at``
    and moves ``updated_at``. A patch with no verdict and no comment clears the judgement:
    the row is deleted and the answer is ``{"removed": true, "target_id": ...}`` -- with
    ``removed`` false when no row was there to clear, and nothing written then.
    """
    if not isinstance(patch, dict):
        raise ContentError("Feedback must be an object")
    unknown = [key for key in patch if key not in FIELDS]
    if unknown:
        raise ContentError(f"Unsupported feedback field: {unknown[0]}")
    missing = [key for key in REQUIRED if key not in patch]
    if missing:
        raise ContentError(f"Missing field: {missing[0]}")
    course_id = check_course(patch["course_id"])
    kind = patch["kind"]
    if kind not in KINDS:
        raise ContentError("kind must be one of " + ", ".join(KINDS))
    target_id = check_id(patch["target_id"], ID_PATTERN, "target id")
    title = _text(patch.get("title"), "title", MAX_TITLE, required=False)
    verdict = patch["verdict"]
    if verdict not in VERDICTS:
        raise ContentError('verdict must be "like", "dislike" or ""')
    comment = _text(patch.get("comment"), "comment", MAX_COMMENT, required=False)
    with _LOCK:
        data = _read()
        entries = data["entries"]
        found = next((index for index, row in enumerate(entries)
                      if (row.get("course_id"), row.get("target_id")) == (course_id, target_id)), None)
        stamp = now_iso()
        if not verdict and not comment:
            if found is None:
                return {"removed": False, "target_id": target_id}  # nothing was held; nothing to clear
            entries.pop(found)
            jobs.write_json(path(), data)
            return {"removed": True, "target_id": target_id}
        if found is None:
            if len(entries) >= MAX_ENTRIES:
                raise ContentError("The feedback file is full")
            row = {"course_id": course_id, "kind": kind, "target_id": target_id, "title": title,
                   "verdict": verdict, "comment": comment, "created_at": stamp, "updated_at": stamp}
            entries.append(row)
        else:
            # A second judgement replaces the row in place: created_at stays, updated_at moves.
            row = entries[found]
            row.update(kind=kind, title=title, verdict=verdict, comment=comment, updated_at=stamp)
        jobs.write_json(path(), data)
    return row


def list_all():
    """Every stored judgement, newest first.

    ``created_at`` breaks a same-second tie, so two judgements written in the same second
    still read newest-first rather than in whatever order the file happens to hold.
    """
    rows = sorted(_read()["entries"],
                  key=lambda row: (str(row.get("updated_at") or ""), str(row.get("created_at") or "")),
                  reverse=True)
    return {"entries": rows}
