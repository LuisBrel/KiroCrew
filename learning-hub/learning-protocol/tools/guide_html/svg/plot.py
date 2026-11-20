"""``plot``: line charts from explicit finite samples, with shared axes, gridlines, nice
ticks, distinct dash patterns and markers per series (readable without colour) and a legend.
No sample is resampled, smoothed or invented."""
from __future__ import annotations

import math

from .base import BODY, Svg, text_width, wrap

STYLES = [("hot", ""), ("hot2", ' stroke-dasharray="8 5"'), ("ink", ' stroke-dasharray="2 4"'),
          ("hot", ' stroke-dasharray="10 4 2 4"')]
FILLS = ["acc", "acc2", "fg", "acc"]


def nice_ticks(lo: float, hi: float, target: int = 6) -> list[float]:
    if hi < lo:
        lo, hi = hi, lo
    if hi == lo:
        pad = abs(lo) * 0.1 or 1.0
        lo, hi = lo - pad, hi + pad
    raw = (hi - lo) / max(1, target - 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    start = math.floor(lo / step + 1e-9) * step
    ticks, value = [], start
    while value <= hi + step * 0.5 and len(ticks) < 40:
        ticks.append(round(value, 12))
        value += step
    if ticks[-1] < hi:
        ticks.append(round(ticks[-1] + step, 12))
    return ticks


def _fmt(value: float, step: float) -> str:
    decimals = max(0, -math.floor(math.log10(step) + 1e-9)) if step < 1 else 0
    text = f"{value:.{decimals}f}"
    return "0" if text in ("-0", "-0.0") else text.replace("-", "\u2212")


def _marker(svg: Svg, shape: int, x: float, y: float, cls: str) -> None:
    if shape == 0:
        svg.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" class="{cls}"/>')
    elif shape == 1:
        svg.add(f'<rect x="{x - 3.4:.1f}" y="{y - 3.4:.1f}" width="6.8" height="6.8" class="{cls}"/>')
    else:
        svg.add(f'<path d="M{x:.1f} {y - 4.4:.1f}L{x + 4:.1f} {y + 3:.1f}L{x - 4:.1f} {y + 3:.1f}Z" '
                f'class="{cls}"/>')


def render_plot(spec: dict) -> str:
    svg = Svg(spec)
    width = svg.width
    series = spec["series"]
    xs = [float(v) for s in series for v in s["x"]]
    ys = [float(v) for s in series for v in s["y"]]
    xt, yt = nice_ticks(min(xs), max(xs)), nice_ticks(min(ys), max(ys))
    x0, x1, y0, y1 = xt[0], xt[-1], yt[0], yt[-1]
    xstep, ystep = xt[1] - xt[0], yt[1] - yt[0]
    right, top, plot_h = 20, 16, 300
    ylab = wrap(str(spec["y_label"]), plot_h, BODY)
    max_tick_w = max((text_width(_fmt(t, ystep), 12) for t in yt), default=24)
    left = max(70, int(math.ceil(max_tick_w + 18 + len(ylab) * 19)))
    plot_w = width - left - right

    def px(v):
        return left + (v - x0) / (x1 - x0) * plot_w

    def py(v):
        return top + plot_h - (v - y0) / (y1 - y0) * plot_h

    for band in spec.get("bands") or ():
        if not isinstance(band, dict):
            continue
        bcls = band.get("cls") if band.get("cls") in ("card", "card2", "tint") else "card2"
        axis = band.get("axis", "y")
        lo_v = max(y0 if axis == "y" else x0, float(band.get("from", 0)))
        hi_v = min(y1 if axis == "y" else x1, float(band.get("to", 0)))
        if hi_v > lo_v:
            if axis == "x":
                bx, bw = px(lo_v), px(hi_v) - px(lo_v)
                svg.add(f'<rect x="{bx:.1f}" y="{top}" width="{bw:.1f}" height="{plot_h}" class="{bcls}" stroke="none" opacity="0.55"/>')
                if band.get("label"):
                    svg.text(bx + bw / 2, top + 16, [str(band["label"])], size=12, cls="b", anchor="middle")
            else:
                by_hi, by_lo = py(hi_v), py(lo_v)
                svg.add(f'<rect x="{left}" y="{by_hi:.1f}" width="{plot_w}" height="{by_lo - by_hi:.1f}" class="{bcls}" stroke="none" opacity="0.55"/>')
                if band.get("label"):
                    svg.text(left + plot_w - 8, by_hi + 14, [str(band["label"])], size=12, cls="b", anchor="end")

    for t in xt:
        svg.line(px(t), top, px(t), top + plot_h, cls="grid")
        svg.text(px(t), top + plot_h + 18, [_fmt(t, xstep)], size=12, cls="n", anchor="middle")
    for t in yt:
        svg.line(left, py(t), left + plot_w, py(t), cls="grid")
        svg.text(left - 8, py(t) + 4, [_fmt(t, ystep)], size=12, cls="n", anchor="end")
    if x0 < 0 < x1:
        svg.line(px(0), top, px(0), top + plot_h, cls="axis")
    if y0 < 0 < y1:
        svg.line(left, py(0), left + plot_w, py(0), cls="axis")
    svg.line(left, top + plot_h, left + plot_w, top + plot_h, cls="axis")
    svg.line(left, top, left, top + plot_h, cls="axis")

    for g in spec.get("guides") or ():
        if not isinstance(g, dict) or "value" not in g:
            continue
        val = float(g["value"])
        dashed = bool(g.get("dashed", True))
        if g.get("axis") == "x" and x0 <= val <= x1:
            gx = px(val)
            svg.line(gx, top, gx, top + plot_h, cls="hot2", dashed=dashed)
            if g.get("label"):
                svg.text(gx + 6, top + 16, [str(g["label"])], size=12, cls="b")
        elif g.get("axis") != "x" and y0 <= val <= y1:
            gy = py(val)
            svg.line(left, gy, left + plot_w, gy, cls="hot2", dashed=dashed)
            if g.get("label"):
                svg.text(left + 8, gy - 6, [str(g["label"])], size=12, cls="b")

    base_y = py(0) if y0 <= 0 <= y1 else top + plot_h
    for index, item in enumerate(series):
        cls, dash = STYLES[index % len(STYLES)]
        mode = str(item.get("mode") or "line").lower()
        coords = [(px(float(a)), py(float(b))) for a, b in zip(item["x"], item["y"])]
        if mode == "area" and len(coords) >= 2:
            poly = f"{coords[0][0]:.1f},{base_y:.1f} " + " ".join(f"{x:.1f},{y:.1f}" for x, y in coords) + f" {coords[-1][0]:.1f},{base_y:.1f}"
            svg.add(f'<polygon points="{poly}" class="tint" stroke="none" opacity="0.55"/>')
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
            svg.add(f'<polyline points="{pts}" class="{cls}"{dash} stroke-linejoin="round"/>')
        elif mode == "stem":
            for x, y in coords:
                svg.line(x, base_y, x, y, cls=cls)
                _marker(svg, index % 3, x, y, FILLS[index % len(FILLS)])
        elif mode == "bars":
            bw = max(6.0, min(28.0, (plot_w / max(1, len(coords))) * 0.6))
            for x, y in coords:
                top_y, h = min(y, base_y), abs(base_y - y)
                svg.rect(x - bw / 2, top_y, bw, max(1.0, h), cls="card2" if index % 2 else "tint", rx=2)
        elif mode == "points":
            for x, y in coords:
                _marker(svg, index % 3, x, y, FILLS[index % len(FILLS)])
        else:
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
            svg.add(f'<polyline points="{pts}" class="{cls}"{dash} stroke-linejoin="round"/>')
            every = max(1, len(coords) // 12)
            for k in range(0, len(coords), every):
                _marker(svg, index % 3, coords[k][0], coords[k][1], FILLS[index % len(FILLS)])

    for ann in spec.get("annotations") or ():
        if not isinstance(ann, dict) or "x" not in ann or "y" not in ann:
            continue
        ax, ay = px(float(ann["x"])), py(float(ann["y"]))
        if ann.get("hollow"):
            svg.add(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="4.5" class="paper" stroke="currentColor" stroke-width="2"/>')
        else:
            _marker(svg, 0, ax, ay, "acc")
        if ann.get("label"):
            svg.text(ax + 8, ay - 6, [str(ann["label"])], size=12, cls="b")

    xl = wrap(str(spec["x_label"]), plot_w, BODY)
    y = top + plot_h + 40
    y += svg.text(left + plot_w / 2, y, xl, anchor="middle", lh=19)
    cx = max(14, int(round(12 + (len(ylab) - 1) * 9)))
    svg.add(f'<g transform="translate({cx} {top + plot_h / 2:.1f}) rotate(-90)">')
    svg.text(0, 0, ylab, anchor="middle", lh=19)
    svg.add("</g>")
    if len(series) > 1 or series[0].get("label"):
        y += 10
        col = (width - 32) if len(series) == 1 else (width - 32) / 2
        max_h = 0
        for index, item in enumerate(series):
            cls, dash = STYLES[index % len(STYLES)]
            label = str(item.get("label") or f"Series {index + 1}")
            lines = wrap(label, col - 60, BODY)
            x = 16 + (0 if len(series) == 1 else (index % 2) * col)
            if len(series) > 1 and index % 2 == 0 and index:
                y += max_h
                max_h = 0
            ly = y + 12
            svg.add(f'<path d="M{x:g} {ly:g}h34" class="{cls}"{dash}/>')
            _marker(svg, index % 3, x + 17, ly, FILLS[index % len(FILLS)])
            h = svg.text(x + 44, ly + 5, lines, lh=19)
            max_h = max(max_h, h + 6)
        y += max_h
    note_txt = spec.get("note") or "Values are the authored samples; every series shares the same axes."
    y += svg.note(y + 14, str(note_txt))
    return svg.finish(y + 10)
