"""A detailed, self-contained route atlas.

The SVG uses coordinates when every overnight stop has them and falls back to an
ordered journey strip otherwise. It never downloads tiles or remote assets. A
compact map sits above a city ledger that carries the facts a route diagram needs
to be useful: nights, date window, theme, transfer mode/time and day-trip names.
"""

from __future__ import annotations

import hashlib
import math

WIDTH = 1080
MAP_X = 72
MAP_Y = 70
MAP_W = WIDTH - 2 * MAP_X
MAP_H = 245
LEDGER_TOP = 350
LEDGER_COLS = 3


def _safe(value) -> str:
    return "" if value is None else str(value).strip()


def _esc(value) -> str:
    return (
        _safe(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _duration(minutes: int) -> str:
    if minutes <= 0:
        return "time not recorded"
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours} h {rest} min"
    if hours:
        return f"{hours} h"
    return f"{rest} min"


def _project(stops: list[dict]) -> tuple[list[tuple[float, float]], bool]:
    """Project coordinates with one scale, preserving approximate map shape."""
    coords = [stop.get("coords") for stop in stops]
    if not all(isinstance(pair, (list, tuple)) and len(pair) == 2 for pair in coords):
        step = MAP_W / max(1, len(stops) - 1) if len(stops) > 1 else 0
        return [
            (MAP_X + (index * step if len(stops) > 1 else MAP_W / 2), MAP_Y + MAP_H / 2)
            for index in range(len(stops))
        ], False
    try:
        pairs = [(float(pair[0]), float(pair[1])) for pair in coords]
    except (TypeError, ValueError):
        return _project([{**stop, "coords": None} for stop in stops])

    lats = [lat for lat, _ in pairs]
    lons = [lon for _, lon in pairs]
    mean_lat = math.radians(sum(lats) / len(lats))
    xs = [(lon - min(lons)) * math.cos(mean_lat) for _, lon in pairs]
    ys = [max(lats) - lat for lat, _ in pairs]
    span_x = max(xs) - min(xs)
    span_y = max(ys) - min(ys)
    if span_x <= 1e-12 and span_y <= 1e-12:
        points = [(MAP_X + MAP_W / 2, MAP_Y + MAP_H / 2) for _ in stops]
        return points, False
    scale = min(
        (MAP_W - 18) / span_x if span_x > 1e-12 else float("inf"),
        (MAP_H - 18) / span_y if span_y > 1e-12 else float("inf"),
    )
    drawn_w = span_x * scale
    drawn_h = span_y * scale
    x0 = MAP_X + (MAP_W - drawn_w) / 2
    y0 = MAP_Y + (MAP_H - drawn_h) / 2
    return [(x0 + x * scale, y0 + y * scale) for x, y in zip(xs, ys)], True


def _leg_for(stops: list[dict], legs: list[dict], start: dict, end: dict) -> dict:
    for leg in legs:
        if (
            isinstance(leg, dict)
            and _safe(leg.get("from")) == _safe(start.get("place"))
            and _safe(leg.get("to")) == _safe(end.get("place"))
        ):
            return leg
    return {}


def _date_window(stop: dict) -> str:
    start = _safe(stop.get("start") or stop.get("checkin") or stop.get("arrival_date"))
    end = _safe(stop.get("end") or stop.get("checkout") or stop.get("departure_date"))
    if start and end:
        return f"{start} → {end}"
    return start or end


def _ledger_card(index: int, stop: dict, *, x: float, y: float, width: float) -> str:
    place = _esc(stop.get("place") or f"Stop {index + 1}")
    nights = _int(stop.get("nights"))
    date_window = _esc(_date_window(stop))
    theme = _esc(stop.get("theme") or stop.get("hook"))
    trip_names = [
        _safe(item)
        for item in (stop.get("day_trips") or [])
        if _safe(item)
    ] if isinstance(stop.get("day_trips"), list) else []
    trips = " · ".join(trip_names[:3])
    if len(trip_names) > 3:
        trips += f" +{len(trip_names) - 3}"
    lines = [
        f'<text x="{x + 42:.1f}" y="{y + 22:.1f}" font-size="14" font-weight="750" '
        f'fill="currentColor">{place}</text>',
        f'<text x="{x + 42:.1f}" y="{y + 40:.1f}" font-size="11" fill="currentColor" opacity=".72">'
        f'{nights} night{"s" if nights != 1 else ""}'
        f'{(" · " + date_window) if date_window else ""}</text>',
    ]
    if theme:
        lines.append(
            f'<text x="{x + 42:.1f}" y="{y + 57:.1f}" font-size="10.5" fill="currentColor" '
            f'opacity=".72">{theme[:58]}</text>'
        )
    if trips:
        lines.append(
            f'<text x="{x + 42:.1f}" y="{y + 73:.1f}" font-size="10" fill="currentColor" '
            f'opacity=".62">Day trips: {_esc(trips)}</text>'
        )
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="82" rx="13" '
        'fill="var(--card)" stroke="var(--line)"/>'
        f'<circle cx="{x + 21:.1f}" cy="{y + 25:.1f}" r="12" fill="#2f6f4f"/>'
        f'<text x="{x + 21:.1f}" y="{y + 29:.1f}" text-anchor="middle" font-size="10" '
        f'font-weight="800" fill="#fff">{index + 1}</text>'
        + "".join(lines)
    )


def route_svg(skeleton: dict, *, title: str = "Route") -> str:
    raw_stops = skeleton.get("stops") if isinstance(skeleton, dict) else None
    stops = [
        stop for stop in (raw_stops if isinstance(raw_stops, list) else [])
        if isinstance(stop, dict) and _safe(stop.get("place"))
    ]
    if not stops:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" role="img" '
            'aria-label="no stops yet" width="1" height="1"></svg>'
        )
    raw_legs = skeleton.get("legs") if isinstance(skeleton, dict) else None
    legs = [leg for leg in (raw_legs if isinstance(raw_legs, list) else []) if isinstance(leg, dict)]
    points, from_coords = _project(stops)
    rows = math.ceil(len(stops) / LEDGER_COLS)
    height = max(490, LEDGER_TOP + rows * 94 + 38)
    marker_id = "route-arrow-" + hashlib.sha256(
        ("|".join(_safe(stop.get("place")) for stop in stops) + title).encode("utf-8")
    ).hexdigest()[:10]

    grid = ""
    if from_coords:
        grid = "".join(
            f'<line x1="{MAP_X}" y1="{MAP_Y + row * MAP_H / 4:.1f}" '
            f'x2="{MAP_X + MAP_W}" y2="{MAP_Y + row * MAP_H / 4:.1f}" '
            'stroke="var(--line)" stroke-width=".7" opacity=".55"/>'
            for row in range(5)
        ) + "".join(
            f'<line x1="{MAP_X + col * MAP_W / 6:.1f}" y1="{MAP_Y}" '
            f'x2="{MAP_X + col * MAP_W / 6:.1f}" y2="{MAP_Y + MAP_H}" '
            'stroke="var(--line)" stroke-width=".7" opacity=".55"/>'
            for col in range(7)
        )

    lines, leg_labels, pins = [], [], []
    for index in range(len(stops) - 1):
        start, end = points[index], points[index + 1]
        leg = _leg_for(stops, legs, stops[index], stops[index + 1])
        dash = ' stroke-dasharray="8 6"' if leg.get("travel_day") else ""
        lines.append(
            f'<line x1="{start[0]:.1f}" y1="{start[1]:.1f}" x2="{end[0]:.1f}" y2="{end[1]:.1f}" '
            f'stroke="#2f6f4f" stroke-width="3.2" opacity=".62"{dash} '
            f'marker-end="url(#{marker_id})"/>'
        )
        mode = _safe(leg.get("mode") or "transfer").upper()
        minutes = _int(leg.get("minutes"))
        label = f"{mode} · {_duration(minutes)}"
        if leg.get("travel_day"):
            label += " · travel day"
        segment_length = math.dist(start, end)
        # Very short metro hops sit on top of two city pins. Keep them in the leg
        # table instead of turning the map into overlapping labels.
        if minutes < 45 or segment_length < 95:
            continue
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2 + (-16 if index % 2 else 16)
        width = max(96, min(190, 7.2 * len(label) + 24))
        leg_labels.append(
            f'<rect x="{mx - width / 2:.1f}" y="{my - 11:.1f}" width="{width:.1f}" height="22" '
            'rx="11" fill="var(--card)" stroke="var(--line)"/>'
            f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="currentColor">{_esc(label)}</text>'
        )

    for index, ((x, y), stop) in enumerate(zip(points, stops)):
        nights = _int(stop.get("nights"))
        below = index % 2 == 0
        name_y = y + 30 if below else y - 28
        nights_y = y + 45 if below else y - 43
        pins.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="#2f6f4f" '
            f'stroke="var(--card)" stroke-width="4"/>'
            f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="850" fill="#fff">{index + 1}</text>'
            f'<text x="{x:.1f}" y="{name_y:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="currentColor">{_esc(stop.get("place"))}</text>'
            f'<text x="{x:.1f}" y="{nights_y:.1f}" text-anchor="middle" font-size="9.5" '
            f'fill="currentColor" opacity=".65">'
            f'{nights}n</text>'
        )

    gap = 13
    card_w = (WIDTH - 2 * MAP_X - gap * (LEDGER_COLS - 1)) / LEDGER_COLS
    ledger = []
    for index, stop in enumerate(stops):
        row, col = divmod(index, LEDGER_COLS)
        ledger.append(
            _ledger_card(
                index,
                stop,
                x=MAP_X + col * (card_w + gap),
                y=LEDGER_TOP + row * 94,
                width=card_w,
            )
        )

    entry = _esc((skeleton.get("entry") if isinstance(skeleton, dict) else "") or stops[0].get("place"))
    exit_ = _esc((skeleton.get("exit") if isinstance(skeleton, dict) else "") or stops[-1].get("place"))
    nights_total = sum(_int(stop.get("nights")) for stop in stops)
    travel_days = sum(1 for leg in legs if leg.get("travel_day"))
    attribution = (
        " · coordinates © OpenStreetMap contributors (ODbL)"
        if from_coords else " · ordered journey; add stop coordinates for a geographic view"
    )
    aria = (
        f"{title}: {len(stops)} stops, {nights_total} nights, "
        f"{travel_days} travel day{'s' if travel_days != 1 else ''}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="100%" '
        f'role="img" aria-label="{_esc(aria)}">'
        f'<title>{_esc(title)}</title>'
        f'<defs><marker id="{marker_id}" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#2f6f4f" opacity=".62"/>'
        "</marker></defs>"
        f'<text x="{MAP_X}" y="25" font-size="13" font-weight="750" fill="currentColor">'
        f"{_esc(title)}</text>"
        f'<text x="{MAP_X}" y="43" font-size="10.5" fill="currentColor" opacity=".68">'
        f"{len(stops)} stops · {nights_total} nights · "
        f"{travel_days} travel day{'s' if travel_days != 1 else ''}</text>"
        f'<text x="{WIDTH - MAP_X}" y="25" text-anchor="end" font-size="10" '
        f'font-weight="750" fill="#2f6f4f">ENTRY · {entry}</text>'
        f'<text x="{WIDTH - MAP_X}" y="43" text-anchor="end" font-size="10" '
        f'font-weight="750" fill="#2f6f4f">EXIT · {exit_}</text>'
        f'<rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="18" '
        'fill="color-mix(in srgb,var(--accent) 5%,var(--card))" stroke="var(--line)"/>'
        + grid
        + "".join(lines)
        + "".join(leg_labels)
        + "".join(pins)
        + f'<text x="{MAP_X}" y="{LEDGER_TOP - 18}" font-size="11" font-weight="750" '
        'fill="currentColor">City ledger</text>'
        + "".join(ledger)
        + f'<text x="{MAP_X}" y="{height - 12}" font-size="10.5" fill="currentColor" opacity=".66">'
        f"{_esc(title)}{_esc(attribution)}</text>"
        "</svg>"
    )
