"""The guide's SVG, restyled as presentation attributes so a rasteriser can draw it.

Why this exists: the guide's SVG engine puts its colours, stroke widths and font sizes in a
``<style>`` block, and macOS ``sips`` -- the only rasteriser this app is allowed to use, because
the alternatives put a browser or a Node build in the render path -- ignores that block. Measured:
a rendered road map came back as solid black chevrons with *invisible* labels, because the text
was white by stylesheet.

So a picture that is going to be rasterised, encoded and looked at carries its styling as
attributes instead. Nothing about the picture changes, only where the styling lives, and the
engine's own stylesheet stays the single source of every value: this reads that stylesheet rather
than hard-coding a palette, so a change there follows through here.

Three CSS features have to be resolved on the way, because SVG 1.1 presentation attributes know
none of them: ``var(--x, fallback)`` (there is no custom-property block, so the fallback is the
value), ``currentColor`` (resolved against the colour the caller asks for), and ``rgba()``
(split into a hex colour and its own ``-opacity`` attribute, which is what a rasteriser accepts).

Two more of the rasteriser's own habits are corrected here, both measured rather than assumed, and
both found by rendering a picture and *looking at it*:

* a wrapped caption is a ``<text>`` full of ``<tspan x dy>`` lines, and CoreSVG ignores the ``tspan``
  positions -- every line landed on the first baseline, so a four-line caption printed as one
  unreadable smear across its neighbours. Each line becomes its own ``<text>`` element instead.
* ``width="100%"`` is read as the number 100, so a background plate written that way covers a
  100-unit square and leaves the rest transparent; transparency becomes black once the encode drops
  the alpha. The plate is sized from the picture's own numbers.
"""
from __future__ import annotations

import re

#: The engine's own ink and paper (``.lhv .dark`` and ``.lhv .paper``). Used as the frame's
#: defaults so a rasterised picture is the guide's colours, not whatever a rasteriser picks.
INK = "#1f1b18"
PAPER = "#f4efe8"

_STYLE = re.compile(r"<style[^>]*>(.*?)</style>", re.S)
_RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
_VAR = re.compile(r"var\(\s*--[\w-]+\s*(?:,([^()]*(?:\([^()]*\))?[^()]*))?\)")
_RGBA = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)")
_CLASS = re.compile(r'class="([^"]*)"')
_ELEMENT = re.compile(r"</?[a-zA-Z][^>]*>")
_NAME = re.compile(r"<([a-zA-Z][\w:.-]*)")
_ROOT = re.compile(r"<svg\b[^>]*>")
_SIDE = re.compile(r"""\b(width|height)=["']([^"']+)["']""")
_VIEWBOX = re.compile(r"""\bviewBox=["'][^"']*["']""")
_TEXT = re.compile(r"<text([^>]*)>(.*?)</text>", re.S)
_SPAN = re.compile(r"<tspan\b([^>]*)>(.*?)</tspan>", re.S)
_POSITION = re.compile(r'\s*\b(?:y|dy)="[-\d.]+"')


def _side(root: str, name: str) -> float:
    value = dict(_SIDE.findall(root)).get(name, "")
    try:
        return float(value)
    except ValueError:
        return 0.0


def _line_by_line(match: re.Match) -> str:
    """One ``<text>`` per line of a multi-line caption, positioned absolutely.

    The engine wraps a caption into ``<tspan x dy>`` lines, and CoreSVG ignores ``tspan``
    positioning: every line is drawn on the first baseline, so a four-line caption reads as one
    smear running across its neighbours. A single-line caption is left exactly as it was.
    """
    head, body = match.group(1), match.group(2)
    spans = _SPAN.findall(body)
    if len(spans) < 2:
        return match.group(0)
    base = re.search(r'\by="([-\d.]+)"', head)
    y = float(base.group(1)) if base else 0.0
    head_x = re.search(r'\bx="([-\d.]+)"', head)
    shared = re.sub(r'\s*\bx="[-\d.]+"', "", _POSITION.sub("", head))
    out = []
    for attrs, inner in spans:
        step = re.search(r'\bdy="([-\d.]+)"', attrs)
        if step:
            y += float(step.group(1))
        own_x = re.search(r'\bx="([-\d.]+)"', attrs)
        x = own_x.group(1) if own_x else (head_x.group(1) if head_x else "0")
        out.append(f'<text{shared} x="{x}" y="{y:g}">{inner}</text>')
    return "".join(out)


def fitted(svg: str, width: int, height: int) -> str:
    """Fix *svg*'s canvas at *width* x *height*, leaving the picture exactly where it was drawn.

    Why this and not a padding tool: a set of pictures that differ in height becomes one video only
    if they share a canvas, and ``sips`` pads *centred* (measured: ``--padToHeightWidth`` put a
    134-pixel-tall road map at row 33 of a 234-pixel frame and a 194-pixel one at row 13, so the
    drawing climbed 20 pixels between two steps of one walkthrough). Growing the canvas inside the
    SVG instead anchors every picture to the top left, so the frames sit still -- and the rasteriser
    is never asked to resize anything, which also means it can neither pad nor crop the picture.

    Only growth is allowed: a picture that is already larger than the canvas is a caller mistake and
    is refused, because silently cropping a diagram is worse than not making the video.
    """
    root = _ROOT.search(svg)
    if root is None:
        raise ValueError("There is no SVG element to fit onto a canvas")
    own_width, own_height = _side(root.group(0), "width"), _side(root.group(0), "height")
    if own_width <= 0 or own_height <= 0:
        raise ValueError("That SVG declares no size, so it cannot be placed on a canvas")
    if own_width > width or own_height > height:
        raise ValueError(f"A {own_width:g}x{own_height:g} picture does not fit in a "
                         f"{width}x{height} canvas")
    tag = _SIDE.sub(lambda m: f'{m.group(1)}="{width if m.group(1) == "width" else height}"',
                    root.group(0))
    tag = _VIEWBOX.sub(f'viewBox="0 0 {width} {height}"', tag)
    return svg[:root.start()] + tag + svg[root.end():]


def _hex(value: str) -> str:
    return "#%02x%02x%02x" % (int(value[0]), int(value[1]), int(value[2]))


def _declarations(body: str, color: str) -> list[tuple[str, str]]:
    """One rule body -> (attribute, value) pairs a presentation attribute can carry."""
    out = []
    for chunk in body.split(";"):
        if ":" not in chunk:
            continue
        prop, value = chunk.split(":", 1)
        prop, value = prop.strip(), value.strip()
        if not prop or not value:
            continue
        value = _VAR.sub(lambda m: (m.group(1) or "").strip(), value)
        value = value.replace("currentColor", color).strip()
        if not value:
            continue
        found = _RGBA.search(value)
        if found:
            rest = _RGBA.sub("", value).strip()
            if rest:
                continue          # a shorthand we cannot split without guessing: skip it
            if found.group(4) is None or float(found.group(4)) >= 1:
                out.append((prop, _hex(found.groups()[:3])))
            else:
                out.append((prop, _hex(found.groups()[:3])))
                out.append((prop + "-opacity", found.group(4)))
            continue
        out.append((prop, value))
    return out


def _rules(style: str, color: str) -> tuple[list[tuple[str, tuple[str, ...], list]], list]:
    """``(rules, root)``: each rule is (tag-or-None, classes, declarations); root is the ``.lhv``
    rule's declarations, which belong on the ``<svg>`` element itself."""
    rules, root = [], []
    for selectors, body in _RULE.findall(style):
        decls = _declarations(body, color)
        if not decls:
            continue
        for selector in selectors.split(","):
            parts = selector.strip().replace(".lhv", " ", 1).split()
            if not parts:
                root.extend(decls)
                continue
            tail = parts[-1]
            tag, classes = None, []
            for piece in re.findall(r"([a-zA-Z][\w:.-]*)|\.([\w-]+)", tail):
                if piece[0]:
                    tag = piece[0]
                elif piece[1]:
                    classes.append(piece[1])
            rules.append((tag, tuple(classes), decls))
    return rules, root


def rasterisable(svg: str, *, color: str = INK, background: str = PAPER,
                 font: str = "Helvetica, Arial, sans-serif") -> str:
    """*svg* with its stylesheet folded into presentation attributes, on an opaque background.

    A picture left on a transparent background cannot survive an encode to ``yuv420p``: the alpha
    is dropped and the guide's dark ink lands on black, which is the same invisible frame a
    stylesheet-less rasteriser produces. So the frame is given the guide's own paper and ink.
    """
    found = _STYLE.search(svg)
    if not found:
        return svg
    rules, root = _rules(found.group(1), color)
    rules = [r for r in rules if r[1] or r[0]]
    body = _STYLE.sub("", svg)
    # The background plate is sized from the picture's OWN numbers, never as a percentage:
    # CoreSVG reads ``width="100%"`` as the number 100 (measured: a 100x100 patch in the corner of a
    # 720-pixel frame, with the rest left TRANSPARENT -- and transparency becomes black once the
    # encode drops the alpha, so the diagram would have looked black on black).
    open_tag = _ROOT.search(svg)
    plate_width = _side(open_tag.group(0), "width") if open_tag else 0
    plate_height = _side(open_tag.group(0), "height") if open_tag else 0
    plate_size = (f'width="{plate_width:g}" height="{plate_height:g}"'
                  if plate_width > 0 and plate_height > 0 else 'width="100%" height="100%"')

    def restyle(match: re.Match) -> str:
        element = match.group(0)
        if element.startswith("</"):
            return element
        name = _NAME.match(element)
        if name is None:            # a tag we cannot read is left exactly as it was written
            return element
        tag = name.group(1)
        # Split the tag without losing its shape: an empty element keeps its self-closing slash,
        # or the picture stops being well-formed XML and no rasteriser will read it at all.
        opened = element[:-1].rstrip()
        slash = "/" if opened.endswith("/") else ""
        if slash:
            opened = opened[:-1].rstrip()
        classes = _CLASS.search(element)
        names = set((classes.group(1) if classes else "").split())
        values: dict[str, str] = {}
        for rule_tag, rule_classes, decls in rules:
            if rule_tag and rule_tag != tag:
                continue
            if not set(rule_classes) <= names:
                continue
            values.update(dict(decls))
        if not values:
            # No rule touches this element, but an attribute may still say ``currentColor``, which
            # a rasteriser without a stylesheet resolves to black. Resolve it here as well.
            return element.replace("currentColor", color)
        res_opened = opened
        for name in values:
            res_opened = re.sub(rf'\s+{re.escape(name)}\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)', '', res_opened)
        attrs = "".join(f' {name}="{value}"' for name, value in values.items())
        return f"{res_opened}{attrs}{slash}>".replace("currentColor", color)

    body = _TEXT.sub(_line_by_line, body)
    body = _ELEMENT.sub(restyle, body)
    # One attribute per name, and the stylesheet's own value wins: two ``font-family`` attributes
    # on one element is invalid XML and a rasteriser may take either.
    root_values = dict(root)
    root_values["color"] = color
    if font:
        root_values.setdefault("font-family", font)
    plate = f'<rect x="0" y="0" {plate_size} fill="{background}"/>'

    def _replace_root(m):
        existing = m.group(1)
        for name in root_values:
            existing = re.sub(rf'\s+{re.escape(name)}\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)', '', existing)
        root_attrs = " ".join(f'{name}="{value}"' for name, value in root_values.items())
        sep = " " if root_attrs else ""
        return f"<svg{existing}{sep}{root_attrs}>{plate}"

    return re.sub(r"<svg\b([^>]*)>", _replace_root, body, count=1)


def styled(svg: str) -> bool:
    """Whether *svg* still needs something a bare rasteriser cannot do: a stylesheet, a CSS
    function, or a multi-line ``<text>`` whose ``tspan`` positions would be ignored. False means
    this module has done its whole job on that picture."""
    return bool(_STYLE.search(svg) or _VAR.search(svg) or "currentColor" in svg
                or _RGBA.search(svg) or _multi_line(svg))


def _multi_line(svg: str) -> bool:
    """Whether any ``<text>`` still holds more than one ``<tspan>`` line."""
    return any(len(_SPAN.findall(match.group(2))) > 1 for match in _TEXT.finditer(svg))
