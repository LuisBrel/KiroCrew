"""Fixed model-concept scenes (``neural_network``, ``segmentation``, ``unet``, ``detection``,
``tracking``), redrawn as vector SVG from ``tools/visual_scenes.py``: explicit synthetic
teaching models, no benchmark results or measured performance."""
from __future__ import annotations

from .base import Svg, text_width, wrap


def render_neural_network(spec: dict) -> str:
    svg = Svg(spec)
    xs, counts = [90, 270, 450, 630], [3, 4, 4, 2]
    layers = [[(x, 90 + k * (180 / (n - 1))) for k in range(n)] for x, n in zip(xs, counts)]
    for first, second in zip(layers, layers[1:]):
        for x, y in first:
            for xx, yy in second:
                svg.line(x + 16, y, xx - 16, yy, cls="nn-edge")
    for layer in layers:
        for x, y in layer:
            svg.add(f'<circle cx="{x}" cy="{y:g}" r="16" class="tint"/>')
    for x, label in zip(xs, ["Inputs", "Hidden layer", "Hidden layer", "Outputs"]):
        svg.text(x, 44, [label], cls="b", anchor="middle")
    y = 296 + svg.note(310, "Connections carry learned weights; each unit also has an activation rule.")
    return svg.finish(y + 6)


def render_segmentation(spec: dict) -> str:
    svg = Svg(spec)
    titles = ["Image regions", "Semantic mask", "Instance mask"]
    for i, title in enumerate(titles):
        x = 16 + i * 236
        svg.text(x + 108, 34, [title], cls="b", anchor="middle")
        svg.rect(x, 48, 216, 220, cls="card", rx=6)
        shapes = ((x + 26, 82, 64, 132), (x + 124, 112, 64, 130))
        for k, (sx, sy, w, h) in enumerate(shapes):
            cls = "shade" if i == 0 else ("acc2" if i == 2 and k == 1 else "acc")
            svg.rect(sx, sy, w, h, cls=cls, rx=4)
            if i:
                svg.text(sx + w / 2, sy + h / 2 + 9, ["A" if i == 1 else str(k + 1)], size=24,
                         cls="on b", anchor="middle")
    y = 282 + svg.note(296, "Same semantic class does not mean the same object instance.")
    return svg.finish(y + 6)


def _box(svg, x, y, w, h, label):
    svg.rect(x, y, w, h, cls="card2")
    lines = wrap(label, w - 16, 15, True)
    lh = 20.0
    start_y = y + (h - (len(lines) - 1) * lh) / 2 + 5
    svg.text(x + w / 2, start_y, lines, cls="b", anchor="middle", lh=lh)


def render_unet(spec: dict) -> str:
    svg = Svg(spec)
    svg.text(360, 28, wrap("Encoder \u2192 context \u2192 decoder, with resolution-matched skips", 680,
                           16, True), size=16, cls="b", anchor="middle")
    left = [(24, 56, 180, 54, "Fine features"), (64, 156, 160, 54, "Coarser context"),
            (104, 256, 150, 54, "Deep context")]
    right = [(516, 56, 180, 54, "Pixel prediction"), (496, 156, 160, 54, "Refine locations"),
             (466, 256, 150, 54, "Decode context")]
    for x, y, w, h, label in left + right:
        _box(svg, x, y, w, h, label)
    for (x, y, w, h, _), (xx, yy, ww, _hh, _l) in zip(left, left[1:]):
        svg.line(x + w / 2, y + h, xx + ww / 2, yy - 2, arrow=True)
    svg.line(254, 283, 464, 283, arrow=True)
    for (x, y, w, _h, _), (xx, yy, ww, hh, _l) in zip(right[::-1], right[-2::-1]):
        svg.line(x + w / 2, y, xx + ww / 2, yy + hh + 2, arrow=True)
    for (x, y, w, h, _), (xx, _yy, _ww, _hh, _l) in zip(left[:2], right[:2]):
        svg.line(x + w, y + h / 2, xx - 2, y + h / 2, cls="hot2", arrow=True, dashed=True)
        svg.text((x + w + xx) / 2, y + h / 2 - 8, ["Skip: same resolution"], size=13, cls="m",
                 anchor="middle")
    y = 324 + svg.note(338, "Dashed skip links carry localization information across the network. "
                            "A conceptual three-resolution model, not an exact architecture.")
    return svg.finish(y + 6)


def render_detection(spec: dict) -> str:
    svg = Svg(spec)
    svg.rect(20, 20, 680, 270, cls="card", rx=6)
    objects = ((130, 110, 160, 148, "shade", "Object A: class + box"),
               (430, 98, 150, 142, "stone", "Object B: class + box"))
    for x, y, w, h, cls, label in objects:
        svg.rect(x, y, w, h, cls=cls, rx=4)
        svg.rect(x - 16, y - 16, w + 32, h + 32, cls="hot", rx=2)
        tag_w = text_width(label, 14, True) + 18
        svg.rect(x - 16, y - 40, tag_w, 24, cls="acc", rx=3)
        svg.text(x - 8, y - 23, [label], size=14, cls="on b")
    y = 302 + svg.note(316, "Boxes localize instances; they do not specify every foreground pixel.")
    return svg.finish(y + 6)


def render_tracking(spec: dict) -> str:
    svg = Svg(spec)
    for i in range(3):
        fx = 16 + i * 236
        svg.text(fx + 108, 34, [f"Frame {i + 1}"], cls="b", anchor="middle")
        svg.rect(fx, 48, 216, 210, cls="card", rx=6)
        ox, oy = fx + 28 + i * 46, 168 - i * 30
        svg.rect(ox, oy, 56, 64, cls="acc", rx=3)
        svg.text(ox + 28, oy - 8, ["ID 7"], size=14, cls="b", anchor="middle")
        if i:
            px, py = fx + 28 + (i - 1) * 46, 168 - (i - 1) * 30
            svg.rect(px, py, 56, 64, cls="grid", rx=3, extra=' fill="none" stroke-dasharray="4 4"')
            # Previous centre -> current centre, drawn over the box so the whole move is visible.
            svg.line(px + 28, py + 32, ox + 28, oy + 32, cls="hot2", arrow=True)
    svg.text(360, 284, ["The identity persists while image position changes."], size=16, cls="b",
             anchor="middle")
    y = 292 + svg.note(308, "Arrows show displacement from the previous frame (dashed outline), "
                            "not measured physical velocity.")
    return svg.finish(y + 6)
