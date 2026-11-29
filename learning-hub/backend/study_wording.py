"""Apply reviewed wording to older published lesson text without replacing its guide."""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

EDIT_PATH = Path(__file__).resolve().parents[1] / "setup" / "study-wording.json"
SECTION_TEXT_ATOM = re.compile(
    r"(/units/\d+/sections/\d+)/(?:summary|intuition|explanation|key_points|recognition|definitions|considerations)(?:/[^/]+)*"
)
SHA256 = re.compile(r"[0-9a-f]{64}")


@lru_cache(maxsize=2)
def _edits(path, stamp):
    del stamp  # The file stamp invalidates the cache on a new edition.
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(record, dict) or not isinstance(record.get("courses"), dict):
        return {}
    courses = {}
    for course, rows in record["courses"].items():
        if not isinstance(rows, list):
            continue
        groups = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            atom, before, after = row.get("atom"), row.get("before_sha256"), row.get("text")
            match = SECTION_TEXT_ATOM.fullmatch(atom) if isinstance(atom, str) else None
            if (match and isinstance(before, str) and SHA256.fullmatch(before)
                    and isinstance(after, str) and 0 < len(after.strip()) <= 8_000):
                groups.setdefault(match[1], {})[atom] = before, after
        if groups:
            courses[course] = groups
    return courses


def _map_nodes(value, visit):
    if isinstance(value, list):
        children = [_map_nodes(child, visit) for child in value]
        return children if any(a is not b for a, b in zip(children, value)) else value
    if not isinstance(value, dict):
        return value
    updated = visit(value)
    children = {key: _map_nodes(child, visit) for key, child in updated.items()}
    return children if any(children[key] is not child for key, child in updated.items()) else updated


def _full_text(node, text):
    if node.get("kind") != "ref":
        return {**node, "text": text}
    data = dict(node["data"]) if isinstance(node.get("data"), dict) else {}
    kind = data.pop("orig_kind", "text")
    for field in ("refs", "where", "short"):
        data.pop(field, None)
    return {**node, "kind": kind if isinstance(kind, str) and kind != "ref" else "text",
            "text": text, "data": data}


def _rewrite(section, rows):
    applied = set()

    def replace_text(node):
        atom, text = node.get("atom"), node.get("text")
        if isinstance(atom, str) and atom in rows and isinstance(text, str):
            before, after = rows[atom]
            if hashlib.sha256(text.encode("utf-8")).hexdigest() == before:
                applied.add(atom)
                return _full_text(node, after)
        return node

    def retain_original_reference_text(node):
        if node.get("kind") == "ref" and isinstance(node.get("text"), str):
            data = node.get("data")
            targets = data.get("refs") if isinstance(data, dict) else None
            if isinstance(targets, list) and any(isinstance(target, str) and target in applied for target in targets):
                return _full_text(node, node["text"])
        return node

    revised = _map_nodes(section, replace_text)
    return _map_nodes(revised, retain_original_reference_text) if applied else revised


def apply(view, course):
    """Refresh exact matching text atoms on a copy of the affected lesson blocks."""
    try:
        stamp = EDIT_PATH.stat()
    except OSError:
        return view
    if stamp.st_size > 256 * 1024:
        return view
    groups = _edits(EDIT_PATH, (stamp.st_mtime_ns, stamp.st_size)).get(course)
    if not groups:
        return view
    units = []
    for unit in view["units"]:
        sections = []
        for section in unit["sections"]:
            pointer = section.get("ptr")
            rows = groups.get(pointer) if isinstance(pointer, str) else None
            sections.append(_rewrite(section, rows) if rows else section)
        units.append({**unit, "sections": sections})
    return {**view, "units": units}
