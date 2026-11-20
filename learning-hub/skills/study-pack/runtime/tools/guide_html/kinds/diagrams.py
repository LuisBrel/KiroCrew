"""Diagram views: authored figures (computer vision first, used by every course type).

* Every authored figure is numbered per lesson ("Figure 1.3-2") and labelled with its kind
  ("Sampling grid", "U-Net"), so text and recall questions can point at it.
* When the diagram renders, its alt text is shown under it as "What it shows" (CV alt texts carry
  the reading of the figure); the remaining text version stays folded.  When it does not render,
  the text version is open instead.
* The figure's own question becomes a "Read the diagram" check under it.
* An Enlarge button opens the diagram over the page (Escape closes it); nothing is loaded.
"""

from __future__ import annotations

from . import view
from .common import data, esc, figure_numbers, humanize

KIND_NAMES = {
    "unet": "U-Net", "eye_optics": "Eye optics", "camera": "Camera model", "neural_network": "Neural network",
    "matrix": "Value grid", "plot": "Plot", "concept_map": "Concept map", "mind_map": "Mind map",
    "sentence_lanes": "Sentence lanes", "flow": "Flow", "contrast": "Contrast", "timeline": "Timeline",
    "sequence": "Sequence", "reference_graph": "Reference graph", "stack_frames": "Stack frames",
    "data_split": "Data split", "metric_grid": "Metric grid", "sampling_grid": "Sampling grid",
    "frequency_pair": "Frequency pair", "image_comparison": "Image comparison",
    "acquisition_comparison": "Acquisition comparison", "segmentation": "Segmentation",
    "detection": "Detection", "tracking": "Tracking", "case_roles": "Case roles",
    "room_prepositions": "Room prepositions", "cafe_menu": "Café menu", "sample_comparison": "Sample comparison",
}


def kind_name(kind) -> str:
    if not isinstance(kind, str) or not kind:
        return ""
    return KIND_NAMES.get(kind) or humanize(kind)


def _svg(ctx, spec) -> str:
    from .. import render as R          # late import: render imports this package
    eng = ctx.eng.get("svg")
    if not eng:
        return ""
    try:
        out = R._safe_svg(eng.render(spec))
    except Exception:  # noqa: BLE001 - UnsupportedVisual or any failure: text version only
        return ""
    return out if out and out.lstrip().startswith("<svg") else ""


@view("visual", "diagrams")
def figure(b, ctx):
    from .. import render as R
    d = data(b)
    spec = d.get("spec") or {}
    svg = _svg(ctx, spec)
    num = figure_numbers(ctx).get(id(b), "")
    kname = kind_name(spec.get("kind"))
    head = (f'<span class="fignum">{esc(num)}</span> ' if num else "") + \
        (f'<span class="figkind">{esc(kname)}</span> ' if kname else "")
    title = ctx.leaf(d.get("title"), "span", "vt")
    alt, textalt = d.get("alt"), ctx.blocks(d.get("textalt"))
    if svg:
        shows = ctx.leaf(alt, "p", "what", label="What it shows") if alt else ""
        tv = f'<details class="textalt"><summary>Text version of the diagram</summary>{textalt}</details>' \
            if textalt else ""
        body = (f'<div class="svg">{svg}</div><button type="button" class="zoom" '
                f'aria-label="Enlarge {esc(num or "the diagram")}">Enlarge</button>')
    else:
        shows, body = "", ""
        inner = (ctx.leaf(alt, "p", "alt") if alt else "") + textalt
        tv = f'<details class="textalt" open><summary>Text version of the diagram</summary>{inner}</details>' \
            if inner else ""
    qa = d.get("qa")
    qa = f'<div class="readfig"><p class="rf-h">Read the diagram</p>{ctx.block(qa)}</div>' if qa else ""
    vid = f' id="v-{R._slug(d["vid"])}"' if d.get("vid") else ""
    dk = esc(spec.get("kind")) if isinstance(spec.get("kind"), str) else ""
    return (f'<figure class="visual fig"{vid} data-kind="{dk}"><figcaption>{head}{title}</figcaption>'
            f'{body}{ctx.leaf(d.get("caption"), "p", "cap")}{shows}{tv}{qa}</figure>')
