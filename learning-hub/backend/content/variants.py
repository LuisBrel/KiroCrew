"""Explain-it-differently variants: links between a teaching artifact and its rewrite.

The tutor agent writes each variant from course sources and saves it as a
normal teaching artifact; ``link`` only records which artifact re-explains
which, and in which of the seven styles. There is no render engine, so the
``variant`` backend is always ready. Links live in ``data/content/variants.json``.
"""
from __future__ import annotations

import threading

from . import config, jobs, styles
from .base import ID_PATTERN, ContentError, check_course, check_id, make_status, now_iso

#: The variant ids, derived from the one style table (content/styles.py) so a style can
#: never be offered here unless it is also written down there with its own brief.
STYLES = styles.VARIANT_KEYS
MAX_LINKS = 5000
_LOCK = threading.Lock()


def path():
    return config.content_root() / "variants.json"


def _read():
    target = path()
    if not target.is_file():
        return {"schema_version": 1, "links": []}
    data = jobs.read_json(target, limit=4 * 1024 * 1024)
    if not isinstance(data, dict) or not isinstance(data.get("links"), list):
        raise ContentError("data/content/variants.json is not a variants file")
    return data


def link(course_id, original_id, variant_id, style):
    check_course(course_id)
    check_id(original_id, ID_PATTERN, "original artifact id")
    check_id(variant_id, ID_PATTERN, "variant artifact id")
    if original_id == variant_id:
        raise ContentError("A variant must be a different artifact from its original")
    if style not in STYLES:
        raise ContentError("Style must be one of: " + ", ".join(STYLES))
    with _LOCK:
        data = _read()
        for row in data["links"]:
            if (row.get("course_id"), row.get("original_id"), row.get("variant_id")) == \
                    (course_id, original_id, variant_id):
                if row.get("style") != style:
                    raise ContentError(f"These artifacts are already linked as {row.get('style')}")
                return {**row, "created": False}
        if len(data["links"]) >= MAX_LINKS:
            raise ContentError("The variants file is full")
        row = {"course_id": course_id, "original_id": original_id, "variant_id": variant_id,
               "style": style, "linked_at": now_iso()}
        data["links"].append(row)
        jobs.write_json(path(), data)
    return {**row, "created": True}


def list_links(course_id=None, original_id=None):
    if course_id is not None:
        check_course(course_id)
    rows = _read()["links"]
    return [row for row in rows if (course_id is None or row.get("course_id") == course_id)
            and (original_id is None or row.get("original_id") == original_id)]


class Variants:
    name = "variant"
    engine = "tutor-written"

    def status(self):
        return make_status(self.name, self.engine, "ready",
                           "The tutor writes each variant from course sources and links it to the original; "
                           "styles: " + ", ".join(STYLES) + ". Nothing is rendered.")

    def render(self, spec, out_dir):
        raise ContentError("Variants have no render step; link them with link_variant")
