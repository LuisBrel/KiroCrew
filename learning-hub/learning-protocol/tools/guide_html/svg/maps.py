"""Relationship diagrams: ``contrast`` (side-by-side columns), ``concept_map`` and
``mind_map`` (a centre idea with grouped branches) and ``reference_graph`` (names pointing
at the objects they refer to)."""
from __future__ import annotations

from .base import BODY, LABEL, Svg, node_text, text_width, wrap


def _top_rounded(x, y, w, h, r=10) -> str:
    return (f"M{x:g} {y + h:g}L{x:g} {y + r:g}Q{x:g} {y:g} {x + r:g} {y:g}"
            f"L{x + w - r:g} {y:g}Q{x + w:g} {y:g} {x + w:g} {y + r:g}L{x + w:g} {y + h:g}Z")


def render_contrast(spec: dict) -> str:
    svg = Svg(spec)
    nodes = [node_text(n) for n in spec["nodes"]]
    n, width = len(nodes), svg.width
    cols = n if n <= 3 else (2 if n == 4 else 3)
    gap = 14
    col = (width - 32 - gap * (cols - 1)) / cols
    inner = col - 26
    y = 14
    for start in range(0, n, cols):
        row = nodes[start:start + cols]
        blocks = [(wrap(lab, inner - 30, LABEL, True), wrap(det, inner, BODY) if det else [])
                  for lab, det in row]
        head_h = max(len(lab) for lab, _ in blocks) * 21 + 18
        body_h = max((len(det) * 20 + 16) if det else 6 for _, det in blocks)
        for k, (lab, det) in enumerate(blocks):
            x = 16 + k * (col + gap)
            svg.rect(x, y, col, head_h + body_h)
            svg.path(_top_rounded(x, y, col, head_h), cls="card2")
            svg.badge(x + 20, y + head_h / 2, chr(65 + start + k) if start + k < 26 else str(start + k + 1),
                      r=11, cls="acc2")
            svg.text(x + 38, y + 25, lab, size=LABEL, cls="b", lh=21)
            if det:
                svg.text(x + 13, y + head_h + 22, det, lh=20)
        y += head_h + body_h + gap
    y += svg.note(y + 8, "Compare the entries side by side; no ranking is implied.")
    return svg.finish(y + 8)


def _root(svg: Svg, cx: float, top: float, text: str, max_w: float):
    size = 18
    for size in (18, 16, 15, 14):  # shrink before ever splitting a word
        if all(text_width(word, size, True) <= max_w - 28 for word in text.split()):
            break
    lh = round(size * 1.33)
    lines = wrap(text, max_w - 28, size, True)
    w = min(max_w, max(text_width(line, size, True) for line in lines) + 32)
    h = len(lines) * lh + 20
    svg.rect(cx - w / 2, top, w, h, cls="acc", rx=h / 2 if len(lines) == 1 else 14)
    svg.text(cx, top + 10 + size * 1.05, lines, size=size, cls="on b", anchor="middle", lh=lh)
    return w, h


def _child_blocks(nodes, inner):
    return [(wrap(lab, inner, LABEL, True), wrap(det, inner, BODY) if det else []) for lab, det in nodes]


def _child_card(svg, x, y, w, lab, det):
    h = 14 + len(lab) * 21 + (4 + len(det) * 20 if det else 0) + 10
    svg.rect(x, y, w, h)
    used = svg.text(x + 12, y + 27, lab, size=LABEL, cls="b", lh=21)
    if det:
        svg.text(x + 12, y + 27 + used + 2, det, cls="m", lh=20)
    return h


def _hub(spec: dict, note: str) -> str:
    """Centre idea with branches on both sides, connected by curves (no arrows)."""
    svg = Svg(spec)
    width = svg.width
    nodes = [node_text(n) for n in spec["nodes"]]
    col, gutter = 214, 26
    half = (len(nodes) + 1) // 2
    sides = [nodes[:half], nodes[half:]]
    blocks = [_child_blocks(side, col - 24) for side in sides]
    heights = [[14 + len(l) * 21 + (4 + len(d) * 20 if d else 0) + 10 for l, d in side] for side in blocks]
    totals = [sum(h) + 14 * max(0, len(h) - 1) for h in heights]
    root_text = str(spec.get("root") or spec.get("title") or "")
    mid_w = width - 2 * (16 + col + gutter)
    probe = Svg(spec)
    _, root_h = _root(probe, 0, 0, root_text, mid_w)
    body = max(max(totals), root_h)
    top = 14
    cx, cy = width / 2, top + body / 2
    root_w, _ = _root(svg, cx, cy - root_h / 2, root_text, mid_w)
    for side_index, (side, hs, total) in enumerate(zip(blocks, heights, totals)):
        x = 16 if side_index == 0 else width - 16 - col
        y = top + (body - total) / 2
        for (lab, det), h in zip(side, hs):
            _child_card(svg, x, y, col, lab, det)
            ey = y + h / 2
            if side_index == 0:
                sx, ex = cx - root_w / 2, x + col
            else:
                sx, ex = cx + root_w / 2, x
            mx = (sx + ex) / 2
            svg.path(f"M{sx:g} {cy:g}C{mx:g} {cy:g} {mx:g} {ey:g} {ex:g} {ey:g}")
            y += h + 14
    y = top + body + 6
    y += svg.note(y + 12, note)
    return svg.finish(y + 8)


def _tree(spec: dict, note: str) -> str:
    """Root on top, up to three branches in one row underneath."""
    svg = Svg(spec)
    width = svg.width
    nodes = [node_text(n) for n in spec["nodes"]]
    n = len(nodes)
    gap = 16
    col = (width - 32 - gap * (n - 1)) / n
    blocks = _child_blocks(nodes, col - 24)
    root_text = str(spec.get("root") or spec.get("title") or "")
    _, root_h = _root(svg, width / 2, 14, root_text, min(width - 32, 460))
    bus = 14 + root_h + 22
    top = bus + 22
    svg.line(width / 2, 14 + root_h, width / 2, bus)
    centers = [16 + k * (col + gap) + col / 2 for k in range(n)]
    if n > 1:
        svg.line(centers[0], bus, centers[-1], bus)
    tallest = 0
    for k, (lab, det) in enumerate(blocks):
        svg.line(centers[k], bus, centers[k], top)
        tallest = max(tallest, _child_card(svg, 16 + k * (col + gap), top, col, lab, det))
    y = top + tallest + 6
    y += svg.note(y + 12, note)
    return svg.finish(y + 8)


def render_concept_map(spec: dict) -> str:
    note = "Branches group ideas under the centre; they do not show causes or prerequisites."
    nodes = spec["nodes"]
    if len(nodes) <= 3:
        return _tree(spec, note)
    return _hub(spec, note)


def render_mind_map(spec: dict) -> str:
    return _hub(spec, "Branches group ideas under the centre; they do not show causes.")


def render_reference_graph(spec: dict) -> str:
    svg = Svg(spec)
    width = svg.width
    names, objects = spec["names"], spec["objects"]
    name_w, obj_w = 190, 300
    ox = width - 16 - obj_w
    svg.text(16 + name_w / 2, 26, ["Names"], size=LABEL, cls="b", anchor="middle")
    svg.text(ox + obj_w / 2, 26, ["Objects / buffers"], size=LABEL, cls="b", anchor="middle")

    def stack(items, w, size, mono):
        out = []
        for item in items:
            lines = wrap(str(item["label"]), w - 28, size, False) if not mono else \
                wrap(str(item["label"]), (w - 28) * 0.9, size, False)
            out.append((item["id"], lines, len(lines) * 21 + 22))
        return out

    left, right = stack(names, name_w, LABEL, True), stack(objects, obj_w, LABEL, False)
    total = lambda col: sum(h for _, _, h in col) + 18 * max(0, len(col) - 1)  # noqa: E731
    body = max(total(left), total(right))
    pos = {}
    for col, x, w, mono in ((left, 16, name_w, True), (right, ox, obj_w, False)):
        y = 46 + (body - total(col)) / 2
        for ident, lines, h in col:
            svg.rect(x, y, w, h, cls="card" if mono else "card2", rx=h / 2 if mono and len(lines) == 1 else 10)
            svg.text(x + w / 2, y + 26, lines, size=LABEL, anchor="middle", lh=21, mono=mono,
                     cls="" if mono else "b")
            pos[ident] = (x, y, w, h)
            y += h + 18
    for link in spec["links"]:
        x, y, w, h = pos[link["from"]]
        tx, ty, _, th = pos[link["to"]]
        sx, sy, ex, ey = x + w, y + h / 2, tx - 2, ty + th / 2
        mx = (sx + ex) / 2
        svg.path(f"M{sx:g} {sy:g}C{mx:g} {sy:g} {mx:g} {ey:g} {ex:g} {ey:g}", cls="hot", arrow=True)
    y = 46 + body + 6
    y += svg.note(y + 12, "An arrow means \u201crefers to\u201d; a second name is not a copy.")
    return svg.finish(y + 8)
