"""Scripts written by the tutor agents, validated and stored per course.

Kinds: ``narration`` (scenes), ``podcast`` (two speakers' turns), ``image-brief``
(prompt, alt text, caption) and ``slides`` (narrated slides). Backends render
these words; they never write them. Unknown keys are refused, matching the
strict argument checks of the MCP tools. Stored at
``data/content/<course>/scripts/<script_id>.json``.

Narration, podcast and slides scripts may also carry an optional ``scope``: the
part of the course the words came from (``course``, ``unit:u<n>`` or
``section:s-<n>`` -- ``practice.check_scope``'s one vocabulary). An image brief
carries none, and a script without a scope stays byte for byte the script it was
before the field existed and reads as the whole course.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import secrets

from . import config, jobs
from .base import JOB_ID, SCRIPT_ID, SIMPLE_ID, ContentError, check_course, check_id, clean_text, courses, now_iso
from .config import IMAGE_SIZES

MAX_PAYLOAD_BYTES = 256 * 1024
MAX_CHARS = 30000
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
BACKEND_KINDS = {"narration": "narration", "podcast": "podcast", "image": "image-brief",
                 "narrated-slides": "slides"}
#: The optional delivery hints a podcast turn may carry: ``pause`` seconds of silence after
#: the turn, and a ``delivery`` preset from ``config.DELIVERY_PRESETS`` -- the same two a
#: narration scene carries, because the render path already applies them the same way
#: (``narration.line_hints`` splats both onto the turn's own narration line). Both are
#: optional: a script without them is stored and rendered exactly as it was before they
#: existed.
TURN_HINTS = {"pause", "delivery"}
SCENE_HINTS = {"pause", "delivery"}


def _keys(payload, allowed, required, what):
    if not isinstance(payload, dict):
        raise ContentError(f"A {what} script must be an object")
    extra, missing = set(payload) - set(allowed), set(required) - set(payload)
    if extra or missing:
        raise ContentError(f"A {what} script takes {', '.join(sorted(allowed))}; "
                           + (f"unexpected {', '.join(sorted(extra))}" if extra else
                              f"missing {', '.join(sorted(missing))}"))


def _language(payload):
    if payload.get("language") not in ("en", "de"):
        raise ContentError("language must be en or de")
    return payload["language"]


def _title(payload, required=False):
    value = payload.get("title")
    if value is None and not required:
        return ""
    return clean_text(value, "title", high=200)


def _lines(rows, what, low, high):
    if not isinstance(rows, list) or not low <= len(rows) <= high:
        raise ContentError(f"Supply {low}-{high} {what}")
    return rows


def _pause(value, what):
    """*value* seconds of silence after a scene or turn, 0-3, or a labelled refusal.

    *what* names the offending key, so a bad hint comes back as a ContentError that
    says which key of which kind was wrong -- never a bare ValueError.
    """
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 3:
        raise ContentError(f"{what} must be 0-3 seconds")
    return value


def _delivery(value, what):
    """A delivery preset name from ``config.DELIVERY_PRESETS``, or a labelled refusal."""
    if value not in config.DELIVERY_PRESETS:
        raise ContentError(f"{what} must be one of " + ", ".join(config.DELIVERY_PRESETS))
    return value


def narration(payload):
    _keys(payload, {"title", "language", "scenes", "scope"}, {"language", "scenes"}, "narration")
    scenes, ids = [], set()
    for row in _lines(payload["scenes"], "scenes", 1, 50):
        if not isinstance(row, dict) or not {"id", "narration"} <= set(row) <= {"id", "narration", *SCENE_HINTS}:
            raise ContentError("Each scene is {id, narration, pause?, delivery?}")
        check_id(row["id"], SIMPLE_ID, "scene id")
        if row["id"] in ids:
            raise ContentError("Scene ids must be unique")
        ids.add(row["id"])
        scene = {"id": row["id"], "narration": clean_text(row["narration"], "narration")}
        if "pause" in row:
            scene["pause"] = _pause(row["pause"], "Scene pause")
        if "delivery" in row:
            scene["delivery"] = _delivery(row["delivery"], "Scene delivery")
        scenes.append(scene)
    if sum(len(s["narration"]) for s in scenes) > MAX_CHARS:
        raise ContentError(f"Narration exceeds {MAX_CHARS} characters")
    return _with_scope({"title": _title(payload), "language": _language(payload), "scenes": scenes}, payload)


def podcast(payload):
    _keys(payload, {"title", "language", "concept", "names", "turns", "scope"},
          {"title", "language", "turns"}, "podcast")
    names = payload.get("names", {"A": "Host A", "B": "Host B"})
    if not isinstance(names, dict) or set(names) != {"A", "B"}:
        raise ContentError("names must map A and B to display names")
    names = {key: clean_text(value, f"name {key}", high=40) for key, value in names.items()}
    turns = []
    for row in _lines(payload["turns"], "turns", 2, 80):
        if not isinstance(row, dict) or not {"speaker", "text"} <= set(row) <= {"speaker", "text", *TURN_HINTS} \
                or row["speaker"] not in ("A", "B"):
            raise ContentError("Each turn is {speaker: A or B, text, pause?, delivery?}")
        turn = {"speaker": row["speaker"], "text": clean_text(row["text"], "turn text")}
        if "pause" in row:
            turn["pause"] = _pause(row["pause"], "Turn pause")
        # A turn's delivery preset, exactly as a narration scene carries one: the render path
        # already passes it to the engine per turn (narration.line_hints), so a two-host
        # episode can change temperature between its turns instead of one flat reading.
        if "delivery" in row:
            turn["delivery"] = _delivery(row["delivery"], "Turn delivery")
        turns.append(turn)
    if {t["speaker"] for t in turns} != {"A", "B"}:
        raise ContentError("A two-voice podcast needs turns from both A and B")
    if sum(len(t["text"]) for t in turns) > MAX_CHARS:
        raise ContentError(f"The script exceeds {MAX_CHARS} characters")
    concept = payload.get("concept")
    return _with_scope({"title": _title(payload, required=True), "language": _language(payload),
                        "concept": "" if concept is None else clean_text(concept, "concept", high=300),
                        "names": names, "turns": turns}, payload)


def image_brief(payload):
    _keys(payload, {"prompt", "negative_prompt", "alt", "caption", "size", "seed"}, {"prompt", "alt"}, "image-brief")
    size, seed = payload.get("size"), payload.get("seed")
    if size is not None and (type(size) is not int or size not in IMAGE_SIZES):
        raise ContentError("size must be one of " + ", ".join(map(str, IMAGE_SIZES)))
    if seed is not None and (type(seed) is not int or not 0 <= seed < 2 ** 31):
        raise ContentError("seed must be 0-2147483647")
    negative, caption = payload.get("negative_prompt"), payload.get("caption")
    return {"prompt": clean_text(payload["prompt"], "prompt", high=2000),
            "negative_prompt": "" if negative is None else clean_text(negative, "negative_prompt", high=1000),
            "alt": clean_text(payload["alt"], "alt text", high=300),
            "caption": "" if caption is None else clean_text(caption, "caption", high=500),
            "size": size, "seed": seed}


def slides(payload):
    _keys(payload, {"title", "language", "slides", "scope"}, {"title", "language", "slides"}, "slides")
    rows, ids = [], set()
    for row in _lines(payload["slides"], "slides", 1, 30):
        if not isinstance(row, dict) or not {"id", "narration"} <= set(row) <= {"id", "narration", "image"}:
            raise ContentError("Each slide is {id, narration, image?}")
        check_id(row["id"], SIMPLE_ID, "slide id")
        if row["id"] in ids:
            raise ContentError("Slide ids must be unique")
        ids.add(row["id"])
        image = row.get("image", {"color": "#1f2937"})
        if not isinstance(image, dict) or len(image) != 1:
            raise ContentError("A slide image is {job_id} of an image job or {color: #rrggbb}")
        if "job_id" in image:
            image = {"job_id": check_id(image["job_id"], JOB_ID, "image job id")}
        elif "color" in image and isinstance(image["color"], str) and COLOR.fullmatch(image["color"]):
            image = {"color": image["color"].lower()}
        else:
            raise ContentError("A slide image is {job_id} of an image job or {color: #rrggbb}")
        rows.append({"id": row["id"], "narration": clean_text(row["narration"], "slide narration"), "image": image})
    if sum(len(r["narration"]) for r in rows) > MAX_CHARS:
        raise ContentError(f"Slide narration exceeds {MAX_CHARS} characters")
    return _with_scope({"title": _title(payload, required=True), "language": _language(payload),
                        "slides": rows}, payload)


KINDS = {"narration": narration, "podcast": podcast, "image-brief": image_brief, "slides": slides}


def _with_scope(clean, payload):
    """Carry the optional part-of-the-course scope on a cleaned script, untouched when absent.

    The vocabulary is ``practice.check_scope``'s -- ``course``, ``unit:u<n>`` or
    ``section:s-<n>`` -- never a second one, so the part a creation was asked for can be
    grouped the same way afterwards. A script that carries none keeps exactly the payload
    (and so the sha256) it had before the field existed, and reads as the whole course.
    """
    if "scope" not in payload:
        return clean
    import practice
    try:
        clean["scope"] = practice.check_scope(payload["scope"])
    except ValueError as exc:   # a labelled refusal, never a bare ValueError from the validator
        raise ContentError(str(exc)) from None
    return clean


def _folder(course_id):
    check_course(course_id)
    return config.content_root() / course_id / "scripts"


def save(course_id, kind, payload):
    """Validate a tutor-written script and store it; returns its summary row."""
    check_course(course_id)
    if kind not in KINDS:
        raise ContentError("kind must be one of: " + ", ".join(KINDS))
    try:
        size = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    except (TypeError, ValueError):
        raise ContentError("The script must be plain JSON") from None
    if size > MAX_PAYLOAD_BYTES:
        raise ContentError("The script is larger than 256 KB")
    clean = KINDS[kind](payload)
    canonical = json.dumps(clean, ensure_ascii=False, sort_keys=True).encode("utf-8")
    record = {"schema_version": 1, "script_id": "cs-" + secrets.token_hex(12), "course_id": course_id,
              "kind": kind, "created_at": now_iso(), "author": "tutor-agent",
              "sha256": hashlib.sha256(canonical).hexdigest(), "payload": clean}
    folder = _folder(course_id)
    folder.mkdir(parents=True, exist_ok=True)
    jobs.write_json(folder / f"{record['script_id']}.json", record)
    return summary(record)


def summary(record):
    payload = record["payload"]
    # The part of the course the script was written for; a script written before the field
    # existed (or one that never carries it) reads as the whole course.
    scope = payload.get("scope")
    return {"script_id": record["script_id"], "course_id": record["course_id"], "kind": record["kind"],
            "title": payload.get("title") or payload.get("alt", ""), "language": payload.get("language"),
            "created_at": record["created_at"], "sha256": record["sha256"],
            "scope": scope if isinstance(scope, str) and scope else "course"}


def load(course_id, script_id):
    check_id(script_id, SCRIPT_ID, "script id")
    target = _folder(course_id) / f"{script_id}.json"
    if not target.is_file():
        raise ContentError("Unknown script for this course")
    record = jobs.read_json(target, limit=MAX_PAYLOAD_BYTES * 2)
    if record.get("script_id") != script_id or record.get("course_id") != course_id \
            or record.get("kind") not in KINDS:
        raise ContentError("The stored script does not match its file")
    return record


def list_scripts(course_id=None):
    found = []
    for course in ([course_id] if course_id else courses()):
        folder = _folder(course)
        if not folder.is_dir():
            continue
        for target in sorted(folder.glob("cs-*.json")):
            try:
                found.append(summary(load(course, target.stem)))
            except ContentError:
                continue
    return sorted(found, key=lambda row: row["created_at"], reverse=True)
