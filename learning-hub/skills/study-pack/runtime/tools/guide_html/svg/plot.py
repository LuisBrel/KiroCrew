"""``plot``: line charts from explicit finite samples, with shared axes, gridlines, nice
ticks, distinct dash patterns and markers per series (readable without colour) and a legend.
No sample is resampled, smoothed or invented."""
from __future__ import annotations

import math

from .base import BODY, Svg, wrap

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
    left, right, top, plot_h = 70, 20, 16, 300
    plot_w = width - left - right

    def px(v):
        return left + (v - x0) / (x1 - x0) * plot_w

    def py(v):
        return top + plot_h - (v - y0) / (y1 - y0) * plot_h

    xstep, ystep = xt[1] - xt[0], yt[1] - yt[0]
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
    for index, item in enumerate(series):
        cls, dash = STYLES[index % len(STYLES)]
        pts = " ".join(f"{px(float(a)):.1f},{py(float(b)):.1f}" for a, b in zip(item["x"], item["y"]))
        svg.add(f'<polyline points="{pts}" class="{cls}"{dash} stroke-linejoin="round"/>')
        every = max(1, len(item["x"]) // 12)
        for k in range(0, len(item["x"]), every):
            _marker(svg, index % 3, px(float(item["x"][k])), py(float(item["y"][k])),
                    FILLS[index % len(FILLS)])
    xl = wrap(str(spec["x_label"]), plot_w, BODY)
    y = top + plot_h + 40
    y += svg.text(left + plot_w / 2, y, xl, anchor="middle", lh=19)
    ylab = wrap(str(spec["y_label"]), plot_h, BODY)
    cx = 18
    svg.add(f'<g transform="translate({cx} {top + plot_h / 2:.1f}) rotate(-90)">')
    svg.text(0, 0, ylab, anchor="middle", lh=19)
    svg.add("</g>")
    if len(series) > 1 or series[0].get("label"):
        y += 10
        col = (width - 32) / 2
        for index, item in enumerate(series):
            cls, dash = STYLES[index % len(STYLES)]
            label = str(item.get("label") or f"Series {index + 1}")
            lines = wrap(label, col - 60, BODY)
            x = 16 + (index % 2) * col
            if index % 2 == 0 and index:
                y += max_h
            if index % 2 == 0:
                max_h = 0
            ly = y + 12
            svg.add(f'<path d="M{x:g} {ly:g}h34" class="{cls}"{dash}/>')
            _marker(svg, index % 3, x + 17, ly, FILLS[index % len(FILLS)])
            h = svg.text(x + 44, ly + 5, lines, lh=19)
            max_h = max(max_h, h + 6)
        y += max_h
    y += svg.note(y + 14, "Values are the authored samples; every series shares the same axes.")
    return svg.finish(y + 10)
