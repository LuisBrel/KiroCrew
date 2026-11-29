"""Views for language study guides.

* Vocabulary and lexicon entries become word cards: the article coloured by gender (der / die / das),
  the plural, the word class, the meaning and one example on the card, and the full grammar entry
  folded under "Full entry".  Provenance and dictionary evidence never reach the card (they are in
  the appendix); notes that repeat across many words are folded once under the list.
* Reader chrome: guide labels are English by default and switch to German from a reader setting
  (the Labels button), never from ``meta.language``; German text carries ``lang="de"``.
* Grammar companion (the old P5 DOCX, folded in as a view of the same file): the View switch shows
  only the grammar reference parts and each lesson's paradigm tables.
* A multi-level programme renders one file per CEFR level plus an index (``levels.render_program``).
"""

from __future__ import annotations

import json
import re

from . import guide_view, methods, node, page_hook, view
from .chrome_de import CHROME_DE
from .common import add_attr, add_class, col, data, esc

_ARTICLES = {"der": "m", "die": "f", "das": "n"}
_GRAMMAR = re.compile(r"\bgrammar\b|contrast clinic|\bgrammatik\b", re.I)
_VOCAB_COLS = {"/meaning", "/gender", "/pos", "/plural"}


def gender_class(text: str) -> str:
    t = str(text or "").strip().lower()
    if not t:
        return "x"
    if "plural" in t:
        return "pl"
    arts = set(re.findall(r"\b(der|die|das)\b", t))
    if len(arts) > 1:
        return "mx"
    if arts:
        return _ARTICLES[arts.pop()]
    for word, g in (("masc", "m"), ("fem", "f"), ("neut", "n")):
        if t.startswith(word):
            return g
    return "x"


def _is_vocab(rows) -> bool:
    hits = 0
    for r in rows:
        cols = {col(f) for f in data(r).get("facts", [])}
        hits += "/term" in cols and bool(cols & _VOCAB_COLS)
    return bool(rows) and hits >= 0.6 * len(rows)


def _target_language(view) -> str:
    language = str((view.get("meta") or {}).get("language") or "").lower()
    return "es" if language.replace("_", "-").split("-", 1)[0] == "es" else "de"


def _localized(fragment: str, language: str) -> str:
    return add_attr(fragment, f'lang="{language}"') if fragment else ""


def _card(r, ctx) -> tuple[str, str]:
    facts = data(r).get("facts", [])
    by = {}
    for f in facts:
        by.setdefault(col(f), f)
    term, gender, plural = by.get("/term"), by.get("/gender"), by.get("/plural")
    meaning, example, pos = by.get("/meaning"), by.get("/example"), by.get("/pos")
    gtext = (gender or by.get("/dictionary_forms/article") or {}).get("text", "")
    g = gender_class(gtext)
    shown = {id(x) for x in (term, plural, meaning, example, pos) if x}
    language = _target_language(ctx.view)
    head = ""
    ttext = (term or {}).get("text", "")
    first = ttext.split(" ", 1)
    if term and term.get("kind") == "head" and gender and len(first) == 2 and first[0].lower() == gtext.strip().lower():
        head = (f'<h5 class="term" lang="{language}"{ctx.atom_attr(term)}><span class="art art-{g}">{esc(first[0])}</span> '
                f'{esc(first[1])}</h5>')
    else:
        if gender and gender.get("kind") != "ref":
            head = _localized(ctx.leaf(gender, "span", f"art art-{g}", label=""), language)
            shown.add(id(gender))
        head += _localized(ctx.leaf(term, "h5", "term", label=""), language) if term else ""
    head += _localized(ctx.leaf(plural, "span", "vpl", label=""), language) if plural else ""
    head += ctx.leaf(pos, "span", "tag vpos", label="") if pos else ""
    body = f'<div class="vhead">{head}</div>'
    body += ctx.leaf(meaning, "p", "vmean", label="") if meaning else ""
    body += _localized(ctx.leaf(example, "p", "vex", label=""), language) if example else ""
    rest = [f for f in facts if id(f) not in shown]
    if rest:
        dl = "".join(f'<div><dt>{esc(data(f).get("label") or "")}</dt>{ctx.leaf(f, "dd", label="")}</div>'
                     for f in rest)
        body += f'<details class="ventry"><summary>Full entry</summary><dl class="facts">{dl}</dl></details>'
    return g, body


@view("records", "language")
def vocabulary(b, ctx):
    d = data(b)
    rows = d.get("rows", [])
    if getattr(ctx, "zone", "flow") != "flow" or not _is_vocab(rows):
        return None
    base = d.get("base") or ""

    def body():
        cards = []
        for r in rows:
            anchor = data(r).get("anchor", "")
            holder = {}

            def one(r=r, holder=holder):
                holder["g"], html = _card(r, ctx)
                return html
            inner = ctx.with_ap(anchor, one)
            cards.append(f'<div class="vcard g-{holder.get("g", "x")}"{ctx.ap_attr(anchor)}>{inner}</div>')
        hoisted = "".join(ctx.k_hoisted(h, data(h)) for h in d.get("hoisted", []))
        notes = (f'<details class="vnotes"><summary>Notes that apply to many words</summary>{hoisted}</details>'
                 if hoisted else "")
        filt = ('<input type="search" class="vfilter" placeholder="Find a word" aria-label="Find a word">'
                if len(rows) >= 24 else "")
        return f'{filt}<div class="cards vcards">{"".join(cards)}</div>{notes}'
    attr = ctx.ap_attr(base) if base else ""
    return f'<section class="records vocab"{attr}>{ctx.title(d.get("title"))}{ctx.with_ap(base, body)}</section>'


@view("dialogue", "language")
def dialogue(b, ctx):
    language = _target_language(ctx.view)
    return re.sub(r'<(p|div) class="line\b', rf'<\1 lang="{language}" class="line', ctx.builtin(b))


def _is_paradigm(d) -> bool:
    t = d.get("title")
    ptrs = [t.get("atom") or "" if isinstance(t, dict) else ""]
    ptrs += [h.get("atom") or "" for h in d.get("headers") or [] if isinstance(h, dict)]
    return any("/paradigms/" in p for p in ptrs)


@view("table", "language")
def paradigm(b, ctx):
    if not _is_paradigm(data(b)):
        return None
    out = ctx.builtin(b)
    out = add_class(out, "v-gr paradigm") if out else out
    return methods.card_for(b, ctx, anchor="paradigm") + out if out else out


def _paradigms(blocks) -> bool:
    from ..learner_view import _walk_blocks
    return any(b["kind"] == "table" and _is_paradigm(data(b)) for b in _walk_blocks(blocks))


@node("language")
def grammar_nodes(v, n, where):
    if where == "part" and _GRAMMAR.search(n.get("title") or ""):
        return ["v-gr"]
    if where == "lesson" and _paradigms(n.get("blocks") or []):
        return ["v-gr-has"]
    if where == "unit" and any(_paradigms(s.get("blocks") or []) for s in n.get("sections") or []):
        return ["v-gr-has"]
    return []


def _has_grammar(v) -> bool:
    if any(_GRAMMAR.search(p.get("title") or "") for p in v.get("back", [])):
        return True
    return any(_paradigms(s.get("blocks") or []) for u in v.get("units", []) for s in u.get("sections", []))


guide_view("grammar", "Grammar companion", "language", test=_has_grammar)


@page_hook("language")
def language_page(v, fills):
    fills["{{LANG}}"] = "en"          # chrome and teaching text are English
    main = fills.get("{{MAIN}}", "")
    prog = (v.get("meta") or {}).get("program")
    if prog:
        from .levels import program_nav, program_tail
        main = program_nav(prog) + main + program_tail(prog)
    if _target_language(v) == "de":
        payload = json.dumps(CHROME_DE, ensure_ascii=False).replace("</", "<\\/")
        main += f'<script type="application/json" id="lh-chrome" data-lang="de">{payload}</script>'
    fills["{{MAIN}}"] = main


__all__ = ["gender_class", "render_program"]


def render_program(contract, out_dir, *, course_type=None, engines=None):
    """Write index.html + one file per CEFR level (see ``levels.render_program``)."""
    from .levels import render_program as _rp
    return _rp(contract, out_dir, course_type=course_type, engines=engines)
