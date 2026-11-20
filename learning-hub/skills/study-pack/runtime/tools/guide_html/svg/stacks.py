"""``layered_stack``: service-model responsibility matrix and layered architecture stacks."""
from __future__ import annotations

from .base import BODY, Svg, wrap

_OWNER_CLS = {"you": "tint", "customer": "tint", "provider": "card2", "shared": "card"}
_OWNER_TXT = {"you": "You", "customer": "You", "provider": "Provider", "shared": "Shared"}


def render_layered_stack(spec: dict) -> str:
    svg = Svg(spec)
    cols = [str(c) for c in spec["columns"]]
    layers = spec["layers"]
    n_cols = len(cols)
    label_w = 188
    gap = 8
    col_w = (svg.width - 32 - label_w - gap * n_cols) / max(1, n_cols)
    y = 20.0

    legend = spec.get("legend")
    if isinstance(legend, dict) and legend:
        lx = 16.0
        for key, desc in list(legend.items())[:4]:
            cls = _OWNER_CLS.get(str(key).lower(), "card")
            svg.rect(lx, y, 16, 16, cls=cls, rx=4)
            svg.text(lx + 24, y + 13, [str(desc)], size=13, cls="m")
            lx += 200
        y += 30

    for c_idx, cname in enumerate(cols):
        cx = 16 + label_w + gap + c_idx * (col_w + gap)
        svg.text(cx + col_w / 2, y + 16, wrap(cname, col_w - 6, 14, True), size=14, cls="b", anchor="middle")
    y += 28

    row_h = 46.0
    for layer in layers:
        lbl = str(layer.get("label") or "")
        owners = list(layer.get("owners") or [])
        lines = wrap(lbl, label_w - 12, 13, True)
        h = max(row_h, 16 + len(lines) * 17)
        svg.rect(16, y, label_w, h, cls="card", rx=6)
        svg.text(26, y + (h - (len(lines) - 1) * 17) / 2 + 5, lines, size=13, cls="b", lh=17)
        for c_idx in range(n_cols):
            owner_raw = str(owners[c_idx] if c_idx < len(owners) else "shared")
            cls = _OWNER_CLS.get(owner_raw.lower(), "card")
            tag = _OWNER_TXT.get(owner_raw.lower(), owner_raw)
            cx = 16 + label_w + gap + c_idx * (col_w + gap)
            svg.rect(cx, y, col_w, h, cls=cls, rx=6)
            svg.text(cx + col_w / 2, y + h / 2 + 5, [tag], size=13, cls="b", anchor="middle")
        y += h + 6

    note_txt = spec.get("note") or "Boundaries shift by service model; data classification and IAM always stay yours."
    y += svg.note(y + 8, str(note_txt))
    return svg.finish(y + 8)
