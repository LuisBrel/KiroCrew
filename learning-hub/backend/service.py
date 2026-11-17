"""Owner-configured bridge to the canonical Learning Protocol, never a second tracker."""
from __future__ import annotations
import importlib.util
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import course_study, topic_study
import study_timer

APP_ROOT = Path(__file__).resolve().parents[1]
try:
    from .course_catalog import COURSES
except ImportError:  # fixed app-local direct MCP launch
    from course_catalog import COURSES

class ConfigurationError(RuntimeError):
    pass


# One adapter load at a time: concurrent requests (the GUI sends several at once)
# otherwise pop each other's half-imported state_store/tutor_handoff -> KeyError.
_ADAPTER_LOAD_LOCK = threading.Lock()


def load_hub(config_path=None):
    path = Path(config_path or APP_ROOT / "data/config.json")
    if not path.is_file():
        raise ConfigurationError("Learning Protocol is not connected. Configure the local course workspace first.")
    config = json.loads(path.read_text())
    root = Path(config["protocol_root"]).resolve(strict=True)
    script = root / "scripts/learning_hub.py"
    if not script.is_file() or not (root / "scripts/state_store.py").is_file():
        raise ConfigurationError("The configured Learning Protocol does not contain the course adapter.")
    # This path is owner configuration, never accepted from tutor/API arguments.
    scripts = str(root / "scripts")
    # Refresh the adapter's own sibling modules before executing it: the imports
    # below resolve by plain name, so a cached ``state_store``/``tutor_handoff`` from
    # an earlier load keeps serving the old file and an engine *dependency* change
    # never goes live on the documented app update path (observed: the adapter's
    # change to state_store's transaction journal needed a full gateway restart,
    # while the adapter file itself was re-executed on every call).
    with _ADAPTER_LOAD_LOCK:
        # First on sys.path every time: the siblings resolve by plain name, so an earlier
        # root's scripts/ still ahead of this one would serve ITS state_store (R14-Y).
        while scripts in sys.path:
            sys.path.remove(scripts)
        sys.path.insert(0, scripts)
        for _sibling in ("state_store", "tutor_handoff", "portable_fs"):
            sys.modules.pop(_sibling, None)
        spec = importlib.util.spec_from_file_location("learning_hub_protocol_adapter", script)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return module.LearningHub(Path(config["state_root"])), config


def course_id(value):
    if value not in COURSES:
        raise ValueError("Unknown course")
    return value


def call(hub, course, operation, payload=None):
    """Explicit operation allowlist; no reflection into owner methods."""
    course_id(course)
    p = dict(payload or {})
    if "course_id" in p or "course" in p or "root" in p or "path" in p:
        raise ValueError("Course and workspace are bound by the route")
    operations = {
        "resume": getattr(hub, "resume", None),
        "start_session": getattr(hub, "start_session", None),
        "checkpoint": getattr(hub, "checkpoint", None),
        "record_attempt": getattr(hub, "record_attempt", None),
        "confirm_attempt": getattr(hub, "confirm_attempt", None),
        "search_sources": getattr(hub, "search_sources", None),
        "close_session": getattr(hub, "close_session", None),
        "resolve_review": getattr(hub, "resolve_review", None),
    }
    func = operations.get(operation)
    if func is None:
        raise ValueError("Unknown operation")
    return func(course, **p)


def course_catalog(hub):
    catalog = hub.catalog()
    rows = catalog.get("courses", []) if isinstance(catalog, dict) else catalog
    return [row for row in rows if isinstance(row, dict)]


def course_info(hub, course):
    info = next((x for x in course_catalog(hub) if x.get("id", x.get("course_id")) == course),
                {"id": course, "title": course})
    return info


def _course_topic_ids(hub, course):
    return {t.get("id") for t in course_info(hub, course).get("topics", []) if isinstance(t, dict) and t.get("id")}


def _ledger_course_metrics(course, now=None):
    entries = study_timer.read_entries()
    return study_timer.course_metrics(entries, course, now=now)


# One migration at a time. The app is one ThreadingHTTPServer process (server.py) and
# the only caller is its study dispatcher, so a process lock is enough. The GUI's first
# page load sends several study reads at once; unserialised, each one saw no record,
# migrated, and on Windows their os.replace onto migration.json collided (WinError 5,
# surfaced as a 503 on /api/study/timer).
_MIGRATION_LOCK = threading.Lock()


def ensure_legacy_migration(hub):
    """Classify pre-timer open sessions once, from the protocol's own records.

    Runs lazily (first study read), writes ``data/study/migration.json`` once,
    and is idempotent afterwards -- the recorded classification is returned from
    the file without re-reading the courses. Concurrent first callers wait for
    the one migration in flight and then return its record.
    """
    with _MIGRATION_LOCK:
        record = study_timer.read_migration()
        if record is not None and record.get("policy") == study_timer.MIGRATION_POLICY:
            return record
        sessions_by_course = {}
        for cid in COURSES:
            try:
                data = hub.resume(cid)
            except Exception:
                continue
            progress = data.get("progress", {}) if isinstance(data, dict) else {}
            sessions = progress.get("sessions", []) if isinstance(progress, dict) else []
            if sessions:
                sessions_by_course[cid] = sessions
        return study_timer.migrate_legacy(sessions_by_course, force=True)


def _block_rows(block, key="items"):
    """A list-valued field of an owner-editable block, or an empty list.

    ``block.get(key) or []`` kept a truthy non-list (an int, after an edit) and
    iterating it raised TypeError, which the route reported as a misleading
    client-side 400 for a perfectly valid request.
    """
    value = block.get(key) if isinstance(block, dict) else None
    return value if isinstance(value, list) else []


MAX_GUIDE_BYTES = 64 * 1024 * 1024
_PUBLISHED = {}  # course -> ((path, mtime_ns, size), units)


def _outline_units(view):
    """Units and sections of an F1 learner view, ids and titles only."""
    units = []
    for unit in _block_rows(view, "units"):
        if not isinstance(unit, dict) or not isinstance(unit.get("id"), str):
            continue
        sections = [{"id": s["id"], "title": str(s.get("title") or ""), "priority": str(s.get("priority") or "")}
                    for s in _block_rows(unit, "sections") if isinstance(s, dict) and isinstance(s.get("id"), str)]
        row = {"id": unit["id"], "title": str(unit.get("title") or ""), "sections": sections}
        if unit.get("number") is not None:
            row["number"] = unit["number"]
        units.append(row)
    return units


def _outline(course, units, source):
    return {"course_id": course, "state": "ready", "source": source, "units": units,
            "sections": sum(len(u["sections"]) for u in units)}


def _no_outline(course, detail):
    return {"course_id": course, "state": "not-available", "source": None, "units": [], "sections": 0,
            "detail": detail}


def published_outline(course):
    """The published guide's outline (F5 ``<app data>/guides/<id>/learner_view.json``, written by C3).

    Reads one file, cached by its stamp, so the course view and the course list stay cheap."""
    course_id(course)
    path = study_timer._app_data() / "guides" / course / "learner_view.json"
    try:
        stat = path.stat()
    except OSError:
        return _no_outline(course, "This course's study guide is not published yet.")
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    cached = _PUBLISHED.get(course)
    if cached is None or cached[0] != key:
        try:
            if stat.st_size > MAX_GUIDE_BYTES:
                raise ValueError("oversized")
            view = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            return _no_outline(course, "The published study guide could not be read; publish it again.")
        import render_bridge
        view = render_bridge.augment_course_view(course, view)
        cached = _PUBLISHED[course] = (key, _outline_units(view))
    if not any(u["sections"] for u in cached[1]):
        return _no_outline(course, "The published study guide has no sections.")
    return _outline(course, cached[1], "published")


def course_outline(course):
    """``GET /courses/<id>/outline``: the published guide, else the course contract.

    The contract fallback goes through render_bridge.guide_view, the same view the
    study route renders sections from, so the outline never lists a section the
    study route cannot open."""
    published = published_outline(course)
    if published["state"] == "ready":
        return published
    try:
        import render_bridge
        view, source = render_bridge.guide_view(course)
    except Exception as exc:  # noqa: BLE001 - a broken guide engine is a labelled state, not a 404/503
        return _no_outline(course, f"The course guide could not be read ({type(exc).__name__}).")
    view = render_bridge.augment_course_view(course, view)
    units = _outline_units(view) if source == "contract" and isinstance(view, dict) else []
    if not any(u["sections"] for u in units):
        return published
    return _outline(course, units, "contract")


def course_view(hub, course, *, now=None):
    course_id(course)
    data = hub.resume(course)
    catalog = hub.catalog()
    rows = catalog.get("courses", []) if isinstance(catalog, dict) else catalog
    info = next((x for x in rows if x.get("id", x.get("course_id")) == course), {"id": course, "title": course})
    progress = data.get("progress", {})
    if not isinstance(progress, dict):
        progress = {}
    # Every structure below comes from the protocol store, which an owner can edit.
    # Guarding the shape keeps a malformed record a labelled refusal (or a skipped
    # row) instead of a misleading 404/503 from a stray AttributeError/KeyError.
    sessions = progress.get("sessions")
    sessions = sessions if isinstance(sessions, list) else []
    checkpoints = [c for session in sessions if isinstance(session, dict)
                   for c in (session.get("checkpoints") if isinstance(session.get("checkpoints"), list) else [])
                   if isinstance(c, dict)]
    checkpoint = max(checkpoints,key=lambda c:c.get("created_at","")) if checkpoints else {}
    next_action = progress.get("exact_next_action")
    active = progress.get("active_topic_id")
    # ``active`` keys topic_states and is compared with catalog topic ids, so a
    # non-string (an owner-edited record) must not reach dict.get: a list is
    # unhashable, and the TypeError surfaced as a misleading client-side
    # "Unsupported field or value for this action." 400 for a valid request.
    active = active if isinstance(active, str) else None
    info_topics = info.get("topics") if isinstance(info.get("topics"), list) else []
    topic = next((t for t in info_topics if isinstance(t, dict) and t.get("id") == active), {})
    curriculum = data.get("curriculum") if isinstance(data.get("curriculum"), dict) else {}
    registered_sources = curriculum.get("sources") if isinstance(curriculum.get("sources"), dict) else {}
    sources = [{"id":sid,"name":Path(str(source.get("path") or "")).name,"status":"registered","scope":source.get("scope"),"sha256":source.get("sha256")}
               for sid,source in registered_sources.items() if isinstance(source, dict)]
    registered={s["id"] for s in sources}
    for role in (info.get("source_roles") or []):
        if not isinstance(role, dict) or not role.get("id"):
            continue
        if role["id"] not in registered:
            sources.append({"id":role["id"],"name":role["title"],"status":"missing" if role.get("required") else "not registered","scope":role.get("role")})
    reviews_block = data.get("reviews") if isinstance(data.get("reviews"), dict) else {}
    reviews = [r for r in _block_rows(reviews_block) if isinstance(r, dict)]
    struggles_block = data.get("misconceptions") if isinstance(data.get("misconceptions"), dict) else {}
    struggles = [s for s in _block_rows(struggles_block) if isinstance(s, dict)]
    projects_block = data.get("projects") if isinstance(data.get("projects"), dict) else {}
    artifacts = [{**a["spec"], "id":a["id"], "content_review":a.get("content_review","unreviewed")}
                 for a in _block_rows(projects_block)
                 if isinstance(a, dict) and isinstance(a.get("spec"), dict)]

    # Counted study time and the live timer both come from the app's own
    # append-only study ledger; protocol records never imply them.
    metrics = _ledger_course_metrics(course, now=now)
    timer_state = study_timer.read_timer()
    active_timer = None
    if isinstance(timer_state, dict):
        view = study_timer.timer_view(timer_state, now=now)
        if view.get("course_id") == course:
            active_timer = view
    legacy_rows = study_timer.legacy_classification().get(course, [])
    study = course_study(progress, info, reviews, ledger=metrics, timer=active_timer,
                         legacy=legacy_rows, now=now)
    topic_states = progress.get("topics") if isinstance(progress.get("topics"), dict) else {}
    # The duration side of every topic: the catalogue's own estimate when it
    # authors one, else the person's own per-topic plan, else nothing. The source
    # travels with the number so the UI can label it honestly and never present a
    # plan as the course's estimate.
    plan_minutes = study_timer.read_prefs().get("plan_minutes_per_topic")
    topics = {}
    for t in info_topics:
        if not isinstance(t, dict) or not t.get("id"):
            continue
        tid = t["id"]
        state = topic_states.get(tid)
        state = state if isinstance(state, dict) else {}
        # NOTE: this must NOT be called `study` -- `study` above is the
        # COURSE-level roll-up that the course view returns and that the courses
        # list route reads (this_week_minutes, ...). Shadowing it here made the
        # list route raise KeyError -> 404 for the whole catalogue.
        topic_study_row = topic_study(tid, state, reviews, ledger=(metrics.get("topics") or {}).get(tid))
        authored = t.get("estimated_minutes")
        if isinstance(authored, (int, float)) and authored > 0:
            estimate, estimate_source = float(authored), "catalog"
        elif isinstance(plan_minutes, (int, float)) and plan_minutes > 0:
            estimate, estimate_source = float(plan_minutes), "plan"
        else:
            estimate, estimate_source = None, None
        topics[tid] = {**t, **state, "study": topic_study_row,
                       "estimate_minutes": estimate, "estimate_source": estimate_source,
                       "invested_minutes": topic_study_row.get("all_time_minutes")}
    reported = []
    for tid, value in topic_states.items():
        history = value.get("reported_history") if isinstance(value, dict) else None
        if isinstance(history, dict) and history.get("note"):
            reported.append(f"{tid}: {history['note']}")
    return {"course": {**info, "id": course}, "sessions": sessions,
            "sources": sources, "progress": {**progress, "next_action": next_action,
              "current_topic":topic.get("title",active),
              "confidence":(topic_states.get(active) or {}).get("confidence") if isinstance(topic_states.get(active), dict) else None,
              "review_topics":[f"{x.get('topic_id','')}: {x.get('reason','Review')} — {x.get('due_at','unscheduled')}" for x in reviews],
              "struggles":[f"{x.get('topic_id','')}: {x.get('description','')}" for x in struggles],
              "reported_mastery":reported},
            "topics": topics,
            "study": study,
            "outline": published_outline(course),
            "checkpoint": {**checkpoint,"exact_next_action":next_action}, "artifacts": artifacts,
            "state": data, "tutor_status": "Requires fresh isolation verification before each turn"}


def media_job(config, course, operation, identifier):
    """Fixed local worker entry points; callers never supply paths, voices or providers."""
    import re
    course_id(course)
    if not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", identifier):
        raise ValueError("Invalid media job or artifact identifier")
    if operation not in {"create", "status"}: raise ValueError("Unknown media operation")
    root = Path(config["protocol_root"]).resolve(strict=True)
    script = root / "scripts/learning_media_jobs.py"
    if not script.is_file(): raise ConfigurationError("The local narrated-video worker is not installed yet.")
    with _ADAPTER_LOAD_LOCK:
        if str(root / "scripts") not in sys.path: sys.path.insert(0, str(root / "scripts"))
        spec = importlib.util.spec_from_file_location("learning_hub_media_jobs", script)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    function = module.create_job if operation == "create" else module.job_status
    return function(config, course, identifier)
