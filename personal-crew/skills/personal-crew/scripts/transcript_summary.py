#!/usr/bin/env python3
"""Summarize a saved transcript excerpt using the configured loopback model only."""
from __future__ import annotations
import json
import re
import sys
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
from networking_summarize import summarize_page, summary_text_is_safe  # noqa: E402


_TIMESTAMP = re.compile(r"^\[\d{2}:\d{2}:\d{2}\] ", re.MULTILINE)
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[^\W\d_])|(?<=[。！？])\s*")
_DEPENDENT_START = re.compile(r"^(?:it|its|they|their|them|he|his|she|her|these|those)\b", re.I)
_LINE_IDS = r"[1-9][0-9]*(?:(?:[,;]\s*|\s+)[1-9][0-9]*)"
_LINE_LIST = re.compile(rf"{_LINE_IDS}{{0,23}}")
_SECTION_LIST = re.compile(rf"Section ([1-9][0-9]*): ({_LINE_IDS}{{0,23}})")
_SELECTION = re.compile(
    rf"Selected source lines: (.+?)"
    rf"(?:\s*[;.]\s*Priority source lines: (none|{_LINE_IDS}{{0,3}}))?\.?"
)
_EXCERPT_SEPARATOR = " … "
_MAX_EXCERPTS = 12
_MAX_DRAFT_CHARS = 1200


def _source_text(text: str) -> str:
    return " ".join(_TIMESTAMP.sub("", text).split())


def _source_units(text: str) -> list[str]:
    # The Panel uses the same zero stamp for every block of untimed text.
    lines = text.splitlines()
    blocks = lines if lines and all(line.startswith("[00:00:00] ") for line in lines) else text.split("\n\n")
    fragments = []
    for block in blocks:
        normalized = _source_text(block)
        start = 0
        for match in _SENTENCE_BOUNDARY.finditer(normalized):
            if match.start() > start:
                separator = match[0] if match.end() < len(normalized) else " "
                fragments.append((normalized[start:match.start()], separator))
            start = match.end()
        if start < len(normalized):
            fragments.append((normalized[start:], " "))

    # Keep an immediately preceding sentence when a line opens with a
    # pronoun, so the model cannot quote that line without its context.
    units = []
    for fragment, separator in fragments:
        if units and _DEPENDENT_START.match(fragment):
            previous, space = units.pop()
            units.append((previous + space + fragment, separator))
        else:
            units.append((fragment, separator))

    # Keep labels within the shared 40 KB request limit, including inputs
    # with many short sentences. Merge only adjacent complete source units.
    if len(units) <= 120:
        return [text for text, _ in units]
    size = (len(units) + 119) // 120
    return [
        "".join(unit + separator for unit, separator in units[start:start + size]).rstrip()
        for start in range(0, len(units), size)
    ]


def _source_sections(text: str) -> list[list[str]]:
    """Keep complete source units, including lists in untimed paragraph blocks."""
    units = _source_units(text)
    total = sum(len(unit) + 1 for unit in units)
    count = min(4, max(1, total // 500), max(1, len(units) // 3))
    if count == 1:
        return [units] if units else []
    positions = [0]
    for unit in units:
        positions.append(positions[-1] + len(unit) + 1)
    boundaries = [0]
    for part in range(1, count):
        candidates = range(boundaries[-1] + 1, len(units) - (count - part) + 1)
        boundaries.append(min(candidates, key=lambda i: abs(positions[i] * count - total * part)))
    return [units[first:last] for first, last in zip(boundaries, boundaries[1:] + [len(units)])]


def _source_ids(raw: str, sections: list[list[str]]) -> list[int] | None:
    if _LINE_LIST.fullmatch(raw):
        return [int(value) for value in re.split(r"[,;\s]+", raw)]
    grouped = raw.split(";")
    if len(grouped) != len(sections):
        return None

    result = []
    first = 1
    for number, (selection, section) in enumerate(zip(grouped, sections), start=1):
        match = _SECTION_LIST.fullmatch(selection.strip())
        if not match or int(match[1]) != number:
            return None
        ids = [int(value) for value in re.split(r"[,\s]+", match[2])]
        end = first + len(section)
        if any(not first <= index < end for index in ids):
            return None
        result.extend(ids)
        first = end
    return result if len(result) <= 24 else None


def _selected_excerpts(sections: list[list[str]], selection: str | None) -> str | None:
    """Resolve ranked IDs to verbatim source lines, with coverage in every section."""
    match = _SELECTION.fullmatch(" ".join((selection or "").split()))
    if not match:
        return None
    ids = _source_ids(match[1], sections)
    if ids is None:
        return None
    priorities = [] if match[2] in {None, "none"} else [int(value) for value in re.split(r"[,;\s]+", match[2])]
    source = [line for section in sections for line in section]
    if (len(set(ids)) != len(ids) or len(set(priorities)) != len(priorities)
            or any(index > len(source) for index in [*priorities, *ids])):
        return None
    ids = list(dict.fromkeys([*ids, *priorities]))
    groups = []
    section_by_id = {}
    first = 1
    for section_index, section in enumerate(sections):
        end = first + len(section)
        group = [index for index in ids if first <= index < end]
        groups.append(group)
        section_by_id.update(dict.fromkeys(group, section_index))
        first = end
    if not all(groups):
        return None

    # Charge a separator to each line against a budget with one extra separator.
    # Reserve room for a candidate from every uncovered section before spending
    # it on higher-ranked detail from a section that already has an excerpt.
    separator_chars = len(_EXCERPT_SEPARATOR)
    costs = {index: len(source[index - 1]) + separator_chars for index in ids}
    required = {section: min(costs[index] for index in group) for section, group in enumerate(groups)}
    reserved_chars = sum(required.values())
    budget = _MAX_DRAFT_CHARS + separator_chars
    if reserved_chars > budget:
        return None

    selected = set()
    remaining = budget
    ranked = [index for row in zip_longest(*groups) for index in row if index is not None]
    for index in dict.fromkeys([*priorities, *ranked]):
        section = section_by_id[index]
        reservation = required.get(section, 0)
        uncovered_after_selection = len(required) - (section in required)
        if (len(selected) + 1 + uncovered_after_selection > _MAX_EXCERPTS
                or costs[index] + reserved_chars - reservation > remaining):
            continue
        selected.add(index)
        remaining -= costs[index]
        reserved_chars -= required.pop(section, 0)
    if required:
        return None
    answer = _EXCERPT_SEPARATOR.join(source[index - 1] for index in sorted(selected))
    return answer if summary_text_is_safe(answer) else None


def main():
    try:
        raw = sys.stdin.read(120_001)
        if len(raw) > 120_000:
            raise ValueError("input too large")
        data = json.loads(raw)
        text = data["text"]
        if not isinstance(text, str) or not text or len(text) > 39_000:
            raise ValueError("invalid excerpt")
        sections = _source_sections(text)
        line_number = 0
        labeled_sections = []
        for number, units in enumerate(sections, start=1):
            lines = [f"Section {number}"]
            for unit in units:
                line_number += 1
                lines.append(f"{line_number}. {unit}")
            labeled_sections.append("\n".join(lines))
        labeled_source = "\n\n".join(labeled_sections)
        selection = summarize_page(
            "Select source lines covering every section of the transcript, with each section's most useful lines first.",
            str(data.get("title") or "Transcript")[:1000], labeled_source, ROOT, ROOT,
            response_instructions=(
                "Exact output example: Selected source lines: Section 1: 2, 1, 4; Section 2: 7, 9, 6; Priority source lines: 7, 2. "
                "List the given section labels and three or four distinct line numbers per section, or all if fewer. "
                "Put an event's name and actual date first, then unique facts before definitions and extra description. "
                "In Priority source lines list at most four of your choices, one for each available kind: a complete date list, "
                "specific practical advice, the cause of an explicit difference, and a major topic not yet covered. "
                "Use none if all four are absent. Return only the labels and numbers, with no prose or ending punctuation."
            ),
            bound_occamy_reasoning=True,
        )
        answer = _selected_excerpts(sections, selection)
        if not answer:
            print(json.dumps({"ok": False, "error": "local_summary_unavailable"}))
            return 1
        print(json.dumps({"ok": True, "summary": answer}, ensure_ascii=False))
        return 0
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        print(json.dumps({"ok": False, "error": "invalid_summary_input"}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
