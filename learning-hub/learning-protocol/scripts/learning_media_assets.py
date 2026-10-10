"""Bounded, source-owned SVG storyboard states for new teaching visuals."""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

TAGS = {"svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "text", "tspan"}
ATTRS = {"viewBox", "width", "height", "x", "y", "cx", "cy", "r", "rx", "ry", "x1", "y1", "x2", "y2",
         "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "opacity", "fill-opacity",
         "stroke-opacity", "font-size", "font-family", "font-weight", "text-anchor", "dominant-baseline",
         "d", "points", "dx", "dy", "id"}
NUMERIC = {"width", "height", "x", "y", "cx", "cy", "r", "rx", "ry", "x1", "y1", "x2", "y2",
           "stroke-width", "opacity", "fill-opacity", "stroke-opacity", "font-size", "dx", "dy"}
NAMESPACE = "http://www.w3.org/2000/svg"

def safe_svg(raw):
    if len(raw) > 1024 * 1024: raise ValueError("Visual asset exceeds 1 MiB")
    if b"<!" in raw or b"<?" in raw: raise ValueError("SVG declarations and entities are forbidden")
    root = ET.fromstring(raw)
    if root.tag not in {"svg", "{" + NAMESPACE + "}svg"} or root.get("viewBox") not in {"0 0 710 235", "0 0 800 450"}:
        raise ValueError("Use a qualified 710x235 or 800x450 teaching viewport")
    nodes = list(root.iter())
    if len(nodes) > 400: raise ValueError("SVG exceeds 400 nodes")
    for node in nodes:
        if node.tag.startswith("{") and not node.tag.startswith("{" + NAMESPACE + "}"):
            raise ValueError("Foreign SVG namespace")
        tag = node.tag.rsplit("}", 1)[-1]
        if tag not in TAGS or (node is not root and tag == "svg"): raise ValueError("Unsupported SVG element")
        node.tag = tag
        for name, value in node.attrib.items():
            if name not in ATTRS: raise ValueError("Unsupported SVG attribute: " + name)
            if name in {"fill", "stroke"} and value != "none" and not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
                raise ValueError("Use explicit SVG hex colours")
            if name in NUMERIC:
                number = float(value)
                if not math.isfinite(number) or abs(number) > 10000: raise ValueError("Unbounded SVG coordinate")
                if name in {"opacity", "fill-opacity", "stroke-opacity"} and not 0 <= number <= 1: raise ValueError("Invalid SVG opacity")
                if name in {"width", "height", "r", "rx", "ry", "stroke-width", "font-size"} and number < 0: raise ValueError("Negative SVG size")
            if name == "font-family" and value not in {"Arial", "sans-serif", "Arial, sans-serif", "monospace"}: raise ValueError("Unsupported SVG font")
            if name == "font-weight" and value not in {"normal", "bold", "400", "600", "700"}: raise ValueError("Invalid SVG font weight")
            if name == "text-anchor" and value not in {"start", "middle", "end"}: raise ValueError("Invalid text anchor")
            if name == "dominant-baseline" and value not in {"auto", "middle", "central", "hanging"}: raise ValueError("Invalid text baseline")
            if name in {"stroke-linecap", "stroke-linejoin"} and value not in {"butt", "round", "square", "miter", "bevel"}: raise ValueError("Invalid stroke edge")
            if name == "d" and (len(value) > 10000 or not re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZz0-9eE., +\-]+", value)): raise ValueError("Invalid SVG path")
            if name == "points" and (len(value) > 10000 or not re.fullmatch(r"[0-9eE., +\-]+", value)): raise ValueError("Invalid SVG points")
            if name in {"d", "points", "viewBox"}:
                numbers = re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?", value)
                if any(not math.isfinite(float(x)) or abs(float(x)) > 10000 for x in numbers): raise ValueError("Unbounded SVG geometry")
            if name == "id" and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", value): raise ValueError("Invalid SVG ID")
        if node.text and len(node.text) > 500: raise ValueError("SVG text is too long")
    root.set("x", "470"); root.set("y", "245"); root.set("width", "710"); root.set("height", "235")
    root.set("xmlns", NAMESPACE)
    return ET.tostring(root, encoding="unicode")

def load_states(root, scene):
    rows = scene.get("visual_assets")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 12: raise ValueError("Asset scene needs 1–12 states")
    prepared = []
    previous = -1.0
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"path", "sha256", "at", "alt"}: raise ValueError("Invalid visual state contract")
        at = row["at"]
        if type(at) not in {int, float} or not math.isfinite(at) or not 0 <= at < 1 or at <= previous: raise ValueError("State times must strictly increase from zero below one")
        if not prepared and at != 0: raise ValueError("First visual state must start at zero")
        previous = at
        if not isinstance(row["alt"], str) or not 1 <= len(row["alt"]) <= 1500: raise ValueError("Each visual state needs an explanation")
        if not isinstance(row["path"], str) or "\\" in row["path"]: raise ValueError("Invalid visual asset path")
        rel = Path(row["path"])
        source_asset=rel.parts[:2] == ("assets", "learning-media")
        private_asset=len(rel.parts)==5 and rel.parts[:3] == ("output","media-explainers","_authoring") and re.fullmatch(r"video-[a-f0-9]{24}",rel.parts[3])
        if rel.is_absolute() or ".." in rel.parts or not (source_asset or private_asset) or rel.suffix != ".svg": raise ValueError("Visual assets must belong to the media owner")
        path = root / rel
        if any(p.is_symlink() for p in (path, *path.parents)): raise ValueError("SVG symlinks are forbidden")
        if not path.resolve().is_relative_to(root.resolve()) or not path.is_file() or path.stat().st_size > 1024*1024: raise ValueError("Invalid source-owned SVG")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != row["sha256"]: raise ValueError("Visual asset hash changed")
        prepared.append({**row, "raw": raw, "svg": safe_svg(raw)})
    return prepared

def state_at(states, phase):
    return next(row for row in reversed(states) if row["at"] <= max(0, phase))

def place_svg(svg, x, y, width, height):
    """Flatten the viewport: MuPDF ignores positions on embedded SVG roots."""
    root=ET.fromstring(svg)
    _,_,vw,vh=map(float,root.attrib["viewBox"].split())
    scale=min(width/vw,height/vh)
    left=x+(width-vw*scale)/2;top=y+(height-vh*scale)/2
    group=ET.Element("g",{"transform":f"translate({left:g} {top:g}) scale({scale:g})"})
    for child in root:group.append(child)
    return ET.tostring(group,encoding="unicode")
