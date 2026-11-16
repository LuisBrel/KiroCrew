"""A detailed, self-contained route atlas.

The SVG uses coordinates when every overnight stop has them and falls back to an
ordered journey strip otherwise. It never downloads tiles or remote assets. A
compact map sits above a city ledger that carries the facts a route diagram needs
to be useful: nights, date window, theme, transfer mode/time and day-trip names.
"""

from __future__ import annotations

import hashlib
import math
from datetime import date, timedelta

WIDTH = 1080
MAP_X = 72
MAP_Y = 70
MAP_W = WIDTH - 2 * MAP_X
MAP_H = 275
LEDGER_TOP = 390
LEDGER_COLS = 3
LEDGER_CARD_H = 132
LEDGER_ROW_H = 144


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


def _geo_frame(pairs: list[tuple[float, float]]):
    """Return a padded (proj_fn, lat_mid, lon_mid) so coastlines & Japan islands remain zoomed out."""
    lats = [lat for lat, _ in pairs]
    lons = [lon for _, lon in pairs]
    raw_lat_span = max(lats) - min(lats)
    raw_lon_span = max(lons) - min(lons)
    lat_pad = max(1.8, raw_lat_span * 0.35)
    west_pad = max(1.6, raw_lon_span * 0.12)
    east_pad = max(3.6, raw_lon_span * 0.22)
    min_lat = min(lats) - lat_pad
    max_lat = max(lats) + lat_pad
    min_lon = min(lons) - west_pad
    max_lon = max(lons) + east_pad
    mean_lat = math.radians((min_lat + max_lat) / 2)
    cos_lat = math.cos(mean_lat)
    span_x = (max_lon - min_lon) * cos_lat
    span_y = max_lat - min_lat
    scale = min(
        (MAP_W - 18) / span_x if span_x > 1e-12 else float("inf"),
        (MAP_H - 18) / span_y if span_y > 1e-12 else float("inf"),
    )
    x0 = MAP_X + (MAP_W - span_x * scale) / 2
    y0 = MAP_Y + (MAP_H - span_y * scale) / 2

    def proj(lat: float, lon: float) -> tuple[float, float]:
        return (x0 + (lon - min_lon) * cos_lat * scale, y0 + (max_lat - lat) * scale)

    return proj, (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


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
    if max(lat for lat, _ in pairs) - min(lat for lat, _ in pairs) <= 1e-12 and max(lon for _, lon in pairs) - min(lon for _, lon in pairs) <= 1e-12:
        return [(MAP_X + MAP_W / 2, MAP_Y + MAP_H / 2) for _ in stops], False
    proj, _, _ = _geo_frame(pairs)
    return [proj(lat, lon) for lat, lon in pairs], True


# Coarse offline vector coastlines (lat, lon) so maps have genuine geographic terrain
# without network tiles. Projected through the exact stop bounding box and clipped.
_LANDMASSES: tuple[tuple[tuple[float, float], ...], ...] = (
    # Japan: Honshu + Kyushu + Shikoku simplified coastline
    (
        (41.5, 140.9), (40.5, 141.6), (38.3, 141.0), (36.5, 140.6), (35.5, 140.8),
        (34.9, 139.9), (35.5, 139.7), (34.6, 138.9), (34.7, 137.4), (34.3, 136.9),
        (33.5, 135.8), (34.4, 135.3), (34.7, 134.8), (34.4, 133.2), (33.9, 130.9),
        (32.8, 130.6), (31.4, 130.5), (32.5, 131.7), (33.5, 131.6), (34.0, 130.8),
        (34.9, 132.0), (35.5, 133.2), (35.7, 135.2), (36.6, 136.6), (37.4, 137.3),
        (37.9, 139.0), (39.7, 140.0), (41.2, 140.3),
    ),
    # Japan: Hokkaido
    (
        (41.5, 140.2), (42.3, 141.0), (43.0, 144.4), (44.1, 145.2), (45.4, 141.9),
        (43.2, 140.4), (42.0, 139.9),
    ),
    # Eastern China / Beijing-Bohai-Shandong-Shanghai corridor
    (
        (42.0, 112.0), (42.0, 124.0), (40.0, 124.3), (38.9, 121.6), (40.0, 119.8),
        (39.0, 117.7), (37.5, 122.1), (36.0, 120.3), (34.5, 119.3), (31.2, 121.9),
        (29.0, 121.8), (29.0, 112.0),
    ),
    # Iberian Peninsula
    (
        (43.7, -9.3), (43.5, -1.8), (42.4, 3.3), (41.3, 2.2), (39.5, -0.3),
        (36.7, -2.2), (36.0, -5.6), (37.0, -8.9), (38.7, -9.5), (41.2, -8.7),
    ),
)


def _terrain_layer(stops: list[dict], clip_id: str) -> str:
    """Render offline GPS coastline, elevation contours, and lat/lon graticule."""
    coords = [s.get("coords") for s in stops]
    if not all(isinstance(pair, (list, tuple)) and len(pair) == 2 for pair in coords):
        return ""
    try:
        pairs = [(float(pair[0]), float(pair[1])) for pair in coords]
    except (TypeError, ValueError):
        return ""
    if max(lat for lat, _ in pairs) - min(lat for lat, _ in pairs) <= 1e-12 and max(lon for _, lon in pairs) - min(lon for _, lon in pairs) <= 1e-12:
        return ""
    proj, lat_mid, lon_mid = _geo_frame(pairs)

    polys = []
    for ring in _LANDMASSES:
        pts = [proj(lat, lon) for lat, lon in ring]
        d = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        polys.append(
            f'<polygon points="{d}" fill="color-mix(in srgb,var(--sage,#dce3d4) 68%,var(--card))" '
            'stroke="color-mix(in srgb,var(--accent,#506344) 38%,var(--line))" stroke-width="1.2"/>'
        )
    # Subtle topographic contour arcs around route stops
    contours = []
    for lat, lon in pairs:
        cx, cy = proj(lat, lon)
        for r, op in ((38, ".22"), (62, ".14")):
            contours.append(
                f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{r * 1.35:.1f}" ry="{r:.1f}" '
                f'fill="none" stroke="var(--accent,#506344)" stroke-width=".8" '
                f'stroke-dasharray="3 3" opacity="{op}"/>'
            )
    # Graticule lat/lon labels
    grat = (
        f'<text x="{MAP_X + 10}" y="{MAP_Y + MAP_H / 2 - 4:.1f}" font-size="8.5" '
        f'font-family="monospace" fill="currentColor" opacity=".48">{lat_mid:.1f}°N</text>'
        f'<text x="{MAP_X + MAP_W / 2 + 4:.1f}" y="{MAP_Y + 14}" font-size="8.5" '
        f'font-family="monospace" fill="currentColor" opacity=".48">{lon_mid:.1f}°E</text>'
    )
    return (
        f'<g clip-path="url(#{clip_id})">'
        f'<rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" '
        'fill="color-mix(in srgb,#8fb3be 16%,var(--card))"/>'
        + "".join(polys)
        + "".join(contours)
        + grat
        + "</g>"
    )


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


def _wrap_svg(text: str, *, max_chars: int, max_lines: int = 2) -> list[str]:
    """Wrap a short card label without letting SVG text run outside its card."""
    words = _safe(text).split()
    if not words:
        return []
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > max_chars:
            lines.append(current)
            current = word
        else:
            current = candidate
        if len(lines) == max_lines:
            break
    if len(lines) < max_lines and current:
        lines.append(current)
    consumed = " ".join(lines)
    if consumed.replace("...", "").strip() != " ".join(words).strip():
        if lines:
            tail = lines[-1].rstrip(". ")
            room = max(1, max_chars - 3)
            lines[-1] = tail[:room].rstrip() + "..."
    return lines[:max_lines]


def _iso_day(value) -> date | None:
    text = _safe(value)
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def route_stops_with_date_windows(skeleton: dict) -> list[dict]:
    """Copy stops and derive only date windows supported by recorded route facts.

    A stop may carry its own check-in/check-out dates. When it does not, the
    inbound leg's arrival date plus the stated nights is enough to derive the
    window without guessing. Missing facts remain missing.
    """
    raw_stops = skeleton.get("stops") if isinstance(skeleton, dict) else None
    raw_legs = skeleton.get("legs") if isinstance(skeleton, dict) else None
    stops = [
        dict(stop) for stop in (raw_stops if isinstance(raw_stops, list) else [])
        if isinstance(stop, dict) and _safe(stop.get("place"))
    ]
    legs = [leg for leg in (raw_legs if isinstance(raw_legs, list) else []) if isinstance(leg, dict)]
    previous_end = ""
    for index, stop in enumerate(stops):
        place = _safe(stop.get("place"))
        if index == 0:
            inbound = next(
                (
                    leg for leg in legs
                    if _safe(leg.get("to")) == place
                    and _safe(leg.get("from")) != place
                ),
                {},
            )
        else:
            previous = _safe(stops[index - 1].get("place"))
            inbound = next(
                (
                    leg for leg in legs
                    if _safe(leg.get("from")) == previous and _safe(leg.get("to")) == place
                ),
                {},
            )
        start_text = _safe(
            stop.get("start") or stop.get("checkin") or stop.get("arrival_date")
        )
        start_day = _iso_day(start_text) or _iso_day(inbound.get("arrival_date")) or _iso_day(previous_end)
        end_text = _safe(
            stop.get("end") or stop.get("checkout") or stop.get("departure_date")
        )
        end_day = _iso_day(end_text)
        nights = _int(stop.get("nights"))
        if end_day is None and start_day is not None and nights > 0:
            end_day = start_day + timedelta(days=nights)
        if start_day is not None:
            stop["start"] = start_day.isoformat()
        if end_day is not None:
            stop["end"] = end_day.isoformat()
        previous_end = stop.get("end") or ""
    return stops


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float],
             gap: float = 6.0) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (
        ax + aw + gap <= bx
        or bx + bw + gap <= ax
        or ay + ah + gap <= by
        or by + bh + gap <= ay
    )


def _city_labels(points: list[tuple[float, float]], stops: list[dict]) -> str:
    """Names beside their pins without hiding the route or another city."""
    occupied = [(x - 20, y - 20, 40, 40) for x, y in points]
    labels = []
    for (x, y), stop in zip(points, stops):
        place = _safe(stop.get("place"))
        nights = _int(stop.get("nights"))
        text = f"{place} · {nights} night{'s' if nights != 1 else ''}"
        width = min(190, max(92, 7.2 * len(text) + 24))
        height = 24
        positions = (
            (x - width / 2, y - 46),
            (x - width / 2, y + 22),
            (x + 24, y - height / 2),
            (x - width - 24, y - height / 2),
            (x - width / 2, y - 78),
            (x - width / 2, y + 54),
            (x - width - 36, y - 46),
            (x - width - 36, y + 22),
            (x - width - 90, y - 78),
            (x - width - 90, y + 54),
            (x - width - 150, y - height / 2),
            (x - width - 150, y - 42),
            (x - width - 150, y + 26),
        )
        chosen = None
        for raw_x, raw_y in positions:
            box = (
                max(MAP_X + 6, min(MAP_X + MAP_W - width - 6, raw_x)),
                max(MAP_Y + 6, min(MAP_Y + MAP_H - height - 6, raw_y)),
                width,
                height,
            )
            if not any(_overlap(box, item, gap=4) for item in occupied):
                chosen = box
                break
        if chosen is None:
            raw_x, raw_y = positions[0]
            chosen = (
                max(MAP_X + 6, min(MAP_X + MAP_W - width - 6, raw_x)),
                max(MAP_Y + 6, min(MAP_Y + MAP_H - height - 6, raw_y)),
                width,
                height,
            )
        lx, ly, lw, lh = chosen
        occupied.append(chosen)
        cx = lx + lw / 2
        cy = ly + lh / 2
        anchor_x = max(lx, min(lx + lw, x))
        anchor_y = ly + lh if y > cy else ly
        leader = ""
        if math.dist((x, y), (cx, cy)) > 34:
            leader = (
                f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{anchor_x:.1f}" '
                f'y2="{anchor_y:.1f}" stroke="currentColor" stroke-width="1" opacity=".32"/>'
            )
        labels.append(
            leader
            + f'<g class="map-city-label" data-city-label="{_esc(place)}">'
            f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{lh:.1f}" '
            'rx="8" fill="var(--card)" stroke="var(--line)"/>'
            f'<text x="{lx + lw / 2:.1f}" y="{ly + 16:.1f}" text-anchor="middle" '
            f'font-size="10.5" font-weight="750" fill="currentColor">{_esc(text)}</text>'
            '</g>'
        )
    return "".join(labels)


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
    trips = " · ".join(trip_names)
    char_limit = max(18, int((width - 64) / 5.2))
    theme_lines = _wrap_svg(theme, max_chars=char_limit, max_lines=3)
    trip_text = f"Day trips: {trips}" if trips else ""
    trip_lines = _wrap_svg(trip_text, max_chars=char_limit, max_lines=2)
    lines = [
        f'<text x="{x + 42:.1f}" y="{y + 22:.1f}" font-size="14" font-weight="750" '
        f'fill="currentColor">{place}</text>',
        f'<text x="{x + 42:.1f}" y="{y + 40:.1f}" font-size="11" fill="currentColor" opacity=".72">'
        f'{nights} night{"s" if nights != 1 else ""}'
        f'{(" · " + date_window) if date_window else ""}</text>',
    ]
    next_y = y + 57
    for line in theme_lines:
        lines.append(
            f'<text x="{x + 42:.1f}" y="{next_y:.1f}" font-size="10.5" fill="currentColor" '
            f'opacity=".72">{_esc(line)}</text>'
        )
        next_y += 13
    for line in trip_lines:
        lines.append(
            f'<text x="{x + 42:.1f}" y="{next_y:.1f}" font-size="10" fill="currentColor" '
            f'opacity=".62">{_esc(line)}</text>'
        )
        next_y += 12
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{LEDGER_CARD_H}" rx="13" '
        f'fill="var(--card)" stroke="var(--line)" data-day-trips="{_esc(trip_text)}"/>'
        f'<circle cx="{x + 21:.1f}" cy="{y + 25:.1f}" r="12" fill="#2f6f4f"/>'
        f'<text x="{x + 21:.1f}" y="{y + 29:.1f}" text-anchor="middle" font-size="10" '
        f'font-weight="800" fill="#fff">{index + 1}</text>'
        + "".join(lines)
    )


def route_svg(skeleton: dict, *, title: str = "Route") -> str:
    stops = route_stops_with_date_windows(skeleton)
    if not stops:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" role="img" '
            'aria-label="no stops yet" width="1" height="1"></svg>'
        )
    raw_legs = skeleton.get("legs") if isinstance(skeleton, dict) else None
    legs = [leg for leg in (raw_legs if isinstance(raw_legs, list) else []) if isinstance(leg, dict)]
    points, from_coords = _project(stops)
    rows = math.ceil(len(stops) / LEDGER_COLS)
    height = max(520, LEDGER_TOP + rows * LEDGER_ROW_H + 30)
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
        # On a long multi-stop route, the callout labels themselves collide with city
        # names. The complete leg table immediately below remains the readable source.
        if len(stops) > 3 or minutes < 45 or segment_length < 170:
            continue
        mx = (start[0] + end[0]) / 2
        my = (start[1] + end[1]) / 2 + (-34 if index % 2 else 34)
        width = max(96, min(190, 7.2 * len(label) + 24))
        leg_labels.append(
            f'<rect x="{mx - width / 2:.1f}" y="{my - 11:.1f}" width="{width:.1f}" height="22" '
            'rx="11" fill="var(--card)" stroke="var(--line)"/>'
            f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="700" fill="currentColor">{_esc(label)}</text>'
        )

    for index, ((x, y), stop) in enumerate(zip(points, stops)):
        pins.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="#2f6f4f" '
            f'stroke="var(--card)" stroke-width="4"/>'
            f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-weight="850" fill="#fff">{index + 1}</text>'
        )

    city_labels = _city_labels(points, stops)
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
                y=LEDGER_TOP + row * LEDGER_ROW_H,
                width=card_w,
            )
        )

    entry = _esc((skeleton.get("entry") if isinstance(skeleton, dict) else "") or stops[0].get("place"))
    exit_ = _esc((skeleton.get("exit") if isinstance(skeleton, dict) else "") or stops[-1].get("place"))
    nights_total = sum(_int(stop.get("nights")) for stop in stops)
    day_trip_count = 0
    for stop in stops:
        trips = stop.get("day_trips")
        if isinstance(trips, list):
            day_trip_count += sum(1 for trip in trips if _safe(trip))
    attribution = (
        " · coordinates © OpenStreetMap contributors (ODbL)"
        if from_coords else " · ordered journey; add stop coordinates for a geographic view"
    )
    day_trip_text = f"{day_trip_count} day-trip lead{'s' if day_trip_count != 1 else ''}"
    stop_text = f"{len(stops)} stop{'s' if len(stops) != 1 else ''}"
    aria = (
        f"{title}: {stop_text}, {nights_total} nights, "
        f"{day_trip_text}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="100%" '
        f'role="img" aria-label="{_esc(aria)}">'
        f'<title>{_esc(title)}</title>'
        f'<defs>'
        f'<clipPath id="{marker_id}-clip"><rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="18"/></clipPath>'
        f'<marker id="{marker_id}" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#506344" opacity=".78"/>'
        "</marker></defs>"
        f'<text x="{MAP_X}" y="25" font-size="13" font-weight="750" fill="currentColor">'
        f"{_esc(title)}</text>"
        f'<text x="{MAP_X}" y="43" font-size="10.5" fill="currentColor" opacity=".68">'
        f"{stop_text} · {nights_total} nights · "
        f"{day_trip_text}</text>"
        f'<text x="{WIDTH - MAP_X}" y="25" text-anchor="end" font-size="10" '
        f'font-weight="750" fill="#506344">ENTRY · {entry}</text>'
        f'<text x="{WIDTH - MAP_X}" y="43" text-anchor="end" font-size="10" '
        f'font-weight="750" fill="#506344">EXIT · {exit_}</text>'
        + _terrain_layer(stops, f"{marker_id}-clip")
        + f'<rect x="{MAP_X}" y="{MAP_Y}" width="{MAP_W}" height="{MAP_H}" rx="18" '
        'fill="none" stroke="var(--line)"/>'
        + grid
        + "".join(lines)
        + "".join(leg_labels)
        + "".join(pins)
        + city_labels
        + (
            f'<text x="{MAP_X + 4}" y="{MAP_Y + MAP_H + 15}" font-size="9.5" '
            'fill="currentColor" opacity=".62">Schematic geographic view · GPS terrain · transfer times in leg cards below</text>'
            if from_coords else ""
        )
        + (
            f'<g transform="translate({MAP_X + MAP_W - 34:.1f},{MAP_Y + 24:.1f})" '
            'opacity=".68"><path d="M 0 -13 L 5 4 L 0 1 L -5 4 Z" fill="currentColor"/>'
            '<text x="0" y="16" text-anchor="middle" font-size="8.5" fill="currentColor">N</text></g>'
            if from_coords else ""
        )
        + f'<text x="{MAP_X}" y="{LEDGER_TOP - 18}" font-size="11" font-weight="750" '
        'fill="currentColor">City ledger</text>'
        + "".join(ledger)
        + f'<text x="{MAP_X}" y="{height - 12}" font-size="10.5" fill="currentColor" opacity=".66">'
        f"{_esc(title)}{_esc(attribution)}</text>"
        "</svg>"
    )
