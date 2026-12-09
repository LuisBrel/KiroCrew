"""Owner-configured bridge to the canonical Learning Protocol, never a second tracker."""
from __future__ import annotations
import html
import importlib.util
import json
import re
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
    state_root = Path(config["state_root"])
    hub = module.LearningHub(state_root)
    learner_id = config.get("learner_id")
    if (isinstance(learner_id, str) and learner_id.strip()
            and isinstance(getattr(hub, "courses", None), dict)
            and any((state_root / c / ".learning-state/CURRENT.json").is_file() for c in COURSES)):
        for c in COURSES:
            if c in hub.courses and not (state_root / c / ".learning-state/CURRENT.json").is_file():
                try:
                    hub.initialize(c, learner_id)
                    if hasattr(hub, "seed_starter_artifacts"):
                        hub.seed_starter_artifacts(c)
                except Exception:
                    pass
    return hub, config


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
        level = unit.get("level")
        if level in ("A1", "A2", "B1", "B2", "C1", "C2"):
            row["level"] = level
        units.append(row)
    return units


def _merge_outline_done(course, units):
    try:
        import study_done
        done_ids = study_done.read_course(course)
    except Exception:
        done_ids = set()
    if not done_ids:
        return units
    return [
        {
            **u,
            "sections": [
                ({**s, "done": True} if (s.get("done") or s.get("id") in done_ids) else s)
                for s in _block_rows(u, "sections") if isinstance(s, dict)
            ],
        }
        for u in units if isinstance(u, dict)
    ]


def _outline(course, units, source, *, include_progress=True):
    merged_units = _merge_outline_done(course, units) if include_progress else units
    return {"course_id": course, "state": "ready", "source": source, "units": merged_units,
            "sections": sum(len(u["sections"]) for u in merged_units)}


def _no_outline(course, detail):
    return {"course_id": course, "state": "not-available", "source": None, "units": [], "sections": 0,
            "detail": detail}


def published_outline(course, *, include_progress=True):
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
        import practice
        import render_bridge
        view = practice.normalize_published_view(view, course)
        if not practice.is_usable_published_view(course, view):
            return _no_outline(course, "The published study guide is unusable; falling back to the course contract.")
        view = render_bridge.augment_course_view(course, view)
        cached = _PUBLISHED[course] = (key, _outline_units(view))
    if not any(u["sections"] for u in cached[1]):
        return _no_outline(course, "The published study guide has no sections.")
    return _outline(course, cached[1], "published", include_progress=include_progress)


def _attach_syntea_outline_summary(course: str, payload: dict) -> dict:
    try:
        import practice
        ep = practice.get_exam_prep_overview(course)
        if ep.get("has_syntea_data"):
            return {
                **payload,
                "syntea_exam_overview": {
                    "counts": ep.get("counts"),
                    "saturation": ep.get("saturation"),
                    "pz_rules_inferred": ep.get("pz_rules_inferred"),
                    "evaluation_and_portfolio": (ep.get("meta") or {}).get("evaluation_and_portfolio"),
                    "units": [
                        {
                            "unit_id": u.get("unit_id"),
                            "question_count": u.get("question_count"),
                            "exam_weight_pct": u.get("exam_weight_pct"),
                            "avg_difficulty": u.get("avg_difficulty"),
                        }
                        for u in (ep.get("units") or [])
                    ],
                    "sections": [
                        {
                            "guide_section_number": s.get("guide_section_number"),
                            "guide_section_title": s.get("guide_section_title"),
                            "coursebook_section": s.get("coursebook_section"),
                            "page_refs": s.get("page_refs"),
                            "question_count": s.get("question_count"),
                            "mock_exam_count": s.get("mock_exam_count"),
                            "cycle_quiz_count": s.get("cycle_quiz_count"),
                            "exam_weight_pct": s.get("exam_weight_pct"),
                        }
                        for s in (ep.get("sections") or [])
                    ],
                },
            }
    except Exception:
        pass
    return payload


def course_outline(course, *, include_progress=True):
    """``GET /courses/<id>/outline``: the published guide, else the course contract.

    The contract fallback goes through render_bridge.guide_view, the same view the
    study route renders sections from, so the outline never lists a section the
    study route cannot open."""
    published = published_outline(course, include_progress=include_progress)
    if published["state"] == "ready":
        return _attach_syntea_outline_summary(course, published) if include_progress else published
    try:
        import render_bridge
        view, source = render_bridge.guide_view(course)
    except Exception as exc:  # noqa: BLE001 - a broken guide engine is a labelled state, not a 404/503
        return _no_outline(course, f"The course guide could not be read ({type(exc).__name__}).")
    view = render_bridge.augment_course_view(course, view)
    units = _outline_units(view) if isinstance(view, dict) else []
    if not any(u["sections"] for u in units):
        return published
    outline = _outline(course, units, source or "foundations", include_progress=include_progress)
    return _attach_syntea_outline_summary(course, outline) if include_progress else outline


def tutor_guide_location(course, topic_id, *, outline=None):
    """Resolve a protocol topic to exactly one registered guide unit or section."""
    if not isinstance(topic_id, str) or not topic_id:
        return None
    outline = course_outline(course, include_progress=False) if outline is None else outline
    if outline.get("course_id", course) != course:
        return None
    from collections import Counter
    registered = Counter((unit["id"], None) for unit in outline.get("units", []))
    registered.update((unit["id"], section["id"]) for unit in outline.get("units", []) for section in unit.get("sections", []))
    locations = {location for location in registered if (location[1] or location[0]) == topic_id}
    import practice
    guide = practice.guide(course)
    if guide.get("state") == "ready":
        authored = {(unit["id"], None) for unit in guide["units"] if unit.get("topic_id") == topic_id}
        authored.update((unit["id"], section["id"]) for unit in guide["units"] for section in unit.get("sections", [])
                        if section.get("topic_id") == topic_id)
        locations.update(authored & registered.keys())
    if len(locations) != 1:
        return None
    unit, section = next(iter(locations))
    return {"unit": unit, "section": section} if registered[(unit, section)] == 1 else None


_SECTION_DROP_KEYS = frozenset({
    "generated_scaffold_replacements", "source_refs", "voice_activity", "teaching_mode",
})


def _strip_meta(obj):
    if isinstance(obj, dict):
        return {k: _strip_meta(v) for k, v in obj.items() if k not in _SECTION_DROP_KEYS and not k.endswith("sha256")}
    if isinstance(obj, list):
        return [_strip_meta(x) for x in obj]
    return obj


def _normalize_sec_key(value: str) -> str:
    raw = str(value or "").strip()
    if raw.startswith("section-"):
        raw = raw[len("section-"):]
    if raw.startswith("s-") and raw[2:].replace("-", "").isdigit():
        return raw
    if "." in raw and all(p.isdigit() for p in raw.split(".")):
        return "s-" + raw.replace(".", "-")
    return raw


def _flatten_view_blocks(node, bucket: list[str]) -> None:
    if isinstance(node, dict):
        t = node.get("text")
        if isinstance(t, str) and t.strip():
            bucket.append(t.strip())
        for k, v in node.items():
            if k not in ("atom", "kind", "spec", "ptr", "uid", "gid"):
                _flatten_view_blocks(v, bucket)
    elif isinstance(node, list):
        for x in node:
            _flatten_view_blocks(x, bucket)


def _method_cards_for(course: str, sec_num: str | None) -> list[dict]:
    import practice
    import render_bridge
    root = render_bridge.protocol_root()
    pkg = practice.package_path(course, root)
    if pkg is None:
        return []
    mc_path = Path(pkg).parent / "method_cards.json"
    if not mc_path.is_file():
        return []
    try:
        mc = json.loads(mc_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    cards = mc.get("cards") if isinstance(mc, dict) else None
    if not isinstance(cards, list):
        return []
    out = []
    for c in cards:
        if not isinstance(c, dict):
            continue
        if sec_num is None or str(c.get("section") or "") == str(sec_num):
            out.append({k: c[k] for k in ("id", "section", "title", "when", "steps", "checks", "pitfalls", "example", "sheet") if k in c})
    return out


def _syntea_section_intelligence(course: str, sec_num: str | None) -> dict | None:
    if not sec_num:
        return None
    try:
        import practice
        qs = practice.query_exam_prep_questions(course, mode="all", section_id=sec_num, limit=250)
        ep = practice.get_exam_prep_overview(course)
    except Exception:
        return None
    if not qs:
        return None

    from collections import Counter
    cb_sections = sorted({str(q.get("coursebook_section") or "") for q in qs if q.get("coursebook_section")})
    pages = sorted({int(p) for q in qs for p in (q.get("page_refs") or []) if isinstance(p, int)})
    page_range = [pages[0], pages[-1]] if len(pages) >= 2 else (pages if pages else [])

    sec_row = next((s for s in (ep.get("sections") or []) if str(s.get("guide_section_number")) == str(sec_num)), None)
    sec_weight_pct = sec_row.get("exam_weight_pct") if isinstance(sec_row, dict) else None
    sec_podcasts = (sec_row.get("radio_podcasts") if isinstance(sec_row, dict) else None) or []

    concept_counts: Counter[str] = Counter()
    concept_appearances: Counter[str] = Counter()
    for q in qs:
        cname = str(q.get("guide_formula_name") or q.get("coursebook_section") or "").strip()
        if cname:
            concept_counts[cname] += 1
            concept_appearances[cname] += int(q.get("appearance_count") or 1)

    def _summarize_q(q: dict) -> dict:
        item = {
            "question_id": q.get("question_id"),
            "question_type": q.get("question_type"),
            "stem": q.get("stem"),
            "options": q.get("options") if q.get("question_type") == "mcq" else [],
            "correct_answer": q.get("correct_answer"),
            "hint": q.get("hint"),
            "appearance_count": q.get("appearance_count"),
            "frequency_rate": q.get("frequency_rate"),
            "difficulty_tier": q.get("difficulty_tier"),
            "difficulty_score": q.get("difficulty_score"),
            "max_points": q.get("max_points"),
            "source_modes": q.get("source_modes"),
            "coursebook_section": q.get("coursebook_section"),
            "page_refs": q.get("page_refs"),
            "where_to_find": q.get("where_to_find"),
        }
        rub = q.get("open_ended_rubric")
        if isinstance(rub, dict):
            item["open_ended_rubric"] = {
                "answer_format_blueprint": rub.get("answer_format_blueprint"),
                "desired_output_hint": rub.get("desired_output_hint"),
                "what_to_include": (rub.get("what_to_include") or [])[:5],
                "what_to_avoid": (rub.get("what_to_avoid") or [])[:4],
                "common_fail_traps": (rub.get("common_fail_traps") or [])[:4],
                "model_answer": rub.get("model_answer"),
                "probe_evidence": [
                    {k: p.get(k) for k in ("tier", "score_pct", "syntea_feedback")}
                    for p in (rub.get("probe_evidence") or [])[:3] if isinstance(p, dict)
                ],
            }
        return item

    by_freq = sorted(qs, key=lambda x: (-int(x.get("appearance_count") or 0), -float(x.get("difficulty_score") or 0)))
    by_hard = sorted(qs, key=lambda x: (-float(x.get("difficulty_score") or 0), -int(x.get("appearance_count") or 0)))

    return {
        "guide_section_number": sec_num,
        "section_exam_weight_pct": sec_weight_pct,
        "coursebook_sections": cb_sections,
        "coursebook_page_range": page_range,
        "evaluation_and_portfolio": (ep.get("meta") or {}).get("evaluation_and_portfolio"),
        "radio_syntea_podcasts": sec_podcasts,
        "question_counts": {
            "total": len(qs),
            "mock_exam": sum(1 for q in qs if "mock_exam" in (q.get("source_modes") or [])),
            "cycle_quiz": sum(1 for q in qs if "cycle_quiz" in (q.get("source_modes") or [])),
            "mcq": sum(1 for q in qs if q.get("question_type") == "mcq"),
            "open_ended": sum(1 for q in qs if q.get("question_type") == "open_ended"),
            "total_appearances": sum(int(q.get("appearance_count") or 1) for q in qs),
        },
        "top_tested_concepts": [
            {"concept": k, "question_count": v, "total_appearances": concept_appearances[k]}
            for k, v in concept_counts.most_common(6)
        ],
        "top_high_frequency_questions": [_summarize_q(q) for q in by_freq[:8]],
        "hardest_questions": [_summarize_q(q) for q in by_hard[:5]],
    }


def course_study_section(course: str, section_id: str) -> dict:
    """Course-bound structured study content for one Unit 0 topic or guide section."""
    course_id(course)
    if not isinstance(section_id, str) or not section_id.strip() or len(section_id) > 128:
        raise ValueError("Invalid section_id")
    key = section_id.strip()
    import render_bridge
    if render_bridge.is_unit0_section(course, key):
        rich = render_bridge._load_unit0_rich(course=course)
        topic = rich.get(key)
        if not isinstance(topic, dict):
            raise ValueError(f"Unknown Unit 0 topic: {key}")
        return {"course_id": course, "section_id": key, "source": "unit0", "section": _strip_meta(topic), "method_cards": []}

    norm = _normalize_sec_key(key)
    import practice
    root = render_bridge.protocol_root()
    pkg_path = practice.package_path(course, root)
    if pkg_path is not None:
        try:
            pkg = json.loads(Path(pkg_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pkg = None
        if isinstance(pkg, dict):
            for ui, unit in enumerate(pkg.get("units") or []):
                for si, sec in enumerate(unit.get("sections") or []):
                    if not isinstance(sec, dict):
                        continue
                    s_num = str(sec.get("number") or f"{ui + 1}.{si + 1}")
                    sid = "s-" + s_num.replace(".", "-")
                    if norm in (sid, s_num) or key == sec.get("id"):
                        out = {
                            "course_id": course,
                            "section_id": sid,
                            "unit_title": str(unit.get("title") or ""),
                            "source": "study-package",
                            "section": _strip_meta(sec),
                            "method_cards": _method_cards_for(course, s_num),
                        }
                        syntea_intel = _syntea_section_intelligence(course, s_num)
                        if syntea_intel is not None:
                            out["syntea_section_intelligence"] = syntea_intel
                        return out

    view, source = render_bridge.guide_view(course)
    if isinstance(view, dict):
        for unit in view.get("units") or []:
            for sec in unit.get("sections") or []:
                if not isinstance(sec, dict):
                    continue
                sid = str(sec.get("id") or "")
                s_num = str(sec.get("number") or "")
                if norm in (sid, s_num) or key == sid:
                    lines: list[str] = []
                    _flatten_view_blocks(sec.get("blocks"), lines)
                    out = {
                        "course_id": course,
                        "section_id": sid,
                        "unit_title": str(unit.get("title") or ""),
                        "source": source or "guide",
                        "section": {"id": sid, "number": s_num, "title": str(sec.get("title") or ""), "content_lines": lines[:250]},
                        "method_cards": _method_cards_for(course, s_num),
                    }
                    syntea_intel = _syntea_section_intelligence(course, s_num)
                    if syntea_intel is not None:
                        out["syntea_section_intelligence"] = syntea_intel
                    return out
    raise ValueError(f"Unknown study section: {section_id}")


_SEARCH_FIELD_LABELS = {
    "summary": "Lesson",
    "intuition": "Intuition",
    "intuitive_explanation": "Intuition",
    "explanation": "Explanation",
    "why_it_matters": "Why it matters",
    "recognition": "Recognition",
    "recognition_signals": "Recognition",
    "considerations": "Considerations",
    "definitions": "Definitions",
    "formulas": "Formulas & Symbols",
    "procedure": "Procedure",
    "how_to_guides": "How-to recipes",
    "alternative_methods": "Alternative methods",
    "exam_phrasing_guide": "Exam phrasing",
    "comparisons": "Comparisons",
    "notes": "Notes",
    "worked_examples": "Worked examples",
    "traps": "Watch out",
    "watch_out": "Watch out",
    "recall_questions": "Recall",
    "practice_problems": "Exercises",
    "exercises": "Exercises",
    "glossary": "Symbols & Glossary",
    "symbol_reference": "Course-Book Symbols",
    "vocabulary": "Vocabulary",
    "vocabulary_core": "Vocabulary",
    "visuals": "Diagrams & Visuals",
    "guide": "Guide",
    "method_card": "Method card",
    "title": "Section title",
}

_VIEW_GROUP_FIELD = {
    "worked": "worked_examples",
    "howto": "how_to_guides",
    "symbols": "symbol_reference",
    "formulas": "formulas",
    "alternatives": "alternative_methods",
    "exam-phrasing": "exam_phrasing_guide",
    "notes": "notes",
    "mistake": "traps",
    "misconceptions": "traps",
    "practice": "recall_questions",
    "recall": "recall_questions",
}


def _collect_view_search_fields(node, buckets: dict[str, list[str]], field: str = "summary") -> None:
    """Walk learner_view blocks preserving semantic field buckets for accurate live search badges & tab jumps."""
    if node is None:
        return
    if isinstance(node, list):
        for item in node:
            _collect_view_search_fields(item, buckets, field)
        return
    if not isinstance(node, dict):
        if isinstance(node, str) and node.strip():
            buckets.setdefault(field, []).append(node.strip())
        return
    kind = node.get("kind")
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    cur_field = field
    if kind == "ref":
        return
    if kind == "group":
        cur_field = _VIEW_GROUP_FIELD.get(str(data.get("role") or ""), field)
    elif kind == "formula":
        cur_field = "formulas"
    elif kind == "howto":
        cur_field = "how_to_guides"
    elif kind == "symref":
        cur_field = "symbol_reference"
    elif kind == "worked":
        cur_field = "worked_examples"
    elif kind == "qa":
        cur_field = "recall_questions"
    elif kind == "deflist":
        cur_field = "definitions"
    elif kind == "caution":
        cur_field = "traps"
    elif kind == "visual":
        cur_field = "visuals"
    elif kind == "table":
        cur_field = "procedure" if data.get("role") == "steps" else "comparisons"

    txt = node.get("text")
    if isinstance(txt, str) and txt.strip():
        buckets.setdefault(cur_field, []).append(txt.strip())

    if kind == "visual" and isinstance(data.get("spec"), dict):
        for sk in ("title", "caption", "alt_text", "nodes", "question", "answer"):
            sv = data["spec"].get(sk)
            if sv:
                _plain_search_text(sv, buckets.setdefault("visuals", []))

    for k, v in node.items():
        if k in ("atom", "kind", "spec", "ptr", "uid", "gid", "text", "stale_fix"):
            continue
        _collect_view_search_fields(v, buckets, cur_field)

_SEARCH_WORKED_FIELDS = {"worked_examples"}
_SEARCH_EXERCISES_FIELDS = {"recall_questions", "practice_problems", "exercises", "unit_self_test"}
_SEARCH_SKIP_KEYS = {"id", "atom", "source_refs", "verified_with", "verification", "format",
                     "sha256", "binding_sha256", "source_fields_sha256", "provenance"}


def _plain_search_text(val, out: list[str] | None = None) -> list[str]:
    if out is None:
        out = []
    if isinstance(val, str):
        s = re.sub(r"\s+", " ", val).strip()
        if s and (not out or out[-1].casefold() != s.casefold()):
            out.append(s)
    elif isinstance(val, list):
        for item in val:
            _plain_search_text(item, out)
    elif isinstance(val, dict):
        for k, item in val.items():
            if k in _SEARCH_SKIP_KEYS or str(k).endswith("_provenance"):
                continue
            _plain_search_text(item, out)
    return out


def _clean_search_blob(text: str) -> str:
    clean = re.sub(r"\$+", "", str(text or ""))
    clean = re.sub(r"\\(?:text|mathrm|mathbf|operatorname|boldsymbol|mathcal)\{([^{}]*)\}", r"\1", clean)
    clean = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", clean)
    clean = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", clean)
    clean = re.sub(r"\\mathbb\{([A-Z])\}", lambda m: {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ"}.get(m.group(1), m.group(1)), clean)
    for tok, rep in (("\\left", ""), ("\\right", ""), ("\\quad", " "), ("\\;", " "), ("\\,", " "),
                     ("\\div", "÷"), ("\\times", "×"), ("\\cdot", "·"), ("\\le", "≤"), ("\\leq", "≤"),
                     ("\\ge", "≥"), ("\\geq", "≥"), ("\\neq", "≠"), ("\\ne", "≠"), ("\\approx", "≈"),
                     ("\\implies", "⇒"), ("\\iff", "⇔"), ("\\to", "→"), ("\\infty", "∞"), ("\\sum", "∑"),
                     ("\\prod", "∏"), ("\\int", "∫"), ("\\lim", "lim"), ("\\partial", "∂"), ("\\nabla", "∇"),
                     ("\\forall", "∀"), ("\\exists", "∃"), ("\\in", "∈"), ("\\notin", "∉"),
                     ("\\cup", "∪"), ("\\cap", "∩"), ("\\Omega", "Ω"), ("\\epsilon", "ε"), ("\\varepsilon", "ε"),
                     ("\\Delta", "Δ"), ("\\lambda", "λ"), ("\\mu", "μ"), ("\\sigma", "σ"), ("\\theta", "θ"),
                     ("\\alpha", "α"), ("\\beta", "β"), ("\\gamma", "γ"), ("\\pi", "π")):
        clean = clean.replace(tok, rep)
    clean = re.sub(r"\s+([:;,.)\]])", r"\1", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    # Collapse immediately adjacent identical tokens like "∀ · ∀"
    clean = re.sub(r"\b(\S+)(?:\s*·\s*\1)+\b", r"\1", clean)
    return clean


def _snippet_window(text: str, terms: list[str], width: int = 180) -> tuple[str, str]:
    """Return (plain_snippet, html_snippet_with_mark) centered around first query hit cleanly on word boundaries."""
    clean = _clean_search_blob(text)
    uniq = sorted({t for t in terms if t}, key=len, reverse=True)
    pos = -1
    if uniq:
        hit_m = re.search("|".join(re.escape(t) for t in uniq), clean, re.IGNORECASE)
        if hit_m:
            pos = hit_m.start()
    if pos == -1:
        end = min(len(clean), width)
        if end < len(clean):
            sp = clean.rfind(" ", width // 2, end + 1)
            if sp > 0:
                end = sp
        win = clean[:end].rstrip() + ("…" if end < len(clean) else "")
    else:
        start = max(0, pos - 55)
        if start > 0:
            sp = clean.find(" ", start, min(len(clean), pos + 1))
            if sp != -1 and sp < pos:
                start = sp + 1
        end = min(len(clean), start + width)
        if end < len(clean):
            sp2 = clean.rfind(" ", start + width // 2, end + 1)
            if sp2 > pos:
                end = sp2
        win = ("…" if start > 0 else "") + clean[start:end].strip() + ("…" if end < len(clean) else "")
    escaped = html.escape(win)
    if uniq:
        pat = re.compile("|".join(re.escape(html.escape(t)) for t in uniq), re.IGNORECASE)
        highlighted = pat.sub(lambda m: f'<mark class="lh-search-hit">{m.group(0)}</mark>', escaped)
    else:
        highlighted = escaped
    return win, highlighted


def _search_tab(field_name: str) -> str:
    if field_name in _SEARCH_WORKED_FIELDS:
        return "worked"
    if field_name in _SEARCH_EXERCISES_FIELDS:
        return "exercises"
    return "lesson"


def search_course_guide(course: str, query: str, limit: int = 12) -> dict:
    """Course-bound full-text keyword search across Unit 0 topics, guide formulas/methods/examples, and method cards."""
    course_id(course)
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError("query must be nonempty text of at most 200 characters")
    if type(limit) is not int or not 1 <= limit <= 30:
        raise ValueError("limit must be 1..30")
    q_clean = query.strip()
    q_low = q_clean.casefold()
    terms = [t.casefold() for t in q_clean.split() if len(t) >= 2] or [q_low]

    def score_text(text: str) -> int:
        low = text.casefold()
        if q_low in low:
            return len(terms) + 3
        hits = sum(1 for t in terms if t in low)
        return hits if hits else 0

    outline = course_outline(course)
    sec_to_unit: dict[str, tuple[str, str, str]] = {}
    for u in outline.get("units") or []:
        if not isinstance(u, dict):
            continue
        uid = str(u.get("id") or "")
        utitle = str(u.get("title") or "")
        for s in u.get("sections") or []:
            if isinstance(s, dict) and s.get("id"):
                sec_to_unit[s["id"]] = (uid, utitle, str(s.get("title") or ""))

    candidates = []
    import render_bridge
    if course in render_bridge.UNIT0_SPEC:
        raw_u0 = render_bridge._load_unit0_rich(course=course)
        u0_title = render_bridge.UNIT0_SPEC[course][0]
        if isinstance(raw_u0, dict):
            for tid, topic in raw_u0.items():
                if not isinstance(topic, dict):
                    continue
                uid, utitle, o_title = sec_to_unit.get(tid, (render_bridge.UNIT0_ID, u0_title, ""))
                title = o_title or f"{tid} · {topic.get('title') or tid}"
                t_sc = score_text(title)
                if t_sc > 0:
                    candidates.append((t_sc + 4, uid, utitle, tid, title, "title", title))
                for field_name in ("plain_english_hook", "summary", "intuitive_explanation", "learning_objectives",
                                   "considerations", "definitions", "notation_guide", "symbol_reference", "formulas",
                                   "how_to_guides", "alternative_methods", "notes", "recognition_signals",
                                   "tiered_examples", "worked_examples", "micro_steps", "watch_out", "exercises",
                                   "deep_formal_note"):
                    val = topic.get(field_name)
                    if not val:
                        continue
                    blob = " · ".join(_plain_search_text(val))
                    if not blob:
                        continue
                    sc = score_text(blob)
                    if sc > 0:
                        if t_sc > 0:
                            sc += 1
                        candidates.append((sc, uid, utitle, tid, title, field_name, blob))

    import practice
    root = render_bridge.protocol_root()
    pkg_path = practice.package_path(course, root)
    used_pkg = False
    if pkg_path is not None:
        try:
            pkg = json.loads(Path(pkg_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pkg = None
        if isinstance(pkg, dict) and isinstance(pkg.get("units"), list) and pkg.get("units"):
            used_pkg = True
            for ui, unit in enumerate(pkg.get("units") or []):
                for si, sec in enumerate(unit.get("sections") or []):
                    if not isinstance(sec, dict):
                        continue
                    s_num = str(sec.get("number") or f"{ui + 1}.{si + 1}")
                    sid = "s-" + s_num.replace(".", "-")
                    uid, utitle, o_title = sec_to_unit.get(sid, (f"u-{ui + 1}", str(unit.get("title") or ""), ""))
                    title = o_title or f"{s_num} {sec.get('title') or ''}".strip()
                    t_sc = score_text(title)
                    if t_sc > 0:
                        candidates.append((t_sc + 4, uid, utitle, sid, title, "title", title))
                    for field_name in ("summary", "intuition", "explanation", "why_it_matters", "recognition",
                                       "considerations", "definitions", "symbol_reference", "formulas", "procedure",
                                       "how_to_guides", "alternative_methods", "exam_phrasing_guide",
                                       "comparisons", "notes", "worked_examples", "traps",
                                       "recall_questions", "practice_problems"):
                        val = sec.get(field_name)
                        if not val:
                            continue
                        blob = " · ".join(_plain_search_text(val))
                        if not blob:
                            continue
                        sc = score_text(blob)
                        if sc > 0:
                            if t_sc > 0:
                                sc += 1
                            candidates.append((sc, uid, utitle, sid, title, field_name, blob))
            for card in _method_cards_for(course, None):
                sec_raw = str(card.get("section") or "").strip()
                if not sec_raw:
                    continue
                blob = " · ".join(_plain_search_text(card))
                sc = score_text(blob)
                if sc > 0:
                    sid = "s-" + sec_raw.replace(".", "-")
                    uid, utitle, o_title = sec_to_unit.get(sid, ("", "", ""))
                    candidates.append((sc, uid, utitle, sid, o_title or str(card.get("title") or card.get("id")), "method_card", blob))

    if not used_pkg:
        view, _ = render_bridge.guide_view(course)
        if isinstance(view, dict):
            for unit in view.get("units") or []:
                uid = str(unit.get("id") or "")
                utitle = str(unit.get("title") or "")
                for sec in unit.get("sections") or []:
                    if not isinstance(sec, dict):
                        continue
                    buckets: dict[str, list[str]] = {}
                    _collect_view_search_fields(sec.get("blocks"), buckets, "summary")
                    sid = str(sec.get("id") or "")
                    title = f"{sec.get('number') or ''} {sec.get('title') or ''}".strip()
                    t_sc = score_text(title)
                    if t_sc > 0 and sid:
                        candidates.append((t_sc + 4, uid, utitle, sid, title, "title", title))
                    for field_name, segs in buckets.items():
                        blob = " · ".join(segs)
                        if not blob:
                            continue
                        sc = score_text(blob)
                        if sc > 0:
                            if t_sc > 0:
                                sc += 1
                            candidates.append((sc, uid, utitle, sid, title, field_name, blob))

    candidates.sort(key=lambda r: -r[0])
    seen = set()
    matches = []
    for sc, uid, utitle, sid, title, field, blob in candidates:
        dedup = (sid, field)
        if dedup in seen:
            continue
        seen.add(dedup)
        plain_snip, html_snip = _snippet_window(blob, terms)
        matches.append({
            "unit_id": uid,
            "unit_title": utitle,
            "section_id": sid,
            "title": title,
            "field": field,
            "field_label": _SEARCH_FIELD_LABELS.get(field, field.replace("_", " ").capitalize()),
            "tab": _search_tab(field),
            "snippet": plain_snip,
            "snippet_html": html_snip,
            "score": sc,
        })
        if len(matches) >= limit:
            break
    return {"course_id": course, "query": query, "matches": matches}


def course_view(hub, course, *, now=None):
    course_id(course)
    catalog = hub.catalog()
    rows = catalog.get("courses", []) if isinstance(catalog, dict) else catalog
    info = next((x for x in rows if x.get("id", x.get("course_id")) == course), {"id": course, "title": course})
    try:
        data = hub.resume(course)
    except ValueError as exc:
        if str(exc) != "Course is not initialized":
            raise
        data = {
            "course_id": course,
            "course": info,
            "progress": {"course_id": course, "topics": {}, "sessions": [], "attempts": []},
            "curriculum": {"course_id": course, "sources": {}},
            "reviews": {"items": []},
            "misconceptions": {"items": []},
            "projects": {"items": []},
        }
    progress = data.get("progress", {})
    if not isinstance(progress, dict):
        progress = {}
    # Every structure below comes from the protocol store, which an owner can edit.
    # Guarding the shape keeps a malformed record a labelled refusal (or a skipped
    # row) instead of a misleading 404/503 from a stray AttributeError/KeyError.
    sessions = progress.get("sessions")
    sessions = [row for row in sessions if isinstance(row, dict) and not row.get("archived_at")] if isinstance(sessions, list) else []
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
    import tutor_context
    session_previews = tutor_context.previews(course)
    tutor_sessions = [{**row, **session_previews.get(row.get("id"), {})} for row in sessions if isinstance(row, dict)]
    return {"course": {**info, "id": course}, "sessions": tutor_sessions,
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
