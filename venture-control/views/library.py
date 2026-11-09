"""Library viewer: each rule with its status, check date and link health (0.17.0).

Reads ``Business/Library/{EU|DE|ES|...}/*.yaml`` and ``watch-list.md``. Before knowledge-curator has copied the
starting library into the Business folder, it shows the copy shipped in ``skills/country-rules/library/`` and
says so. Link health comes from the last monthly check (library-refresh SOP): this view never opens a link.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .business import APP_ROOT, Reader, day, short

SHIPPED = APP_ROOT / "skills" / "country-rules" / "library"
LAYER = re.compile(r"EU|[A-Z]{2}")
ENTRY_ID = re.compile(r"[a-z]{2}(?:-[a-z0-9]+)+")
KEY = re.compile(r"([a-z_]+):(?:[ \t]+(.*))?")
STATUSES = ("in-force", "announced", "pending", "changed", "link-broken")
LISTS = ("official", "explainer", "to_verify", "used_by")
REQUIRED = ("id", "country", "topic", "rule", "official", "checked", "next_check", "status")
MAX_ENTRY = 64 * 1024
MAX_WATCH = 100
HEALTH = {
    "link-broken": "A link no longer answers. Review the entry before relying on it.",
    "changed": "The page changed since the last check. Review the entry before relying on it.",
    "never-checked": "No link has been read yet. Never rely on it; ask the professional the entry names.",
    "check-due": "The monthly check is overdue. Check the entry before relying on it.",
    "pending": "Pending: promised or waiting for publication. Never relied on as law.",
    "no-official": "Explainer only, not checked against an official source.",
    "announced": "An announced change, not in force yet (see the watch list).",
    "ok": "Links read on the check date.",
}
SHIPPED_NOTE = ("This is the starting library shipped with the app. Your own library lives in Business/Library "
                "once knowledge-curator copies it there at setup; from then on that copy is the one that counts.")
CHECK_NOTE = ("Venture does not open these links itself. Link health is what the last monthly check "
              "(library-refresh) wrote into each entry.")


class EntryError(ValueError):
    pass


_PENDING = object()


def _quoted(text: str) -> tuple[str, str]:
    if text[0] == '"':
        try:
            value, end = json.JSONDecoder().raw_decode(text)
        except ValueError as exc:
            raise EntryError("a quoted value does not close") from exc
        if not isinstance(value, str):
            raise EntryError("a quoted value is not text")
        return value, text[end:]
    out, i = [], 1
    while i < len(text):
        if text[i] == "'":
            if text[i + 1:i + 2] == "'":
                out.append("'")
                i += 2
                continue
            return "".join(out), text[i + 1:]
        out.append(text[i])
        i += 1
    raise EntryError("a quoted value does not close")


def _rest(rest: str) -> None:
    rest = rest.strip()
    if rest and not rest.startswith("#"):
        raise EntryError("text after a quoted value")


def _plain(text: str) -> Any:
    text = re.split(r"[ \t]#", text, maxsplit=1)[0].strip()
    if text in ("", "null", "~", "Null", "NULL"):
        return None
    if text in ("true", "false"):
        return text == "true"
    if text[0] in "[]{}&*!|>%@`":
        raise EntryError("unsupported value")
    return text


def _value(text: str) -> Any:
    text = text.strip()
    if text[:1] in ('"', "'"):
        value, rest = _quoted(text)
        _rest(rest)
        return value
    if text.startswith("["):
        body = re.split(r"\][ \t]*(?:#.*)?$", text[1:], maxsplit=1)
        if len(body) != 2 or body[1]:
            raise EntryError("an inline list does not close")
        items, inner = [], body[0].strip()
        while inner:
            if inner[0] in ('"', "'"):
                item, inner = _quoted(inner)
            else:
                item, _, inner = inner.partition(",")
                item = _plain(item)
                inner = "," + inner if _ else ""
            items.append(item)
            inner = inner.strip()
            if inner.startswith(","):
                inner = inner[1:].strip()
                if not inner:
                    raise EntryError("an inline list ends with a comma")
            elif inner:
                raise EntryError("an inline list needs commas")
        return items
    return _plain(text)


def parse_entry(text: str) -> dict[str, Any]:
    """The flat YAML of one library entry: scalars, quoted text and lists (block or inline). Nothing else."""
    out: dict[str, Any] = {}
    key = None
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") or stripped == "-":
            if key is None or not (out[key] is _PENDING or isinstance(out[key], list)) or not line.startswith((" ", "-")):
                raise EntryError("a list item without its key")
            if out[key] is _PENDING:
                out[key] = []
            out[key].append(_value(stripped[1:]) if stripped != "-" else None)
            continue
        if line[0] in " \t":
            raise EntryError("unexpected indentation")
        m = KEY.fullmatch(line)
        if not m:
            raise EntryError("a line that is not 'key: value'")
        if key is not None and out[key] is _PENDING:
            out[key] = None
        key = m.group(1)
        if key in out:
            raise EntryError("a key appears twice: " + key)
        value = (m.group(2) or "").strip()
        out[key] = _PENDING if value == "" or value.startswith("#") else _value(value)
    if key is not None and out[key] is _PENDING:
        out[key] = None
    return out


def _links(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [v[:500] for v in value if isinstance(v, str) and v.startswith(("https://", "http://"))][:8]


def health(entry: dict[str, Any], today: date) -> str:
    status = entry.get("status")
    if status == "link-broken":
        return "link-broken"
    if status == "changed":
        return "changed"
    if day(entry.get("checked")) is None:
        return "never-checked"
    due = day(entry.get("next_check"))
    if due is None or due < today:
        return "check-due"
    if status == "pending":
        return "pending"
    if not _links(entry.get("official")):
        return "no-official"
    if status == "announced":
        return "announced"
    return "ok"


def entry_row(entry: dict[str, Any], rel: str, layer: str, today: date) -> dict[str, Any]:
    state = health(entry, today)
    return {"id": entry.get("id"), "file": rel, "layer": layer, "country": short(entry.get("country"), 8),
            "topic": short(entry.get("topic"), 80), "status": entry.get("status"),
            "checked": short(str(entry["checked"]) if entry.get("checked") is not None else None, 10),
            "next_check": short(str(entry["next_check"]) if entry.get("next_check") is not None else None, 10),
            "official": _links(entry.get("official")), "explainer": _links(entry.get("explainer")),
            "to_verify": len(entry.get("to_verify") or []) if isinstance(entry.get("to_verify") or [], list) else 0,
            "rule": short(entry.get("rule"), 900), "applies_when": short(entry.get("applies_when"), 300),
            "ask_a_professional": short(entry.get("ask_a_professional"), 300),
            "health": state, "health_text": HEALTH[state]}


def _problem_in(entry: dict[str, Any], name: str) -> str | None:
    missing = [k for k in REQUIRED if k not in entry]
    if missing:
        return "missing " + ", ".join(missing)
    if not isinstance(entry["id"], str) or not ENTRY_ID.fullmatch(entry["id"]) or entry["id"] + ".yaml" != name:
        return "its id does not match the file name"
    if entry["status"] not in STATUSES:
        return "unknown status"
    for key in LISTS:
        if key in entry and entry[key] is not None and not isinstance(entry[key], list):
            return key + " is not a list"
    for key in ("checked", "next_check"):
        if entry[key] is not None and day(str(entry[key])) is None:
            return key + " is not a date"
    return None


def watch_rows(text: str | None) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in (text or "").split("\n"):
        line = line.strip()
        if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]+\|?", line):
            continue
        cells = [c.strip().strip("`")[:300] for c in line.strip("|").split("|")][:6]
        rows.append(cells)
        if len(rows) > MAX_WATCH:
            break
    return rows


def library_view(reader: Reader | None, today: date, *, reason: str | None = None) -> dict[str, Any]:
    """Entries from Business/Library when it exists, else the shipped starting copy (labelled)."""
    if reader is not None and reader.path("Library") is not None:
        source, base, lib = "business", "Library/", reader
    else:
        source, base, lib = "shipped", "", Reader(SHIPPED)
    rows, counts = [], {}
    for layer in lib.entries(base.rstrip("/"), dirs=True):
        if not LAYER.fullmatch(layer):
            continue
        for name in lib.entries(base + layer, dirs=False, suffix=".yaml"):
            rel = base + layer + "/" + name
            text = lib.text(rel, MAX_ENTRY)
            if text is None:
                continue
            try:
                entry = parse_entry(text)
            except EntryError as exc:
                lib.problem(rel, "could not be read: " + str(exc))
                continue
            problem = _problem_in(entry, name)
            if problem:
                lib.problem(rel, problem)
                continue
            row = entry_row(entry, rel, layer, today)
            rows.append(row)
            counts[row["health"]] = counts.get(row["health"], 0) + 1
    watch = watch_rows(lib.text(base + "watch-list.md", 64 * 1024))
    body = {"source": source, "entries": rows, "health_counts": counts,
            "watch_list": {"header": watch[0] if watch else [], "rows": watch[1:]},
            "check_note": CHECK_NOTE, "problems": lib.problems, "truncated": lib.truncated}
    if source == "shipped":
        body["source_note"] = SHIPPED_NOTE
    if reason:
        body["business_folder"] = reason
    return body
