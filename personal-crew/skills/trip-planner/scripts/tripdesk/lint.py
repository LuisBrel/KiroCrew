"""Deterministic anti-slop & slot-completeness linter for Trip Desk plans."""

from __future__ import annotations

import re

CLICHE_RE = re.compile(
    r"\b(nestled|vibrant|unforgettable|hidden gem|bustling|stunning|soaked in|"
    r"culinary journey|must-see|breathtaking|tapestry|symphony of|"
    r"as you walk through|immerse yourself in|step into a world|something for everyone|"
    r"a true feast|rich history)\b",
    re.I,
)

MAX_SLOT_SUMMARY_CHARS = 240


def lint_stays(stays: dict | None) -> tuple[list[str], list[str]]:
    """Verify stay groups carry 2-adult private-toilet conditions, cancellation, and >=2 alternatives."""
    warnings: list[str] = []
    errors: list[str] = []
    if not isinstance(stays, dict) or not stays:
        return warnings, errors
    groups = stays.get("stays") or stays.get("groups") or []
    for idx, group in enumerate(groups):
        if not isinstance(group, dict):
            continue
        city = group.get("city") or group.get("place") or f"stays[{idx}]"
        cond = str(group.get("conditions") or "")
        choice = group.get("choice") or {}
        if not cond and not choice.get("conditions") and group.get("private_toilet") is not True:
            warnings.append(f"stays[{idx}] ({city}): missing explicit private-toilet / party conditions")
        if isinstance(choice, dict) and not choice.get("cancellation"):
            warnings.append(f"stays[{idx}] ({city}): choice missing cancellation terms")
        alts = group.get("alternatives") or [c for c in (group.get("candidates") or []) if c != choice]
        if len(alts) < 2:
            warnings.append(f"stays[{idx}] ({city}): fewer than 2 stay alternatives ({len(alts)})")
        for a_idx, alt in enumerate(alts):
            if isinstance(alt, dict) and not str(alt.get("url") or alt.get("book_url") or "").startswith(("http://", "https://")):
                errors.append(f"stays[{idx}] ({city}) alternative[{a_idx}]: missing http/https URL")
    return warnings, errors


def lint_plan(plan: dict | None, *, stays: dict | None = None) -> dict:
    """Check plan.json for prose slop, clichés, and missing structured day slots."""
    warnings: list[str] = []
    errors: list[str] = []
    if not isinstance(plan, dict) or not plan:
        return {"ok": True, "warnings": [], "errors": []}

    for idx, entry in enumerate(plan.get("pitch") or []):
        if isinstance(entry, dict):
            sent = str(entry.get("sentence") or "")
            if len(sent) > MAX_SLOT_SUMMARY_CHARS:
                warnings.append(f"pitch[{idx}].sentence exceeds {MAX_SLOT_SUMMARY_CHARS} chars ({len(sent)})")
            m = CLICHE_RE.search(sent)
            if m:
                errors.append(f"pitch[{idx}].sentence uses banned cliché {m.group(1)!r}")

    for d_idx, day in enumerate(plan.get("days") or []):
        if not isinstance(day, dict):
            continue
        day_label = f"days[{d_idx}] ({day.get('date') or day.get('day') or d_idx + 1})"
        variants = day.get("variants") or {}
        if not isinstance(variants, dict) or not variants:
            warnings.append(f"{day_label}: missing structured variants (chill/balanced/active)")
            continue
        for v_name, v_body in variants.items():
            if not isinstance(v_body, dict):
                continue
            for i_idx, item in enumerate(v_body.get("items") or []):
                if not isinstance(item, dict):
                    continue
                for field in ("title", "summary", "note", "notes"):
                    val = str(item.get(field) or "")
                    if not val:
                        continue
                    if len(val) > MAX_SLOT_SUMMARY_CHARS:
                        warnings.append(f"{day_label}.{v_name}.items[{i_idx}].{field} exceeds {MAX_SLOT_SUMMARY_CHARS} chars ({len(val)})")
                    m = CLICHE_RE.search(val)
                    if m:
                        errors.append(f"{day_label}.{v_name}.items[{i_idx}].{field} uses banned cliché {m.group(1)!r}")

    stay_w, stay_e = lint_stays(stays)
    warnings.extend(stay_w)
    errors.extend(stay_e)
    return {"ok": len(errors) == 0, "warnings": warnings, "errors": errors}


def templates() -> dict:
    """Return deterministic slot-filled JSON templates for weaker models."""
    return {
        "request": {
            "slug": "example-trip",
            "departure": "BCN",
            "date_kind": "fixed",
            "start_date": "2027-05-12",
            "end_date": "2027-05-19",
            "party": [{"age": 34, "role": "adult"}],
            "budget": {"amount": 2500, "currency": "EUR", "basis": "total"},
            "destination_kind": "country",
            "destination": "Japan",
            "route_shape": "open_jaw",
            "vibe": ["culture", "food", "low_incline"],
            "comparison_mode": "full_routes",
        },
        "day_slot": {
            "date": "2027-05-12",
            "place": "City Name",
            "title": "Short day title (< 60 chars)",
            "summary": "One-line day focus (< 140 chars)",
            "day_type": "full",
            "hard_end": "22:30",
            "variants": {
                "balanced": {
                    "items": [
                        {
                            "name": "Concrete venue or workshop (< 55 chars)",
                            "kind": "sight",
                            "address": "Street address or district",
                            "period": "morning",
                            "start": "09:30",
                            "minutes": 120,
                            "local": False,
                            "booking": {
                                "route": "https://official-site.example/tickets",
                                "language": "Local; English signage",
                                "no_show": "Timed entry required 7d ahead; no hold.",
                            },
                            "effort": {"level": "low", "ascent_m": 10, "gradient_percent": 3, "surface": "paved"},
                            "evidence": ["ev-001"],
                            "alternatives": [
                                {
                                    "name": "Indoor alternative (< 50 chars)",
                                    "why": "Short rain/low-incline reason (< 100 chars)",
                                    "url": "https://official-site.example/alt",
                                    "start": "09:30",
                                    "minutes": 120,
                                    "evidence": ["ev-002"],
                                }
                            ],
                        }
                    ]
                }
            },
            "weather_alternate": {"name": "Covered market fallback", "why": "Dry indoor option", "evidence": ["ev-002"]},
        },
        "stay_group": {
            "city": "City Name",
            "checkin": "2027-05-12",
            "checkout": "2027-05-18",
            "nights": 6,
            "currency": "EUR",
            "conditions": "2 adults · Private en-suite toilet & bathroom",
            "choice": {
                "kind": "Hotel / Ryokan",
                "name": "Property Name",
                "effective": {"total": 960, "currency": "EUR"},
                "price_complete": True,
                "cancellation": "Free cancellation until 3d prior",
                "book_url": "https://www.booking.com/",
                "evidence": ["ev-stay-01"],
            },
            "alternatives": [
                {
                    "kind": "Value Alternative",
                    "name": "Alt Property A",
                    "total": 780,
                    "currency": "EUR",
                    "conditions": "2 adults · Private en-suite toilet",
                    "tradeoff": "10 min further from JR station",
                    "url": "https://www.booking.com/",
                }
            ],
        },
        "car_rental": {
            "title": "Strategic Scenic Drive Segment",
            "pickup": "Pickup Hub",
            "dropoff": "Drop-off Hub",
            "start": "2027-05-18T09:00:00+09:00",
            "end": "2027-05-20T18:00:00+09:00",
            "waypoints": ["Stop 1", "Stop 2", "Stop 3"],
            "vehicle": "Compact automatic + ETC card",
            "cost": "EUR 240-310 (2-3d rental + one-way + tolls)",
            "requirements": "1949 Geneva IDP + physical licence + passport",
            "url": "https://rent.toyota.co.jp/eng/",
            "why": "Connects rural/alpine stops impossible cleanly by train.",
        },
    }
