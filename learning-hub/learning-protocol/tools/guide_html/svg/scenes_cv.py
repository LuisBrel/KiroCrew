"""Fixed computer-vision teaching scenes, redrawn as vector SVG from the protocol's own
scene definitions (``tools/visual_assets.py``, ``tools/concept_illustrations.py``): same
objects, same labels, same stated simplifications. Image effects use native SVG filters."""
from __future__ import annotations

import math

from .base import Svg, wrap


def _panel_titles(svg, xs, width, y, titles):
    for x, title in zip(xs, titles):
        svg.text(x + width / 2, y, wrap(title, width, 15, True), cls="b", anchor="middle")


def render_camera(spec: dict) -> str:
    svg = Svg(spec)
    svg.line(30, 170, 690, 170, cls="grid", dashed=True)
    svg.line(110, 170, 110, 72, cls="hot", arrow=True)
    svg.line(360, 40, 360, 160, cls="ink")
    svg.line(360, 180, 360, 300, cls="ink")
    svg.add('<path d="M356 40h8v120h-8zM356 180h8v120h-8z" class="fg" fill-opacity=".55"/>')
    svg.line(600, 60, 600, 290, cls="ink")
    svg.path("M110 72L360 170L598 263", cls="hot")
    svg.line(600, 170, 600, 262, cls="hot2", arrow=True)
    for x, y, label in ((110, 56, "Object"), (360, 28, "Pinhole"), (600, 48, "Sensor")):
        svg.text(x, y, [label], cls="b", anchor="middle")
    for x1, x2, label in ((110, 356, "Object distance D"), (364, 600, "Image distance d")):
        svg.add(f'<path d="M{x1} 318H{x2}" class="edge" marker-end="{svg.arrow}" '
                f'marker-start="{svg.arrow}"/>')
        svg.text((x1 + x2) / 2, 308, [label], size=14, anchor="middle")
    y = 336 + svg.note(350, "Schematic: the ray from the object's top passes the pinhole and "
                            "lands lower on the sensor, so the image is inverted.")
    return svg.finish(y + 6)


def _synthetic(fid: str = "") -> str:
    filt = f' filter="url(#{fid})"' if fid else ""
    return (f'<g{filt}><rect width="200" height="200" fill="#232323"/>'
            '<rect x="42" y="42" width="106" height="113" fill="#cdcdcd"/>'
            '<circle cx="140" cy="56" r="43" fill="#828282"/></g>')


def render_image_comparison(spec: dict) -> str:
    svg = Svg(spec)
    u = svg.uid
    defs = (f'<filter id="{u}-blur"><feGaussianBlur stdDeviation="6"/></filter>'
            f'<filter id="{u}-edge" color-interpolation-filters="sRGB">'
            '<feConvolveMatrix order="3" kernelMatrix="-1 -1 -1 -1 8 -1 -1 -1 -1" '
            'preserveAlpha="true" edgeMode="duplicate"/></filter>'
            f'<clipPath id="{u}-clip"><rect width="200" height="200"/></clipPath>')
    xs = [30, 260, 490]
    _panel_titles(svg, xs, 200, 30, ["Synthetic image", "Gaussian smoothing", "Edge response"])
    for x, fid in zip(xs, ["", f"{u}-blur", f"{u}-edge"]):
        svg.add(f'<g transform="translate({x} 50)" clip-path="url(#{u}-clip)">{_synthetic(fid)}</g>')
        svg.rect(x, 50, 200, 200, cls="grid", rx=0, extra=' fill="none"')
    y = 262 + svg.note(276, "Synthetic image: the same pixels before and after two different filters.")
    return svg.finish(y + 6, defs)


def _card(fid: str = "") -> str:
    filt = f' filter="url(#{fid})"' if fid else ""
    return (f'<g{filt}><rect width="200" height="172" fill="#232323"/>'
            '<rect x="39" y="14" width="122" height="144" rx="9" fill="#ebebeb"/>'
            '<path d="M100 43L134 86L100 129L66 86Z" fill="#232323"/>'
            '<rect x="52" y="29" width="12" height="4" fill="#232323"/>'
            '<rect x="52" y="39" width="12" height="4" fill="#232323"/>'
            '<path d="M82 133H123M82 139H123M82 145H123" stroke="#d7d7d7" stroke-width="1.5"/></g>')


def render_acquisition_comparison(spec: dict) -> str:
    svg = Svg(spec)
    u = svg.uid
    defs = (f'<filter id="{u}-blur"><feGaussianBlur stdDeviation="5"/></filter>'
            f'<filter id="{u}-clipf" color-interpolation-filters="sRGB"><feComponentTransfer>'
            '<feFuncR type="linear" slope="4"/><feFuncG type="linear" slope="4"/>'
            '<feFuncB type="linear" slope="4"/></feComponentTransfer></filter>'
            f'<clipPath id="{u}-clip"><rect width="200" height="172"/></clipPath>')
    xs = [30, 260, 490]
    _panel_titles(svg, xs, 200, 30, ["Detail retained", "Defocus blur", "Clipped bright region"])
    for x, fid in zip(xs, ["", f"{u}-blur", f"{u}-clipf"]):
        svg.add(f'<g transform="translate({x} 50)" clip-path="url(#{u}-clip)">{_card(fid)}</g>')
    svg.text(360, 252, wrap("Inspect the actual model input before blaming the classifier.", 680, 16, True),
             size=16, cls="b", anchor="middle")
    y = 262 + svg.note(278, "Synthetic patch; display processing illustrates information loss.")
    return svg.finish(y + 6, defs)


def _stripes(gid: str, cycles: int) -> str:
    steps = cycles * 8
    stops = []
    for k in range(steps + 1):
        t = k / steps
        level = round(255 * (0.5 + 0.45 * math.sin(2 * math.pi * cycles * t)))
        stops.append(f'<stop offset="{t:.4f}" stop-color="rgb({level},{level},{level})"/>')
    return f'<linearGradient id="{gid}">{"".join(stops)}</linearGradient>'


def render_frequency_pair(spec: dict) -> str:
    svg = Svg(spec)
    u = svg.uid
    defs = _stripes(f"{u}-f3", 3) + _stripes(f"{u}-f15", 15)
    for y, gid, cycles in ((40, f"{u}-f3", 3), (170, f"{u}-f15", 15)):
        svg.text(360, y, [f"{cycles} cycles across the same width"], cls="b", anchor="middle")
        svg.add(f'<rect x="40" y="{y + 14}" width="640" height="80" fill="url(#{gid})"/>')
        svg.rect(40, y + 14, 640, 80, cls="grid", rx=0, extra=' fill="none"')
    y = 272 + svg.note(286, "Higher spatial frequency means more rapid variation, not more objects.")
    return svg.finish(y + 6, defs)


def render_sampling_grid(spec: dict) -> str:
    svg = Svg(spec)
    tint = {"R": "pinkt", "G": "greent", "B": "bluet"}
    svg.text(122, 34, ["Raw colour-filter mosaic"], cls="b", anchor="middle")
    for r in range(4):
        for c in range(4):
            symbol = [["R", "G"], ["G", "B"]][r % 2][c % 2]
            x, y = 30 + c * 46, 50 + r * 46
            svg.add(f'<rect x="{x}" y="{y}" width="44" height="44" class="{tint[symbol]}"/>')
            svg.text(x + 22, y + 28, [symbol], cls="b ondark", anchor="middle")
    svg.line(232, 142, 330, 142, cls="hot", arrow=True)
    svg.text(281, 96, ["Estimate", "missing", "channels"], size=14, anchor="middle", lh=17)
    svg.text(525, 34, ["Reconstructed colour"], cls="b", anchor="middle")
    for k, (cls, label) in enumerate((("pinkt", "R plane"), ("greent", "G plane"), ("bluet", "B plane"))):
        x = 360 + k * 110
        svg.add(f'<rect x="{x}" y="60" width="96" height="164" rx="6" class="{cls}"/>')
        svg.text(x + 48, 148, [label], cls="b ondark", anchor="middle")
    y = 236 + svg.note(250, "A raw photosite is not three independently measured RGB values.")
    return svg.finish(y + 6)


def render_eye_optics(spec: dict) -> str:
    svg = Svg(spec)
    svg.add('<ellipse cx="230" cy="180" rx="150" ry="128" class="ink"/>')
    svg.path("M96 108A80 92 0 0 0 96 252", cls="hot2")
    svg.add('<ellipse cx="126" cy="180" rx="14" ry="50" class="tint"/>')
    svg.path("M110 122V160M110 200V238", cls="ink", extra=' stroke-width="4"')
    svg.path("M332 88A150 128 0 0 1 332 272", cls="hot2", extra=' stroke-width="4"')
    svg.line(12, 180, 92, 180, cls="hot", arrow=True)
    svg.line(140, 152, 372, 180, cls="hot", arrow=True)
    svg.line(140, 208, 372, 180, cls="hot", arrow=True)
    labels = ((60, 64, 92, 116, "Cornea"), (110, 334, 110, 238, "Pupil: opening"),
              (170, 46, 130, 132, "Lens"), (372, 46, 352, 106, "Retina"))
    for tx, ty, px, py, label in labels:
        svg.text(tx, ty, [label], size=14, anchor="middle")
        svg.line(tx, ty + (6 if ty < 180 else -18), px, py, cls="edge")
    svg.line(388, 180, 468, 180, cls="hot", arrow=True)
    svg.rect(474, 140, 220, 80, cls="card2")
    svg.text(584, 174, ["Neural signals", "\u2192 interpretation"], cls="b", anchor="middle", lh=21)
    svg.text(584, 250, ["Camera analogy:", "optics \u2192 sensor \u2192 software"], size=14,
             cls="m", anchor="middle", lh=18)
    svg.text(360, 372, ["Optical capture \u2260 recognition"], size=18, cls="b", anchor="middle")
    y = 380 + svg.note(396, "Schematic cross-section: no ray trace or clinical anatomy is claimed.")
    return svg.finish(y + 6)
