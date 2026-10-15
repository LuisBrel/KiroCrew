"""A schematic route diagram, drawn from the skeleton alone.

No tiles, no third-party map, no remote asset: the diagram is a polyline through
whatever coordinates the skeleton carries, with the nights written under each stop.
When coordinates are absent the same function draws a linear strip, which is still
useful as a "what order, how many nights" picture and cannot be mistaken for a map.

Coordinates that come from OpenStreetMap carry the ODbL attribution line the caller
prints; the attribution is part of the returned SVG so it cannot be dropped by
accident.
"""

from __future__ import annotations

WIDTH = 720
HEIGHT = 260
PAD = 48


def _project(stops: list[dict]) -> tuple[list[tuple[float, float]], bool]:
    """Return pixel points and whether they came from real coordinates."""
    coords = [s.get("coords") for s in stops]
    if all(isinstance(c, (list, tuple)) and len(c) == 2 for c in coords):
        lats = [float(c[0]) for c in coords]
        lons = [float(c[1]) for c in coords]
        span_x = (max(lons) - min(lons)) or 1.0
        span_y = (max(lats) - min(lats)) or 1.0
        points = [
            (
                PAD + (float(c[1]) - min(lons)) / span_x * (WIDTH - 2 * PAD),
                PAD + (max(lats) - float(c[0])) / span_y * (HEIGHT - 2 * PAD),
            )
            for c in coords
        ]
        return points, True
    step = (WIDTH - 2 * PAD) / max(1, len(stops) - 1)
    return [(PAD + i * step, HEIGHT / 2) for i in range(len(stops))], False


def route_svg(skeleton: dict, *, title: str = "Route") -> str:
    raw_stops = skeleton.get("stops") if isinstance(skeleton, dict) else None
    stops = [s for s in (raw_stops if isinstance(raw_stops, list) else [])
             if isinstance(s, dict) and s.get("place")]
    if not stops:
        return '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="no stops yet" width="1" height="1"></svg>'
    points, from_coords = _project(stops)
    segments = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    dots, labels = [], []
    for (x, y), stop in zip(points, stops):
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#2f6f4f" stroke="#fff" stroke-width="2"/>')
        try:
            nights = int(stop.get("nights") or 0)
        except (TypeError, ValueError):
            nights = 0
        labels.append(
            f'<text x="{x:.1f}" y="{y - 16:.1f}" text-anchor="middle" font-size="14" fill="currentColor">'
            f"{_esc(str(stop['place']))}</text>"
        )
        labels.append(
            f'<text x="{x:.1f}" y="{y + 26:.1f}" text-anchor="middle" font-size="12" fill="currentColor" opacity="0.75">'
            f"{nights} night{'s' if nights != 1 else ''}</text>"
        )
    caption = (
        f'<text x="{PAD}" y="{HEIGHT - 8}" font-size="11" fill="currentColor" opacity="0.7">'
        f"{_esc(title)}{' · coordinates © OpenStreetMap contributors (ODbL)' if from_coords else ' · order and nights only, not geography'}"
        "</text>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="100%" '
        f'role="img" aria-label="route diagram">'
        f'<polyline points="{segments}" fill="none" stroke="#2f6f4f" stroke-width="3" opacity="0.55"/>'
        + "".join(dots)
        + "".join(labels)
        + caption
        + "</svg>"
    )


def _esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
