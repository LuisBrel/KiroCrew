"""Procedural views (math, statistics; also used by hybrid and conceptual guides).

* Step tables (``procedure``): numbered step badges and per-cell labels, so on a phone each row
  stacks into a readable card ("What you do" / "What you write").
* Formula cards: name, the expression in a display box, its meaning, a symbol legend whose
  symbols render as MathML, and the "Check yourself" fold.
* Worked examples: try the question first, then open the solution and reveal it one step at a
  time (the page script adds Next step / Show all; print shows every step).
* "Watch out" traps and misconceptions: labelled cards, "Watch out" -> "How to avoid it".
"""

from __future__ import annotations

from . import view
from . import methods
from .common import caution_items, col, data, esc, pair_labels, title_text

_PAIR_LABELS = {"mistake": ("Watch out", "How to avoid it"),
                "misconception": ("Misconception", "Correction")}


@view("table", "procedural")
def steps_table(b, ctx):
    d = data(b)
    if d.get("role") != "steps":
        return None
    heads = d.get("headers") or []
    labels = [title_text(h) if isinstance(h, dict) else str(h) for h in heads]
    th = "".join(ctx.leaf(h, "th") if isinstance(h, dict) else f"<th>{esc(h)}</th>" for h in heads)
    rows = []
    for row in d.get("rows", []):
        cells = []
        for ci, cell in enumerate(row):
            lab = labels[ci] if ci < len(labels) else ""
            sn = ' class="sn"' if ci == 0 else ""
            cells.append(f'<td{sn} data-label="{esc(lab)}">{ctx.blocks(cell)}</td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    cap = ctx.title(d.get("title"), "figcaption")
    thead = f"<thead><tr>{th}</tr></thead>" if th else ""
    return (f'<figure class="tbl role-steps steps-table">{cap}<div class="scroll"><table>{thead}<tbody>'
            f'{"".join(rows)}</tbody></table></div>{ctx.blocks(d.get("after"))}</figure>'
            + methods.card_for(b, ctx, anchor="steps"))


def _inline_math(f, ctx) -> str:
    text = f.get("text", "")
    return ctx.prose(text) if "$" in text else ctx.math(text, False)


def _fact(f, ctx) -> str:
    if col(f) == "/meaning":
        return ctx.leaf(f, "span", "sm", label="")
    lab = data(f).get("label") or ""
    if f.get("kind") == "math":
        return f'<span class="sf"><b class="k">{esc(lab)}</b> <span class="v"{ctx.atom_attr(f)}>{_inline_math(f, ctx)}</span></span>'
    return ctx.leaf(f, "span", "sf", label=lab)


def _symbol(f, ctx) -> str:
    if f.get("kind") == "math":
        return f'<span class="sym"{ctx.atom_attr(f)}>{_inline_math(f, ctx)}</span>'
    return ctx.leaf(f, "span", "sym", label="")


def symbol_legend(rec, ctx) -> str:
    """A formula's symbol records as a two-column legend (symbol -> meaning, domain, unit)."""
    if rec.get("kind") != "records":
        return ctx.block(rec)
    d = data(rec)
    base = d.get("base") or ""

    def body():
        hoisted = "".join(ctx.k_hoisted(h, data(h)) for h in d.get("hoisted", []))
        rows = []
        for r in d.get("rows", []):
            anchor = data(r).get("anchor", "")

            def one(r=r):
                facts = data(r).get("facts", [])
                sym = next((f for f in facts if col(f) == "/symbol"), None)
                rest = " ".join(_fact(f, ctx) for f in facts if f is not sym)
                return f'<dt>{_symbol(sym, ctx) if sym else ""}</dt><dd>{rest}</dd>'
            rows.append(f'<div class="symrow"{ctx.ap_attr(anchor)}>{ctx.with_ap(anchor, one)}</div>')
        return hoisted + f'<dl class="symbols">{"".join(rows)}</dl>'
    attr = ctx.ap_attr(base) if base else ""
    return f'<div class="symlegend"{attr}><p class="symhead">Symbols</p>{ctx.with_ap(base, body)}</div>'


@view("formula", "procedural")
def formula(b, ctx):
    d = data(b)
    name = ctx.leaf(d.get("name"), "h5", "fname")
    expr = ctx.leaf(d.get("expression"), "div", "expr")
    meaning = ctx.leaf(d.get("meaning"), "p", "fmeaning", label="Meaning") if d.get("meaning") else ""
    syms = "".join(symbol_legend(s, ctx) for s in d.get("symbols", []))
    extras = ctx.blocks(d.get("extras"))
    extras = f'<div class="fextras">{extras}</div>' if extras else ""
    check = ctx.blocks(d.get("check"))
    check = f'<details class="check"><summary>Check yourself</summary>{check}</details>' if check else ""
    card = methods.card_for(b, ctx, anchor="formula")       # lessons without a step table
    return card + f'<div class="formula fcard">{name}{expr}{meaning}{syms}{extras}{check}{ctx.blocks(d.get("more"))}</div>'


@view("worked", "procedural")
def worked(b, ctx):
    d = data(b)
    steps = d.get("steps") or []
    if not steps:
        return None
    items = []
    for work, reason, extra in steps:
        why = ctx.blocks(reason)
        why = f'<div class="rwhy"><b class="k">Why</b> {why}</div>' if why else ""
        items.append(f'<li class="rstep"><div class="rwork">{ctx.blocks(work)}</div>{why}{ctx.blocks(extra)}</li>')
    n = len(steps)
    sol = (f'<details class="solution stepwise"><summary>Worked solution · {n} step{"s" if n != 1 else ""}</summary>'
           f'<ol class="reveal-steps">{"".join(items)}</ol>{ctx.blocks(d.get("reveal"))}</details>')
    tags = "".join(ctx.leaf(t, "span", "tag") for t in d.get("tags", []))
    tags = f"<p class=tags>{tags}</p>" if tags else ""
    phrasing = ctx.blocks(d.get("phrasing"))
    phrasing = f'<div class="exam-phrasing">{phrasing}</div>' if phrasing else ""
    py = methods.check_html(b, ctx)
    wid = methods.worked_id(b, ctx) if py else ""
    cls = "worked is-tricky" if d.get("tricky") else "worked"
    return (f'<div class="{cls}"{wid}>{ctx.leaf(d.get("title"), "h5")}{tags}{phrasing}{ctx.leaf(d.get("question"), "p", "q")}'
            f'{ctx.blocks(d.get("setup"))}{sol}{py}{ctx.blocks(d.get("after"))}{ctx.blocks(d.get("more"))}</div>')


@view("caution", "procedural")
def caution(b, ctx):
    d = data(b)
    kind, _ = pair_labels(d)
    if not kind:
        return None
    first, second = _PAIR_LABELS[kind]
    items = caution_items(ctx, d, first, second, "trap")
    return (f'<section class="caution trap-cards role-{kind}">{ctx.title(d.get("title"))}'
            f'{"".join(items)}</section>')
