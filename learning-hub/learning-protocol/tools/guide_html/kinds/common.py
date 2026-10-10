"""Shared helpers for the course-type views (no registrations here).

Every helper renders atoms only through the renderer (``ctx.leaf``, ``ctx.block``, ``ctx.blocks``),
so the ``data-atom`` / ``data-ref`` attributes the coverage gate reads are always written.
"""

from __future__ import annotations

import html
import re

from ..learner_view import iter_blocks


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def atom(b) -> str:
    return (b or {}).get("atom") or ""


def ends(b, *suffixes) -> bool:
    a = atom(b)
    return bool(a) and any(a.endswith(s) for s in suffixes)


def data(b) -> dict:
    return (b or {}).get("data") or {}


def col(fact) -> str:
    """Column pointer of a record fact, e.g. ``/term`` or ``/dictionary_forms/plural``."""
    return data(fact).get("col") or ""


def title_text(t) -> str:
    if isinstance(t, dict):
        return t.get("text") or ""
    return t or ""


def title_atom(t) -> str:
    return atom(t) if isinstance(t, dict) else ""


def add_class(fragment: str, cls: str) -> str:
    """Add ``cls`` to the class attribute of the first element of ``fragment``."""
    m = re.match(r'\s*<([a-zA-Z0-9]+)\b([^>]*)>', fragment)
    if not m:
        return fragment
    attrs = m.group(2)
    cm = re.search(r'\sclass="([^"]*)"', attrs)
    if cm:
        new_attrs = attrs[:cm.start()] + f' class="{cm.group(1)} {cls}"' + attrs[cm.end():]
    else:
        new_attrs = f' class="{cls}"' + attrs
    return fragment[:m.start(2)] + new_attrs + fragment[m.end(2):]


def add_attr(fragment: str, attr: str) -> str:
    """Insert ``attr`` (e.g. ``lang="de"``) into the first element of ``fragment``."""
    m = re.match(r'\s*<([a-zA-Z0-9]+)\b', fragment)
    if not m:
        return fragment
    return fragment[:m.end()] + " " + attr + fragment[m.end():]


def humanize(kind: str) -> str:
    return str(kind or "").replace("_", " ").replace("-", " ").strip().capitalize()


def figure_numbers(ctx) -> dict:
    """{id(visual block): 'Figure 1.2-1'} for the whole view, computed once per renderer."""
    cache = getattr(ctx, "_b3_figures", None)
    if cache is not None:
        return cache
    cache, view = {}, ctx.view
    loose = 0                                   # lessons without a number: one running count
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        for sec in part.get("sections", []):
            n = 0
            for b in _walk(sec.get("blocks", [])):
                if b["kind"] == "visual":
                    n += 1
                    if sec.get("number"):
                        cache[id(b)] = f"Figure {sec['number']}-{n}"
                    else:
                        loose += 1
                        cache[id(b)] = f"Figure R{loose}"
    ctx._b3_figures = cache
    return cache


def _walk(blocks):
    from ..learner_view import _walk_blocks
    return _walk_blocks(blocks)


def has_kind(blocks, kind: str) -> bool:
    return any(b["kind"] == kind for b in _walk(blocks))


def view_has(view: dict, pred) -> bool:
    return any(pred(b) for b in iter_blocks(view))


def caution_items(ctx, d, first_label: str, second_label: str, cls: str = "trap") -> list[str]:
    """One card per pair: a labelled tempting step and its correction.

    A pair whose two halves both repeat an earlier pair (refs) becomes one short "seen above" line,
    still carrying both atoms through their ``data-ref`` links."""
    out = []
    for it in d.get("items", []):
        if it.get("kind") != "pair":
            out.append(f'<div class="{cls} other">{ctx.block(it)}</div>')
            continue
        p = data(it)
        first, second = p.get("first"), p.get("second")
        if first and second and first.get("kind") == "ref" and second.get("kind") == "ref" and not p.get("rest"):
            out.append(f'<div class="{cls}-seen">{ctx.leaf(first, "p", "seen-a", label="")}'
                       f'{ctx.leaf(second, "p", "seen-b", label="")}</div>')
            continue
        a = _labelled(ctx, first, "mistake", first_label) if first else ""
        b = _labelled(ctx, second, "fix", second_label) if second else ""
        arrow = '<div class="arrow" aria-hidden="true">→</div>' if (a and b and cls == "arg") else ""
        out.append(f'<div class="{cls}">{a}{arrow}{b}{ctx.blocks(p.get("rest"))}</div>')
    return out


def _labelled(ctx, b, cls: str, label: str) -> str:
    """A cell with its label on its own line (a heading for the cell, not part of its text)."""
    return f'<div class="{cls}"><p class="k">{esc(label)}</p>{ctx.leaf(b, "div", "v", label="")}</div>'


def pair_labels(d) -> tuple[str, str]:
    """('mistake', 'avoid') or ('misconception', 'correction') pairs, from the atoms' field names."""
    for it in d.get("items", []):
        first = data(it).get("first") if it.get("kind") == "pair" else None
        if first and atom(first).endswith("/misconception"):
            return "misconception", "correction"
        if first and atom(first).endswith("/mistake"):
            return "mistake", "avoid"
    return "", ""
