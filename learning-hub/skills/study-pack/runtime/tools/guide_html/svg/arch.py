"""``architecture``: grid-positioned zones, nodes, and labelled connections."""
from __future__ import annotations

from .base import Svg, wrap


def render_architecture(spec: dict) -> str:
    svg = Svg(spec)
    nodes = spec["nodes"]
    zones = spec.get("zones") or []
    edges = spec.get("edges") or []

    max_col = max(
        [int(n.get("col", 1)) for n in nodes] + [int(z["cols"][1]) for z in zones if isinstance(z.get("cols"), list)] + [1]
    )
    max_row = max(
        [int(n.get("row", 1)) for n in nodes] + [int(z["rows"][1]) for z in zones if isinstance(z.get("rows"), list)] + [1]
    )

    pad_x, top_y = 28.0, 22.0
    cell_w = (svg.width - 2 * pad_x) / max(1, max_col)
    cell_h = 92.0
    box_w = min(176.0, cell_w - 28.0)
    box_h = 56.0

    for z in zones:
        c0, c1 = int(z["cols"][0]) - 1, int(z["cols"][1]) - 1
        r0, r1 = int(z["rows"][0]) - 1, int(z["rows"][1]) - 1
        zx = pad_x + c0 * cell_w + 4
        zy = top_y + r0 * cell_h + 2
        zw = (c1 - c0 + 1) * cell_w - 8
        zh = (r1 - r0 + 1) * cell_h - 6
        style = str(z.get("style") or "dashed")
        extra = ' stroke-dasharray="6 4"' if style == "dashed" else ""
        cls = "card2" if style == "card2" else "card"
        svg.rect(zx, zy, zw, zh, cls=cls, rx=10, extra=extra)
        if z.get("label"):
            svg.text(zx + 10, zy + 16, [str(z["label"])], size=12, cls="b m")

    pos: dict[str, tuple[float, float]] = {}
    for n in nodes:
        col = int(n.get("col", 1)) - 1
        row = int(n.get("row", 1)) - 1
        cx = pad_x + (col + 0.5) * cell_w
        cy = top_y + (row + 0.5) * cell_h + 6
        pos[str(n["id"])] = (cx, cy)

    for e in edges:
        src, dst = pos.get(str(e.get("from"))), pos.get(str(e.get("to")))
        if not src or not dst:
            continue
        sx, sy = src
        dx, dy = dst
        if abs(dx - sx) >= abs(dy - sy):
            x1 = sx + (box_w / 2 if dx > sx else -box_w / 2)
            x2 = dx - (box_w / 2 if dx > sx else -box_w / 2)
            y1, y2 = sy, dy
        else:
            x1, x2 = sx, dx
            y1 = sy + (box_h / 2 if dy > sy else -box_h / 2)
            y2 = dy - (box_h / 2 if dy > sy else -box_h / 2)
        svg.line(x1, y1, x2, y2, cls="hot2" if e.get("dashed") else "edge", arrow=True, dashed=bool(e.get("dashed")))
        if e.get("label"):
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 5
            svg.text(mx, my, [str(e["label"])], size=11, cls="b n", anchor="middle")

    for n in nodes:
        cx, cy = pos[str(n["id"])]
        x, y = cx - box_w / 2, cy - box_h / 2
        cls = n.get("cls") if n.get("cls") in ("card", "card2", "tint") else "card2"
        svg.rect(x, y, box_w, box_h, cls=cls, rx=8)
        lbl = wrap(str(n.get("label") or ""), box_w - 14, 13, True)
        det = str(n.get("detail") or "")
        if det:
            svg.text(cx, y + 21, lbl[:2], size=13, cls="b", anchor="middle", lh=15)
            svg.text(cx, y + box_h - 10, [det[:26]], size=11, cls="m", anchor="middle")
        else:
            svg.text(cx, y + (box_h - (len(lbl) - 1) * 15) / 2 + 5, lbl, size=13, cls="b", anchor="middle", lh=15)

    end_y = top_y + max_row * cell_h + 10
    if spec.get("note"):
        end_y += svg.note(end_y, str(spec["note"]))
    return svg.finish(end_y + 8)
