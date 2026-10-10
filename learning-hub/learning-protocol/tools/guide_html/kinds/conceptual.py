"""Conceptual views (cloud computing).

* Comparisons: "X vs Y" tables read as a contrast. The first column becomes row headers (the
  decision axis), the option columns are marked, and on a phone each axis stacks with its labels.
* Argument maps: traps and misconceptions are drawn as claim -> better reasoning pairs with an
  arrow, so the reader sees the tempting position next to the reason it fails.  A pair that only
  repeats an earlier one collapses to one "seen above" line (both atoms keep their links).
"""

from __future__ import annotations

from . import view
from .common import caution_items, data, esc, pair_labels, title_atom, title_text

_ARG_LABELS = {"mistake": ("Tempting claim", "Better reasoning"),
               "misconception": ("Common belief", "What holds instead")}


def _is_comparison(d) -> bool:
    if d.get("role"):
        return False
    ptrs = [title_atom(d.get("title"))] + [title_atom(h) for h in d.get("headers") or []]
    return any("/comparisons/" in p for p in ptrs if p)


@view("table", "conceptual")
def comparison(b, ctx):
    d = data(b)
    if not _is_comparison(d):
        return None
    heads = d.get("headers") or []
    labels = [title_text(h) if isinstance(h, dict) else str(h) for h in heads]
    th = []
    for i, h in enumerate(heads):
        cls = "axis" if i == 0 else "opt"
        th.append(ctx.leaf(h, "th", cls) if isinstance(h, dict) else f'<th class="{cls}">{esc(h)}</th>')
    rows = []
    for row in d.get("rows", []):
        cells = []
        for ci, cell in enumerate(row):
            body = ctx.blocks(cell)
            if ci == 0:
                cells.append(f'<th scope="row" class="axis">{body}</th>')
            else:
                lab = labels[ci] if ci < len(labels) else ""
                cells.append(f'<td data-label="{esc(lab)}">{body}</td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    cap = ctx.title(d.get("title"), "figcaption")
    thead = f"<thead><tr>{''.join(th)}</tr></thead>" if th else ""
    return (f'<figure class="tbl compare">{cap}<div class="scroll"><table>{thead}<tbody>{"".join(rows)}'
            f'</tbody></table></div>{ctx.blocks(d.get("after"))}</figure>')


@view("caution", "conceptual")
def argument_map(b, ctx):
    d = data(b)
    kind, _ = pair_labels(d)
    if not kind:
        return None
    first, second = _ARG_LABELS[kind]
    items = caution_items(ctx, d, first, second, "arg")
    return (f'<section class="caution argmap role-{kind}">{ctx.title(d.get("title"))}'
            f'{"".join(items)}</section>')
