"""Ordered diagrams: ``flow`` (numbered steps with arrows), ``sequence`` (a chevron strip
of positions) and ``timeline`` (evenly spaced events on an axis). Every label and detail is
kept whole; layouts grow taller instead of cutting text."""
from __future__ import annotations

from .base import BODY, LABEL, Svg, node_text, wrap

GAP = 18


def _lines(label: str, detail: str, width: float, bold: bool):
    return wrap(label, width, LABEL, bold), (wrap(detail, width, BODY) if detail else [])


def _card_height(lab, det) -> float:
    return 16 + len(lab) * 21 + (6 + len(det) * 20 if det else 0) + 10


def _vertical(spec: dict, items, note: str) -> str:
    svg = Svg(spec)
    width = svg.width
    card_x, bx = 64, 34
    inner = width - card_x - 16 - 28
    y, layout = 14, []
    for label, detail, bold in items:
        lab, det = _lines(label, detail, inner, bold)
        h = _card_height(lab, det)
        layout.append((y, h, lab, det, bold))
        y += h + GAP
    for index, (top, h, lab, det, bold) in enumerate(layout):
        svg.rect(card_x, top, width - card_x - 16, h)
        cy = top + 24
        svg.badge(bx, cy, str(index + 1))
        used = svg.text(card_x + 14, top + 28, lab, size=LABEL, cls="b" if bold else "", lh=21)
        if det:
            svg.text(card_x + 14, top + 28 + used + 4, det, cls="m", lh=20)
        if index + 1 < len(layout):
            nxt = layout[index + 1][0] + 24
            svg.line(bx, cy + 16, bx, nxt - 17, arrow=True)
    y += 4
    y += svg.note(y + 10, note)
    return svg.finish(y + 8)


def _horizontal(spec: dict, items, note: str, chevrons: bool):
    svg = Svg(spec)
    n, width = len(items), svg.width
    gap = 8 if chevrons else 30
    col = (width - 32 - gap * (n - 1)) / n
    inner = col - (44 if chevrons else 24)
    blocks = [_lines(label, detail, inner, bold) for label, detail, bold in items]
    if any(len(lab) > 3 or len(lab) + len(det) > 7 for lab, det in blocks):
        return None
    top = 14 if chevrons else 50
    h = max(_card_height(lab, det) for lab, det in blocks) + (6 if chevrons else 0)
    for index, ((label, detail, bold), (lab, det)) in enumerate(zip(items, blocks)):
        x = 16 + index * (col + gap)
        if chevrons:
            tip, notch = 16, 16 if index else 0
            pts = [(x, top), (x + col - tip, top), (x + col, top + h / 2), (x + col - tip, top + h),
                   (x, top + h), (x + notch, top + h / 2)]
            svg.add('<polygon points="' + " ".join(f"{a:g},{b:g}" for a, b in pts)
                    + f'" class="{"tint" if index % 2 else "card2"}"/>')
            tx = x + col / 2 + (notch - tip) / 4
            used = svg.text(tx, top + 30, lab, size=LABEL, cls="b", anchor="middle", lh=21)
            if det:
                svg.text(tx, top + 30 + used + 4, det, cls="m", anchor="middle", lh=20)
        else:
            svg.badge(x + col / 2, 26, str(index + 1))
            svg.rect(x, top, col, h)
            used = svg.text(x + 12, top + 28, lab, size=LABEL, cls="b" if bold else "", lh=21)
            if det:
                svg.text(x + 12, top + 28 + used + 4, det, cls="m", lh=20)
            if index + 1 < n:
                svg.line(x + col + 3, top + h / 2, x + col + gap - 3, top + h / 2, arrow=True)
    y = top + h + 4
    y += svg.note(y + 14, note)
    return svg.finish(y + 10)


def _items(nodes):
    out = []
    for node in nodes:
        label, detail = node_text(node)
        out.append((label, detail, isinstance(node, dict)))
    return out


def render_flow(spec: dict) -> str:
    items = _items(spec["nodes"])
    note = "Arrows show the order of the steps, not causes outside this procedure."
    if 2 <= len(items) <= 4:
        horizontal = _horizontal(spec, items, note, chevrons=False)
        if horizontal:
            return horizontal
    return _vertical(spec, items, note)


def render_sequence(spec: dict) -> str:
    items = [(label, detail, True) for label, detail, _ in _items(spec["nodes"])]
    note = "Read left to right: each block is one position in the order."
    if 2 <= len(items) <= 5:
        strip = _horizontal(spec, items, note, chevrons=True)
        if strip:
            return strip
    return _vertical(spec, items, "Arrows show the order of positions.")


def render_timeline(spec: dict) -> str:
    events = [node_text(e) for e in spec["events"]]
    note = "Events are evenly spaced: this shows their order, not a time scale."
    svg = Svg(spec)
    n, width = len(events), svg.width
    col = (width - 32) / n
    inner = col - 16
    blocks = [(wrap(label, inner, LABEL, True), wrap(detail, inner, BODY) if detail else [])
              for label, detail in events]
    if n <= 6 and all(len(lab) <= 2 and len(det) <= 5 for lab, det in blocks):
        label_h = max(len(lab) for lab, _ in blocks) * 21
        axis = 22 + label_h + 16
        svg.line(16, axis, width - 16, axis, cls="axis", arrow=True)
        lowest = axis
        for index, (lab, det) in enumerate(blocks):
            cx = 16 + col * (index + 0.5)
            svg.add(f'<circle cx="{cx:g}" cy="{axis:g}" r="8" class="acc"/>')
            svg.text(cx, axis - 14 - (len(lab) - 1) * 21, lab, size=LABEL, cls="b", anchor="middle", lh=21)
            if det:
                used = svg.text(cx, axis + 30, det, anchor="middle", cls="m", lh=20)
                lowest = max(lowest, axis + 30 + used)
        y = lowest + 6
        y += svg.note(y + 12, note)
        return svg.finish(y + 10)
    items = [(label, detail, True) for label, detail in events]
    return _vertical(spec, items, note)
