#!/usr/bin/env python3
"""Validate structural and arithmetic invariants in an assessment blueprint."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


ALLOWED_TYPES = {
    "single_choice",
    "multiple_select",
    "matching",
    "ordering",
    "numeric",
    "open_response",
}


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    requested = data.get("requested")
    sections = data.get("sections")

    if not isinstance(requested, dict):
        errors.append("requested must be an object")
        requested = {}
    if not isinstance(sections, list) or not sections:
        errors.append("sections must be a non-empty array")
        sections = []

    for key in ("duration_minutes", "item_count", "section_count", "points"):
        if not is_number(requested.get(key)):
            errors.append(f"requested.{key} must be a finite number")

    seen_sections: set[str] = set()
    seen_items: set[str] = set()
    total_items = 0
    total_minutes = 0.0
    total_points = 0.0

    for section_index, section in enumerate(sections):
        prefix = f"sections[{section_index}]"
        if not isinstance(section, dict):
            errors.append(f"{prefix} must be an object")
            continue

        section_id = section.get("id")
        if not isinstance(section_id, str) or not section_id.strip():
            errors.append(f"{prefix}.id must be a non-empty string")
        elif section_id in seen_sections:
            errors.append(f"duplicate section id: {section_id}")
        else:
            seen_sections.add(section_id)

        minutes = section.get("duration_minutes")
        points = section.get("points")
        items = section.get("items", [])

        if not is_number(minutes) or minutes < 0:
            errors.append(f"{prefix}.duration_minutes must be non-negative")
        else:
            total_minutes += float(minutes)
        if not is_number(points) or points < 0:
            errors.append(f"{prefix}.points must be non-negative")
        else:
            total_points += float(points)
        if not isinstance(items, list):
            errors.append(f"{prefix}.items must be an array")
            continue

        declared_count = section.get("item_count")
        if declared_count is not None and declared_count != len(items):
            errors.append(
                f"{prefix}.item_count is {declared_count} but items length is {len(items)}"
            )
        total_items += len(items)

        item_point_sum = 0.0
        for item_index, item in enumerate(items):
            item_prefix = f"{prefix}.items[{item_index}]"
            if not isinstance(item, dict):
                errors.append(f"{item_prefix} must be an object")
                continue

            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id.strip():
                errors.append(f"{item_prefix}.id must be a non-empty string")
            elif item_id in seen_items:
                errors.append(f"duplicate item id: {item_id}")
            else:
                seen_items.add(item_id)

            item_type = item.get("type")
            if item_type not in ALLOWED_TYPES:
                errors.append(f"{item_prefix}.type must be one of {sorted(ALLOWED_TYPES)}")
            item_points = item.get("points")
            if is_number(item_points) and item_points >= 0:
                item_point_sum += float(item_points)
            elif item_points is not None:
                errors.append(f"{item_prefix}.points must be non-negative")

            if item_type == "single_choice":
                options = item.get("options")
                answer = item.get("answer")
                if not isinstance(options, list) or len(options) < 2:
                    errors.append(f"{item_prefix}.options needs at least two entries")
                elif not isinstance(answer, int) or isinstance(answer, bool):
                    errors.append(f"{item_prefix}.answer must be an option index")
                elif answer < 0 or answer >= len(options):
                    errors.append(f"{item_prefix}.answer is outside options")

            elif item_type == "multiple_select":
                options = item.get("options")
                answer = item.get("answer")
                if not isinstance(options, list) or len(options) < 2:
                    errors.append(f"{item_prefix}.options needs at least two entries")
                if not isinstance(answer, list) or not answer:
                    errors.append(f"{item_prefix}.answer must be a non-empty array")
                elif len(set(answer)) != len(answer):
                    errors.append(f"{item_prefix}.answer contains duplicates")
                elif not isinstance(options, list) or any(
                    not isinstance(index, int)
                    or isinstance(index, bool)
                    or index < 0
                    or index >= len(options)
                    for index in answer
                ):
                    errors.append(f"{item_prefix}.answer contains an invalid option index")
                if item.get("partial_credit") not in {
                    None,
                    "exact",
                    "proportional",
                    "per_correct_minus_incorrect",
                    "criterion",
                }:
                    errors.append(f"{item_prefix}.partial_credit is not recognized")

            elif item_type == "matching":
                pairs = item.get("pairs")
                if not isinstance(pairs, list) or len(pairs) < 2:
                    errors.append(f"{item_prefix}.pairs needs at least two entries")
                else:
                    left = [pair.get("left_id") for pair in pairs if isinstance(pair, dict)]
                    right = [pair.get("right_id") for pair in pairs if isinstance(pair, dict)]
                    if len(left) != len(pairs) or len(right) != len(pairs):
                        errors.append(f"{item_prefix}.pairs entries need left_id and right_id")
                    elif len(set(left)) != len(left) or len(set(right)) != len(right):
                        errors.append(f"{item_prefix}.pairs IDs must be unique within each side")

            elif item_type == "ordering":
                tokens = item.get("tokens")
                answer = item.get("answer")
                if not isinstance(tokens, list) or len(tokens) < 2:
                    errors.append(f"{item_prefix}.tokens needs at least two entries")
                elif not isinstance(answer, list):
                    errors.append(f"{item_prefix}.answer must be an array")
                elif sorted(answer) != sorted(range(len(tokens))):
                    errors.append(f"{item_prefix}.answer must be a permutation of token indices")
                if item.get("partial_credit") not in {None, "exact", "adjacent_pairs"}:
                    errors.append(f"{item_prefix}.partial_credit is not recognized")

            elif item_type == "numeric":
                target = item.get("answer")
                tolerance = item.get("tolerance")
                if not is_number(target):
                    errors.append(f"{item_prefix}.answer must be numeric")
                if not is_number(tolerance) or tolerance < 0:
                    errors.append(f"{item_prefix}.tolerance must be non-negative")
                if not isinstance(item.get("unit", ""), str):
                    errors.append(f"{item_prefix}.unit must be a string")

            elif item_type == "open_response":
                rubric = item.get("rubric")
                if not isinstance(rubric, list) or not rubric:
                    errors.append(f"{item_prefix}.rubric must be a non-empty array")
                elif is_number(item_points):
                    rubric_points = 0.0
                    valid = True
                    for criterion_index, criterion in enumerate(rubric):
                        if not isinstance(criterion, dict) or not is_number(criterion.get("points")):
                            errors.append(
                                f"{item_prefix}.rubric[{criterion_index}].points must be numeric"
                            )
                            valid = False
                        else:
                            rubric_points += float(criterion["points"])
                    if valid and not math.isclose(rubric_points, float(item_points)):
                        errors.append(
                            f"{item_prefix}.rubric sums to {rubric_points}, "
                            f"not item points {item_points}"
                        )

            if item_type != "open_response" and item.get("rationale") in (None, ""):
                errors.append(f"{item_prefix}.rationale is required")
            if item.get("objective_id") in (None, ""):
                errors.append(f"{item_prefix}.objective_id is required")
            if item.get("source") in (None, {}):
                errors.append(f"{item_prefix}.source is required")

        if items and not math.isclose(item_point_sum, float(points or 0)):
            errors.append(
                f"{prefix} item points sum to {item_point_sum}, not section points {points}"
            )

    requested_count = requested.get("item_count")
    if is_number(requested_count) and total_items != requested_count:
        errors.append(f"total item count is {total_items}, not requested {requested_count}")
    requested_sections = requested.get("section_count")
    if is_number(requested_sections) and len(sections) != requested_sections:
        errors.append(f"section count is {len(sections)}, not requested {requested_sections}")
    requested_minutes = requested.get("duration_minutes")
    if is_number(requested_minutes) and not math.isclose(total_minutes, float(requested_minutes)):
        errors.append(f"duration is {total_minutes}, not requested {requested_minutes}")
    requested_points = requested.get("points")
    if is_number(requested_points) and not math.isclose(total_points, float(requested_points)):
        errors.append(f"points are {total_points}, not requested {requested_points}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    args = parser.parse_args()

    try:
        data = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, indent=2))
        return 2

    if not isinstance(data, dict):
        print(json.dumps({"ok": False, "errors": ["root must be an object"]}, indent=2))
        return 2

    errors = validate(data)
    print(json.dumps({"ok": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
