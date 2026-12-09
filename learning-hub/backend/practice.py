"""Quiz and flashcard sets per course, unit or section, with per-card SM-2 (A4 G2, G3).

App-owned store under ``<app data>/tutor/`` -- never the Learning Protocol's state:

* ``sets/<course_id>.json`` -- saved sets (atomic writes);
* ``cards.jsonl`` -- one append-only event per card review; a card's schedule is
  the replay of its events.

Sets come from two sources:

* ``guide`` -- built deterministically from the course's study-guide atoms:
  ``recall_questions``, ``practice_problems``/``practice``/``questions``,
  ``unit_self_test``/``self_test`` (quiz items) and ``definitions``,
  ``vocabulary``, the course glossary and the recall questions (flashcards).
  Each item's ``item_id`` is the JSON pointer of its atom, the id the F1 learner
  view gives it. When ``learning-protocol/tools/guide_html/learner_view.py`` is
  present its (stale-fixed) atom text is used; without it the raw contract text
  is used and nothing else changes.
* ``tutor`` -- items a course tutor wrote and saved through the course MCP.

Every item is a card: ``card_id`` is derived from (course, item_id), so a quiz
question and the flashcard of the same atom share one schedule and a repeated
miss of the same question is countable. SM-2 is the house variant of
``learning-protocol/scripts/review_scheduler.py`` ``grade_item`` (intervals 1, 3,
then interval x ease); a review graded below 3 is a lapse.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from content import lp
import study_timer
from foundation import is_foundation_unit
from course_catalog import COURSES

APP_ROOT = Path(__file__).resolve().parents[1]
SET_SCHEMA = "learning-hub.practice-set/v1"
CARD_SCHEMA = "learning-hub.card-review/v1"
KINDS = ("quiz", "flashcards")
SOURCES = ("guide", "tutor")
MAX_ITEMS = 200
MAX_PROMPT = 4000
MAX_ANSWER = 8000
MAX_TITLE = 200
MAX_SETS_BYTES = 4 * 1024 * 1024
MAX_CARDS_BYTES = 8 * 1024 * 1024
GRADE_WORDS = {"again": 1, "fail": 1, "partial": 2, "hard": 3, "good": 4, "pass": 4, "easy": 5}
QUIZ_KEYS = ("recall_questions", "practice_problems", "practice", "questions")
SELF_TEST_KEYS = ("unit_self_test", "self_test")
VOCAB_KEYS = ("vocabulary", "vocabulary_core")
QUESTION_KEYS = ("question", "problem")
ANSWER_KEYS = ("answer", "model_answer", "solution", "answer_explanation", "answer_example")
TERM_KEYS = ("term", "lemma", "de", "word", "phrase")
MEANING_KEYS = ("meaning", "definition", "en", "translation", "gloss")
ITEM_FIELDS = {"prompt", "answer", "hint", "item_id", "topic_id", "artifact_id", "type", "choices", "correct",
               "assessment"}
_SECTION_PART = r"(?:s-[A-Za-z0-9-]{1,40}|(?:P|S|PY|SQL|DEC|DE|ES|AI|CV|CC|OOP|CB|IK)0\.[0-9]{1,2}(?:\.[a-z0-9_-]{1,20})?)"
SCOPE_RE = re.compile(rf"^(course|unit:(?:u[0-9]{{1,3}}|unit-0-foundations)|section:{_SECTION_PART})$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,199}$")
CARD_RE = re.compile(r"^c-[0-9a-f]{20}$")
SET_RE = re.compile(r"^ps-[0-9a-f]{20}$")
_OPERATIONAL_CARD = re.compile(
    r"(?:\bscript[ _-]?id\b|\bjob[ _-]?id\b|\bcs-[0-9a-f]{8,}\b|\bcg-[0-9a-f]{8,}\b|"
    r"\bnothing was rendered\b|\bfind it in the library\b|\bcreated 20\d{2}-\d{2}-\d{2}\b|"
    r"\bartifact-[0-9a-f]{8,}\b|\bcontent job\s+cg-[0-9a-f]{8,}\b)",
    re.IGNORECASE,
)
INTERNAL_REFERENCE_RE = _OPERATIONAL_CARD


def _operational_card_text(value) -> bool:
    return isinstance(value, str) and bool(_OPERATIONAL_CARD.search(value))


# One lock for every read and replace of the store's whole-file JSON (sets here, and
# tutor_engine's config.json and weak-areas.json). On Windows ``os.replace`` fails with
# PermissionError while another thread has the target open, and a read during a replace
# fails the same way, so the server answered 503. Re-entrant: tutor_engine nests it.
# One process only (the app runs one ThreadingHTTPServer); not a cross-process lock.
STORE_LOCK = threading.RLock()


# ------------------------------------------------------------------ storage

def tutor_root() -> Path:
    """``<app data>/tutor`` -- the same app data root the study ledger uses."""
    return study_timer._app_data() / "tutor"


def sets_path(course: str) -> Path:
    return tutor_root() / "sets" / f"{course}.json"


def cards_path() -> Path:
    return tutor_root() / "cards.jsonl"


def atomic_write_json(path: Path, data) -> None:
    """UTF-8, LF, no BOM; a unique temp file replaced into place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}-{uuid.uuid4().hex[:8]}.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def read_jsonl(path: Path, cap: int) -> list:
    """Rows of an append-only file; a torn final line is dropped (study_timer's rule)."""
    if not path.is_file():
        return []
    if path.stat().st_size > cap:
        raise ValueError(f"{path.name} is larger than expected; refusing to read it")
    return study_timer._parse_jsonl(path.read_text(encoding="utf-8"), path.name)


def read_json(path: Path, cap: int):
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if len(raw) > cap:
        raise ValueError(f"{path.name} is larger than expected; refusing to read it")
    try:
        return json.loads(raw.decode("utf-8-sig") or "null")
    except ValueError:
        raise ValueError(f"{path.name} contains malformed JSON") from None


def as_datetime(now=None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc).replace(microsecond=0)
    if isinstance(now, datetime):
        return now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    epoch = study_timer.parse_iso(now)
    if epoch is None:
        raise ValueError("now must be an ISO-8601 instant")
    return datetime.fromtimestamp(epoch, timezone.utc)


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def check_course(value) -> str:
    if value not in COURSES:
        raise ValueError("Unknown course")
    return value


def check_scope(value) -> str:
    if not isinstance(value, str) or not SCOPE_RE.fullmatch(value):
        raise ValueError("Choose a course, unit or section practice scope")
    return value


def card_id_for(course: str, item_id: str) -> str:
    return "c-" + hashlib.sha256(f"{course}|{item_id}".encode("utf-8")).hexdigest()[:20]


# ------------------------------------------------------------- guide atoms

_MODULES = {}
_ORIGINS = {"recall_questions": "recall", "practice_problems": "practice", "practice": "practice", "exercises": "practice",
            "questions": "practice", "unit_self_test": "self-test", "self_test": "self-test",
            "practice_exam": "practice-exam", "diagnostic": "diagnostic"}


def protocol_root(explicit=None):
    """Owner-configured Learning Protocol root, else the bundled copy, else None."""
    if explicit is not None:
        return Path(explicit)
    config = read_json(study_timer._app_data() / "config.json", 64 * 1024)
    if isinstance(config, dict) and isinstance(config.get("protocol_root"), str):
        root = Path(config["protocol_root"])
        if root.is_dir():
            return root
    bundled = APP_ROOT / "learning-protocol"
    return bundled if bundled.is_dir() else None


def learner_view_module(root):
    """The F1 learner view, executed read-only (no bytecode), or None when absent or broken."""
    if root is None:
        return None
    path = Path(root) / "tools" / "guide_html" / "learner_view.py"
    if not path.is_file():
        return None
    key = (str(path), path.stat().st_mtime_ns)
    if key not in _MODULES:
        import types
        module = types.ModuleType("learning_hub_learner_view")
        module.__file__ = str(path)
        try:
            exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), module.__dict__)
            usable = callable(getattr(module, "learner_view", None)) and callable(getattr(module, "atom_texts", None))
        except Exception:
            usable = False
        _MODULES[key] = module if usable else None
    return _MODULES[key]


# The bundled identity algorithm is independent of an optional external renderer.
_bundled_learner_view_module = learner_view_module


def package_path(course, root):
    """Find a source contract, including those installed as persistent app data."""
    if root is None:
        return None
    catalog = read_json(Path(root) / "knowledge" / "learning-hub" / "catalog.json", 16 * 1024 * 1024)
    rows = catalog.get("courses", []) if isinstance(catalog, dict) else []
    row = next((r for r in rows if isinstance(r, dict) and r.get("id") == course), None)
    folder = row.get("source_folder") if isinstance(row, dict) else None
    base = Path(root).resolve()
    candidates = []
    if isinstance(folder, str) and folder:
        candidates.append(folder)
    if course == "python":
        candidates.append("input/python_zero_to_ml_ai")
    elif course == "german":
        candidates.append("input/german_a1_b2_researched")
    elif course in ("interdisciplinary-knowledge", "communication-business", "german-c1", "spanish"):
        candidates.append(f"knowledge/learning-hub/programs/{course}")
    for cand in candidates:
        path = (base / cand / "study_package.json").resolve()
        if base in path.parents and path.is_file():
            return path
    if row and course in COURSES:
        contracts = (study_timer._app_data() / "course-contracts").resolve()
        stored = (contracts / course / "study_package.json").resolve()
        if contracts in stored.parents and stored.is_file():
            return stored
    return None


def _ptr(parts) -> str:
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def _text(texts, parts, raw):
    if not isinstance(raw, str) or not raw.strip():
        return None
    if texts is not None:
        found = texts.get(_ptr(parts))
        if isinstance(found, str) and found.strip():
            return found
    return raw


def _strings(value, parts, texts):
    if isinstance(value, str):
        text = _text(texts, parts, value)
        return [text] if text else []
    if isinstance(value, list):
        return [t for i, x in enumerate(value) for t in _strings(x, parts + (i,), texts)]
    if isinstance(value, dict):
        return [t for k, x in value.items() for t in _strings(x, parts + (k,), texts)]
    return []


def _qa_item(d, parts, texts, origin):
    qk = next((k for k in QUESTION_KEYS if isinstance(d.get(k), str) and d[k].strip()), None)
    if qk is None:
        return None
    answer = "\n".join(t for k in ANSWER_KEYS if k in d for t in _strings(d[k], parts + (k,), texts))
    if not answer.strip():
        return None
    item = {"item_id": _ptr(parts + (qk,)), "origin": origin,
            "prompt": _text(texts, parts + (qk,), d[qk])[:MAX_PROMPT], "answer": answer[:MAX_ANSWER]}
    hint = "\n".join(_strings(d.get("hint"), parts + ("hint",), texts)) if "hint" in d else ""
    if hint:
        item["hint"] = hint[:MAX_ANSWER]
    for key in ("type", "difficulty", "level"):
        if isinstance(d.get(key), str) and d[key].strip():
            item["type"] = d[key][:60]
            break
    if isinstance(d.get("options"), list) and all(isinstance(o, str) for o in d["options"]):
        item["choices"] = [_text(texts, parts + ("options", i), o) or o for i, o in enumerate(d["options"])]
        if type(d.get("correct")) is int and 0 <= d["correct"] < len(d["options"]):
            item["correct"] = d["correct"]
    return item


def _term_item(d, parts, texts, origin):
    if isinstance(d, list) and len(d) >= 2 and all(isinstance(x, str) for x in d[:2]):
        front, back = _text(texts, parts + (0,), d[0]), _text(texts, parts + (1,), d[1])
        key = (0,)
    elif isinstance(d, dict):
        tk = next((k for k in TERM_KEYS if isinstance(d.get(k), str) and d[k].strip()), None)
        mk = next((k for k in MEANING_KEYS if isinstance(d.get(k), str) and d[k].strip()), None)
        if tk is None or mk is None:
            return None
        front, back = _text(texts, parts + (tk,), d[tk]), _text(texts, parts + (mk,), d[mk])
        example = _text(texts, parts + ("example",), d.get("example"))
        if example and back:
            back = f"{back}\ne.g. {example}"
        key = (tk,)
    else:
        return None
    if not front or not back:
        return None
    return {"item_id": _ptr(parts + key), "origin": origin, "prompt": front[:MAX_PROMPT], "answer": back[:MAX_ANSWER]}


def _qa_list(owner, keys, parts, texts):
    out = []
    for key in keys:
        rows = owner.get(key)
        if isinstance(rows, list):
            for i, d in enumerate(rows):
                item = _qa_item(d, parts + (key, i), texts, _ORIGINS[key]) if isinstance(d, dict) else None
                if item:
                    out.append(item)
    return out


def _term_list(rows, parts, texts, origin):
    if not isinstance(rows, list):
        return []
    return [it for i, d in enumerate(rows) for it in [_term_item(d, parts + (i,), texts, origin)] if it]


_GUIDES = {}
_PUBLISHED_GUIDES = {}
_VIEW_QUESTION_MARKERS = (
    "/exercises/", "/recall_questions/", "/practice_problems/", "/practice/", "/questions/",
    "/unit_self_test/", "/self_test/", "/practice_exam/", "/diagnostic/",
)


def published_view_path(course):
    return study_timer._app_data() / "guides" / check_course(course) / "learner_view.json"


def _view_text(value):
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict) and isinstance(value.get("text"), str):
        return value["text"].strip()
    return ""


def _view_texts(value):
    if isinstance(value, list):
        return "\n".join(text for item in value for text in [_view_texts(item)] if text)
    return _view_text(value)


def _view_atom(value):
    return value.get("atom") if isinstance(value, dict) and isinstance(value.get("atom"), str) else ""


def _as_list(value):
    return value if isinstance(value, list) else []


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _walk_view(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_view(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_view(child)



def is_stale_starter_publication(course, view):
    """Whether a starter publication lacks practice anywhere in its syllabus."""
    if (course not in ("interdisciplinary-knowledge", "communication-business")
            or not isinstance(view, dict) or not isinstance(view.get("units"), list)):
        return False
    return not any(
        node.get("kind") == "practice"
        for unit in view["units"] if isinstance(unit, dict) and not is_foundation_unit(unit)
        for field in ("sections", "blocks", "end")
        for node in _walk_view(unit.get(field) if isinstance(unit.get(field), list) else [])
    )

def has_valid_published_structure(view):
    return (isinstance(view, dict) and isinstance(view.get("units"), list)
            and (view.get("back") is None or isinstance(view.get("back"), list))
            and all(not isinstance(unit, dict) or unit.get("sections") is None
                    or isinstance(unit["sections"], list) for unit in view["units"] + _as_list(view.get("back"))))


def is_usable_published_view(course, view):
    return has_valid_published_structure(view) and not is_stale_starter_publication(course, view)


def _published_origin(atom):
    if "/unit_self_test/" in atom or "/self_test/" in atom:
        return "self-test"
    if "/practice_exam/" in atom:
        return "practice-exam"
    if "/diagnostic/" in atom:
        return "diagnostic"
    if "/recall_questions/" in atom:
        return "recall"
    return "practice"


def _published_qa(node):
    data = _as_dict(_as_dict(node).get("data"))
    question = data.get("question") if isinstance(data.get("question"), dict) else {}
    atom = _view_atom(question)
    prompt = _view_text(question)
    if not atom or not prompt or not any(marker in atom for marker in _VIEW_QUESTION_MARKERS):
        return None
    answer = _view_texts(data.get("answer"))
    if not answer:
        return None
    item = {"item_id": atom, "origin": _published_origin(atom), "prompt": prompt[:MAX_PROMPT],
            "answer": answer[:MAX_ANSWER]}
    hint = _view_texts(data.get("hint"))
    if hint:
        item["hint"] = hint[:MAX_ANSWER]
    tags = data.get("tags") if isinstance(data.get("tags"), list) else []
    kind = next((_view_text(tag) for tag in tags if _view_text(tag)), "")
    if kind:
        item["type"] = kind[:60]
    choices = data.get("choices") if isinstance(data.get("choices"), list) else []
    texts = [_view_text(choice) for choice in choices]
    if len(texts) >= 2 and all(texts):
        item["choices"] = [text[:500] for text in texts]
        if type(data.get("correct")) is int and 0 <= data["correct"] < len(texts):
            item["correct"] = data["correct"]
    return item


def _published_definition(node, *, glossary=False):
    data = _as_dict(_as_dict(node).get("data"))
    term = data.get("term")
    definition = data.get("definition") if data.get("definition") is not None else data.get("meaning")
    if definition is None:
        definition = next((item for item in _as_list(data.get("rest")) if isinstance(item, dict)
                           and _as_dict(item.get("data")).get("label") == "Meaning"), None)
    prompt, answer = _view_text(term), _view_text(definition)
    atom = _view_atom(term)
    if not prompt or not answer or not atom:
        return None
    return {"item_id": atom, "origin": "glossary" if glossary else "definition",
            "prompt": prompt[:MAX_PROMPT], "answer": answer[:MAX_ANSWER]}


def _published_items(value, *, glossary=False):
    quizzes, cards, glosses = [], [], []
    for node in _walk_view(value):
        kind = node.get("kind")
        if kind == "qa":
            item = _published_qa(node)
            if item:
                quizzes.append(item)
        elif kind == "def" and not glossary:
            item = _published_definition(node)
            if item:
                cards.append(item)
        elif kind == "gloss" and glossary:
            item = _published_definition(node, glossary=True)
            if item:
                glosses.append(item)
    return quizzes, cards, glosses


def _foundation_practice(course: str = "math-analysis", *, reserved_ids=()):
    from render_bridge import _load_unit0_rich

    return _foundation_practice_from_data(course, {"topics": list(_load_unit0_rich(course=course).values())},
                                          reserved_ids=reserved_ids)


def _foundation_practice_from_data(course, data, *, reserved_ids=()):
    from render_bridge import UNIT0_ID, UNIT0_SPEC

    spec = UNIT0_SPEC.get(course)
    raw_title = data.get("unit_title")
    unit_title = raw_title if isinstance(raw_title, str) and raw_title.strip() else (spec[0] if spec else "Unit 0 · Foundations")
    sections = []
    topics = [t for t in _as_list(data.get("topics")) if isinstance(t, dict)]
    module = _bundled_learner_view_module(APP_ROOT / "learning-protocol")
    for topic, topic_id in zip(topics, module.foundation_section_ids(topics, reserved_ids)):
        location = {"unit_id": UNIT0_ID, "section_id": topic_id, "topic_id": topic_id}
        parts = ("unit-0-foundations", topic_id)
        exercises = _qa_list(topic, ("exercises",), parts, None)
        definitions = _term_list(topic.get("definitions"), parts + ("definitions",), None, "definition")
        sections.append({"id": topic_id, "number": topic_id, "title": str(topic.get("title") or topic_id),
                         "topic_id": topic_id, "quiz": _tag(exercises, **location),
                         "cards": _tag(definitions, **location)})
    return ({"id": UNIT0_ID, "number": "0", "title": unit_title, "topic_id": UNIT0_ID,
             "sections": sections, "quiz": [], "cards": []} if sections else None)


def _read_published_view(path):
    """Read a view only when its file stamp is stable across the read."""
    for _ in range(2):
        try:
            before = path.stat()
            if before.st_size > 64 * 1024 * 1024:
                return None, None
            raw = path.read_text(encoding="utf-8")
            after = path.stat()
            key = (str(path), before.st_mtime_ns, before.st_size)
            if (before.st_mtime_ns, before.st_size) == (after.st_mtime_ns, after.st_size):
                return json.loads(raw), key
        except (OSError, UnicodeDecodeError, ValueError):
            return None, None
    return None, None


def normalize_published_view(view, course=None):
    """Repair positional IDs emitted for publications with inline foundations."""
    if not has_valid_published_structure(view):
        return view

    def parts(key):
        return [
            {**unit, "sections": [dict(section) for section in _as_list(unit.get("sections"))
                                  if isinstance(section, dict) and isinstance(section.get("id"), str)
                                  and section["id"].strip()]}
            for unit in _as_list(view.get(key)) if isinstance(unit, dict)
        ]

    view = {**view, "units": parts("units"), "back": parts("back")}
    foundations = [unit for unit in view["units"] if unit.get("id") == "unit-0-foundations"]
    if not foundations:
        return view
    syllabus = [unit for unit in view["units"] if unit.get("id") != "unit-0-foundations"]
    shifted = any(section["id"] == f"s-u{ui + 2}-{si + 1}" for ui, unit in enumerate(syllabus)
                  for si, section in enumerate(unit["sections"]))
    lessons = [section for unit in syllabus for section in unit["sections"]]
    nums = [_number(s.get("number")) for s in lessons]
    unique = all(nums) and len(set(nums)) == len(nums)
    for ui, unit in enumerate(syllabus if shifted else []):
        for si, section in enumerate(unit["sections"]):
            section["id"] = ("s-" + re.sub(r"[^0-9A-Za-z]+", "-", _number(section.get("number"))).strip("-")
                             if unique else f"s-u{ui + 1}-{si + 1}")
    def positional(section):
        if section.get("id_origin") == "authored":
            return False
        sid = section["id"]
        return (bool(shifted and re.fullmatch(r"s-u1-\d+", sid))
                or bool(re.fullmatch(r"s-u0-\d+", sid)
                        and re.fullmatch(r"/unit0/topics/\d+", str(section.get("ptr") or ""))))

    used = {section["id"] for section in lessons}
    used.update(section["id"] for unit in foundations for section in unit["sections"] if not positional(section))
    from render_bridge import _load_unit0_rich
    topics = list(_load_unit0_rich(course=course).values()) if course else []
    for unit in foundations:
        module = _bundled_learner_view_module(APP_ROOT / "learning-protocol")
        identities = [module.foundation_identity(section) for section in unit["sections"]]
        for section in unit["sections"]:
            if positional(section):
                sec_title = _view_text(section.get("title")).strip().casefold()
                sec_num = (_number(section.get("number")) or "").strip().casefold()
                matches = []
                for topic in topics:
                    if not isinstance(topic, dict):
                        continue
                    title = _view_text(topic.get("title")).strip().casefold()
                    num = (_number(topic.get("number")) or "").strip().casefold()
                    if sec_title and title and sec_title != title:
                        continue
                    if sec_title and title and sec_title == title:
                        if not (sec_num and num and sec_num != num):
                            matches.append(topic)
                    elif sec_num and num and sec_num == num:
                        matches.append(topic)
                raw = matches[0].get("id") if len(matches) == 1 else None
                sid = raw if isinstance(raw, str) and SCOPE_RE.fullmatch(f"section:{raw}") and raw not in used else None
                if not sid or sid in used or sid == "s-":
                    sid = module.foundation_section_id(section, used, identities.count(module.foundation_identity(section)) > 1)
                section["id"] = sid
                used.add(sid)
    return view


def published_guide(course):
    """Build Practice from a stable, bounded published learner view."""
    path = published_view_path(course)
    try:
        stat = path.stat()
    except OSError:
        return None
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if course in _PUBLISHED_GUIDES and _PUBLISHED_GUIDES[course][0] == key:
        return _PUBLISHED_GUIDES[course][1]
    view, key = _read_published_view(path)
    if key is None:
        return None
    view = normalize_published_view(view, course)
    if not has_valid_published_structure(view):
        return None
    glossary_nodes = [node for node in _walk_view(_as_list(view.get("glossary"))) if node.get("kind") == "gloss"]
    used_gloss, units = set(), []
    reserved_ids = {s.get("id") for u in view["units"] if isinstance(u, dict)
                    and u.get("id") != "unit-0-foundations" for s in (u.get("sections") if isinstance(u.get("sections"), list) else [])
                    if isinstance(s, dict) and isinstance(s.get("id"), str) and s["id"].strip()}
    foundation = _foundation_practice(course, reserved_ids=reserved_ids) if any(
        isinstance(unit, dict) and unit.get("id") == "unit-0-foundations" for unit in view["units"]
    ) else None
    foundation_sections = {section["id"]: section for section in foundation["sections"]} if foundation else {}
    for unit in view["units"]:
        if not isinstance(unit, dict):
            continue
        number = _number(unit.get("number"))
        uid = unit.get("id") if isinstance(unit.get("id"), str) else f"u{len(units) + 1}"
        unit_topic = f"unit-{number}" if number else None
        unit_body = {"blocks": _as_list(unit.get("blocks")), "end": _as_list(unit.get("end"))}
        unit_quiz, _, _ = _published_items(unit_body)
        unit_cards = []
        for index, node in enumerate(glossary_nodes):
            item = _published_definition(node, glossary=True)
            if item and _view_text(_as_dict(node.get("data")).get("unit")) == number:
                unit_cards.append(item)
                used_gloss.add(index)
        sections = []
        for section in (unit.get("sections") if isinstance(unit.get("sections"), list) else []):
            if not isinstance(section, dict):
                continue
            sid = section.get("id") if isinstance(section.get("id"), str) else ""
            snum = _number(section.get("number"))
            if not sid:
                continue
            quiz, cards, _ = _published_items(section)
            if uid == "unit-0-foundations":
                for item in quiz + cards:
                    item["item_id"] = re.sub(r"^/unit0/topics/[0-9]+/",
                                             lambda _: f"/unit-0-foundations/{sid}/", item["item_id"])
            topic_id = sid if uid == "unit-0-foundations" else (f"section-{snum}" if snum else unit_topic)
            cards += [{**item, "origin": "recall"} for item in quiz if item["origin"] == "recall"]
            if uid == "unit-0-foundations" and not (quiz or cards) and sid in foundation_sections:
                base = foundation_sections[sid]
                if _view_text(section.get("title")).strip().casefold() == (base.get("title") or "").strip().casefold():
                    quiz, cards = list(base["quiz"]), list(base["cards"])
            sections.append({
                "id": sid, "number": snum, "title": _view_text(section.get("title")), "topic_id": topic_id,
                "quiz": _tag(quiz, unit_id=uid, section_id=sid, topic_id=topic_id),
                "cards": _tag(cards, unit_id=uid, section_id=sid, topic_id=topic_id),
            })
        units.append({
            "id": uid, "number": number, "title": _view_text(unit.get("title")), "topic_id": unit_topic,
            "sections": sections, "quiz": _tag(unit_quiz, unit_id=uid, topic_id=unit_topic),
            "cards": _tag(unit_cards, unit_id=uid, topic_id=unit_topic),
        })
    root_body = {"front": _as_list(view.get("front")), "back": _as_list(view.get("back")),
                 "appendix": _as_list(view.get("appendix"))}
    course_quiz, _, _ = _published_items(root_body)
    course_cards = [
        item for index, node in enumerate(glossary_nodes) if index not in used_gloss
        for item in [_published_definition(node, glossary=True)] if item
    ]
    syllabus_units = [u for u in units if not is_foundation_unit(u)]
    if course in ("interdisciplinary-knowledge", "communication-business") and not any(
        s["quiz"] for u in syllabus_units for s in u["sections"]
    ) and not any(u["quiz"] for u in syllabus_units):
        return None
    from render_bridge import UNIT0_SPEC
    if course in UNIT0_SPEC and not any(unit["id"] == "unit-0-foundations" for unit in units):
        foundations = _foundation_practice(course, reserved_ids=reserved_ids)
        if foundations:
            units.insert(0, foundations)
    result = {"state": "ready", "course_id": course, "source": "published",
              "learner_view": True, "units": units, "course_quiz": course_quiz,
              "course_cards": course_cards}
    if len(_PUBLISHED_GUIDES) >= 2 * len(COURSES):
        _PUBLISHED_GUIDES.clear()
    _PUBLISHED_GUIDES[course] = (key, result)
    return result


def _number(value):
    return value if isinstance(value, str) else (str(value) if value is not None else None)


def _layout(contract):
    """[(unit index, unit id, unit, [(section index, section id, section)])], learner-view ids.

    Unit ids are ``u<original index + 1>``; section ids follow learner_view's
    ``_assign_ids``: ``s-<number>`` when every number is present and unique,
    otherwise ``s-u<unit position>-<section position>``.
    """
    units = []
    for ui, u in enumerate(_as_list(contract.get("units"))):
        if isinstance(u, dict):
            units.append((ui, u, [(si, s) for si, s in enumerate(u.get("sections") if isinstance(u.get("sections"), list) else []) if isinstance(s, dict)]))
    nums = [_number(s.get("number")) for _, _, secs in units for _, s in secs]
    unique = all(nums) and len(set(nums)) == len(nums)
    out = []
    for upos, (ui, u, secs) in enumerate(units):
        rows = []
        for spos, (si, s) in enumerate(secs):
            sid = ("s-" + re.sub(r"[^0-9A-Za-z]+", "-", _number(s.get("number"))).strip("-")) if unique \
                else f"s-u{upos + 1}-{spos + 1}"
            rows.append((si, sid, s))
        out.append((ui, f"u{ui + 1}", u, rows))
    return out


def _tag(items, **where):
    return [{**item, **{k: v for k, v in where.items() if v}} for item in items]


def _load_contract(course, package, root):
    if isinstance(package, dict):
        return package, "inline", None
    path = Path(package) if package is not None else package_path(course, root)
    if path is None or not path.is_file():
        return None, None, None
    return read_json(path, 32 * 1024 * 1024), path.name, (str(path), path.stat().st_mtime_ns)


def guide(course, *, package=None, root=None) -> dict:
    """Every quiz and flashcard item the course's study guide offers, by unit and section."""
    check_course(course)
    if package is None and root is None:
        published = published_guide(course)
        if published is not None:
            return published
    root = protocol_root(root)
    contract, label, key = _load_contract(course, package, root)
    if not isinstance(contract, dict):
        foundation = _foundation_practice(course) if package is None else None
        if foundation:
            return {"state": "ready", "course_id": course, "source": None, "learner_view": False,
                    "units": [foundation], "course_quiz": [], "course_cards": []}
        return {"state": "not-available", "course_id": course,
                "detail": "This course has no study_package.json in the configured Learning Protocol catalog."}
    module = learner_view_module(root)
    cache_key = (course, key, id(module), package is None) if key else None
    if cache_key and cache_key in _GUIDES:
        return _GUIDES[cache_key]
    texts, view_sections = None, None
    if module is not None:
        try:
            view = module.learner_view(contract)
            texts = module.atom_texts(view)
            view_sections = [[s.get("id") for s in u.get("sections", [])] for u in view.get("units", [])
                             if u.get("id") != "unit-0-foundations"]
        except Exception:
            texts, view_sections = None, None
    layout = _layout(contract)
    glossary = contract.get("glossary") if isinstance(contract.get("glossary"), list) else []
    units, used_gloss = [], set()
    for upos, (ui, uid, u, rows) in enumerate(layout):
        unum = _number(u.get("number"))
        utopic = f"unit-{unum}" if unum else None
        sections = []
        for spos, (si, sid, s) in enumerate(rows):
            if view_sections and upos < len(view_sections) and spos < len(view_sections[upos]):
                sid = view_sections[upos][spos] or sid
            sparts = ("units", ui, "sections", si)
            snum = _number(s.get("number"))
            where = {"unit_id": uid, "section_id": sid, "topic_id": f"section-{snum}" if snum else utopic}
            quiz = _qa_list(s, QUIZ_KEYS + ("self_test",), sparts, texts)
            cards = (_term_list(s.get("definitions"), sparts + ("definitions",), texts, "definition")
                     + [t for k in VOCAB_KEYS for t in _term_list(s.get(k), sparts + (k,), texts, "vocabulary")]
                     + [{**q, "origin": "recall"} for q in quiz if q["origin"] == "recall"])
            sections.append({"id": sid, "number": snum, "title": s.get("title") if isinstance(s.get("title"), str) else "",
                             "topic_id": where["topic_id"], "quiz": _tag(quiz, **where), "cards": _tag(cards, **where)})
        uparts = ("units", ui)
        uquiz = _qa_list(u, SELF_TEST_KEYS + QUIZ_KEYS, uparts, texts)
        ucards = []
        for gi, g in enumerate(glossary):
            gunit = _number(g.get("unit")) if isinstance(g, dict) else None
            if unum and gunit == unum:
                item = _term_item(g, ("glossary", gi), texts, "glossary")
                if item:
                    ucards.append(item)
                    used_gloss.add(gi)
        units.append({"id": uid, "number": unum, "title": u.get("title") if isinstance(u.get("title"), str) else "",
                      "topic_id": utopic, "sections": sections,
                      "quiz": _tag(uquiz, unit_id=uid, topic_id=utopic), "cards": _tag(ucards, unit_id=uid, topic_id=utopic)})
    from render_bridge import UNIT0_ID, UNIT0_SPEC
    reserved_ids = {s["id"] for u in units for s in u["sections"] if s.get("id")}
    inline = contract.get("unit0")
    if isinstance(inline, dict) and isinstance(inline.get("topics"), list) and inline["topics"]:
        foundation = _foundation_practice_from_data(course, inline, reserved_ids=reserved_ids)
    else:
        foundation = _foundation_practice(course, reserved_ids=reserved_ids) if package is None and course in UNIT0_SPEC else None
    if foundation and not any(unit.get("id") == UNIT0_ID for unit in units):
        units.insert(0, foundation)
    course_quiz = _qa_list(contract, ("practice_exam", "diagnostic"), (), texts) \
        if any(isinstance(contract.get(k), list) for k in ("practice_exam", "diagnostic")) else []
    loose = [it for gi, g in enumerate(glossary) if gi not in used_gloss
             for it in [_term_item(g, ("glossary", gi), texts, "glossary")] if it]
    result = {"state": "ready", "course_id": course, "source": label, "learner_view": texts is not None,
              "units": units, "course_quiz": course_quiz, "course_cards": loose}
    if cache_key:
        if len(_GUIDES) >= 2 * len(COURSES):
            _GUIDES.clear()
        _GUIDES[cache_key] = result
    return result


def _dedupe(items):
    seen_ids, seen_text, out = set(), set(), []
    for item in items:
        text = " ".join(item["prompt"].lower().split())
        if item["item_id"] in seen_ids or text in seen_text:
            continue
        seen_ids.add(item["item_id"])
        seen_text.add(text)
        out.append(item)
    return out


def scope_items(index, scope, kind):
    """The guide's items of *kind* (quiz | flashcards) for *scope*, deduplicated, in guide order."""
    check_scope(scope)
    if kind not in KINDS:
        raise ValueError("kind must be quiz or flashcards")
    key = "quiz" if kind == "quiz" else "cards"
    units = index["units"]
    if scope == "course":
        # Preserve existing whole-course quiz order before the supplementary foundations.
        main_units = [unit for unit in units if unit["id"] != "unit-0-foundations"]
        items = [i for u in main_units for s in u["sections"] for i in s[key]] + [i for u in main_units for i in u[key]]
        items += index["course_quiz"] if kind == "quiz" else index["course_cards"]
        items += [i for u in units if u["id"] == "unit-0-foundations" for s in u["sections"] for i in s[key]]
        return _dedupe(items), {"title": "Whole course"}
    level, ident = scope.split(":", 1)
    if level == "unit":
        unit = next((u for u in units if u["id"] == ident), None)
        if unit is None:
            raise ValueError("Unknown unit for this course")
        items = [i for s in unit["sections"] for i in s[key]] + unit[key]
        title = unit["title"] if ident == "unit-0-foundations" else f"Unit {unit['number'] or ident}: {unit['title']}".strip()
        return _dedupe(items), {"title": title, "topic_id": unit["topic_id"]}
    section = next((s for u in units for s in u["sections"] if s["id"] == ident), None)
    if section is None:
        raise ValueError("Unknown section for this course")
    return _dedupe(section[key]), {"title": f"{section['number'] or ident} {section['title']}".strip(),
                                   "topic_id": section["topic_id"]}


def scope_for_topic(index, topic_id):
    """The practice scope that matches a protocol topic id, or None."""
    if not isinstance(index, dict) or index.get("state") != "ready":
        return None
    for unit in index["units"]:
        if unit["topic_id"] == topic_id:
            return f"unit:{unit['id']}"
        for section in unit["sections"]:
            if section["topic_id"] == topic_id:
                return f"section:{section['id']}"
    return None


# -------------------------------------------------------------------- sets

def _read_sets(course):
    with STORE_LOCK:
        data = read_json(sets_path(course), MAX_SETS_BYTES)
    if data is None:
        return {"schema": SET_SCHEMA, "course_id": course, "sets": {}}
    if not isinstance(data, dict) or not isinstance(data.get("sets"), dict):
        raise ValueError(f"{sets_path(course).name} is not a practice-set file")
    return data


def _clean_text(value, name, cap):
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        raise ValueError(f"{name} must be nonempty text of at most {cap} characters")
    return value


def _tutor_items(items):
    if not isinstance(items, list) or not items or len(items) > MAX_ITEMS:
        raise ValueError(f"items must be a list of 1..{MAX_ITEMS} entries")
    out, seen = [], set()
    for raw in items:
        if not isinstance(raw, dict) or set(raw) - ITEM_FIELDS:
            raise ValueError("Unsupported practice item field")
        item = {"prompt": _clean_text(raw.get("prompt"), "prompt", MAX_PROMPT),
                "answer": _clean_text(raw.get("answer"), "answer", MAX_ANSWER), "origin": "tutor"}
        if raw.get("hint") is not None:
            item["hint"] = _clean_text(raw["hint"], "hint", MAX_ANSWER)
        if raw.get("type") is not None:
            item["type"] = _clean_text(raw["type"], "type", 60)
        for key in ("item_id", "topic_id", "artifact_id"):
            value = raw.get(key)
            if value is not None:
                if not isinstance(value, str) or not ID_RE.fullmatch(value):
                    raise ValueError(f"Invalid {key}")
                item[key] = value
        if raw.get("choices") is not None:
            choices = raw["choices"]
            if not isinstance(choices, list) or not 2 <= len(choices) <= 10:
                raise ValueError("choices must be a list of 2..10 options")
            item["choices"] = [_clean_text(c, "choice", 500) for c in choices]
            if raw.get("correct") is None:
                raise ValueError("An item with choices must supply a correct choice index")
        if raw.get("correct") is not None:
            if type(raw["correct"]) is not int or not 0 <= raw["correct"] < len(item.get("choices", [])):
                raise ValueError("correct must index one of the choices")
            item["correct"] = raw["correct"]
        if raw.get("assessment") is not None:
            # Imported here so the practice store can stay usable when the optional richer
            # assessment module is absent; a malformed contract is refused before persistence.
            import assessment
            item["assessment"] = assessment.clean_definition(raw["assessment"], answer=item["answer"])
        item.setdefault("item_id", "tutor:" + hashlib.sha256(item["prompt"].encode("utf-8")).hexdigest()[:16])
        if item["item_id"] in seen:
            raise ValueError("Duplicate item_id in practice items")
        seen.add(item["item_id"])
        out.append(item)
    return out


def _require_learning_answer(item):
    """Refuse a card whose 'prompt' or 'answer' is really internal navigation or job metadata."""
    answer = str(item.get("answer") or "")
    prompt = str(item.get("prompt") or "")
    if _operational_card_text(answer) or _operational_card_text(prompt):
        raise ValueError("A practice answer must teach the idea, not point to an internal record")


def _set_id(course, scope, kind, source, items):
    # Legacy item ids remain stable. An extended item's grading contract is part of
    # its identity, otherwise changing exact-set to proportional credit (or changing
    # a rubric) would falsely answer "already saved".
    identities = []
    for item in items:
        row = [item["item_id"], item["prompt"], item["answer"]]
        if item.get("assessment") is not None:
            row.append(item["assessment"])
        identities.append(row)
    basis = json.dumps([course, scope, kind, source, identities],
                       ensure_ascii=False)
    return "ps-" + hashlib.sha256(basis.encode("utf-8")).hexdigest()[:20]


def save_set(course_id, scope, kind, items=None, source="guide", *, title=None, package=None, root=None, now=None):
    """Save a quiz or flashcard set for a course, unit or section.

    ``source="guide"`` builds the items deterministically from the study guide
    (send no items); ``source="tutor"`` saves the items a tutor wrote. Saving the
    same set twice is idempotent and answers ``already-saved``.
    """
    course = check_course(course_id)
    check_scope(scope)
    if kind not in KINDS:
        raise ValueError("kind must be quiz or flashcards")
    if source not in SOURCES:
        raise ValueError("source must be guide or tutor")
    if title is not None:
        title = _clean_text(title, "title", MAX_TITLE)
    index = guide(course, package=package, root=root)
    meta = {}
    if source == "guide":
        if items is not None:
            raise ValueError("A guide set is built from the study guide; send no items")
        if index["state"] != "ready":
            raise ValueError(index["detail"])
        built, meta = scope_items(index, scope, kind)
        if not built:
            raise ValueError(f"The study guide has no {kind} items for {scope}")
        chosen = [dict(i) for i in built[:MAX_ITEMS]]
    else:
        chosen = _tutor_items(items)
        for item in chosen:
            _require_learning_answer(item)
        if index["state"] == "ready" and scope != "course":
            meta = scope_items(index, scope, kind)[1]
        for item in chosen:
            if meta.get("topic_id"):
                item.setdefault("topic_id", meta["topic_id"])
    for item in chosen:
        item["card_id"] = card_id_for(course, item["item_id"])
    set_id = _set_id(course, scope, kind, source, chosen)
    with STORE_LOCK, lp.write_lock(sets_path(course).with_suffix(".lock")):
        data = _read_sets(course)
        if set_id in data["sets"]:
            return {"status": "already-saved", "set": data["sets"][set_id]}
        if len(data["sets"]) >= 500:
            raise ValueError("This course already holds 500 practice sets")
        label = "Quiz" if kind == "quiz" else "Flashcards"
        record = {"schema": SET_SCHEMA, "set_id": set_id, "course_id": course, "scope": scope, "kind": kind,
                  "source": source, "title": title or f"{label} - {meta.get('title') or scope}",
                  "created_at": iso(as_datetime(now)), "count": len(chosen), "items": chosen}
        if source == "guide":
            record["built_from"] = {"source": index.get("source"), "learner_view": index.get("learner_view")}
        data["sets"][set_id] = record
        atomic_write_json(sets_path(course), data)
    return {"status": "saved", "set": record}


def norm_prompt(text) -> str:
    """A prompt compared the way _dedupe compares it: lower case, single spaces."""
    return " ".join(str(text or "").lower().split())


def deck_index(course_id) -> dict:
    """{kind: {"cards": card ids, "prompts": normalised prompts}} over every saved set of a course.

    The session pack (R16 H4) uses it to leave out what the deck already holds."""
    course = check_course(course_id)
    out = {kind: {"cards": set(), "prompts": set()} for kind in KINDS}
    for pset in _read_sets(course)["sets"].values():
        bucket = out.get(pset.get("kind"))
        if bucket is None:
            continue
        for item in pset.get("items", []):
            if isinstance(item, dict):
                if item.get("card_id"):
                    bucket["cards"].add(item["card_id"])
                bucket["prompts"].add(norm_prompt(item.get("prompt")))
    return out


# An item id the session pack may carry: a guide atom's JSON pointer (shares that atom's
# card schedule), or a pack-made id for a card written from the conversation or an attempt.
PACK_ITEM_RE = re.compile(r"^(/[A-Za-z0-9_.~-]{1,80}){1,12}$|^(session|attempt|tutor):[A-Za-z0-9._-]{1,80}$")
PACK_FIELDS = ITEM_FIELDS | {"origin"}
PACK_ORIGINS = ("covered", "mistake", "weak")
MAX_PACK_ITEMS = 20


def _pack_items(items):
    if not isinstance(items, list) or len(items) > MAX_PACK_ITEMS:
        raise ValueError(f"A session pack holds at most {MAX_PACK_ITEMS} items of each kind")
    out, seen = [], set()
    for raw in items:
        if not isinstance(raw, dict) or set(raw) - PACK_FIELDS:
            raise ValueError("Unsupported practice item field")
        item_id = raw.get("item_id")
        if not isinstance(item_id, str) or not PACK_ITEM_RE.fullmatch(item_id):
            raise ValueError("Invalid item_id")
        if item_id in seen:
            raise ValueError("Duplicate item_id in practice items")
        seen.add(item_id)
        item = {"item_id": item_id, "prompt": _clean_text(raw.get("prompt"), "prompt", MAX_PROMPT),
                "answer": _clean_text(raw.get("answer"), "answer", MAX_ANSWER), "origin": "tutor"}
        if _operational_card_text(item["prompt"]) or _operational_card_text(item["answer"]):
            raise ValueError("A practice answer must teach the idea, not point to a saved-content or tool receipt")
        if raw.get("origin") is not None:
            if raw["origin"] not in PACK_ORIGINS:
                raise ValueError("origin must be covered, mistake or weak")
            item["pack_reason"] = raw["origin"]
        for key in ("hint",):
            if raw.get(key) is not None:
                item[key] = _clean_text(raw[key], key, MAX_ANSWER)
        if raw.get("type") is not None:
            item["type"] = _clean_text(raw["type"], "type", 60)
        for key in ("topic_id", "artifact_id"):
            if raw.get(key) is not None:
                if not isinstance(raw[key], str) or not ID_RE.fullmatch(raw[key]):
                    raise ValueError(f"Invalid {key}")
                item[key] = raw[key]
        if raw.get("choices") is not None:
            choices = raw["choices"]
            if not isinstance(choices, list) or not 2 <= len(choices) <= 10:
                raise ValueError("choices must be a list of 2..10 options")
            item["choices"] = [_clean_text(c, "choice", 500) for c in choices]
        if raw.get("correct") is not None:
            if type(raw["correct"]) is not int or not 0 <= raw["correct"] < len(item.get("choices", [])):
                raise ValueError("correct must index one of the choices")
            item["correct"] = raw["correct"]
        out.append(item)
    return out


def save_pack_set(course_id, scope, kind, items, *, provenance, title=None, now=None) -> dict:
    """Save one kind of an end-of-session pack (R16 H4) as a tutor set with its provenance.

    Items already in the deck for this kind (same card or the same prompt) are left out,
    so a pack never adds a duplicate. Answers ``saved``, ``already-saved`` (this exact set
    exists) or ``nothing-new`` (every item was already in the deck), plus ``skipped``.
    """
    course = check_course(course_id)
    check_scope(scope)
    if kind not in KINDS:
        raise ValueError("kind must be quiz or flashcards")
    if not isinstance(provenance, dict):
        raise ValueError("provenance must be an object")
    chosen = _pack_items(items)
    for item in chosen:
        _require_learning_answer(item)
        item["card_id"] = card_id_for(course, item["item_id"])
    if title is not None:
        title = _clean_text(title, "title", MAX_TITLE)
    with STORE_LOCK, lp.write_lock(sets_path(course).with_suffix(".lock")):
        data = _read_sets(course)
        deck = {"cards": set(), "prompts": set()}
        for pset in data["sets"].values():
            if pset.get("kind") == kind:
                for old in pset.get("items", []):
                    deck["cards"].add(old.get("card_id"))
                    deck["prompts"].add(norm_prompt(old.get("prompt")))
        fresh = [i for i in chosen if i["card_id"] not in deck["cards"] and norm_prompt(i["prompt"]) not in deck["prompts"]]
        skipped = len(chosen) - len(fresh)
        if not fresh:
            return {"status": "nothing-new", "set": None, "skipped": skipped}
        set_id = _set_id(course, scope, kind, "tutor", fresh)
        if set_id in data["sets"]:
            return {"status": "already-saved", "set": data["sets"][set_id], "skipped": skipped}
        if len(data["sets"]) >= 500:
            raise ValueError("This course already holds 500 practice sets")
        label = "Quiz" if kind == "quiz" else "Flashcards"
        moment = as_datetime(now)
        record = {"schema": SET_SCHEMA, "set_id": set_id, "course_id": course, "scope": scope, "kind": kind,
                  "source": "tutor", "title": title or f"{label} - Tutor session {moment.date().isoformat()}",
                  "created_at": iso(moment), "count": len(fresh), "items": fresh,
                  "provenance": {**provenance, "kind": "session-pack"}}
        data["sets"][set_id] = record
        atomic_write_json(sets_path(course), data)
    return {"status": "saved", "set": record, "skipped": skipped}


def _outline(index):
    rows = []
    for unit in index["units"]:
        rows.append({"id": unit["id"], "number": unit["number"], "title": unit["title"],
                     "scope": f"unit:{unit['id']}",
                     "quiz": len(scope_items(index, f"unit:{unit['id']}", "quiz")[0]),
                     "flashcards": len(scope_items(index, f"unit:{unit['id']}", "flashcards")[0]),
                     "sections": [{"id": s["id"], "number": s["number"], "title": s["title"],
                                   "scope": f"section:{s['id']}", "quiz": len(_dedupe(s["quiz"])),
                                   "flashcards": len(_dedupe(s["cards"]))} for s in unit["sections"]]})
    return rows


def _saved_items(pset):
    return [item for item in pset.get("items", []) if isinstance(item, dict)
            and not (pset.get("provenance", {}).get("kind") == "session-pack"
                     and (_operational_card_text(item.get("prompt")) or _operational_card_text(item.get("answer"))))]


def _flashcard_counts(saved, states, moment):
    if states is None:
        return {"due_state": "unavailable", "due_count": None, "due_review_count": None,
                "new_card_count": None, "flashcard_count": None}
    cards = {item["card_id"] for pset in saved if pset.get("kind") == "flashcards"
             for item in _saved_items(pset) if item.get("card_id")}
    new = sum(card not in states for card in cards)
    reviews = sum(card in states and public_state(states[card], moment)["due"] for card in cards)
    return {"due_state": "ready", "due_count": new + reviews, "due_review_count": reviews,
            "new_card_count": new, "flashcard_count": len(cards)}


def flashcard_due(course_id, scope=None, *, now=None) -> dict:
    """Count distinct saved flashcards using the same scope and schedule as Practice."""
    course = check_course(course_id)
    if scope is not None:
        check_scope(scope)
    try:
        with STORE_LOCK:
            saved = [pset for pset in _read_sets(course)["sets"].values()
                     if scope in (None, "course") or pset.get("scope") == scope]
            return _flashcard_counts(saved, card_states(course), as_datetime(now))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return {**_flashcard_counts([], None, None), "detail": type(exc).__name__}


def list_sets(course_id, scope=None, *, package=None, root=None, now=None) -> dict:
    """Saved sets for a course (one scope, or all), each item with its card schedule, plus what the guide offers."""
    course = check_course(course_id)
    if scope is not None:
        check_scope(scope)
    moment = as_datetime(now)
    with STORE_LOCK:
        try:
            states = card_states(course)
        except (OSError, ValueError, TypeError, KeyError):
            states = None
        try:
            all_saved = list(_read_sets(course)["sets"].values())
        except (OSError, ValueError, TypeError, KeyError):
            all_saved, states = [], None
    saved = [s for s in all_saved if scope is None or s.get("scope") == scope]
    saved.sort(key=lambda s: (s.get("created_at", ""), s.get("set_id", "")))
    sets = []
    for pset in saved:
        raw_items = _saved_items(pset)
        if not raw_items:
            continue
        items = [{**i, "schedule": public_state(states.get(i.get("card_id")), moment)
                 if states is not None else {"status": "unknown", "due": None}} for i in raw_items]
        sets.append({**pset, "items": items, "count": len(items),
                     "due": sum(1 for i in items if i["schedule"]["due"])})
    index = guide(course, package=package, root=root)
    counts = _flashcard_counts(all_saved if scope in (None, "course") else saved, states, moment)
    result = {"course_id": course, "scope": scope, "sets": sets, "available": [], **counts,
              "guide": {"state": index["state"], "detail": index.get("detail"),
                        "learner_view": index.get("learner_view", False)}}
    if index["state"] == "ready":
        target = scope or "course"
        for kind in KINDS:
            built, meta = scope_items(index, target, kind)
            result["available"].append({"scope": target, "kind": kind, "source": "guide",
                                        "count": len(built), "title": meta["title"]})
        result["guide"]["outline"] = _outline(index)
    return result



# ------------------------------------------------------------- SM-2 cards

def sm2(state, quality, moment) -> dict:
    """Next schedule after one review graded *quality* (0..5); same rule as review_scheduler.grade_item."""
    state = state or {}
    ease = float(state.get("ease", 2.5))
    reps = int(state.get("repetitions", 0))
    interval = int(state.get("interval_days", 0))
    lapses = int(state.get("lapses", 0))
    if quality < 3:
        reps, interval, lapses = 0, 1, lapses + 1
    else:
        interval = 1 if reps == 0 else 3 if reps == 1 else max(1, int(round(interval * ease)))
        reps += 1
    ease = max(1.3, ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
    return {"ease": round(ease, 3), "repetitions": reps, "interval_days": interval, "lapses": lapses,
            "reviews": int(state.get("reviews", 0)) + 1, "last_grade": quality,
            "reviewed_at": iso(moment), "due_at": iso(moment + timedelta(days=interval))}


def public_state(state, moment) -> dict:
    if not state:
        return {"status": "new", "due": True, "due_at": None, "interval_days": 0, "repetitions": 0,
                "ease": 2.5, "lapses": 0, "reviews": 0}
    due_epoch = study_timer.parse_iso(state.get("due_at"))
    return {"status": "review" if int(state.get("repetitions", 0)) >= 2 else "learning",
            "due": due_epoch is not None and due_epoch <= moment.timestamp(),
            **{k: state.get(k) for k in ("due_at", "interval_days", "repetitions", "ease", "lapses",
                                         "reviews", "last_grade", "reviewed_at")}}


def card_events(course=None) -> list:
    rows = read_jsonl(cards_path(), MAX_CARDS_BYTES)
    for row in rows:
        if not isinstance(row, dict) or row.get("schema") != CARD_SCHEMA:
            raise ValueError("cards.jsonl contains an unsupported record")
    return [r for r in rows if course is None or r.get("course_id") == course]


def card_states(course=None) -> dict:
    """{card_id: latest review event} -- the replay of the append-only log."""
    return {row["card_id"]: row for row in card_events(course)}


def _grade(value) -> int:
    if type(value) is int and 0 <= value <= 5:
        return value
    if isinstance(value, str) and value.strip().lower() in GRADE_WORDS:
        return GRADE_WORDS[value.strip().lower()]
    raise ValueError("grade must be 0..5 or one of again, hard, good, easy, pass, partial, fail")


def find_card(card_id, set_id=None):
    """(course, set, item) holding *card_id*: in the set *set_id* when given, else the first saved set.

    A section's recall items are in its quiz AND its flashcards under one card id, so the first set
    found is not always the one the learner answered in (R17 K5)."""
    for course in COURSES:
        for pset in _read_sets(course)["sets"].values():
            if set_id is not None and pset.get("set_id") != set_id:
                continue
            for item in pset.get("items", []):
                if item.get("card_id") == card_id:
                    return course, pset, item
    raise KeyError("Unknown practice card")


def review(card_id, grade, *, set_id=None, now=None) -> dict:
    """Record one review of a card (a quiz answer or a flashcard) and return its next schedule.

    *set_id* names the set it was answered in; the review is then filed under that set's kind."""
    if not isinstance(card_id, str) or not CARD_RE.fullmatch(card_id):
        raise ValueError("Invalid card id")
    if set_id is not None and (not isinstance(set_id, str) or not SET_RE.fullmatch(set_id)):
        raise ValueError("Invalid set id")
    quality = _grade(grade)
    moment = as_datetime(now)
    course, pset, item = find_card(card_id, set_id)
    state = sm2(card_states(course).get(card_id), quality, moment)
    event = {"schema": CARD_SCHEMA, "event_id": "cr-" + uuid.uuid4().hex[:16], "card_id": card_id,
             "course_id": course, "set_id": pset["set_id"], "kind": pset["kind"], "scope": pset["scope"],
             "item_id": item["item_id"], "artifact_id": item.get("artifact_id"), "topic_id": item.get("topic_id"),
             "origin": item.get("origin"), "grade": quality,
             "result": "pass" if quality >= 3 else ("partial" if quality == 2 else "fail"), **state}
    append_jsonl(cards_path(), event)
    return {"status": "reviewed", "card_id": card_id, "result": event["result"],
            "schedule": public_state(event, moment), "event_id": event["event_id"]}


def topic_summary(course, *, now=None, kind=None, attempts=()) -> dict:
    """{topic_id or None: reviews, lapses, misses per item, due reviewed cards, last review} for the engine.

    *kind* (quiz | flashcards) keeps only reviews made from sets of that kind.
    *attempts* supplies protocol evidence for the advisory readiness signal. Card reviews
    carry neither learner confirmation nor assistance, so they don't count as independent checks.
    """
    from tutor_engine import topic_readiness

    moment = as_datetime(now)
    attempts = tuple(attempts or ())
    out, latest = {}, {}
    for event in card_events(course):
        latest[event["card_id"]] = event
        if kind is not None and event.get("kind") != kind:
            continue
        row = out.setdefault(event.get("topic_id"), {"reviews": 0, "lapses": 0, "misses": {}, "event_ids": [],
                                                     "card_ids": [], "due_cards": [], "last_reviewed_at": None})
        row["reviews"] += 1
        if int(event.get("grade", 5)) < 3:
            row["lapses"] += 1
            row["misses"][event["item_id"]] = row["misses"].get(event["item_id"], 0) + 1
        row["event_ids"].append(event.get("event_id"))
        if event["card_id"] not in row["card_ids"]:
            row["card_ids"].append(event["card_id"])
        if (row["last_reviewed_at"] or "") < (event.get("reviewed_at") or ""):
            row["last_reviewed_at"] = event.get("reviewed_at")
    by_topic = {}
    for attempt in attempts or ():
        if isinstance(attempt, dict) and isinstance(attempt.get("topic_id"), str) and attempt["topic_id"].strip():
            by_topic.setdefault(attempt["topic_id"], []).append(attempt)
    for topic_id in by_topic:
        out.setdefault(topic_id, {"reviews": 0, "lapses": 0, "misses": {}, "event_ids": [],
                                  "card_ids": [], "due_cards": [], "last_reviewed_at": None})
    for topic_id, row in out.items():
        row["readiness"] = topic_readiness(attempts, topic_id=topic_id, course_id=course)
        for card in row["card_ids"]:
            due = study_timer.parse_iso(latest[card].get("due_at"))
            if due is not None and due <= moment.timestamp():
                row["due_cards"].append(card)
    return out


# ------------------------------------------------------- mixed practice (R17 K10 G3)

MIX_SCOPE = "mix"
MIX_SIZE = 12
MIX_MIN, MIX_MAX = 4, 30
MIX_KEEP = 20          # newest mixed rounds kept in the sets file; their reviews stay in cards.jsonl
MIX_DUE_WEIGHT = 0.5   # what a topic's share of due reviews adds to its weak score
MIX_POLICY = ("interleaving-policy.md: only topics already practised on their own; no two neighbours from "
              "one topic; more items from weak topics and due reviews; deterministic, no random variety")


class _GuideTopics:
    """A stand-in hub for ``tutor_engine.assess_course``: the guide's topics and no learning record, so
    each topic is scored from the practice store alone (quiz answers, flashcard reviews, study time)."""

    def __init__(self, topics):
        self.topics = topics

    def resume(self, course):
        return {"course": {"id": course, "topics": self.topics}}


def _mix_pool(course, index, *, syllabus_only=False):
    """{topic_id: {"title", "items"}}: the guide's quiz items per section (else unit) topic, plus the quiz
    items of saved sets that name one of those topics; one item per card."""
    pool, seen = {}, set()

    def add(topic, title, item):
        card = item.get("card_id") or card_id_for(course, item["item_id"])
        if not topic or card in seen:
            return
        seen.add(card)
        pool.setdefault(topic, {"title": title, "items": []})["items"].append({**item, "card_id": card, "topic_id": topic})

    for unit in index["units"]:
        if syllabus_only and is_foundation_unit(unit):
            continue
        for section in unit["sections"]:
            for item in _dedupe(section["quiz"]):
                add(item.get("topic_id"), section["title"] or section["number"] or "", item)
        for item in _dedupe(unit["quiz"]):
            add(item.get("topic_id"), unit["title"] or unit["number"] or "", item)
    for pset in _read_sets(course)["sets"].values():
        if pset.get("kind") == "quiz" and pset.get("scope") != MIX_SCOPE:
            for item in pset.get("items", []):
                if isinstance(item, dict) and item.get("item_id") and item.get("topic_id") in pool:
                    add(item["topic_id"], pool[item["topic_id"]]["title"], item)
    return pool


def _mix_scores(course, pool, hub, moment) -> dict:
    """{topic_id: tutor_engine weak score} for every topic with evidence (the engine's "touched" rows):
    the guide's topics scored from the practice store, then the learning record's topics when *hub* is
    given, which win. A topic missing here has not been practised yet."""
    import tutor_engine  # here, not at the top: tutor_engine imports this module
    cfg, _ = tutor_engine.load_config()
    sources = [_GuideTopics([{"id": topic, "title": row["title"]} for topic, row in pool.items()])]
    if hub is not None:
        sources.append(hub)
    scores = {}
    for source in sources:
        for row in tutor_engine.assess_course(source, course, cfg, moment)["topics"]:
            scores[row["topic_id"]] = row["score"]
    return scores


def mixed_eligibility(course_id, *, hub=None, now=None) -> dict:
    """Read the same mixed-practice prerequisites used to start a timed paper."""
    course = check_course(course_id)
    index = guide(course)
    if index["state"] != "ready":
        return {"status": "unavailable", "practised_topics": None, "needed": 2}
    pool = _mix_pool(course, index, syllabus_only=True)
    scores = _mix_scores(course, pool, hub, as_datetime(now))
    count = sum(topic in scores for topic in pool)
    return {"status": "ready" if count >= 2 else "not-enough-practice", "practised_topics": count, "needed": 2}


def _mix_queue(items, states, moment):
    """(items in draw order, due reviews): due reviews first (the longest overdue first), then never-seen
    items, then the rest (the soonest due first)."""
    def due_at(item):
        return study_timer.parse_iso((states.get(item["card_id"]) or {}).get("due_at")) or 0.0
    rows = [(public_state(states.get(i["card_id"]), moment), i) for i in items]
    due = sorted((i for s, i in rows if s["due"] and s["status"] != "new"), key=due_at)
    fresh = [i for s, i in rows if s["status"] == "new"]
    later = sorted((i for s, i in rows if not s["due"]), key=due_at)
    return due + fresh + later, len(due)


def _mix_quotas(weights, sizes, n) -> dict:
    """Items per topic: one each first (heaviest first), then one at a time by weight (D'Hondt). Each topic
    is capped at its item count and at half the round rounded up, so the round can always alternate."""
    total = min(n, sum(sizes.values()))
    while total and sum(min(s, (total + 1) // 2) for s in sizes.values()) < total:
        total -= 1
    cap = {t: min(s, (total + 1) // 2) for t, s in sizes.items()}
    order = sorted(weights, key=lambda t: (-weights[t], t))
    quota = {t: (1 if i < total else 0) for i, t in enumerate(order)}
    for _ in range(total - sum(quota.values())):
        room = [t for t in order if quota[t] < cap[t]]
        best = max(room, key=lambda t: (weights[t] / (quota[t] + 1), -order.index(t)))
        quota[best] += 1
    return quota


def _interleave(queues, quota, weights) -> list:
    """Each slot takes the topic with the most items still to place that is not the previous one (ties:
    the heavier topic). With every quota at most half the round, rounded up, no topic comes twice in a row."""
    left, taken, out, prev = dict(quota), {t: 0 for t in quota}, [], None
    rank = sorted(quota, key=lambda t: (-weights[t], t))
    while any(left.values()):
        options = [t for t in rank if left[t] and t != prev] or [t for t in rank if left[t]]
        pick = max(options, key=lambda t: (left[t], -rank.index(t)))
        out.append(queues[pick][taken[pick]])
        taken[pick] += 1
        left[pick] -= 1
        prev = pick
    return out


def mixed_set(course_id, n=MIX_SIZE, now=None, *, hub=None, package=None, root=None, syllabus_only=False) -> dict:
    """One interleaved quiz round across topics, saved as a ``mix`` set (R17 K10 G3).

    G4 (the timed mock exam) reuses this draw: call it with the paper's size and take ``set["items"]``.
    The draw follows learning-protocol/skills/spaced-repetition-planner/references/interleaving-policy.md:

    * only topics already practised on their own (blocked practice first): a topic with no review and no
      learning-record evidence is left out, and fewer than two practised topics answers
      ``{"status": "not-enough-practice", "set": None, "practised_topics": k}`` and saves nothing;
    * the items are quiz items of their topic (the guide's section or unit quiz, or a saved quiz item that
      names the topic), mixed so the learner has to tell the topics apart; nothing is random;
    * a topic weighs its ``tutor_engine`` weak score (scored from the practice store, and from the learning
      record when *hub* is given) plus ``MIX_DUE_WEIGHT`` x its share of due reviews;
    * every practised topic gets one item, then more go by weight, capped at half the round so neighbours
      always differ; inside a topic, due reviews (the longest overdue first) come before new items.

    The round is saved under scope ``mix`` (kind ``quiz``, source ``mix``, title "Mixed practice"; the
    newest ``MIX_KEEP`` are kept). ``review(card_id, grade, set_id=<the mix set id>)`` files each answer
    under it, and the engine counts it as a quiz answer of the item's own topic (K5 B8). Each item carries
    ``topic_id`` and ``topic_title``. The same draw saved twice answers ``already-saved``.
    Returns ``{"status": "saved" | "already-saved", "set": <record>, "topics": [per-topic weights]}``.
    """
    course = check_course(course_id)
    if type(n) is not int or not MIX_MIN <= n <= MIX_MAX:
        raise ValueError(f"n must be a whole number from {MIX_MIN} to {MIX_MAX}")
    moment = as_datetime(now)
    index = guide(course, package=package, root=root)
    if index["state"] != "ready":
        raise ValueError(index["detail"])
    pool = _mix_pool(course, index, syllabus_only=syllabus_only)
    scores = _mix_scores(course, pool, hub, moment)
    practised = [topic for topic in pool if topic in scores]
    if len(practised) < 2:
        return {"status": "not-enough-practice", "set": None, "practised_topics": len(practised), "needed": 2,
                "policy": MIX_POLICY}
    states = card_states(course)
    queues, weights, topics = {}, {}, {}
    for topic in practised:
        queues[topic], due = _mix_queue(pool[topic]["items"], states, moment)
        weights[topic] = max(0.01, float(scores[topic]) + MIX_DUE_WEIGHT * due / len(queues[topic]))
        topics[topic] = {"topic_id": topic, "title": pool[topic]["title"], "score": scores[topic], "due": due,
                         "weight": round(weights[topic], 3)}
    quota = _mix_quotas(weights, {t: len(q) for t, q in queues.items()}, n)
    for topic, row in topics.items():
        row["count"] = quota[topic]
    chosen = [{**item, "topic_title": topics[item["topic_id"]]["title"]} for item in _interleave(queues, quota, weights)]
    set_id = _set_id(course, MIX_SCOPE, "quiz", "mix", chosen)
    with STORE_LOCK, lp.write_lock(sets_path(course).with_suffix(".lock")):
        data = _read_sets(course)
        if set_id in data["sets"]:
            return {"status": "already-saved", "set": data["sets"][set_id], "topics": list(topics.values())}
        mixes = sorted((s for s in data["sets"].values() if s.get("scope") == MIX_SCOPE),
                       key=lambda s: (s.get("created_at", ""), s.get("set_id", "")))
        for old in mixes[:max(0, len(mixes) - MIX_KEEP + 1)]:
            del data["sets"][old["set_id"]]
        if len(data["sets"]) >= 500:
            raise ValueError("This course already holds 500 practice sets")
        record = {"schema": SET_SCHEMA, "set_id": set_id, "course_id": course, "scope": MIX_SCOPE, "kind": "quiz",
                  "source": "mix", "title": "Mixed practice", "created_at": iso(moment), "count": len(chosen),
                  "items": chosen, "mix": {"topics": list(topics.values()), "policy": MIX_POLICY}}
        data["sets"][set_id] = record
        atomic_write_json(sets_path(course), data)
    return {"status": "saved", "set": record, "topics": list(topics.values())}


# ---------------------------------------- exam-sheet step practice (R17 K11 G6)

STEPS_SCOPE = "steps"   # not a practice scope: a steps set never lists among "Your saved sets" (the UI's isScope)
STEPS_KIND = "steps"    # the engine reads quiz and flashcard reviews only, and the deck, the session pack and
                        # mixed practice take quiz/flashcard sets only, so a step never turns up out of its example
STEPS_SCHEMA = "learning-hub.steps-fade/v1"
STEPS_HISTORY = 20      # pass outcomes kept per example
MAX_STEPS_BYTES = 2 * 1024 * 1024
SECTION_ID_RE = re.compile(rf"^{_SECTION_PART}$")


def steps_path() -> Path:
    """``<app data>/tutor/steps.json``: the fade level and the open pass of every practised worked example."""
    return tutor_root() / "steps.json"


def _read_steps():
    data = read_json(steps_path(), MAX_STEPS_BYTES)
    if data is None:
        return {"schema": STEPS_SCHEMA, "courses": {}}
    if not isinstance(data, dict) or not isinstance(data.get("courses"), dict):
        raise ValueError(f"{steps_path().name} is not a step-practice file")
    return data


def fade_counts(fade, total) -> dict:
    """How a pass at fade level *fade* splits *total* steps: the first ``shown`` are given, the last ``asked``
    are written by the learner. At least one step is asked and at most every step."""
    asked = max(1, min(int(fade), total))
    return {"asked": asked, "shown": total - asked, "total": total}


def start_steps(course_id, section_id, *, now=None) -> dict:
    """Start one pass of a guide section's worked example, faded from the end (R17 K11 G6).

    The example and its steps are ``explainer.section_steps(course, section_id)``'s (the ONE step extraction,
    ``explainer.ordered_steps``); each step is a card whose ``item_id`` is its JSON pointer in the study package.
    They are saved once as a set of kind and scope ``steps`` (``answer`` = what goes on the exam sheet, ``prompt``
    = why). The example's fade level (1 at first) says how many steps, counted from the end, the learner writes;
    starting opens a new pass over exactly those steps (an unfinished pass is dropped).
    Returns ``{"status": "ready", "set", "fade": {asked, shown, total, passes, misses}, "asked": [card ids]}``,
    or ``{"status": "no-example", "set": None, ...}`` when the section has no worked example with 2+ steps.
    A section the guide does not have raises ``ValueError``."""
    import explainer  # lazy: explainer imports this module lazily too
    course = check_course(course_id)
    if not isinstance(section_id, str) or not SECTION_ID_RE.fullmatch(section_id):
        raise ValueError("section_id must be a study-guide section id such as s-1-2")
    spec = explainer.section_steps(course, section_id)
    if not spec or spec.get("source") != "worked-example" or len(spec.get("steps") or []) < 2:
        return {"status": "no-example", "set": None, "section_id": section_id}
    index = guide(course)
    section = next((s for u in index["units"] for s in u["sections"] if s["id"] == spec["section_id"]), None) \
        if index.get("state") == "ready" else None
    items = []
    for step in spec["steps"]:
        # work/format/reason are the step as extracted; prompt/answer make the card readable on its own, because a
        # missed card can come back elsewhere (the session pack offers every recently missed card as a mistake).
        work = step["work"][:MAX_ANSWER - 2]
        item = {"item_id": step["pointer"], "origin": "worked-example", "n": step["n"], "format": step["format"],
                "work": work, "reason": step["reason"][:MAX_PROMPT // 2],
                "prompt": f"Write step {step['n']} of the worked example \u201c{spec['title'][:300]}\u201d"
                          + (f": {step['reason'][:MAX_PROMPT // 2]}" if step["reason"] else "."),
                "answer": f"${work}$" if step["format"] == "math" else work,
                "section_id": spec["section_id"], "card_id": card_id_for(course, step["pointer"])}
        if section and section.get("topic_id"):
            item["topic_id"] = section["topic_id"]
        items.append(item)
    moment = as_datetime(now)
    set_id = _set_id(course, STEPS_SCOPE, STEPS_KIND, "guide", items)
    with STORE_LOCK, lp.write_lock(sets_path(course).with_suffix(".lock")):
        data = _read_sets(course)
        record = data["sets"].get(set_id)
        if record is None:
            for old in [s for s in data["sets"].values() if s.get("scope") == STEPS_SCOPE
                        and (s.get("steps") or {}).get("pointer") == spec["pointer"]]:
                del data["sets"][old["set_id"]]  # the guide's text changed: one steps set per example
            if len(data["sets"]) >= 500:
                raise ValueError("This course already holds 500 practice sets")
            record = {"schema": SET_SCHEMA, "set_id": set_id, "course_id": course, "scope": STEPS_SCOPE,
                      "kind": STEPS_KIND, "source": "guide", "title": spec["title"][:MAX_TITLE],
                      "created_at": iso(moment), "count": len(items), "items": items,
                      "steps": {k: spec.get(k) for k in ("section_id", "section_title", "pointer", "question", "knowns",
                                                         "answer", "exam_tip")}}
            data["sets"][set_id] = record
            atomic_write_json(sets_path(course), data)
        state = _read_steps()
        entry = state["courses"].setdefault(course, {}).setdefault(
            spec["pointer"], {"fade": 1, "passes": 0, "misses": 0, "history": []})
        counts = fade_counts(entry.get("fade", 1), len(items))
        asked = [i["card_id"] for i in items[counts["shown"]:]]
        entry.update({"fade": counts["asked"], "set_id": set_id,
                      "open": {"asked": asked, "grades": {}, "started_at": iso(moment)}})
        atomic_write_json(steps_path(), state)
    states = card_states(course)
    shown = {**record, "items": [{**i, "schedule": public_state(states.get(i["card_id"]), moment)} for i in record["items"]]}
    return {"status": "ready", "set": shown, "asked": asked,
            "fade": {**counts, "passes": entry.get("passes", 0), "misses": entry.get("misses", 0)}}


def answer_step(set_id, card_id, grade, *, now=None) -> dict:
    """Grade ONE written step of the open pass: a card review filed under the steps set (K5 B8), then, after the
    pass's last step, its outcome. Steps are answered one at a time, in order. Every step graded 3 or more
    (Hard, Good, Easy) is a clean pass and the next pass asks one more step; any lower grade is a miss and the
    next pass asks one step fewer (never below one, never above all of them).
    Returns ``review()``'s answer plus ``"pass"``: ``{"done": False, "left": k}`` mid-pass, else
    ``{"done": True, "result": "pass" | "miss", "asked", "right", "next": fade_counts(...), "solved"}``."""
    if not isinstance(set_id, str) or not SET_RE.fullmatch(set_id):
        raise ValueError("Invalid set id")
    if not isinstance(card_id, str) or not CARD_RE.fullmatch(card_id):
        raise ValueError("Invalid card id")
    quality = _grade(grade)
    moment = as_datetime(now)
    with STORE_LOCK:
        course, pset, _item = find_card(card_id, set_id)
        if pset.get("kind") != STEPS_KIND:
            raise ValueError("This set is not a step practice")
        state = _read_steps()
        entry = state["courses"].get(course, {}).get((pset.get("steps") or {}).get("pointer"))
        current = entry.get("open") if isinstance(entry, dict) and entry.get("set_id") == set_id else None
        if not current:
            raise ValueError("Start the step practice first: no pass of this worked example is open")
        waiting = [c for c in current["asked"] if c not in current["grades"]]
        if not waiting or waiting[0] != card_id:
            raise ValueError("This is not the next step of this pass: write the steps one at a time, in order")
        out = review(card_id, quality, set_id=set_id, now=moment)
        current["grades"][card_id] = quality
        if len(waiting) > 1:
            result = {"done": False, "left": len(waiting) - 1}
        else:
            total, fade = len(pset["items"]), len(current["asked"])
            right = sum(1 for g in current["grades"].values() if g >= 3)
            clean = right == fade
            after = fade_counts(fade + 1 if clean else fade - 1, total)
            entry["fade"] = after["asked"]
            entry["passes" if clean else "misses"] = entry.get("passes" if clean else "misses", 0) + 1
            entry["history"] = (entry.get("history", []) + [{"at": iso(moment), "asked": fade, "right": right,
                                                             "result": "pass" if clean else "miss"}])[-STEPS_HISTORY:]
            entry["open"] = None
            result = {"done": True, "result": "pass" if clean else "miss", "asked": fade, "right": right,
                      "next": after, "solved": clean and fade == total}
        atomic_write_json(steps_path(), state)
    return {**out, "pass": result}


# ---------------------------------------------- due forecast (R17 K13 G8, plan.py)

FORECAST_MAX_DAYS = 400
FORECAST_GRADE = 4      # "good": a forecast assumes each due review is answered right on its day


def local_day(epoch):
    """The local calendar date of an instant: the day the study ledger and the learner count in."""
    return datetime.fromtimestamp(epoch).date()


def due_forecast(course_id, days, *, now=None, learn=None, grade=FORECAST_GRADE) -> dict:
    """Reviews per local day for *days* days (day 0 = today), by replaying ``sm2`` on every scheduled card.

    The exam-date planner (plan.py) reads this; nothing is written. A card is reviewed on its due day
    at *grade* and is then due again after its next SM-2 interval; a card already overdue is reviewed
    today and counted in ``overdue``. *learn* maps a day offset to the card ids first studied that day:
    studying them is not a review, their later reviews are. A card never reviewed and not in *learn*
    is new, not due. Returns ``{"days": [reviews per day], "overdue": n, "cards": n scheduled}``.
    """
    course = check_course(course_id)
    if type(days) is not int or not 1 <= days <= FORECAST_MAX_DAYS:
        raise ValueError(f"days must be a whole number from 1 to {FORECAST_MAX_DAYS}")
    quality = _grade(grade)
    moment = as_datetime(now)
    today = local_day(moment.timestamp())

    def offset(epoch):
        return (local_day(epoch) - today).days

    def at(day):  # review time on a day: local noon (so +n days lands n dates later regardless of time-of-day or DST)
        when = today + timedelta(days=day)
        return datetime(when.year, when.month, when.day, 12).astimezone(timezone.utc)

    states = card_states(course)
    counts, overdue, starts = [0] * days, 0, []
    for state in states.values():
        due = study_timer.parse_iso(state.get("due_at"))
        if due is None:
            continue
        day = offset(due)
        if day < 0:
            overdue += 1
            day = 0
        starts.append((day, state))
    for day, cards in sorted((learn or {}).items()):
        if type(day) is not int or not 0 <= day < days:
            raise ValueError("learn days must fall inside the forecast")
        for card in dict.fromkeys(cards):
            if card not in states:
                state = sm2(None, quality, at(day))
                first_due = offset(study_timer.parse_iso(state["due_at"]))
                if first_due < days:
                    starts.append((first_due, state))
    for day, state in starts:
        while day < days:
            counts[day] += 1
            state = sm2(state, quality, at(day))
            day = max(day + 1, offset(study_timer.parse_iso(state["due_at"])))
    return {"days": counts, "overdue": overdue, "cards": len(starts)}


# ------------------------------------------------------------------ Syntea exam-prep bank

EXAM_PREP_SCHEMA = "learning-hub.exam-prep/v1"


def exam_prep_path(course: str) -> Path:
    return tutor_root() / "exam_prep" / f"{check_course(course)}.json"


def _read_exam_prep(course: str) -> dict:
    path = exam_prep_path(course)
    if not path.is_file():
        return {"schema": EXAM_PREP_SCHEMA, "course_id": course, "has_syntea_data": False,
                "meta": {}, "units": [], "sections": [], "items": {}}
    data = read_json(path, 16 * 1024 * 1024)
    if not isinstance(data, dict):
        return {"schema": EXAM_PREP_SCHEMA, "course_id": course, "has_syntea_data": False,
                "meta": {}, "units": [], "items": {}}
    data.setdefault("items", {})
    data.setdefault("units", [])
    data.setdefault("meta", {})
    return data


_PROBE_TIERS = ("tier_0_fail", "tier_1_partial", "tier_2_full")


def _clean_probe_evidence(raw) -> list[dict]:
    """Keep Syntea's graded sample answers (one per tier) for an open question, bounded in size."""
    if not isinstance(raw, list):
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        tier = str(entry.get("tier") or "")
        if tier not in _PROBE_TIERS or tier in seen:
            continue
        seen.add(tier)

        def _num(key):
            value = entry.get(key)
            return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None

        out.append({
            "tier": tier,
            "submitted_answer": str(entry.get("submitted_answer") or "")[:1500],
            "syntea_feedback": str(entry.get("syntea_feedback") or "")[:1500],
            "score_pct": _num("score_pct"),
            "points_earned": _num("points_earned"),
            "max_points": _num("max_points"),
        })
    return sorted(out, key=lambda e: _PROBE_TIERS.index(e["tier"]))


def upsert_syntea_course_bank(course_id: str, items: list[dict], exam_prep_meta: dict, units: list[dict] | None = None, sections: list[dict] | None = None, *, now=None) -> dict:
    """Idempotently upsert Syntea-extracted questions and rubrics into the course exam-prep bank."""
    course = check_course(course_id)
    moment = iso(as_datetime(now))
    inserted = 0
    updated = 0
    preserved_progress = 0
    rubrics_loaded = 0

    with STORE_LOCK:
        store = _read_exam_prep(course)
        existing = store["items"]
        for raw in items:
            qid = str(raw.get("question_id") or "").strip()
            if not qid:
                continue
            key = f"syntea:{course}:{qid}"
            prev = existing.get(key)
            progress = prev.get("learner_progress") if isinstance(prev, dict) else None
            if prev is None:
                inserted += 1
            else:
                updated += 1
                if progress:
                    preserved_progress += 1
            rubric = raw.get("open_ended_rubric")
            if isinstance(rubric, dict):
                rubrics_loaded += 1
                rubric = {
                    "answer_format_blueprint": str(rubric.get("answer_format_blueprint") or "")[:2000],
                    "desired_output_hint": str(rubric.get("desired_output_hint") or "")[:1200],
                    "what_to_include": list(rubric.get("what_to_include") or [])[:12],
                    "what_to_avoid": list(rubric.get("what_to_avoid") or [])[:12],
                    "common_fail_traps": list(rubric.get("common_fail_traps") or [])[:12],
                    "required_keywords": list(rubric.get("required_keywords") or [])[:20],
                    "model_answer": str(rubric.get("model_answer") or "")[:4000],
                    "probe_evidence": _clean_probe_evidence(rubric.get("probe_evidence")),
                }
            record = {
                "id": key,
                "question_id": qid,
                "syntea_id": str(raw.get("syntea_id") or qid),
                "card_id": card_id_for(course, key),
                "question_type": raw.get("question_type", "mcq"),
                "stem": str(raw.get("stem") or ""),
                "options": list(raw.get("options") or []),
                "correct_answer": raw.get("correct_answer"),
                "hint": str(raw.get("hint") or ""),
                "explanation": str(raw.get("explanation") or ""),
                "max_points": int(raw.get("max_points") or (6 if raw.get("question_type") == "open_ended" else 3)),
                "source_modes": list(raw.get("source_modes") or []),
                "appearance_count": int(raw.get("appearance_count") or 1),
                "frequency_rate": float(raw.get("frequency_rate") or 0.0),
                "difficulty_score": float(raw.get("difficulty_score") or 0.0),
                "difficulty_tier": str(raw.get("difficulty_tier") or "medium"),
                "unit_id": str(raw.get("unit_id") or "Unit 1"),
                "cycle_id": raw.get("cycle_id"),
                "coursebook_section": str(raw.get("coursebook_section") or ""),
                "page_refs": list(raw.get("page_refs") or []),
                "guide_section_id": str(raw.get("guide_section_id") or ""),
                "guide_section_number": str(raw.get("guide_section_number") or ""),
                "guide_section_title": str(raw.get("guide_section_title") or ""),
                "guide_formula_name": str(raw.get("guide_formula_name") or ""),
                "guide_formula_expression": str(raw.get("guide_formula_expression") or ""),
                "highlight_query": str(raw.get("highlight_query") or ""),
                "where_to_find": str(raw.get("where_to_find") or ""),
                "open_ended_rubric": rubric,
                "updated_at": moment,
            }
            if progress is not None:
                record["learner_progress"] = progress
            existing[key] = record

        store["schema"] = EXAM_PREP_SCHEMA
        store["course_id"] = course
        store["has_syntea_data"] = True
        store["updated_at"] = moment
        store["meta"] = dict(exam_prep_meta or {})
        if units is not None:
            store["units"] = list(units)
        if sections is not None:
            store["sections"] = list(sections)
        atomic_write_json(exam_prep_path(course), store)

    return {
        "inserted": inserted,
        "updated": updated,
        "preserved_progress": preserved_progress,
        "rubrics_loaded": rubrics_loaded,
    }


def get_exam_prep_overview(course_id: str) -> dict:
    """Thread-safe summary of Syntea exam-prep signals, unit weights, and PZ rules."""
    course = check_course(course_id)
    with STORE_LOCK:
        store = _read_exam_prep(course)
        items = list(store.get("items", {}).values())
        meta = dict(store.get("meta") or {})
        rp = meta.get("radio_podcasts")
        if isinstance(rp, dict) and isinstance(rp.get("episodes"), list):
            meta["radio_podcasts"] = {
                **rp,
                "episodes": [
                    {k: v for k, v in ep.items() if k != "turns"}
                    for ep in rp["episodes"]
                    if isinstance(ep, dict)
                ],
            }
        return {
            "course_id": course,
            "has_syntea_data": bool(store.get("has_syntea_data")),
            "meta": meta,
            "units": store.get("units") or [],
            "sections": store.get("sections") or [],
            "counts": {
                "total": len(items),
                "mock_exam": sum(1 for i in items if "mock_exam" in (i.get("source_modes") or [])),
                "cycle_quiz": sum(1 for i in items if "cycle_quiz" in (i.get("source_modes") or [])),
                "mcq": sum(1 for i in items if i.get("question_type") == "mcq"),
                "open_ended": sum(1 for i in items if i.get("question_type") == "open_ended"),
                "with_rubric": sum(1 for i in items if isinstance(i.get("open_ended_rubric"), dict)),
                "hard": sum(1 for i in items if i.get("difficulty_tier") == "hard"),
            },
        }


def get_exam_prep_podcast(course_id: str, episode_number: int) -> dict | None:
    """Return full Radio Syntea episode transcript, highlights, and turns for one episode."""
    course = check_course(course_id)
    ep_num = int(episode_number)
    with STORE_LOCK:
        store = _read_exam_prep(course)
    rp_eps = ((store.get("meta") or {}).get("radio_podcasts") or {}).get("episodes") or []
    for ep in rp_eps:
        if isinstance(ep, dict) and int(ep.get("episode_number") or 0) == ep_num:
            return dict(ep)
    for sec in store.get("sections") or []:
        for ep in (sec.get("radio_podcasts") or []):
            if isinstance(ep, dict) and int(ep.get("episode_number") or 0) == ep_num:
                return dict(ep)
    return None


_MATERIAL_MIME = {
    ".pdf": "application/pdf",
    ".md": "text/markdown; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".csv": "text/csv; charset=utf-8",
    ".tsv": "text/tab-separated-values; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}

_MATERIAL_TITLES = {
    "guidelines_portfolio.pdf": "Portfolio Guidelines (Tasks & Requirements)",
    "user_manual_pebblepad_atlas.pdf": "PebblePad & Atlas User Manual",
    "guideline_for_the_use_of_ai-supported_systems_in_studies.pdf": "AI-Supported Systems Guideline",
    "general_citation_guidelines.pdf": "General Citation Guidelines",
    "guidelines_case_study.pdf": "Case Study Guidelines",
    "guidelines_project_report.pdf": "Project Report Guidelines",
    "guidelines_written_assignment.pdf": "Written Assignment Guidelines",
    "syntea_course_analysis.md": "Syntea Empirical Course Analysis",
}

_MATERIAL_CAT_ORDER = {
    "portfolio": 0,
    "exam": 1,
    "course_book": 2,
    "sessions": 3,
    "datasets": 4,
    "other": 5,
}

_COURSE_INPUT_FOLDERS = {
    "statistics": "statistics",
    "computer-vision": "introduction_to_computer_vision",
    "math-analysis": "math_analysis",
    "artificial-intelligence": "artificial_intelligence",
    "python": "python_zero_to_ml_ai",
    "cloud-computing": "cloud_computing",
    "german": "german_a1_b2_researched",
    "german-c1": "german_b2_c1",
    "spanish": "spanish_a1_b2",
    "interdisciplinary-knowledge": "interdisciplinary-knowledge",
    "communication-business": "communication-business",
}


def exam_prep_materials_dir(course: str) -> Path:
    return tutor_root() / "exam_prep_materials" / check_course(course)


def _materials_roots(course: str) -> list[Path]:
    roots = [exam_prep_materials_dir(course)]
    folder = _COURSE_INPUT_FOLDERS.get(course, course.replace("-", "_"))
    src = APP_ROOT / "learning-protocol" / "input" / folder / "sources" / "syntea"
    if src.is_dir():
        roots.append(src)
    return [r for r in roots if r.is_dir()]


def _classify_material(rel_posix: str) -> tuple[str, str]:
    low = rel_posix.lower()
    name = Path(rel_posix).name
    name_low = name.lower()
    stem = Path(rel_posix).stem

    if name_low in _MATERIAL_TITLES:
        title = _MATERIAL_TITLES[name_low]
    elif "course_book" in name_low:
        title = "Official Course Book"
    elif "practice_exam" in name_low:
        title = "Official Practice Exam"
    elif "mastersolution" in name_low:
        title = "Practice Exam Master Solution"
    elif "formulary" in name_low:
        title = "Official Exam Formulary"
    elif "review_book" in name_low:
        title = "Official Review Book"
    elif "slide_structure" in name_low:
        title = "Course Slide Structure"
    elif name_low.startswith("session_"):
        cleaned = re.sub(r"^session_(\d+)[_-]?(?:DLBD[A-Z0-9_-]+)?", r"Session \1 — ", stem, flags=re.I)
        title = re.sub(r"[_-]+", " ", cleaned).strip(" —-")
    else:
        title = re.sub(r"[_-]+", " ", stem).strip()

    if "evaluation_and_portfolio/" in low or any(k in name_low for k in ("portfolio", "pebblepad", "atlas", "guideline", "citation", "written_assignment", "case_study", "project_report")):
        cat = "portfolio"
    elif any(k in name_low for k in ("practice_exam", "mastersolution", "formulary", "review_book")):
        cat = "exam"
    elif any(k in name_low for k in ("course_book", "slide_structure", "course_analysis")):
        cat = "course_book"
    elif low.startswith("sessions/") or name_low.startswith("session_"):
        cat = "sessions"
    elif low.startswith("datasets/") or Path(rel_posix).suffix.lower() in (".csv", ".tsv"):
        cat = "datasets"
    else:
        cat = "other"
    return cat, title


def list_exam_prep_materials(course_id: str) -> dict:
    """List downloadable course, exam, and portfolio files for *course_id*."""
    course = check_course(course_id)
    seen: dict[str, dict] = {}
    for root in _materials_roots(course):
        base = root.resolve(strict=True)
        for path in sorted(base.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(base)
            rel_posix = rel.as_posix()
            if any(part.startswith(".") for part in rel.parts):
                continue
            if rel.parts and rel.parts[0] in ("radio_transcripts", ".staging"):
                continue
            ext = path.suffix.lower()
            if ext not in _MATERIAL_MIME:
                continue
            if rel_posix in seen:
                continue
            size = path.stat().st_size
            if size <= 0:
                continue
            cat, title = _classify_material(rel_posix)
            seen[rel_posix] = {
                "relpath": rel_posix,
                "filename": path.name,
                "title": title,
                "category": cat,
                "ext": ext.lstrip(".").upper(),
                "mime": _MATERIAL_MIME[ext],
                "size_bytes": size,
            }
    files = sorted(
        seen.values(),
        key=lambda row: (_MATERIAL_CAT_ORDER.get(row["category"], 9), row["relpath"].lower()),
    )
    return {"course_id": course, "files": files}


def open_exam_prep_material(course_id: str, relpath: str):
    """Safely open one downloadable Syntea/course material file for inline preview or download."""
    import content_routes

    course = check_course(course_id)
    if not isinstance(relpath, str) or not relpath or "\x00" in relpath or "\\" in relpath:
        raise ValueError("Invalid material file path")
    clean_rel = relpath.strip().lstrip("/")
    rel = Path(clean_rel)
    if rel.is_absolute() or any(part in ("", ".", "..") or part.startswith(".") for part in rel.parts):
        raise ValueError("Invalid material file path")
    if rel.parts[0] in ("radio_transcripts", ".staging"):
        raise ValueError("Invalid material file path")
    ext = rel.suffix.lower()
    if ext not in _MATERIAL_MIME:
        raise ValueError("Unsupported material file type")

    for root in _materials_roots(course):
        base = root.resolve(strict=True)
        candidate = base / rel
        if candidate.is_symlink() or not candidate.is_file():
            continue
        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(base):
            raise ValueError("Invalid material file path")
        size = resolved.stat().st_size
        if size <= 0:
            continue
        handle = resolved.open("rb")
        try:
            return content_routes.FileReply(_MATERIAL_MIME[ext], resolved.name, handle=handle, size=size)
        except BaseException:
            handle.close()
            raise
    raise KeyError("Exam-prep material file not found")


def query_exam_prep_questions(course_id: str, mode: str = "high_frequency", unit_id: str | None = None, section_id: str | None = None, limit: int = 50) -> list[dict]:
    """Return sorted Syntea exam-prep questions filtered by mode, optional unit_id, and optional section_id."""
    course = check_course(course_id)
    if mode not in ("high_frequency", "hardest", "open_ended", "all"):
        raise ValueError("mode must be high_frequency, hardest, open_ended, or all")
    capped = max(1, min(300, int(limit)))
    with STORE_LOCK:
        store = _read_exam_prep(course)
        items = list(store.get("items", {}).values())
    if unit_id:
        u_raw = unit_id.strip().lower()
        u_clean = re.sub(r"^(?:unit[-\s]*|u)(?=\d)", "unit ", u_raw)
        items = [i for i in items if (i.get("unit_id") or "").lower() in (u_raw, u_clean)]
    if section_id:
        sec_norm = section_id.lower().replace("section-", "").replace("s-", "").strip()
        items = [
            i for i in items
            if (i.get("guide_section_number") or "").lower() == sec_norm
            or (i.get("guide_section_id") or "").lower() == section_id.lower()
            or (i.get("cycle_id") or "").lower() == sec_norm
        ]
    if mode == "open_ended":
        items = [i for i in items if i.get("question_type") == "open_ended"]
    if mode == "hardest":
        items.sort(key=lambda i: (-float(i.get("difficulty_score") or 0), -int(i.get("appearance_count") or 0), i.get("question_id", "")))
    else:
        items.sort(key=lambda i: (
            0 if "mock_exam" in (i.get("source_modes") or []) else 1,
            -int(i.get("appearance_count") or 0),
            -float(i.get("difficulty_score") or 0),
            i.get("question_id", ""),
        ))
    return items[:capped]


def get_open_ended_rubric(course_id: str, question_id: str) -> dict | None:
    """Return sanitized open-ended rubric details for a single question_id."""
    course = check_course(course_id)
    qid = str(question_id or "").strip()
    if not qid:
        return None
    key = qid if qid.startswith("syntea:") else f"syntea:{course}:{qid}"
    with STORE_LOCK:
        store = _read_exam_prep(course)
        item = store.get("items", {}).get(key)
    if not isinstance(item, dict):
        return None
    rubric = item.get("open_ended_rubric") or {}
    return {
        "question_id": item.get("question_id"),
        "stem": item.get("stem"),
        "unit_id": item.get("unit_id"),
        "coursebook_section": item.get("coursebook_section"),
        "guide_section_number": item.get("guide_section_number"),
        "guide_section_title": item.get("guide_section_title"),
        "where_to_find": item.get("where_to_find"),
        "highlight_query": item.get("highlight_query"),
        "difficulty_tier": item.get("difficulty_tier"),
        "frequency_rate": item.get("frequency_rate"),
        "appearance_count": item.get("appearance_count"),
        "answer_format_blueprint": str(rubric.get("answer_format_blueprint") or ""),
        "desired_output_hint": str(rubric.get("desired_output_hint") or item.get("hint") or ""),
        "what_to_include": list(rubric.get("what_to_include") or []),
        "what_to_avoid": list(rubric.get("what_to_avoid") or []),
        "common_fail_traps": list(rubric.get("common_fail_traps") or []),
        "required_keywords": list(rubric.get("required_keywords") or []),
        "model_answer": str(rubric.get("model_answer") or ""),
        "probe_evidence": list(rubric.get("probe_evidence") or []),
    }
