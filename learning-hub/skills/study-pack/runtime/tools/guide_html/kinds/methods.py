"""Method cards and build-time Python checks inside the guide (R15 G2).

* A **method card** per procedure / formula set / grammar rule: when to use it, the formula
  (MathML from the contract's LaTeX), numbered steps, checks and pitfalls, a worked example and the
  exam-sheet layout.  It sits after the lesson's step table, else before its first formula, else
  before its first paradigm table.  A card that covers several lessons is shown in full once; later
  lessons get a one-line link to it.
* A **Python check** under every worked example that has one: the code and the output recorded at
  build time, plus one line per number the card shows ("4/3 matches").  Nothing runs in the browser.
* The **build gate** (page hook, whole-guide render only): every check is re-run in a subprocess and
  any claim that disagrees with its computed value, or with the shown example, fails the build.

Card text comes from ``LP/input/<course>/method_cards.json`` (label ``authored-R15``); it carries no
``data-atom``, so the coverage gate is unchanged.  ``GUIDE_HTML_VIEWS=none`` turns all of it off.
"""

from __future__ import annotations

import re

from . import page_hook
from .common import data, esc

try:
    from ...method_cards import overlay as _ov, viewside as _vs
    from ...method_cards.render_md import formulas as _formulas
except ImportError:          # guide_html imported outside the tools package: no cards
    _ov = _vs = _formulas = None


def _state(ctx) -> dict:
    st = getattr(ctx, "_mc", None)
    if st is None:
        view = getattr(ctx, "view", None) or {}
        ovl = None
        if _ov is not None:
            try:
                ovl = _ov.overlay_for(view)
            except _ov.MethodCardError:
                raise
            except Exception:  # noqa: BLE001 - a broken overlay file never breaks reading
                ovl = None
        st = {"overlay": ovl, "idx": _vs.index(ovl) if _vs else {"cards": {}, "checks": {}, "labs": {}},
              "lessons": _vs.lessons(view) if (_vs and ovl) else {}, "emitted": {}, "placed": set()}
        ctx._mc = st
    return st


def first_atom(b) -> str:
    if isinstance(b, dict):
        if b.get("atom"):
            return b["atom"]
        for v in (b.get("data") or {}).values():
            a = first_atom(v)
            if a:
                return a
    elif isinstance(b, (list, tuple)):
        for v in b:
            a = first_atom(v)
            if a:
                return a
    return ""


def lesson(b, ctx):
    st = _state(ctx)
    a = first_atom(b)
    best = None
    for ptr, nt in st["lessons"].items():
        if a == ptr or a.startswith(ptr + "/"):
            if best is None or len(ptr) > len(best[0]):
                best = (ptr, nt)
    return best[1] if best else None


def _t(ctx, s) -> str:
    fn = getattr(ctx, "plain_with_math", None)
    out = fn(str(s)) if fn else esc(s)
    # *Ich habe gegangen.*: the linguists' star marks a wrong form; show it struck through
    return re.sub(r"\*([^*<>]+)\*", r'<s class="mc-wrong">\1</s>', out)


def _list(ctx, items, tag="ul", cls="") -> str:
    if isinstance(items, str):
        items = [items]
    lis = "".join(f"<li>{_t(ctx, x)}</li>" for x in items or [])
    c = f' class="{cls}"' if cls else ""
    return f"<{tag}{c}>{lis}</{tag}>" if lis else ""


def _slug(s) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:60] or "x"


def example_id(section_title, example_title) -> str:
    return f"mc-ex-{_slug(section_title)[:30]}-{_slug(example_title)[:30]}"


def card_for(b, ctx, *, anchor: str):
    """The card HTML for the lesson holding block ``b`` (once per lesson), or ''."""
    st = _state(ctx)
    if not st["overlay"]:
        return ""
    les = lesson(b, ctx)
    if not les:
        return ""
    cards = st["idx"]["cards"].get(les[1])
    if not cards:
        return ""
    card_list = cards if isinstance(cards, list) else [cards]
    placed_cards = st.setdefault("placed_cards", set())

    out = []
    for card in card_list:
        cid = card.get("id")
        if (les[1], cid) in placed_cards:
            continue
        covers = card.get("covers") or []
        is_proc = any(k.endswith("#procedure") for k in covers)
        is_rule = any(k.startswith(f"{les[1]}#rule") for k in covers)

        if anchor == "formula" and is_proc:
            continue                                  # the card goes after this lesson's step table
        if anchor == "steps" and not is_proc:
            if any(k.startswith(f"{les[1]}#formula") for k in covers):
                continue
        if anchor == "paradigm" and not is_rule and any(k.startswith(f"{les[1]}#formula") or k.endswith("#procedure") for k in covers):
            continue

        placed_cards.add((les[1], cid))
        st["placed"].add(les[1])
        c_slug = _slug(cid)
        if cid in st["emitted"]:
            where = st["emitted"][cid]
            out.append(f'<p class="mc-seen"><span class="mc-kind">Method card</span> '
                       f'<a href="#mc-{c_slug}">{_t(ctx, card["title"])}</a> · same method as in {esc(where)}</p>')
        else:
            st["emitted"][cid] = les[0] or les[1]
            out.append(card_html(card, ctx, les))
    return "".join(out)


def card_html(card, ctx, les) -> str:
    st = _state(ctx)
    view_formulas = _formulas(card, _contract_like(ctx)) if _formulas else []
    fhtml = "".join(f'<div class="mc-f"><span class="mc-fname">{esc(n)}</span>{ctx.math(tex, True)}</div>'
                    for n, tex in view_formulas)
    if card.get("pattern"):
        fhtml += _list(ctx, card["pattern"], "ul", "mc-pattern")
    formula = f'<section class="mc-formula"><p class="mc-h">{"Formula" if view_formulas else "Pattern"}</p>{fhtml}</section>' \
        if fhtml else ""
    ex = _example(card, ctx, les)
    sheet = _list(ctx, card.get("sheet"), "ol", "mc-paper")
    return (f'<details class="mc-card" id="mc-{_slug(card["id"])}" open><summary class="mc-head">'
            f'<span class="mc-kind">Method card</span> <span class="mc-title">{_t(ctx, card["title"])}</span>'
            f'<span class="mc-tag" title="Written for this guide in R15 from the course contract; '
            f'not part of the contract">authored</span></summary><div class="mc-body">'
            f'<section class="mc-when"><p class="mc-h">When to use it</p>{_list(ctx, card.get("when"))}</section>'
            f'{formula}'
            f'<section class="mc-steps"><p class="mc-h">Steps</p>{_list(ctx, card.get("steps"), "ol")}</section>'
            f'<section class="mc-checks"><p class="mc-h">Checks before you box the answer</p>'
            f'{_list(ctx, card.get("checks"))}<p class="mc-h mc-h2">Pitfalls</p>'
            f'{_list(ctx, card.get("pitfalls"), "ul", "mc-pit")}</section>'
            f'{ex}<section class="mc-sheet"><p class="mc-h">On the exam sheet</p>{sheet}</section>'
            f'</div></details>')


def _contract_like(ctx) -> dict:
    """discover.items() reads units/sections/formulas; rebuild that much from the view's atoms."""
    st = _state(ctx)
    if "contract" in st:
        return st["contract"]
    from ..learner_view import iter_blocks
    secs = {}
    for b in iter_blocks(ctx.view):
        a = b.get("atom") or ""
        m = re.match(r"(/units/\d+/sections/\d+)/formulas/(\d+)/(name|expression)$", a)
        if m and isinstance(b.get("text"), str):
            secs.setdefault(m.group(1), {}).setdefault(int(m.group(2)), {})[m.group(3)] = b["text"]
    units = []
    for ptr, (num, title) in st["lessons"].items():
        fs = secs.get(ptr, {})
        units.append({"sections": [{"number": num, "title": title,
                                    "formulas": [fs[i] for i in sorted(fs) if fs[i].get("expression")]}]})
    st["contract"] = {"units": units, "meta": {}}
    return st["contract"]


def _example(card, ctx, les) -> str:
    ex = card.get("example") or {}
    st = _state(ctx)
    sec = ex.get("section") or les[1]
    chk = st["idx"]["checks"].get((sec, ex.get("title"))) if ex.get("title") else None
    if ex.get("title"):
        link = f'<a class="mc-jump" href="#{example_id(sec, ex["title"])}">Full worked solution ↓</a>'
        claims = _claims(chk, ctx) if chk else ""
        body = f'<p class="mc-ex-t">{esc(ex["title"])}</p>{_t(ctx, ex.get("note", "")) if ex.get("note") else ""}' \
               f'{claims}{link}'
    else:
        body = (f'<p class="mc-ex-t">{_t(ctx, ex.get("task", ""))}</p>{_list(ctx, ex.get("lines"), "ol", "mc-lines")}'
                + (f'<p class="mc-ans"><b>Answer</b> {_t(ctx, ex["answer"])}</p>' if ex.get("answer") else ""))
    return f'<section class="mc-example"><p class="mc-h">Worked example</p>{body}</section>'


def _claims(chk, ctx) -> str:
    if not _vs or not _vs.stored_ok(chk):
        return '<p class="mc-stale">Python check not recorded for this version.</p>'
    lis = []
    for r in chk.get("result") or []:
        text = r["text"].strip("$")
        shown = _t(ctx, "$" + text + "$") if ("\\" in text or "^" in text) else esc(text)
        lis.append(f'<li class="ok"><span aria-hidden="true">✓</span> <code>{esc(r["var"])}</code> = {shown} '
                   f'<span class="mc-dim">matches the computed value</span></li>')
    return f'<ul class="mc-claims">{"".join(lis)}</ul>'


def check_html(b, ctx) -> str:
    """The Python check block for one worked example (empty when the example has none)."""
    st = _state(ctx)
    if not st["overlay"]:
        return ""
    les = lesson(b, ctx)
    title = data(b).get("title")
    et = (title.get("text") if isinstance(title, dict) else title) or ""
    chk = st["idx"]["checks"].get((les[1], et.strip())) if les else None
    if chk is None:
        return ""
    code = ctx.code(chk["code"].rstrip("\n"), "python")
    if _vs.stored_ok(chk):
        outp = esc((chk.get("output") or "").rstrip("\n")) or "(no printed output)"
        res = f'<p class="mc-out-h">Output</p><pre class="mc-out"><code>{outp}</code></pre>{_claims(chk, ctx)}'
    else:
        res = '<p class="mc-stale">Output not recorded for this version of the code.</p>'
    return (f'<details class="mc-py"><summary><span class="mc-kind">Python check</span> computed when the guide '
            f'was built</summary>{code}{res}</details>')


def lab_status(b, ctx) -> str:
    """'Run at build: matched' for an execution lab whose recorded run matched its expected output."""
    st = _state(ctx)
    if not st["overlay"] or not st["idx"]["labs"]:
        return ""
    les = lesson(b, ctx)
    m = re.search(r"/execution_labs/(\d+)/", first_atom(data(b).get("title")) + "/")
    if not les or not m:
        return ""
    lab = next((x for x in st["idx"]["labs"].values()
                if x["key"].split("#lab:", 1)[0] == les[1] and x.get("n") == int(m.group(1))), None)
    if lab is None:
        return ""
    if lab["status"] == "ok":
        return '<p class="mc-lab ok"><span aria-hidden="true">✓</span> Run when the guide was built: the output matched.</p>'
    return f'<p class="mc-lab skip">Not run when the guide was built ({esc(lab["status"])}).</p>'



def worked_id(b, ctx) -> str:
    """' id=...' for a worked example that has a Python check (the card links to it)."""
    les = lesson(b, ctx)
    title = data(b).get("title")
    et = (title.get("text") if isinstance(title, dict) else title) or ""
    return f' id="{example_id(les[1], et.strip())}"' if les and et else ""


@page_hook("procedural", "programming", "language")
def method_cards_gate(view, fills):
    """Whole-guide build only: re-run every check now; a disagreeing number fails the build."""
    if _ov is None:
        return
    data_ = _ov.overlay_for(view)
    if not data_:
        return
    probs = _vs.fresh_problems(data_, view)
    if probs:
        raise _ov.MethodCardError(f"{len(probs)} method-card check(s) failed: " + "; ".join(probs[:6]))
