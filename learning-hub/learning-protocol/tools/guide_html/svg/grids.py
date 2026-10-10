"""Grid diagrams: ``matrix`` (exact values in bracketed grids, shaded by magnitude) and
``sentence_lanes`` (sentence positions as columns, one sentence per lane)."""
from __future__ import annotations

import re

from .base import BODY, LABEL, Svg, text_width, wrap

CELL_H = 34


def _panel_size(panel: dict) -> tuple[list[list[str]], float, float]:
    values = [[str(v) for v in row] for row in panel["values"]]
    widest = max(text_width(v, BODY) * 1.12 for row in values for v in row)
    cell_w = max(34.0, widest + 16)
    width = 34 + cell_w * len(values[0]) + 12
    return values, cell_w, width


def render_matrix(spec: dict) -> str:
    svg = Svg(spec)
    width = svg.width
    panels = spec["panels"]
    sized = [_panel_size(p) for p in panels]
    total = sum(max(w, 150) for _, _, w in sized) + 18 * (len(sized) - 1)
    side_by_side = total <= width - 32
    x, y, row_bottom = 16.0, 14.0, 14.0
    if side_by_side:
        x = 16 + (width - 32 - total) / 2
    # Side-by-side grids share one top edge even when one label wraps to more lines.
    label_lines = max(len(wrap(str(p.get("label") or ""), max(w, 150), LABEL, True))
                      if p.get("label") else 0 for p, (_, _, w) in zip(panels, sized))
    for panel, (values, cell_w, panel_w) in zip(panels, sized):
        slot = max(panel_w, 150)
        if not side_by_side:
            x = 16 + (width - 32 - slot) / 2
        label = str(panel.get("label") or "")
        lab = wrap(label, slot, LABEL, True) if label else []
        top, used = y, 0.0
        if lab:
            used = svg.text(x + slot / 2, y + 16, lab, size=LABEL, cls="b", anchor="middle", lh=21)
        if side_by_side and label_lines:
            top += label_lines * 21 + 4
        elif lab:
            top += used + 4
        gx = x + (slot - panel_w) / 2 + 34
        rows, cols = len(values), len(values[0])
        nums = [abs(float(v)) for row in panel["values"] for v in row]
        peak = max(nums) or 1.0
        for c in range(cols):
            svg.text(gx + (c + 0.5) * cell_w, top + 14, [str(c + 1)], size=12, cls="n", anchor="middle")
        gy = top + 22
        for r in range(rows):
            svg.text(gx - 22, gy + r * CELL_H + 22, [str(r + 1)], size=12, cls="n", anchor="middle")
            for c in range(cols):
                raw = panel["values"][r][c]
                share = abs(float(raw)) / peak
                cls = "acc2" if float(raw) < 0 else "acc"
                cx, cy = gx + c * cell_w, gy + r * CELL_H
                svg.add(f'<rect x="{cx:g}" y="{cy:g}" width="{cell_w:g}" height="{CELL_H}" '
                        f'class="{cls}" fill-opacity="{0.05 + 0.4 * share:.2f}"/>')
                svg.add(f'<rect x="{cx:g}" y="{cy:g}" width="{cell_w:g}" height="{CELL_H}" '
                        'class="grid" fill="none"/>')
                svg.text(cx + cell_w / 2, cy + 22, [values[r][c]], anchor="middle", mono=True)
        bottom = gy + rows * CELL_H
        right = gx + cols * cell_w
        svg.path(f"M{gx - 3:g} {gy:g}h-5v{rows * CELL_H:g}h5", cls="ink")
        svg.path(f"M{right + 3:g} {gy:g}h5v{rows * CELL_H:g}h-5", cls="ink")
        row_bottom = max(row_bottom, bottom)
        if side_by_side:
            x += slot + 18
        else:
            y = bottom + 22
    y = (row_bottom if side_by_side else y - 22) + 6
    y += svg.note(y + 12, "Rows and columns are numbered from 1. Values are exact; shading shows "
                          "each value's size within its own grid.")
    return svg.finish(y + 8)


def render_sentence_lanes(spec: dict) -> str:
    svg = Svg(spec)
    width = svg.width
    columns, rows = [str(c) for c in spec["columns"]], spec["rows"]
    lead = 34
    col = (width - 32 - lead - 6 * (len(columns) - 1)) / len(columns)
    focus = {i for i, name in enumerate(columns) if re.search(r"verb", name, re.I)}
    heads = [wrap(c, col - 18, LABEL, True) for c in columns]
    head_h = max(len(h) for h in heads) * 21 + 18
    y = 14
    for i, lines in enumerate(heads):
        x = 16 + lead + i * (col + 6)
        svg.rect(x, y, col, head_h, cls="tint" if i in focus else "card2", rx=8)
        svg.text(x + col / 2, y + 26, lines, size=LABEL, cls="b", anchor="middle", lh=21)
    y += head_h + 8
    for r, row in enumerate(rows):
        cells = [wrap(str(v), col - 18, BODY) for v in row]
        h = max(len(c) for c in cells) * 20 + 18
        svg.text(16 + lead / 2, y + h / 2 + 5, [str(r + 1)], size=13, cls="n", anchor="middle")
        for i, lines in enumerate(cells):
            x = 16 + lead + i * (col + 6)
            svg.rect(x, y, col, h, cls="tint" if i in focus else "card", rx=8)
            svg.text(x + col / 2, y + 24, lines, anchor="middle", lh=20,
                     cls="b" if i in focus else "")
        y += h + 6
    y += svg.note(y + 12, "Each column is a sentence position, not necessarily one word."
                  + (" The highlighted column holds the verb." if focus else ""))
    return svg.finish(y + 8)
