"""Course Tutor presentation metadata and bounded carry-forward context."""
from __future__ import annotations

from contextlib import closing
import sqlite3

import study_timer


def excerpt(value, limit=116):
    if not isinstance(value, str):
        return ""
    value = " ".join(value.split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + "…"


def _database():
    folder = study_timer._app_data() / "tutor"
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "conversation-previews.sqlite3", timeout=1.0)
    try:
        db.execute("""CREATE TABLE IF NOT EXISTS preview (
            course TEXT NOT NULL, session TEXT NOT NULL, opening TEXT NOT NULL,
            latest TEXT NOT NULL, PRIMARY KEY (course, session)
        )""")
    except sqlite3.Error:
        db.close()
        raise
    return db


def remember(course, session_id, message):
    preview = excerpt(message)
    if not preview:
        return
    with closing(_database()) as db, db:
        db.execute("""INSERT INTO preview VALUES (?, ?, ?, ?)
                      ON CONFLICT(course, session) DO UPDATE SET latest=excluded.latest""",
                   (course, session_id, preview, preview))


def previews(course):
    """Return a course-keyed index. A missing or unavailable index leaves history readable."""
    if not (study_timer._app_data() / "tutor" / "conversation-previews.sqlite3").is_file():
        return {}
    try:
        with closing(_database()) as db:
            rows = db.execute("SELECT session, opening, latest FROM preview WHERE course=?", (course,))
            return {session: {"opening": opening, "latest": latest} for session, opening, latest in rows}
    except (OSError, sqlite3.Error):
        return {}



def learner_evidence(brief):
    """Expose measured evidence only when the active guide section or slot is known."""
    evidence = (brief.get("metrics") or {}).get("evidence") or {}
    scope = evidence.get("scope") or {}
    if not (scope.get("course_id") and scope.get("topic_id")
            and (scope.get("section_id") or scope.get("slot_key"))):
        return None
    unavailable = set((brief.get("evidence_state") or {}).get("unavailable", []))
    result = {"scope": scope, "window_days": evidence.get("window_days")}
    if "progress" not in unavailable and "confirmed_protocol" in evidence:
        result["confirmed_protocol"] = evidence["confirmed_protocol"]
    if "metrics" not in unavailable:
        result.update({key: evidence[key] for key in ("graded_checks", "assisted_checks", "independent_checks",
                                                      "worksheet_execution", "listening_practice") if key in evidence})
    return result if len(result) > 2 else None


def model_coaching_brief(brief):
    """Keep planning capabilities without the app's course-wide diagnostic totals."""
    fields = ("course_id", "course_title", "section_id", "section_title", "evidence_state",
              "flashcards", "exam_date", "available_tools", "omitted_context")
    result = {key: brief[key] for key in fields if key in brief}
    voice = brief.get("voice_signals") or {}
    if (brief.get("evidence_state") or {}).get("history") == "included":
        notes = {key: voice[key] for key in ("unresolved_doubts", "misconceptions", "formulas_struggled") if voice.get(key)}
        if notes:
            result["provisional_voice_review_notes"] = notes
    return result


def earlier_study(course, record, selected):
    """Build attributed clues for teaching from this record only, with no mastery inference."""
    if selected.get("carry_context") is False or record.get("course_id", course) != course:
        return []
    progress = record.get("progress") or {}
    if progress.get("course_id", course) != course:
        return []
    topic = selected.get("topic_id")
    course_topics = {row["id"]: excerpt(row.get("title")) for row in (record.get("course") or {}).get("topics", [])
                     if isinstance(row, dict) and isinstance(row.get("id"), str)}
    past = [row for row in progress.get("sessions", []) if isinstance(row, dict)
            and not row.get("archived_at")
            and row.get("id") != selected.get("id") and row.get("topic_id") in course_topics
            and row.get("carry_context") is not False]
    past.sort(key=lambda row: (row.get("topic_id") == topic, str(row.get("started_at") or "")), reverse=True)
    previews_by_session = previews(course)
    result = []
    for row in past:
        session_id = row.get("id")
        lesson = row["topic_id"]
        entry = {"topic": course_topics[lesson], "topic_id": lesson}
        location = row.get("guide_location")
        if isinstance(location, dict) and isinstance(location.get("section"), str):
            entry["past_guide_section_id"] = location["section"]
        checkpoint = next((c for c in reversed(row.get("checkpoints") or []) if isinstance(c, dict)), {})
        if action := excerpt(checkpoint.get("exact_next_action")):
            entry["tutor_checkpoint_next_action"] = action
        if question := previews_by_session.get(session_id, {}).get("latest"):
            entry["learner_previous_message_excerpt"] = question
        if "tutor_checkpoint_next_action" in entry or "learner_previous_message_excerpt" in entry:
            result.append(entry)
        if len(result) == 3:
            break
    return result
