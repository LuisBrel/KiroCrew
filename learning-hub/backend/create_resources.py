"""Resources the learner creates from the tutor chat's Create button (R16 H2).

One creation is one card in one conversation: an image, a diagram, a narration, a
two-voice podcast, a narrated-slides "video explainer", or a flashcard / quiz deck.
Every kind runs through what already exists, unedited:

* image -- an image brief built here from the topic (and the learner's optional focus)
  is saved with ``content.api.save_script`` and rendered by B2's ``image`` backend, the
  configured Pruna Qwen-Image model id; nothing here loads or runs a model.
* narration, podcast, video -- the words are written by the course tutor on the
  conversation's own model: the card sends ``request_text`` to the tutor, the tutor saves
  the script with its ``save_content_script`` tool, and the next refresh here claims that
  script and starts B2's ``narration`` / ``podcast`` / ``narrated-slides`` job.
  A video may also be asked for *silently* (``silent``): the deck is then the slides' own
  words, one frame each, with no audio at all. That field belongs to the video kind alone,
  so another kind carrying it is refused rather than quietly ignored.
* diagram -- the tutor replies with one fenced ``visual`` spec; ``submit_visual`` keeps
  the spec and draws it with A4's SVG engine through ``render_bridge.render_text``.
* flashcards, quiz -- with no focus, ``practice.save_set(..., source="guide")`` builds the
  deck from the study guide at once; with a focus (or when the guide has nothing here)
  the tutor writes it with ``save_practice_set`` and the refresh claims it.
* explainer (R17 K8, gap G1) -- made here at once, with no maker and no tutor turn:
  ``explainer.section_steps`` walks the section's worked example (or its procedure) and
  ``explainer.frames_view`` draws one frame per step with A4's MathML and SVG engines
  through the render bridge.

A backend that is not ready is an answer, never a fake success: the creation reads
``unavailable`` with B2's own detail and fix, and nothing is started or asked.

Creations are kept per conversation slot in
``data/content/<course>/creations/<sha256(slot)[:24]>.json`` and re-read when the
conversation reopens. Bad input raises ``ValueError`` (the server's 400); an unknown
creation raises ``KeyError`` (404).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import stat as _stat
import threading
import time

from content import api as content_api
from content import config, generators, jobs, lp, registry, scripts, styles
from content.base import ContentError, check_course, now_iso

SCHEMA = "learning-hub.tutor-creations/v1"
KINDS = ("image", "diagram", "narration", "podcast", "video", "flashcards", "quiz", "explainer")
RENDER_BACKEND = {"image": "image", "narration": "narration", "podcast": "podcast", "video": "narrated-slides"}
SCRIPT_KIND = {"narration": "narration", "podcast": "podcast", "video": "slides"}
STATES = ("waiting", "queued", "running", "done", "failed", "unavailable")
CREATE_FIELDS = {"slot", "kind", "topic", "prompt", "section_id", "style", "styles", "length",
                 "image_style", "deck_size", "diagram_kind", "scope", "silent"}
VISUAL_FIELDS = {"slot", "text"}
MAX_TOPIC = 200
MAX_PROMPT = 500
MAX_REPLY = 60_000
MAX_VISUAL_JSON = 20_000
MAX_PER_SLOT = 200
MAX_FILE_BYTES = 2 * 1024 * 1024
#: How long a creation waits for the tutor's script, deck or diagram before it reads failed.
WAIT_SECONDS = 20 * 60
CREATION_ID = re.compile(r"^cc-[0-9a-f]{24}$")
LOCAL_REQUEST_ID = re.compile(r"^[0-9a-f]{24}$")
SAFE_SLOT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$")
SECTION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$")
_VISUAL_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*(?:lh-)?visual[ \t]*$", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_LOCK = threading.RLock()

WAIT_EXPIRED = {
    "script": "The tutor did not save a script in time, so nothing was made. Ask again from Create.",
    "deck": "The tutor did not save the deck in time. Ask again from Create.",
    "visual": "The tutor's diagram did not arrive. Ask again from Create.",
}


# ------------------------------------------------------------------ validation

def _text(value, what, high, *, required):
    if value is None and not required:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{what} must be text")
    text = " ".join(_CONTROL.sub(" ", value).split())
    if required and not text:
        raise ValueError(f"{what} is required")
    if len(text) > high:
        raise ValueError(f"{what} must be at most {high} characters")
    if "[[" in text:
        raise ValueError(f"{what} cannot contain speech-control markup")
    return text


def check_slot(course, slot):
    """Only this course's own tutor conversations (the gateway's ``learning-<course>-`` rule)."""
    if not isinstance(slot, str) or not SAFE_SLOT.fullmatch(slot) or not slot.startswith(f"learning-{course}-"):
        raise ValueError("That tutor conversation cannot hold creations")
    return slot


def check_creation_id(value):
    if not isinstance(value, str) or not CREATION_ID.fullmatch(value):
        raise ValueError("Invalid creation id")
    return value


def _body(payload, allowed, required):
    payload = {} if payload is None else payload
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    extra = set(payload) - set(allowed)
    if extra:
        raise ValueError(f"Unsupported field: {sorted(extra)[0]}")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"Missing field: {missing[0]}")
    return payload


# ------------------------------------------------------------------ storage

def _folder(course):
    check_course(course)
    return config.content_root() / course / "creations"


def store_path(course, slot):
    return _folder(course) / (hashlib.sha256(slot.encode("utf-8")).hexdigest()[:24] + ".json")


def _read(course, slot):
    path = store_path(course, slot)
    if not path.is_file():
        return {"schema": SCHEMA, "course_id": course, "slot": slot, "items": []}
    if path.is_symlink() or path.stat().st_size > MAX_FILE_BYTES:
        raise ContentError("The creations file of this conversation cannot be read")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        raise ContentError("The creations file of this conversation is unreadable") from None
    if not isinstance(data, dict) or data.get("slot") != slot or data.get("course_id") != course \
            or not isinstance(data.get("items"), list):
        raise ContentError("The creations file does not match this conversation")
    return data


def _write(course, slot, data):
    jobs.write_json(store_path(course, slot), data)


def _claimed(course):
    """Script ids and set ids already claimed by any creation of this course."""
    found = set()
    folder = _folder(course)
    if not folder.is_dir():
        return found
    for path in folder.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        for item in data.get("items", []) if isinstance(data, dict) else []:
            if isinstance(item, dict):
                found.update(v for v in (item.get("script_id"), item.get("set_id")) if isinstance(v, str))
    return found


# ------------------------------------------------------------------ words for the tutor

def language_for(course):
    if course in ("german", "german-c1"):
        return "de"
    if course == "spanish":
        return "es"
    return "en"


def scope_lines(course, scope):
    """``(label, problem)`` for one part of a course: the words a brief can use, or why it cannot.

    The vocabulary is ``practice.py``'s own (``course``, ``unit:u1``, ``section:s-1-2``) so that a
    choice made here and a practice set built from the guide name the same part of the course. A
    scope that is well formed but absent from this course's own outline is refused rather than sent
    to the tutor as a part that does not exist: a brief that says "Unit 9" when there are three
    units is worse than asking again.
    """
    import practice
    scope = practice.check_scope(scope)
    if scope == "course":
        return "the whole course", None
    guide = practice.list_sets(course).get("guide") or {}
    if guide.get("state") != "ready":
        return None, guide.get("detail") or "The study guide for this course is not built yet."
    level, ident = scope.split(":", 1)
    for unit in guide.get("outline") or []:
        title = str(unit.get("title") or unit.get("id") or "").strip()
        if level == "unit" and unit.get("id") == ident:
            return f'the unit "{title}"', None
        for section in unit.get("sections") or []:
            if level == "section" and section.get("id") == ident:
                return (f'section "{section.get("title") or ident}" (in the unit "{title}")'), None
    return None, f"This course's guide has no {level} {ident!r}."


def _focus(prompt):
    return f", focusing on {prompt}" if prompt else ""


def image_brief(topic, prompt, style=""):
    """The image-brief script for B2's image backend (content.scripts.image_brief).

    *style* is one of ``generators.IMAGE_STYLES``. With no style the brief is exactly the words and the
    negative prompt this module has always produced, and the size is left to the backend's own setting;
    with a style the look it stands for is appended and its negative prompt and square size come with it.
    """
    focus = f" Focus: {prompt}." if prompt else ""
    base = generators.BASE_PROMPT.format(topic=topic, focus=focus)
    row = generators.IMAGE_STYLES.get(style)
    negative = generators.BASE_NEGATIVE
    brief = {"prompt": base[:2000], "negative_prompt": negative,
             "alt": f"Explainer picture about {topic}"[:300], "caption": (prompt or topic)[:500]}
    if row:
        brief["prompt"] = (base + " " + row["prompt"])[:2000]
        if row["negative"]:
            brief["negative_prompt"] = (negative + ", " + row["negative"])[:1000]
        brief["size"] = row["size"]
    return brief


def tutor_request(kind, topic, prompt, course, *, scope=None, styles_keys=None, length=None,
                  deck_size_keys=None, diagram_kind="", scope_label=None, silent=False):
    """What the Create card sends the tutor when the words come from the tutor's model.

    *styles_keys* and *length* are the learner's own pre-generation choices, read from the one table in
    ``content/styles.py``: each style contributes a method (how the explanation is built) and the
    length contributes real counts and the minutes they buy. Both are optional, and a request without
    them reads exactly as it did before -- if nothing is chosen the tutor simply writes about the
    topic it was given.
    """
    lang = language_for(course)
    focus = _focus(prompt)
    # Which part of the course this is about, in the learner's own words. "the whole course" is left
    # out deliberately: a sentence saying so adds nothing when the topic is already named.
    part = (f' from {scope_label}' if scope_label and scope_label != "the whole course" else "")
    # How this kind of script has to be written (styles.KIND_RULES): the two-host shape, the source
    # grounding, the vividness. Empty for a kind that has no rules of its own, so the sentence below
    # reads exactly as it always did for those.
    rules = styles.kind_rules(kind)
    method = styles.style_lines(styles_keys, kind)
    size = styles.length_line(kind, length)
    # What every brief carries without being chosen (content/styles.py ALWAYS_ON). Two of these used to
    # be written out again inside the narration sentence below, which is how a learner could pick
    # "Flag what matters" and be told the same thing twice.
    always = styles.always_lines(kind)
    made = "Learning Hub makes it as soon as you save it, so you do not need to call request_content."
    if kind == "narration":
        return (f'Please write a narration script about "{topic}"{focus}{part}. {size}{always}{method}{rules}'
                f'Write it to be HEARD rather than read: short sentences, and say any list as '
                f'speech instead of reading it out. Give the delivery some shape: send a delivery preset per scene '
                f'-- "calm", "warm" or "lively" ("delivery": "warm") -- and, where a breath or a beat helps, a pause '
                f'after that scene in seconds from 0 to 3 ("pause": 0.8); the same temperature the whole way through '
                f'is the thing to avoid. Save it with save_content_script '
                f'(kind "narration", language "{lang}"). ' + made)
    if kind == "podcast":
        return (f'Please write a two-voice podcast script about "{topic}"{focus}{part}, with a name for each host. '
                f'{size}{always}{method}{rules}'
                f'Save it with '
                f'save_content_script (kind "podcast", language "{lang}", names for A and B). ' + made)
    if kind == "video":
        if silent:
            # A silent deck's words are READ on the slide, not spoken. Asking for a "narrated slides"
            # script would invite a voice-over written for the ear -- "listen for", "as I said" -- in a
            # deck that has no voice at all, so this one asks for slide text.
            return (f'Please write a slide script about "{topic}"{focus}{part}, using my course sources: '
                    f'one idea per slide, one or two short sentences each, written to be READ on the '
                    f'slide rather than spoken aloud. {size}{always}{method}Save it with '
                    f'save_content_script (kind "slides", language "{lang}"). ' + made)
        return (f'Please write a narrated-slides script about "{topic}"{focus}{part}, using my course sources: '
                f'one idea per slide with one or two sentences of narration (plain colour cards are fine). '
                f'{size}{always}{method}Save it with '
                f'save_content_script (kind "slides", language "{lang}"). ' + made)
    if kind == "diagram":
        shape = (f' Draw it as a "{diagram_kind}".' if diagram_kind else '')
        return (f'Please draw "{topic}"{focus}{part} as one diagram, using my course sources.{shape} Reply with a single '
                'fenced ```visual block holding one JSON object: {"kind": "flow", "sequence", "concept_map", '
                '"mind_map", "contrast" or "timeline", "title": "...", "alt_text": "one sentence describing the '
                'diagram", "nodes": [{"label": "short label", "detail": "one short line"}]} (a timeline uses '
                '"events" instead of "nodes"). Keep the labels short.')
    # A deck's size is the one thing worth choosing here, and the table says it in the tutor's own
    # sentence; with nothing chosen the wording is exactly what this module always sent.
    want = "flashcards" if kind == "flashcards" else "quiz"
    where = f' (scope "{scope}")' if scope else ""
    if deck_size_keys:
        sentence = generators.deck_request(want, deck_size_keys, topic, focus)
        return (f'{sentence} and save it with save_practice_set (kind "{kind}"{where}), '
                f'so it opens here in the chat.')
    noun = ("a deck of 10 flashcards" if kind == "flashcards" else
            "a six-question mixed assessment with one single_choice, multiple_select, matching, ordering, "
            "numeric and open_response item")
    contract = ("" if kind == "flashcards" else
                ' Give every item a model answer and an assessment object: options/correct for choice types; '
                'left/right/correct for matching; steps/correct_order for ordering; target/tolerance/unit '
                'for numeric; rubric criteria with id, label, weight and observable evidence for open_response.')
    return (f'Please write {noun} on "{topic}"{focus} from my course sources.{contract} Save it with save_practice_set '
            f'(kind "{kind}"{where}), so it opens here in the chat.')


# ------------------------------------------------------------------ state

def _new(kind, topic, prompt, section_id, *, styles=None, length=None, image_style="", deck_size="",
         diagram_kind="", scope="course", scope_label="", silent=None):
    stamp = now_iso()
    record = {"creation_id": "cc-" + secrets.token_hex(12), "kind": kind, "topic": topic, "prompt": prompt,
              "section_id": section_id or None, "styles": list(styles or []), "length": length,
              "image_style": image_style, "deck_size": deck_size, "diagram_kind": diagram_kind,
              "created_at": stamp, "updated_at": stamp, "created_ts": time.time(),
              "state": "queued", "waiting_for": None, "backend": RENDER_BACKEND.get(kind), "backend_state": None,
              "detail": "", "fix": None, "script_id": None, "job_id": None, "set_id": None,
              # Which part of the course this is about, and the same thing in the words the learner
              # chose from: the Library groups by it, and a card can say it without re-reading the guide.
              "scope": scope, "scope_label": scope_label,
              "visual": None, "request_text": None, "error": None}
    # Only a creation that actually carries the choice records it, so one that does not is byte for
    # byte the record this module wrote before the field existed.
    if silent is not None:
        record["silent"] = silent
    return record


def _unavailable(record, status):
    record.update(state="unavailable", backend_state=status.get("state"), detail=str(status.get("detail") or "")[:500],
                  fix=status.get("fix"))
    return record


def _wait(record, what, text):
    record.update(state="waiting", waiting_for=what, request_text=text)
    return record


def _from_job(record, job):
    status = job.get("status")
    record["state"] = {"queued": "queued", "running": "running", "completed": "done"}.get(status, "failed")
    record["error"] = (job.get("error") or "The job did not finish.")[:500] if record["state"] == "failed" else None
    return record


def _start_job(course, record, script_id):
    """Start (or adopt) B2's job for one saved script; never fakes a start."""
    record["script_id"] = script_id
    for job in jobs.list_jobs(course):
        # `silent` is part of the identity: without it a creation asked for a silent deck adopted an
        # already-rendered NARRATED job of the same script and reported itself done, pointing at a file
        # with a voice in it -- and the other way round.
        if job.get("script_id") == script_id and job.get("backend") == record["backend"] \
                and bool(job.get("silent")) == bool(record.get("silent")):
            record["job_id"] = job["job_id"]
            return _from_job(record, job)
    try:
        # The part of the course the learner chose travels with the job, so the Library can group
        # the finished audio/slides under it even after this creation is gone.
        started = content_api.request(course, script_id, record["backend"],
                                      scope=record.get("scope") or "course",
                                      silent=bool(record.get("silent")))
    except ContentError as exc:
        record.update(state="failed", error=str(exc)[:500])
        return record
    if not started.get("started"):
        return _unavailable(record, started)
    record["job_id"] = started["job_id"]
    return _from_job(record, started)


def _guide_scope(course, section_id, topic, kind):
    """The practice scope for this section (by id, then title), else its unit, else the course."""
    import practice
    listing = practice.list_sets(course)
    guide = listing.get("guide") or {}
    if guide.get("state") != "ready":
        return None, guide.get("detail") or "The study guide for this course is not ready."
    outline = guide.get("outline") or []

    def norm(value):
        value = re.sub(r"^\s*(?:unit|section)?\s*\d+(?:\.\d+)*[.:)]?\s+", "", str(value or "").lower())
        return " ".join(re.sub(r"[^\w]+", " ", value).split())

    wanted = norm(topic)
    candidates = []
    for unit in outline:
        for section in unit.get("sections", []):
            if (section_id and section.get("id") == section_id) or (wanted and norm(section.get("title")) == wanted):
                candidates.append(section)
        if (section_id and unit.get("id") == section_id) or (wanted and norm(unit.get("title")) == wanted):
            candidates.append(unit)
    candidates.append({"scope": "course", kind: sum(int(u.get(kind) or 0) for u in outline)})
    for row in candidates:
        if int(row.get(kind) or 0) > 0:
            return row["scope"], None
    return None, f"The study guide has no {kind} for this part yet."


def _deck_from_guide(course, record, explicit_scope=None):
    import practice
    scope, problem = (explicit_scope, None) if explicit_scope else _guide_scope(course, record["section_id"], record["topic"], record["kind"])
    if scope is None:
        return problem
    try:
        saved = practice.save_set(course, scope, record["kind"], source="guide")
    except ValueError as exc:
        return str(exc)
    record.update(state="done", set_id=saved["set"]["set_id"], scope=scope)
    return None


def _explain(course, record):
    """The explainer, made at once from the study guide (no maker, no tutor turn); never faked."""
    import explainer
    try:
        spec = explainer.section_steps(course, record["section_id"], record["topic"], record["prompt"])
    except ValueError as exc:
        record.update(state="failed", error=str(exc)[:500])
        return record
    if spec is None:
        record.update(state="failed", error="This part of the study guide has no worked example or procedure "
                      "to explain step by step.")
    else:
        record.update(state="done", explainer=spec)
    return record


def create(course, payload, *, local_model=None, local_request_id=None):
    """Start one creation for a conversation; returns its view."""
    check_course(course)
    body = _body(payload, CREATE_FIELDS, ("slot", "kind", "topic"))
    slot = check_slot(course, body["slot"])
    kind = body["kind"]
    if kind not in KINDS:
        raise ValueError("kind must be one of " + ", ".join(KINDS))
    topic = _text(body["topic"], "topic", MAX_TOPIC, required=True)
    prompt = _text(body.get("prompt"), "prompt", MAX_PROMPT, required=False)
    section_id = body.get("section_id")
    if section_id is not None and (not isinstance(section_id, str) or not SECTION_ID.fullmatch(section_id)):
        raise ValueError("Invalid section id")
    chosen = body.get("styles", body.get("style"))
    if chosen is None:
        chosen = []
    elif isinstance(chosen, str):
        chosen = [chosen] if chosen else []
    if not isinstance(chosen, list) or any(not isinstance(key, str) for key in chosen):
        raise ValueError("styles must be a list of style names")
    unknown = [key for key in chosen if key not in styles.STYLE_PRESETS]
    if unknown:
        raise ValueError("styles must be one of " + ", ".join(styles.STYLE_PRESETS))
    if len(set(chosen)) != len(chosen):
        raise ValueError("styles must not repeat a style")
    if len(chosen) > styles.MAX_STYLES:
        raise ValueError(f"at most {styles.MAX_STYLES} styles can be combined")
    # A style written for two hosts is not a choice a single voice can use, so it is dropped here
    # rather than stored and then quietly ignored at render time.
    # Canonical order (the table's), so the record and the brief agree and the same set of chips
    # always stores and reads identically, however it was clicked.
    chosen = [key for key in styles.STYLE_PRESETS
              if key in chosen and key in styles.style_keys_for(kind)]
    length = _text(body.get("length"), "length", 20, required=False)
    if length and length not in styles.length_keys():
        raise ValueError("length must be one of " + ", ".join(styles.length_keys()))
    # The look of a generated artifact: each is validated against its own table, and empty means the
    # behaviour that existed before the tables did.
    look = _text(body.get("image_style"), "image_style", 40, required=False)
    if look and look not in generators.IMAGE_STYLES:
        raise ValueError("image_style must be one of " + ", ".join(generators.IMAGE_STYLES))
    deck_size = _text(body.get("deck_size"), "deck_size", 40, required=False)
    if deck_size and deck_size not in generators.DECK_SIZES:
        raise ValueError("deck_size must be one of " + ", ".join(generators.DECK_SIZES))
    diagram_kind = _text(body.get("diagram_kind"), "diagram_kind", 40, required=False)
    if diagram_kind and diagram_kind not in generators.DIAGRAM_KINDS:
        raise ValueError("diagram_kind must be one of " + ", ".join(generators.DIAGRAM_KINDS))
    # A silent creation is a video whose narration is switched off: the slides' own words are drawn
    # as frames instead of being spoken. The field belongs to that kind alone, so another kind
    # carrying it is refused rather than quietly ignored -- a silent picture or a silent quiz is not
    # a thing, and a learner who asked for one should be told so in one plain sentence.
    silent = body.get("silent")
    if silent is not None and type(silent) is not bool:
        raise ValueError("silent must be true or false")
    if silent is not None and kind != "video":
        raise ValueError("Only a video can be made without narration; a silent picture or a silent "
                         "quiz is not a thing.")
    # Which part of the course this content is about. The learner's own choice from the guide's
    # outline, defaulting to the whole course; validated against this course's outline rather than
    # trusted, so a brief can never name a unit that does not exist.
    scope = _text(body.get("scope"), "scope", 40, required=False) or "course"
    scope_label, scope_problem = scope_lines(course, scope)
    if scope_problem:
        raise ValueError(scope_problem)
    record = _new(kind, topic, prompt, section_id, styles=chosen, length=length,
                  image_style=look if kind == "image" else "",
                  deck_size=deck_size if kind in ("flashcards", "quiz") else "",
                  diagram_kind=diagram_kind if kind == "diagram" else "",
                  scope=scope, scope_label=scope_label or "", silent=silent)
    if local_model:
        if kind not in ("flashcards", "quiz") or not isinstance(local_request_id, str) \
                or not LOCAL_REQUEST_ID.fullmatch(local_request_id):
            raise ValueError("This local creation request must be for flashcards or a quiz")
        return _create_local_deck(course, slot, body, record, local_model, local_request_id)
    if kind in RENDER_BACKEND:
        status = registry.status_of(record["backend"])
        if status["state"] != "ready":
            _unavailable(record, status)
        elif kind == "image":
            try:
                script = content_api.save_script(course, "image-brief",
                                                  image_brief(topic, prompt, record.get("image_style") or ""))
            except ContentError as exc:
                raise ValueError(str(exc)) from None
            _start_job(course, record, script["script_id"])
        else:
            _wait(record, "script", tutor_request(kind, topic, prompt, course, styles_keys=chosen, length=length,
                                      diagram_kind=record.get("diagram_kind") or "",
                                      scope=scope, scope_label=scope_label,
                                      silent=bool(record.get("silent"))))
    elif kind == "diagram":
        if _svg_engine() is None:
            _unavailable(record, {"state": "not-installed", "detail": "The diagram engine of the study guide is not "
                                  "available in this copy of Learning Hub.", "fix": None})
        else:
            _wait(record, "visual", tutor_request(kind, topic, prompt, course,
                                                  scope=scope, scope_label=scope_label))
    elif kind == "explainer":
        _explain(course, record)
    else:
        explicit_scope = scope if "scope" in body else None
        problem = _deck_from_guide(course, record, explicit_scope) if not prompt else "focus"
        if problem is not None:
            # A deck is saved under a practice scope, so a chosen part of the course wins over the
            # one derived from the topic -- and the derived one still fills in when nothing was chosen.
            derived, _ = _guide_scope_safe(course, section_id, topic, kind)
            deck_scope = explicit_scope or derived
            label, _ = scope_lines(course, deck_scope) if deck_scope else (scope_label, None)
            _wait(record, "deck", tutor_request(kind, topic, prompt, course, scope=deck_scope,
                                                scope_label=label,
                                                deck_size_keys=record.get("deck_size") or ""))
            record["scope"] = deck_scope
            record["scope_label"] = label or scope_label or ""
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, slot)
        if len(data["items"]) >= MAX_PER_SLOT:
            raise ValueError(f"This conversation already holds {MAX_PER_SLOT} creations")
        data["items"].append(record)
        _write(course, slot, data)
    return view(course, record)


def _create_local_deck(course, slot, body, record, model, request_id):
    fingerprint = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, slot)
        existing = next((item for item in data["items"] if item.get("local_request_id") == request_id), None)
        if existing:
            if existing.get("local_request_hash") != fingerprint:
                raise ValueError("This creation request was already used for another deck")
            return view(course, existing)
        if len(data["items"]) >= MAX_PER_SLOT:
            raise ValueError(f"This conversation already holds {MAX_PER_SLOT} creations")
        if record["prompt"] or record.get("deck_size") or _deck_from_guide(
                course, record, record["scope"] if "scope" in body else None) is not None:
            record.update(waiting_for="local_deck", request_text=None)
        record.update(local_request_id=request_id, local_request_hash=fingerprint, local_model=model)
        data["items"].append(record)
        _write(course, slot, data)
        return view(course, record)


def begin_local_deck(course, slot, creation_id, model):
    """Atomically claim the generation so repeat submissions can only read the same card."""
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, check_slot(course, slot))
        record = _mutable_creation(data, creation_id)
        if record.get("local_model") != model or record.get("waiting_for") != "local_deck" \
                or record["state"] != "queued":
            return None
        record.update(state="running", updated_at=now_iso())
        _write(course, slot, data)
        return dict(record)


def _mutable_creation(data, creation_id):
    check_creation_id(creation_id)
    for record in data["items"]:
        if record["creation_id"] == creation_id:
            return record
    raise KeyError("Unknown creation")


def finish_local_deck(course, slot, creation_id, *, items=None, error=None):
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, check_slot(course, slot))
        record = _mutable_creation(data, creation_id)
        if record["state"] != "running" or record.get("waiting_for") != "local_deck":
            return
        if error:
            record.update(state="failed", waiting_for=None, error=error, updated_at=now_iso())
        else:
            record["local_items"] = items
            # Persist the exact batch before the separate practice-store write.
            # Refresh can complete it idempotently after an interrupted save.
            _write(course, slot, data)
            _save_local_deck(course, record)
        _write(course, slot, data)


def _save_local_deck(course, record):
    import practice
    try:
        saved = practice.save_set(course, record["scope"], record["kind"], record["local_items"],
                                  source="tutor", title=record["topic"])
    except ValueError:
        record.update(state="failed", error="The local model returned a deck Learning Hub could not validate. Try a more specific focus.")
    else:
        record.update(state="done", set_id=saved["set"]["set_id"], error=None, local_deck_generated=True)
    record.pop("local_items", None)
    record.update(waiting_for=None, updated_at=now_iso())


def _guide_scope_safe(course, section_id, topic, kind):
    try:
        return _guide_scope(course, section_id, topic, kind)
    except Exception:  # noqa: BLE001 - only names a scope for the tutor; the course is the fallback
        return None, None


def _refresh(course, record, claimed, now=None):
    """Move one creation forward; True when it changed."""
    before = json.dumps(record, sort_keys=True)
    now = time.time() if now is None else now
    expired = now > float(record.get("created_ts") or 0) + WAIT_SECONDS
    if record["state"] == "waiting" and record["waiting_for"] == "script":
        wanted = SCRIPT_KIND[record["kind"]]
        found = [s for s in scripts.list_scripts(course) if s["kind"] == wanted
                 and s["created_at"] >= record["created_at"] and s["script_id"] not in claimed]
        if found:
            script_id = sorted(found, key=lambda s: s["created_at"])[0]["script_id"]
            claimed.add(script_id)
            record["waiting_for"] = None
            _start_job(course, record, script_id)
        elif expired:
            record.update(state="failed", waiting_for=None, error=WAIT_EXPIRED["script"])
    elif record["state"] in ("queued", "running") and record.get("waiting_for") == "local_deck":
        if record.get("local_items") is not None:
            _save_local_deck(course, record)
        elif expired:
            record.update(state="failed", waiting_for=None,
                          error="The local deck did not finish. Create it again to make a new attempt.")
    elif record["state"] == "waiting" and record["waiting_for"] == "deck":
        import practice
        sets = [s for s in practice.list_sets(course).get("sets", []) if s.get("kind") == record["kind"]
                and s.get("source") == "tutor" and str(s.get("created_at", "")) >= record["created_at"]
                and s.get("set_id") not in claimed]
        if sets:
            chosen = sorted(sets, key=lambda s: s.get("created_at", ""))[0]
            claimed.add(chosen["set_id"])
            record.update(state="done", waiting_for=None, set_id=chosen["set_id"], scope=chosen.get("scope"))
        elif expired:
            record.update(state="failed", waiting_for=None, error=WAIT_EXPIRED["deck"])
    elif record["state"] == "waiting" and record["waiting_for"] == "visual" and expired:
        record.update(state="failed", waiting_for=None, error=WAIT_EXPIRED["visual"])
    elif record["state"] in ("queued", "running") and record.get("job_id"):
        try:
            _from_job(record, jobs.status(record["job_id"]))
        except ContentError as exc:
            record.update(state="failed", error=str(exc)[:500])
    changed = json.dumps(record, sort_keys=True) != before
    if changed:
        record["updated_at"] = now_iso()
    return changed


def list_for_slot(course, slot, *, now=None):
    """Every creation of one conversation, oldest first, each moved forward first."""
    check_course(course)
    check_slot(course, slot)
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, slot)
        claimed = _claimed(course)
        if any(_refresh(course, item, claimed, now) for item in list(data["items"])):
            _write(course, slot, data)
        items = list(data["items"])
    return {"course_id": course, "slot": slot, "items": [view(course, item) for item in items]}


def get(course, slot, creation_id, *, now=None):
    check_creation_id(creation_id)
    for item in list_for_slot(course, slot, now=now)["items"]:
        if item["creation_id"] == creation_id:
            return item
    raise KeyError("Unknown creation")


def _record(course, slot, creation_id):
    """One creation's stored record -- not the card's view of it.

    ``get`` answers with a view, which has already been shaped for the card and so no longer
    carries the spec a render needs. This refreshes exactly as the card's own list does, then
    reads the record behind the view.
    """
    check_creation_id(creation_id)
    list_for_slot(course, slot)          # the same refresh the card's list performs
    for item in _read(course, slot)["items"]:
        if item.get("creation_id") == creation_id:
            return item
    raise KeyError("Unknown creation")


# ------------------------------------------------------------------ the explainer's own video

def video_dir(course, creation_id):
    """Where one creation's rendered video, its frames and its manifest live.

    Keyed by the creation id alone, the way a job's output files are keyed by the job id: the id
    is the capability, so a card can be handed a URL for what a render produced without also
    being told which conversation asked for it.
    """
    check_course(course)
    return _folder(course) / "video" / check_creation_id(creation_id)


def video_view(course, record):
    """What the card may say about the rendered video: what is on disk, and what the manifest says.

    ``None`` when there is no file, so the card offers to make one rather than showing a player
    over nothing. A manifest that cannot be read does not become an error either: the file is
    still there and still playable, and only the numbers are missing.
    """
    folder = video_dir(course, record["creation_id"])
    path = folder / "explainer.mp4"
    try:
        before = os.lstat(path)
        root = config.content_root().resolve(strict=True)
        expected = root / course / "creations" / "video" / record["creation_id"]
        inside = folder.resolve(strict=True) == expected and path.resolve(strict=True) == expected / path.name
    except OSError:
        return None
    if folder.is_symlink() or _stat.S_ISLNK(before.st_mode) or not _stat.S_ISREG(before.st_mode) or not inside \
            or before.st_size == 0:
        return None
    out = {"file": path.name, "bytes": before.st_size}
    manifest = folder / "explainer.json"
    if manifest.is_file() and not manifest.is_symlink():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            data = {}
        if isinstance(data, dict):
            for key in ("kind", "steps", "seconds_each", "fps", "width", "height", "duration",
                        "equations", "engine", "generated_video", "registered_in_video_catalogue",
                        "review_status"):
                if key in data:
                    out[key] = data[key]
    return out


def render_explainer_video(course, slot, creation_id):
    """Encode a finished explainer's own authored frames into an mp4, in its own folder.

    Only the explainer has frames to encode, and only its own: the render takes the spec the
    card is already showing, so the file cannot disagree with the picture beside it. Nothing is
    generated -- see ``explainer_video`` -- and the result is never registered as generated video.
    """
    import explainer_video
    record = _record(course, check_slot(course, slot), creation_id)
    if record.get("kind") != "explainer" or not isinstance(record.get("explainer"), dict):
        raise ValueError("Only a step-by-step explainer has frames to render as a video")
    ok, why = explainer_video.status()
    if not ok:
        raise ContentError(why)
    folder = video_dir(course, creation_id)
    manifest = explainer_video.render(record["explainer"], folder)
    return {"creation_id": creation_id, "video": video_view(course, record), "manifest": manifest}


def open_video(course, creation_id):
    """The rendered video, open for streaming; a KeyError (404) when there is nothing to serve."""
    directory = video_dir(course, creation_id)
    path = directory / "explainer.mp4"
    try:
        before = os.lstat(path)
        root = config.content_root().resolve(strict=True)
        expected_dir = root / course / "creations" / "video" / creation_id
        inside = directory.resolve(strict=True) == expected_dir and path.resolve(strict=True) == expected_dir / path.name
    except OSError:
        raise KeyError("This explainer has no rendered video") from None
    if directory.is_symlink() or _stat.S_ISLNK(before.st_mode) or not _stat.S_ISREG(before.st_mode) or not inside:
        raise KeyError("This explainer has no rendered video")
    handle = open(path, "rb")
    try:
        opened = os.fstat(handle.fileno())
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino) or opened.st_size == 0:
            raise KeyError("This explainer has no rendered video")
        return {"handle": handle, "size": opened.st_size,
                "name": f"explainer-{creation_id}.mp4"}
    except BaseException:
        handle.close()
        raise


def extract_visual(text):
    """The first fenced ``visual`` / ``lh-visual`` JSON object in a reply, or None."""
    lines = text.replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        opened = _VISUAL_OPEN.match(line)
        if not opened:
            continue
        fence = opened.group(1)
        close = re.compile(r"^ {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$")
        for j in range(i + 1, len(lines)):
            if close.match(lines[j]):
                body = "\n".join(lines[i + 1:j])
                if len(body) > MAX_VISUAL_JSON:
                    return None
                try:
                    spec = json.loads(body)
                except ValueError:
                    return None
                return spec if isinstance(spec, dict) and isinstance(spec.get("kind"), str) else None
        return None
    return None


def _svg_engine():
    try:
        import render_bridge
        return render_bridge.load_engines().get("svg")
    except Exception:  # noqa: BLE001 - no engine means the diagram kind is unavailable
        return None


def draw(spec):
    """A4's SVG figure for one spec, through the chat's own renderer; None when it cannot be drawn."""
    import render_bridge
    fence = "```visual\n" + json.dumps(spec, ensure_ascii=False) + "\n```"
    out = render_bridge.render_text(fence, kind="markdown")
    html = out.get("html") or ""
    if '<figure class="lh-visual"' not in html or "lh-visual-error" in html:
        return None
    return html


def submit_visual(course, creation_id, payload):
    """The tutor's reply for a waiting diagram: keep its spec when A4 can draw it."""
    check_course(course)
    check_creation_id(creation_id)
    body = _body(payload, VISUAL_FIELDS, ("slot", "text"))
    slot = check_slot(course, body["slot"])
    if not isinstance(body["text"], str) or len(body["text"]) > MAX_REPLY:
        raise ValueError(f"text must be at most {MAX_REPLY} characters")
    with _LOCK, lp.write_lock(_folder(course) / ".store.lock"):
        data = _read(course, slot)
        record = next((r for r in data["items"] if r.get("creation_id") == creation_id), None)
        if record is None:
            raise KeyError("Unknown creation")
        if record["kind"] != "diagram" or record["state"] != "waiting":
            raise ValueError("This creation is not waiting for a diagram")
        spec = extract_visual(body["text"])
        if spec is None:
            record.update(state="failed", waiting_for=None,
                          error="The tutor's reply had no diagram Learning Hub can read. Ask again from Create.")
        elif draw(spec) is None:
            record.update(state="failed", waiting_for=None,
                          error="The tutor's diagram could not be drawn. Ask again from Create.")
        else:
            record.update(state="done", waiting_for=None, visual=spec, error=None)
        record["updated_at"] = now_iso()
        _write(course, slot, data)
    return view(course, record)


# ------------------------------------------------------------------ what the card reads

def _job_extras(record):
    out = {}
    try:
        job = content_api.job_view(record["job_id"])
    except (ContentError, KeyError):
        return out
    out["roles"] = sorted(k for k in (job.get("outputs") or {}) if k in content_api.OUTPUT_ROLES)
    out["review"] = job.get("review")
    out["label"] = job.get("label")
    if record["kind"] in ("narration", "podcast", "video"):
        out["transcript"] = job.get("transcript")
    try:
        spec = jobs.read_spec(jobs.load(record["job_id"]))
    except ContentError:
        spec = {}
    if record["kind"] == "image":
        out["alt"], out["caption"] = spec.get("alt") or "", spec.get("caption") or ""
    if record["kind"] == "podcast" and isinstance(spec.get("names"), dict):
        out["speakers"] = [spec["names"].get("A", "Host A"), spec["names"].get("B", "Host B")]
    if spec.get("language") in ("en", "de"):
        out["language"] = spec["language"]
    if spec.get("title"):
        out["title"] = str(spec["title"])[:200]
    return out


def _deck_extras(course, record):
    import practice
    try:
        sets = practice.list_sets(course).get("sets", [])
    except ValueError:
        return {"count": 0}
    found = next((s for s in sets if s.get("set_id") == record["set_id"]), None)
    if found is None:
        return {"count": 0, "missing": True}
    return {"count": len(found.get("items") or []), "due": found.get("due", 0), "set_title": found.get("title"),
            "source": found.get("source")}


def view(course, record):
    """The card's view: never the request internals beyond what the card shows or sends."""
    shown = {key: record.get(key) for key in ("creation_id", "kind", "topic", "prompt", "section_id",
                                              "styles", "length", "image_style", "deck_size", "diagram_kind",
                                              "silent", "scope", "scope_label", "created_at",
                                              "updated_at", "state", "waiting_for", "backend", "backend_state",
                                              "detail", "fix", "job_id", "set_id", "request_text", "error")}
    shown["course_id"] = course
    if record["state"] == "done" and record.get("job_id"):
        shown.update(_job_extras(record))
    elif record["state"] == "done" and record.get("set_id"):
        shown.update(_deck_extras(course, record))
        if record.get("local_deck_generated"):
            shown["generation_model"] = record["local_model"]
    elif record["state"] == "done" and record["kind"] == "diagram" and record.get("visual"):
        html = draw(record["visual"])
        shown["html"] = html
        shown["title"] = str(record["visual"].get("title") or record["topic"])[:300]
        shown["alt"] = str(record["visual"].get("alt_text") or "")[:500]
        if html is None:
            shown.update(state="failed", error="This diagram can no longer be drawn here.")
    elif record["state"] == "done" and record["kind"] == "explainer" and record.get("explainer"):
        import explainer
        shown.update(explainer.frames_view(record["explainer"]))
        # Whether the learner has also asked for the file version of these frames, and what the
        # render's own manifest says about it -- absent, not false, until one exists.
        shown["video"] = video_view(course, record)
    return shown
