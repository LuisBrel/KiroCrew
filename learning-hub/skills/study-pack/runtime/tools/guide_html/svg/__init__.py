"""Visual specs -> inline SVG teaching diagrams (frozen interface F2). Stdlib only.

``render(spec) -> str`` returns one ``<svg role="img">`` with ``<title>`` (the spec title)
and ``<desc>`` (its ``alt_text``). Ink is ``currentColor`` and fills are CSS variables, so a
diagram follows the page's light or dark theme (see ``base.STYLE`` for the variables).
It raises ``UnsupportedVisual`` for an unknown kind (``image_asset`` included: it points
at an external file) or a malformed spec; callers then show the caption as text.

Kinds, by module: ``flows`` flow, sequence, timeline; ``maps`` contrast, concept_map,
mind_map, reference_graph; ``grids`` matrix, sentence_lanes; ``plot`` plot; ``scenes_cv``
camera, image_comparison, acquisition_comparison, frequency_pair, sampling_grid,
eye_optics; ``scenes_models`` neural_network, segmentation, unet, detection, tracking;
``scenes_teach`` room_prepositions, case_roles, stack_frames, data_split, metric_grid,
cafe_menu, sample_comparison.
"""
from __future__ import annotations

import math

from . import arch, flows, grids, maps, plot, scenes_cv, scenes_models, scenes_teach, stacks

__all__ = ["render", "UnsupportedVisual", "KINDS"]


class UnsupportedVisual(ValueError):
    """The spec's kind has no SVG renderer, or its data cannot be drawn."""


KINDS = {
    "flow": flows.render_flow, "sequence": flows.render_sequence, "timeline": flows.render_timeline,
    "contrast": maps.render_contrast, "concept_map": maps.render_concept_map,
    "mind_map": maps.render_mind_map, "reference_graph": maps.render_reference_graph,
    "matrix": grids.render_matrix, "sentence_lanes": grids.render_sentence_lanes,
    "plot": plot.render_plot,
    "camera": scenes_cv.render_camera, "image_comparison": scenes_cv.render_image_comparison,
    "acquisition_comparison": scenes_cv.render_acquisition_comparison,
    "frequency_pair": scenes_cv.render_frequency_pair, "sampling_grid": scenes_cv.render_sampling_grid,
    "eye_optics": scenes_cv.render_eye_optics,
    "neural_network": scenes_models.render_neural_network,
    "segmentation": scenes_models.render_segmentation, "unet": scenes_models.render_unet,
    "detection": scenes_models.render_detection, "tracking": scenes_models.render_tracking,
    "room_prepositions": scenes_teach.render_room_prepositions,
    "case_roles": scenes_teach.render_case_roles, "stack_frames": scenes_teach.render_stack_frames,
    "data_split": scenes_teach.render_data_split, "metric_grid": scenes_teach.render_metric_grid,
    "cafe_menu": scenes_teach.render_cafe_menu,
    "sample_comparison": scenes_teach.render_sample_comparison,
    "layered_stack": stacks.render_layered_stack,
    "architecture": arch.render_architecture,
}
NODE_KINDS = {"flow", "sequence", "concept_map", "mind_map", "contrast"}


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _text_node(node) -> bool:
    if isinstance(node, str):
        return bool(node.strip())
    return isinstance(node, dict) and isinstance(node.get("label"), str) and bool(node["label"].strip()) \
        and isinstance(node.get("detail", ""), str)


def _grid_cell(value) -> bool:
    return type(value) is int and 1 <= value <= 24


def _grid_span(span) -> bool:
    return (isinstance(span, list) and len(span) == 2 and all(map(_grid_cell, span))
            and span[0] <= span[1])


def problems(spec) -> list[str]:
    """Shape problems that would stop ``render``; an empty list means drawable."""
    if not isinstance(spec, dict):
        return ["visual spec must be an object"]
    kind = spec.get("kind")
    if not isinstance(kind, str) or kind not in KINDS:
        return [f"no SVG renderer for kind {kind!r}"]
    out = []
    if kind in NODE_KINDS:
        nodes = spec.get("nodes")
        if not isinstance(nodes, list) or not 1 <= len(nodes) <= 100 or not all(map(_text_node, nodes)):
            out.append("nodes must be 1-100 labelled entries")
    elif kind == "timeline":
        events = spec.get("events")
        if not isinstance(events, list) or not 1 <= len(events) <= 30 or not all(map(_text_node, events)):
            out.append("events must be 1-30 labelled entries")
    elif kind == "sentence_lanes":
        cols, rows = spec.get("columns"), spec.get("rows")
        if not isinstance(cols, list) or not 1 <= len(cols) <= 8 or not isinstance(rows, list) \
                or not 1 <= len(rows) <= 40 \
                or any(not isinstance(r, list) or len(r) != len(cols) for r in rows):
            out.append("sentence lanes need 1-8 columns and rows of the same width")
    elif kind == "reference_graph":
        names, objects, links = spec.get("names"), spec.get("objects"), spec.get("links")
        groups = (names, objects)
        if any(not isinstance(g, list) or not g or not all(
                isinstance(n, dict) and isinstance(n.get("id"), str) and isinstance(n.get("label"), str)
                for n in g) for g in groups):
            out.append("names and objects must be lists of {id, label}")
        else:
            left, right = {n["id"] for n in names}, {n["id"] for n in objects}
            if not isinstance(links, list) or any(
                    not isinstance(e, dict) or e.get("from") not in left or e.get("to") not in right
                    for e in links):
                out.append("every link must join a known name to a known object")
    elif kind == "matrix":
        panels = spec.get("panels")
        if not isinstance(panels, list) or not 1 <= len(panels) <= 6:
            out.append("matrix needs 1-6 panels")
        else:
            for panel in panels:
                rows = panel.get("values") if isinstance(panel, dict) else None
                if not isinstance(rows, list) or not rows or not all(
                        isinstance(r, list) and r and len(r) == len(rows[0]) for r in rows) \
                        or len(rows) > 16 or len(rows[0]) > 16 \
                        or not all(_number(v) for r in rows for v in r):
                    out.append("matrix panels need a rectangle of finite numbers (max 16 x 16)")
    elif kind == "plot":
        series = spec.get("series")
        if not all(isinstance(spec.get(k), str) and spec[k].strip() for k in ("x_label", "y_label")):
            out.append("plot needs x_label and y_label")
        if not isinstance(series, list) or not 1 <= len(series) <= 12 or not all(
                isinstance(s, dict) and isinstance(s.get("x"), list) and isinstance(s.get("y"), list)
                and 1 <= len(s["x"]) == len(s["y"]) <= 5000
                and all(_number(v) for v in s["x"] + s["y"]) for s in series):
            out.append("plot needs 1-12 series of matching finite x/y samples")
    elif kind == "architecture":
        nodes, edges, zones = spec.get("nodes"), spec.get("edges", []), spec.get("zones", [])
        if not isinstance(nodes, list) or not 1 <= len(nodes) <= 64 or not all(
                isinstance(n, dict) and _text_node(n) and isinstance(n.get("id"), str) and n["id"].strip()
                and _grid_cell(n.get("col", 1)) and _grid_cell(n.get("row", 1)) for n in nodes):
            return ["architecture needs 1–64 labelled nodes with ids and bounded grid positions"]
        ids = {n["id"] for n in nodes}
        if len(ids) != len(nodes) or not isinstance(edges, list) or len(edges) > 128 or not all(
                isinstance(e, dict) and isinstance(e.get("from"), str) and isinstance(e.get("to"), str)
                and e["from"] in ids and e["to"] in ids for e in edges):
            out.append("architecture connections must join unique, declared nodes")
        if not isinstance(zones, list) or len(zones) > 24 or not all(
                isinstance(z, dict) and _grid_span(z.get("cols")) and _grid_span(z.get("rows")) for z in zones):
            out.append("architecture zone extents must fit the grid")
    elif kind == "layered_stack":
        columns, layers = spec.get("columns"), spec.get("layers")
        if not isinstance(columns, list) or not 1 <= len(columns) <= 4 or not all(
                isinstance(c, str) and c.strip() for c in columns):
            return ["layered stack needs 1–4 text columns"]
        if not isinstance(layers, list) or not 1 <= len(layers) <= 24 or not all(
                isinstance(layer, dict) and isinstance(layer.get("label"), str) and layer["label"].strip()
                and isinstance(layer.get("owners"), list) and len(layer["owners"]) == len(columns)
                and all(isinstance(owner, str) and owner.strip() for owner in layer["owners"]) for layer in layers):
            out.append("layered stack needs 1–24 labelled rows with an owner for each column")
    return out


def render(spec: dict) -> str:
    """Inline SVG for one visual spec; raises ``UnsupportedVisual``."""
    found = problems(spec)
    if found:
        raise UnsupportedVisual("; ".join(found))
    try:
        return KINDS[spec["kind"]](spec)
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError, OverflowError) as exc:
        raise UnsupportedVisual(f"{spec['kind']}: {type(exc).__name__}: {exc}") from exc
