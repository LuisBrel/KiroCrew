"""F3 renderer: learner view -> one self-contained, offline HTML study guide.

``render_guide(view) -> str``      the whole guide (inline CSS/JS, no network, CSP pinned)
``render_section(view, sid) -> str``  one lesson as an HTML fragment for the app's study mode

Every atom of the view is written with ``data-atom`` (or ``data-ref`` / ``data-pattern`` for
de-duplicated text), so ``tools/guide_coverage.py`` can prove nothing was lost.  Ids are written
relative to the nearest ancestor ``data-ap`` prefix to keep big guides small.  The optional text
engines (markdown, mathml, codefmt, svg) are used when importable; any failure falls back to
escaped text.  Course-type views (``kinds``) override single block kinds and fall back to
``Renderer.builtin``.  CLI::

    python -B tools/guide_html/render.py input/<slug>/study_package.json --out <file>.html
    python -B tools/guide_html/render.py input/<slug>/study_package.json --split-levels --out <folder>
"""

from __future__ import annotations

import html
import importlib
import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

if __name__ == "__main__" and not __package__:          # run as a script: import as tools.guide_html
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.guide_html"
    import tools.guide_html  # noqa: F401

from . import kinds
from .learner_view import (MARKDOWN_HINT, MATH_SPAN, attr_id, child_blocks, iter_blocks, learner_view,
                           split_pointer)
from .mathdetect import auto_math_segments, merge_math_segments, plain_tex

__all__ = ["render_guide", "render_section", "load_engines", "extra_css", "CSP"]

HERE = Path(__file__).resolve().parent
CSP = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'"
_ENGINE_NAMES = ("markdown", "mathml", "codefmt", "svg")
_BLOCK_TAG = re.compile(r"<(?:p|div|ul|ol|li|table|pre|h[1-6]|blockquote|dl|figure|section|hr)\b", re.I)
_UNSAFE_TAG = re.compile(r"<\s*(?:script|style|link|iframe|object|embed|img|base|meta|form|input|foreignObject)\b", re.I)
_UNSAFE_VALUE = re.compile(r"javascript:|@import|url\(", re.I)
_EXT_LINK = re.compile(r"<a\b[^>]*\bhref\s*=\s*(['\"])(.*?)\1[^>]*>(.*?)</a>", re.I | re.S)
_SKIP_TAGS = {"code", "pre", "math", "a", "mark", "svg", "script", "style", "summary", "h1", "h2",
              "h3", "h4", "h5", "dt"}


def load_engines() -> dict:
    """Import the F2 text engines that exist; a missing or broken one is simply absent.

    ``GUIDE_HTML_ENGINES=none`` disables all of them (escaped text everywhere)."""
    out = {}
    if os.environ.get("GUIDE_HTML_ENGINES", "").strip().lower() == "none":
        return out
    for name in _ENGINE_NAMES:
        try:
            out[name] = importlib.import_module(f"{__package__}.{name}")
        except Exception:  # noqa: BLE001 - any import failure means "engine not available"
            continue
    return out


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def _plain(text: str) -> str:
    return esc(text).replace("\n", "<br>")


def _neutralize_links(fragment: str) -> str:
    """Offline guide: external links become visible text plus their address, never an href."""
    def repl(m):
        url, inner = m.group(2), m.group(3)
        if url.startswith("#"):
            return m.group(0)
        return f'<span class="ext">{inner} <code class="url">{esc(html.unescape(url))}</code></span>'
    return _EXT_LINK.sub(repl, fragment)


class _EngineAttributes(HTMLParser):
    """Inspect parsed attributes so source code text stays distinct from markup."""

    unsafe = False

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if (name.startswith("on") or name in {"src", "srcset", "xlink:href", "action", "poster"}
                    or (name == "href" and not (value or "").startswith("#"))
                    or (value and _UNSAFE_VALUE.search(value))):
                self.unsafe = True
                return


def _safe(fragment, allow_links: bool = False) -> str | None:
    """Engine output, or None when it could load anything. Markdown links become visible text."""
    if not isinstance(fragment, str):
        return None
    if allow_links:
        fragment = _neutralize_links(fragment)
    if _UNSAFE_TAG.search(fragment):
        return None
    inspector = _EngineAttributes()
    inspector.feed(fragment)
    inspector.close()
    return None if inspector.unsafe else fragment


def _slug(text: str) -> str:
    s = re.sub(r"[^0-9a-z]+", "-", str(text).casefold()).strip("-")
    return s[:48] or "x"


_PRIORITY = ((re.compile(r"^\s*(?:high|critical|foundational|core|essential)", re.I), "high", "High"),
             (re.compile(r"^\s*med", re.I), "medium", "Medium"),
             (re.compile(r"^\s*low", re.I), "low", "Low"))


def _priority(value) -> tuple[str, str] | None:
    """('high', 'High') for a contract priority such as 'HIGH'; None when absent or unknown."""
    text = value.get("text") if isinstance(value, dict) else value
    for rx, key, label in _PRIORITY:
        if isinstance(text, str) and rx.match(text):
            return key, label
    return None


# ---- plain-text math (R16 H5b)
# The fields where the DOCX builder runs its plain-text math detector (gen_utils.add_rich_text with
# auto_math=True): build_docs._render_section, _render_worked_example and _render_formula,
# unified_study_guide's prose(), task() and answer key, and table cells. Everything the DOCX keeps
# as written stays as written here too: worked-step reasons and working cells, verification,
# labs and studios, reference lessons, titles, captions, diagram labels and the appendix.
_PM_KEYS = frozenset({
    "summary", "explanation", "deep_dive", "intuition", "why_it_matters", "connections", "recognition",
    "method_selection", "considerations", "definitions", "term", "definition", "key_points", "exam_notes",
    "priority", "priority_rationale", "exam_priority", "objectives", "prerequisites", "headers", "rows",
    "step", "action", "write", "steps", "method", "formula", "when_to_use", "vs_other", "notes",
    "sample_phrasing", "what_they_ask", "expected_steps", "misconceptions", "misconception", "correction", "reality", "traps",
    "mistake", "avoid", "question", "problem", "answer", "model_answer", "solution", "hint",
    "answer_explanation", "answer_example", "common_mistake", "how_to_use", "overview", "signals",
    "task_types", "where_marks_are", "question_styles", "checklist", "rapid_recall", "text", "a", "b",
    "difference"})
_PM_PARENT = {"text": "reading_views", "a": "confused_pairs", "b": "confused_pairs", "difference": "confused_pairs"}
_PM_VISUAL = frozenset({"alt_text", "question", "answer", "answer_example", "answer_explanation", "common_mistake"})
_PM_WITHIN = {   # inside the innermost of these, only these fields
    "worked_examples": frozenset({"title", "question", "answer", "exam_plan", "exam_tip", "hidden_cues", "knowns",
                                  "revealing_phrases", "calculator"}),
    "formulas": frozenset({"meaning", "answer_example", "answer_explanation", "common_mistake"}),
    "visuals": _PM_VISUAL, "orientation_visual": _PM_VISUAL}
_PM_OFF = frozenset({"execution_labs", "learning_studios", "implementation_labs", "reference_sections", "projects",
                     "knowledge_gate", "program_roadmap", "study_system", "meta", "dialogues", "listening_studios",
                     "coverage_requirements", "grounding", "source_refs", "transcript", "verification",
                     "verified_with", "tutor_prompt", "voice_activity"})
_PM_ZONES = ("flow", "focus", "glossary")


def plain_math_field(atom) -> bool:
    """True when the DOCX builder would read this atom's plain text for math (see _PM_KEYS)."""
    if not isinstance(atom, str) or not atom.startswith("/"):
        return False
    strs = [p for p in split_pointer(atom) if isinstance(p, str)]
    if not strs or any(s in _PM_OFF for s in strs):
        return False
    key = strs[-1]
    if "rubric" in strs:
        return True
    within = next((s for s in reversed(strs[:-1]) if s in _PM_WITHIN), None)
    if within is not None:
        return key in _PM_WITHIN[within]
    if key not in _PM_KEYS:
        return False
    parent = _PM_PARENT.get(key)
    return parent is None or parent in strs


def plain_math_course(view: dict) -> bool:
    """The DOCX reads plain-text math in every course but a language one (build_docs.BuildContext) and,
    for programming courses, keeps prose and questions as written; a guide with execution or
    implementation labs is such a course, so it keeps all of its plain text as written."""
    if str((view.get("meta") or {}).get("course_type") or "").strip().lower() == "language":
        return False
    return not any(b.get("kind") == "lab" and (b.get("data") or {}).get("lab_kind") in
                   ("execution_labs", "implementation_labs") for b in iter_blocks(view))


def _explicit_spans(text: str) -> list:
    """(is_math, value) around the $..$ spans the guide renders as math (MATH_SPAN, delimiters kept)."""
    out, pos = [], 0
    for m in MATH_SPAN.finditer(text):
        if m.start() > pos:
            out.append((False, text[pos:m.start()]))
        out.append((True, m.group(0)))
        pos = m.end()
    if pos < len(text):
        out.append((False, text[pos:]))
    return out or [(False, text)]


class _TermMarker:
    """Highlights the first use of each glossary term with a link to its entry."""

    def __init__(self, terms: dict):
        self.ids = {}
        for term, gid in terms.items():
            key = term.casefold()
            if len(key) >= 3 and not key.isdigit() and key not in self.ids:
                self.ids[key] = gid
        alts = sorted(self.ids, key=len, reverse=True)
        self.rx = re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in alts) + r")(?![\w-])",
                             re.I) if alts else None
        self.used = set()

    def __call__(self, fragment: str) -> str:
        if not self.rx or len(self.used) >= len(self.ids):
            return fragment
        out, depth = [], 0
        for piece in re.split(r"(<[^>]*>)", fragment):
            if piece.startswith("<"):
                m = re.match(r"<\s*(/)?\s*([a-zA-Z0-9]+)", piece)
                if m and m.group(2).lower() in _SKIP_TAGS and not piece.endswith("/>"):
                    depth += -1 if m.group(1) else 1
                    depth = max(depth, 0)
                out.append(piece)
                continue
            if depth or not piece.strip():
                out.append(piece)
                continue
            out.append(self.rx.sub(self._mark, piece))
        return "".join(out)

    def _mark(self, m):
        key = m.group(1).casefold()
        if key in self.used or key not in self.ids:
            return m.group(0)
        self.used.add(key)
        return f'<a class="gl" href="#{self.ids[key]}"><mark>{m.group(0)}</mark></a>'



class Renderer:
    """Stateful renderer for one view. Course-type views reach it as ``ctx`` (see ``kinds``)."""

    def __init__(self, view: dict, engines: dict | None = None, mark_terms: bool = True):
        self.view = view
        self.eng = load_engines() if engines is None else dict(engines)
        self.ap = ""                         # current data-ap prefix
        self.zone = "flow"
        self.targets = {}                    # atom id -> html id, for refs and glossary
        n = 0
        for b in iter_blocks(view):
            for r in (b.get("data") or {}).get("refs", ()) if b["kind"] == "ref" else ():
                if r not in self.targets:
                    n += 1
                    self.targets[r] = f"t{n:x}"
        terms = {}
        for i, b in enumerate(view.get("glossary", [])):
            term = (b.get("data") or {}).get("term") if b["kind"] == "gloss" else None
            if term and term.get("text"):
                gid = f"g-{_slug(term['text'])}-{i}"
                b.setdefault("data", {})["gid"] = gid
                terms.setdefault(term["text"], gid)
        self.marker = _TermMarker(terms) if mark_terms else _TermMarker({})
        self.plain_math = plain_math_course(view)      # R16 H5b

    # ---- ids
    def rel(self, atom: str) -> str:
        if self.ap and atom.startswith(self.ap + "/"):
            return attr_id(atom[len(self.ap) + 1:])
        return attr_id(atom)

    def atom_attr(self, b) -> str:
        """``data-atom`` (+ ``data-ref``, ``id``) attributes for a block's atoms."""
        if not b or not b.get("atom"):
            return ""
        data = b.get("data") or {}
        ids = [b["atom"]] + list(data.get("also", ()))
        out = f' data-atom="{" ".join(self.rel(a) for a in ids)}"'
        if b["kind"] == "ref":
            out += f' data-ref="{" ".join(self.rel(r) for r in data.get("refs", ()))}"'
        hid = self.targets.get(b["atom"])
        if hid:
            out += f' id="{hid}"'
        return out

    def with_ap(self, ptr: str, fn):
        old, self.ap = self.ap, ptr or self.ap
        try:
            return fn()
        finally:
            self.ap = old

    # ---- text
    def math(self, tex: str, display: bool) -> str:
        eng = self.eng.get("mathml")
        if eng:
            try:
                out = _safe(eng.latex_to_mathml(tex, display=display))
                if out and "<math" in out:
                    return out
            except Exception:  # noqa: BLE001 - engine contract: escaped text on any raise
                pass
        return f'<code class="tex">{esc(tex)}</code>'

    def code(self, src: str, lang: str | None) -> str:
        eng = self.eng.get("codefmt")
        if eng:
            try:
                out = _safe(eng.highlight(src, lang or ""))
                if out:
                    return out if out.lstrip().startswith("<pre") else f'<pre class="code"><code>{out}</code></pre>'
            except Exception:  # noqa: BLE001
                pass
        return f'<pre class="code"><code>{esc(src)}</code></pre>'

    def prose(self, text: str, inline: bool = True, auto: bool = False) -> str:
        fenced = re.fullmatch(r"[ \t]*```([A-Za-z0-9_+-]*)[ \t]*\n([\s\S]*?)\n```[ \t]*", text)
        if fenced:
            return self.code(fenced[2], fenced[1])
        out = None
        eng = self.eng.get("markdown")
        if eng and MARKDOWN_HINT.search(text):   # plain sentences ("0.1*0+0.3*1") never go through Markdown
            try:
                out = _safe(eng.to_html(text), allow_links=True)
            except Exception:  # noqa: BLE001
                out = None
            if out is not None and inline:
                m = re.fullmatch(r"\s*<p>(.*)</p>\s*", out, re.S)
                if m and "<p" not in m.group(1):
                    out = m.group(1)
            if out is not None and auto and self.eng.get("mathml"):
                out = self._apply_auto_math_html(out)
        if out is None:
            out = self.plain_with_math(text, auto=auto)
        if self.zone == "flow":
            out = self.marker(out)
        return out

    def _apply_auto_math_html(self, fragment: str) -> str:
        """Convert plain-text math in prose nodes of Markdown HTML into <math class=\"am\">."""
        from html.parser import HTMLParser
        skip_tags = {"math", "code", "pre", "script", "style", "svg", "annotation"}
        void_tags = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
        pieces = []
        stack = []
        outer = self

        class _Pass(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)

            def handle_starttag(self, tag, attrs):
                raw = self.get_starttag_text()
                pieces.append(raw)
                if tag not in void_tags:
                    stack.append((tag, tag in skip_tags or (bool(stack) and stack[-1][1])))

            def handle_startendtag(self, tag, attrs):
                pieces.append(self.get_starttag_text())

            def handle_endtag(self, tag):
                pieces.append(f"</{tag}>")
                while stack:
                    t, _ = stack.pop()
                    if t == tag:
                        break

            def handle_data(self, data):
                if stack and stack[-1][1]:
                    pieces.append(esc(data))
                else:
                    segs = merge_math_segments(auto_math_segments(data, split=lambda s: [(False, s)]), math=("auto",), keep=("tex",))
                    for k, v in segs:
                        pieces.append(outer.plain_math_span(v) if k == "auto" else esc(v))

        parser = _Pass()
        parser.feed(fragment)
        parser.close()
        return "".join(pieces)

    def plain_with_math(self, text: str, auto: bool = False) -> str:
        """Escaped text with its $..$ spans as MathML; with ``auto``, also the plain-text math the DOCX
        builder's detector finds (``mathdetect``), each as ``<math class="am">``."""
        if not self.eng.get("mathml"):
            return _plain(text)
        segs = _explicit_spans(text)
        if auto:
            segs = merge_math_segments(auto_math_segments(text, split=_explicit_spans), math=("auto",), keep=("tex",))
        else:
            segs = [("tex" if is_math else "text", value) for is_math, value in segs]
        parts = []
        for kind, value in segs:
            if kind == "tex":
                m = MATH_SPAN.match(value)
                tex = next(g for g in m.groups() if g is not None)
                out = self.math(tex, value.startswith(("$$", "\\[")))
                parts.append(out if out.startswith("<math") else f'<code class="tex">{esc(value)}</code>')
            elif kind == "auto":
                parts.append(self.plain_math_span(value))
            else:
                parts.append(_plain(value))
        return "".join(parts)

    def plain_math_span(self, value: str) -> str:
        """One detected span as inline MathML whose annotation is the span's own text (its literal set
        braces escaped), so the coverage gate reads the same words as before; a span the engine
        cannot read stays as text."""
        lead, core, trail = re.fullmatch(r"(\s*)(.*?)(\s*)", value, re.S).groups()
        out = None
        if core:
            try:
                out = _safe(self.eng["mathml"].latex_to_mathml(plain_tex(core), display=False))
            except Exception:  # noqa: BLE001 - the detector guessed; the words stay as written
                out = None
        if not out or not out.startswith("<math") or "<merror" in out:
            return _plain(value)
        return _plain(lead) + '<math class="am"' + out[len("<math"):] + _plain(trail)

    def inner(self, b) -> str:
        """Inner HTML of one leaf block according to its kind."""
        kind = b["kind"]
        data = b.get("data") or {}
        text = b.get("text", "")
        if kind == "ref":
            where = data.get("where") or "its first use"
            place = "above" if where == "above" else f"in {esc(where)}"
            if data.get("label"):
                return f'<span class="ref-mark" aria-hidden="true">↗</span> same as {place}'
            short = data.get("short") or ""
            # R24 A1: in a field the guide reads for math, the snippet draws its formula as the prose does;
            # the snippet's own ellipsis stays outside the math
            if self.plain_math and self.zone in _PM_ZONES and plain_math_field(b.get("atom")):
                core, dots = re.fullmatch(r"(.*?)(\s*…)?", short, re.S).groups()
                snippet = self.plain_with_math(core, auto=True) + esc(dots or "")
            else:
                snippet = esc(short)
            return f'<span class="ref-mark" aria-hidden="true">↗</span> “{snippet}” as {place}'
        if kind == "code":
            return self.code(text, data.get("lang"))
        if kind == "math":
            tex = text.strip()
            disp = not data.get("inline")
            m = re.fullmatch(r"\$\$(.+)\$\$|\$((?:[^$\\]|\\.)+)\$|\\\[(.+)\\\]|\\\((.+)\\\)", tex, re.S)
            if m:
                return self.math(next(g for g in m.groups() if g is not None), disp)
            if "$" in tex:
                return self.prose(text, inline=True)
            out = self.math(text, disp)
            if data.get("am") and out.startswith("<math"):
                return '<math class="am"' + out[len("<math"):]
            return out
        auto = self.plain_math and self.zone in _PM_ZONES and plain_math_field(b.get("atom"))
        return self.prose(text, inline=True, auto=auto)

    def leaf(self, b, tag: str = "p", cls: str = "", label: str | None = None) -> str:
        """One atom as an element; refs become a link to the first use."""
        if not b:
            return ""
        data = b.get("data") or {}
        lab = label if label is not None else data.get("label")
        role = data.get("role")
        classes = " ".join(x for x in (cls, f"role-{role}" if role else "", b["kind"]) if x)
        if b["kind"] == "ref":
            target = self.targets.get((data.get("refs") or [""])[0], "")
            core = f'<a class="ref" href="#{target}"{self.atom_attr(b)}>{self.inner(b)}</a>'
            if lab:
                return f'<{tag} class="kv {classes}"><b class="k">{esc(lab)}</b> {core}</{tag}>'
            return f'<{tag} class="{classes}">{core}</{tag}>'
        inner = self.inner(b)
        block = b["kind"] == "code" or (b["kind"] == "math" and not data.get("inline")) or bool(_BLOCK_TAG.search(inner))
        if block and tag in ("p", "span"):
            tag = "div"
        if lab:
            vt = "div" if block else "span"
            return (f'<{tag} class="kv {classes}"><b class="k">{esc(lab)}</b> '
                    f'<{vt} class="v"{self.atom_attr(b)}>{inner}</{vt}></{tag}>')
        return f'<{tag} class="{classes}"{self.atom_attr(b)}>{inner}</{tag}>'

    # ---- dispatch
    def block(self, b) -> str:
        if not b:
            return ""
        fn = kinds.get(b["kind"])
        if fn:
            return fn(b, self)
        return self.builtin(b)

    def builtin(self, b) -> str:
        """Default rendering of one block, ignoring the kind registry (course-type views fall back here)."""
        if not b:
            return ""
        meth = getattr(self, "k_" + b["kind"].replace("-", "_"), None)
        if meth:
            return meth(b, b.get("data") or {})
        if b.get("atom"):
            return self.leaf(b)
        return "".join(self.block(c) for c in child_blocks(b))

    def blocks(self, bs) -> str:
        return "".join(self.block(b) for b in bs or [] if b)

    def title(self, t, tag="h4", cls="") -> str:
        if not t:
            return ""
        c = f' class="{cls}"' if cls else ""
        if isinstance(t, dict):
            return self.leaf(t, tag, cls)
        return f"<{tag}{c}>{esc(t)}</{tag}>"

    # ---- containers
    def k_group(self, b, d):
        body = self.blocks(d.get("children"))
        if not body:
            return ""
        role = f" role-{d['role']}" if d.get("role") else ""
        if d.get("collapsed"):
            return f'<details class="grp{role}"><summary>{self._title_text(d.get("title"))}</summary>{body}</details>'
        return f'<section class="grp{role}">{self.title(d.get("title"))}{body}</section>'

    def _title_text(self, t):
        if isinstance(t, dict):
            return self.leaf(t, "span")
        return esc(t or "More")

    def k_list(self, b, d):
        items = "".join(self.leaf(i, "li") for i in d.get("items", []))
        return f'<div class="lst">{self.title(d.get("label"), "h5")}<ul>{items}</ul></div>' if items else ""

    def k_focus(self, b, d):
        prio = d.get("priority")
        tag = ""
        if prio:
            level = _slug(prio.get("text", "")).split("-")[0] or "x"
            tag = self.leaf(prio, "span", f"prio prio-{level}", label="Priority")
        # R16 H5: the focus card summarises the lesson, so it is its own zone: a glossary term's one
        # highlight goes where the lesson teaches the term, not to a lone word in the card.
        zone, self.zone = self.zone, "focus"
        try:
            body = self.blocks(d.get("children"))
        finally:
            self.zone = zone
        return f'<aside class="focus" aria-label="Focus">{tag}{body}</aside>'

    def k_caution(self, b, d):
        items = []
        for it in d.get("items", []):
            if it.get("kind") == "pair":
                p = it["data"]
                items.append(f'<li>{self.leaf(p.get("first"), "p", "mistake")}{self.leaf(p.get("second"), "p", "fix")}'
                             f'{self.blocks(p.get("rest"))}</li>')
            else:
                items.append(f"<li>{self.block(it)}</li>")
        return f'<section class="caution">{self.title(d.get("title"))}<ul>{"".join(items)}</ul></section>'

    def k_deflist(self, b, d):
        rows = []
        for it in d.get("items", []):
            if it.get("kind") == "def":
                p = it["data"]
                rows.append(f'<div>{self.leaf(p.get("term"), "dt")}{self.leaf(p.get("definition"), "dd")}'
                            f'{self.blocks(p.get("rest"))}</div>')
            else:
                rows.append(f"<div><dd>{self.block(it)}</dd></div>")
        return f'<section class="defs">{self.title(d.get("title"))}<dl>{"".join(rows)}</dl></section>'

    def k_table(self, b, d):
        heads = d.get("headers") or []
        th = "".join(self.leaf(h, "th") if isinstance(h, dict) else f"<th>{esc(h)}</th>" for h in heads)
        rows = []
        for row in d.get("rows", []):
            cells = "".join(f"<td>{self.blocks(cell)}</td>" for cell in row)
            rows.append(f"<tr>{cells}</tr>")
        cap = self.title(d.get("title"), "figcaption")
        role = f" role-{d['role']}" if d.get("role") else ""
        thead = f"<thead><tr>{th}</tr></thead>" if th else ""
        return (f'<figure class="tbl{role}">{cap}<div class="scroll"><table>{thead}<tbody>{"".join(rows)}'
                f'</tbody></table></div>{self.blocks(d.get("after"))}</figure>')

    def k_plain(self, b, d):
        return esc(b.get("text", ""))

    def k_formula(self, b, d):
        extras = self.blocks(d.get("extras"))
        extras = f'<div class="fextras">{extras}</div>' if extras else ""
        check = self.blocks(d.get("check"))
        check = f'<details class="check"><summary>Check yourself</summary>{check}</details>' if check else ""
        return (f'<div class="formula">{self.leaf(d.get("name"), "h5")}{self.leaf(d.get("expression"), "div", "expr")}'
                f'{self.leaf(d.get("meaning"))}{self.blocks(d.get("symbols"))}{extras}{check}{self.blocks(d.get("more"))}</div>')

    def k_worked(self, b, d):
        rows = "".join(f"<tr><td>{self.blocks(w)}</td><td>{self.blocks(r)}</td></tr>"
                       + (f'<tr class="more"><td colspan="2">{self.blocks(x)}</td></tr>' if x else "")
                       for w, r, x in d.get("steps", []))
        table = (
            '<div class="scroll"><table class="steps"><thead><tr><th>Work</th><th>Reason</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
        ) if rows else ""
        reveal = table + self.blocks(d.get("reveal"))
        reveal = f'<details class="solution"><summary>Worked solution</summary>{reveal}</details>' if reveal else ""
        tags = "".join(self.leaf(t, "span", "tag") for t in d.get("tags", []))
        phrasing = self.blocks(d.get("phrasing"))
        phrasing = f'<div class="exam-phrasing">{phrasing}</div>' if phrasing else ""
        cls = "worked is-tricky" if d.get("tricky") else "worked"
        return (f'<div class="{cls}">{self.leaf(d.get("title"), "h5")}{f"<p class=tags>{tags}</p>" if tags else ""}'
                f'{phrasing}{self.leaf(d.get("question"), "p", "q")}{self.blocks(d.get("setup"))}{reveal}'
                f'{self.blocks(d.get("after"))}{self.blocks(d.get("more"))}</div>')

    def k_howto(self, b, d):
        title = self.leaf(d.get("title"), "h5", "howto-title")
        when = self.blocks(d.get("when"))
        when = f'<div class="howto-when">{when}</div>' if when else ""
        cons = self.blocks(d.get("considerations"))
        cons = f'<div class="howto-cons">{cons}</div>' if cons else ""
        items = []
        for st in d.get("steps") or []:
            if not isinstance(st, dict):
                continue
            if "body" in st:
                items.append(f'<li><div class="howto-step-body">{self.blocks(st.get("body"))}</div></li>')
            else:
                sh = self.leaf(st.get("title"), "strong", "howto-step-title") if st.get("title") else ""
                sa = f'<div class="howto-step-act">{self.blocks(st.get("action"))}</div>' if st.get("action") else ""
                sw = f'<div class="howto-step-why">{self.blocks(st.get("why"))}</div>' if st.get("why") else ""
                sm = self.blocks(st.get("more"))
                items.append(f'<li>{sh}{sa}{sw}{sm}</li>')
        steps_html = f'<ol class="howto-steps">{"".join(items)}</ol>' if items else ""
        sheet = self.blocks(d.get("exam_sheet"))
        sheet = f'<div class="howto-sheet">{sheet}</div>' if sheet else ""
        fix = self.blocks(d.get("catch_and_fix"))
        fix = f'<div class="howto-fix">{fix}</div>' if fix else ""
        links = self.blocks(d.get("links"))
        links = f'<div class="howto-links">{links}</div>' if links else ""
        return f'<div class="howto-card">{title}{when}{cons}{steps_html}{sheet}{fix}{links}{self.blocks(d.get("more"))}</div>'

    def k_symref(self, b, d):
        rows_html = []
        for r in d.get("rows") or []:
            if not isinstance(r, dict):
                continue
            sym_cell = self.leaf(r.get("sym"), "td", "symref-sym") if r.get("sym") else '<td class="symref-sym"></td>'
            sp_parts = []
            if r.get("spoken"):
                sp_parts.append(self.leaf(r.get("spoken"), "span", "symref-spoken"))
            if r.get("category"):
                sp_parts.append(self.leaf(r.get("category"), "span", "tag"))
            sp_cell = f'<td>{"".join(sp_parts)}</td>'
            m_parts = []
            if r.get("meaning"):
                m_parts.append(self.leaf(r.get("meaning"), "div", "symref-meaning"))
            if r.get("where_seen"):
                m_parts.append(self.leaf(r.get("where_seen"), "div", "symref-where", label="Where"))
            m_cell = f'<td>{"".join(m_parts)}</td>'
            t_parts = []
            if r.get("common_trap"):
                t_parts.append(self.leaf(r.get("common_trap"), "div", "symref-trap", label="Watch out"))
            if r.get("more"):
                t_parts.append(self.blocks(r.get("more")))
            t_cell = f'<td>{"".join(t_parts)}</td>'
            rows_html.append(f"<tr>{sym_cell}{sp_cell}{m_cell}{t_cell}</tr>")
        if not rows_html:
            return ""
        head = self.title(d.get("title"), "h4") or "<h4>Course-Book Symbols &amp; Notation</h4>"
        return (
            f'<section class="grp role-symbols">{head}'
            '<div class="scroll"><table class="symref-table">'
            '<thead><tr><th>Symbol</th><th>How to read it</th><th>Meaning &amp; where seen</th><th>Watch out</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody></table></div></section>'
        )

    def k_qa(self, b, d):
        qid = f'<span class="qid">{esc(d["qid"])}</span> ' if d.get("qid") else ""
        hid = f' id="q-{_slug(d["qid"])}"' if d.get("qid") else ""
        tags = "".join(self.leaf(t, "span", "tag") for t in d.get("tags", []))
        choices = "".join(self.leaf(c, "li") for c in d.get("choices", []))
        choices = f'<ol class="choices" type="A">{choices}</ol>' if choices else ""
        hint = self.blocks(d.get("hint"))
        hint = f'<details class="hint"><summary>Hint</summary>{hint}</details>' if hint else ""
        ans = self.blocks(d.get("answer"))
        corr = d.get("correct")
        if isinstance(corr, int) and d.get("choices") and 0 <= corr < 26:
            ans = f'<p class="correct">Correct choice: {chr(65 + corr)}</p>' + ans
        ans = f'<details class="answer"><summary>Answer</summary>{ans}</details>' if ans else ""
        q = self.leaf(d.get("question"), "span", "q") if d.get("question") else ""
        return (f'<div class="qa"{hid}><div class="qline">{qid}{q}</div>{f"<p class=tags>{tags}</p>" if tags else ""}'
                f'{choices}{hint}{ans}{self.blocks(d.get("more"))}</div>')

    def k_practice(self, b, d):
        body = self.blocks(d.get("children"))
        return f'<section class="practice">{self.title(d.get("title"))}{body}</section>' if body else ""

    def k_note(self, b, d):
        return f'<aside class="note">{self.title(d.get("title"), "h5")}{self.blocks(d.get("children"))}</aside>'

    def k_masthead(self, b, d):
        tags = "".join(self.leaf(t, "span", "tag") for t in d.get("tags", []))
        return (f'<header class="masthead">{self.leaf(d.get("title"), "h1")}'
                f'{f"<p class=tags>{tags}</p>" if tags else ""}{self.leaf(d.get("target"), "p", "target")}</header>')

    def k_gloss(self, b, d):
        unit = self.leaf(d.get("unit"), "dd", "unit") if d.get("unit") else ""
        return (f'<div class="gloss" id="{esc(d.get("gid") or "")}">{self.leaf(d.get("term"), "dt")}'
                f'{self.leaf(d.get("definition"), "dd")}{unit}{self.blocks(d.get("rest"))}</div>')

    def k_appendix_part(self, b, d):
        return (f'<details class="app-part" id="app-{esc(d.get("bucket") or "x")}"><summary>{esc(d.get("title") or "")}'
                f'</summary>{self.blocks(d.get("children"))}</details>')

    def k_dialogue(self, b, d):
        turns = []
        for t in d.get("turns", []):
            if t.get("kind") == "turn":
                p = t["data"]
                turns.append(f'<div class="turn">{self.leaf(p.get("speaker"), "span", "who")}<div class="say">'
                             f'{self.leaf(p.get("line"), "p", "line")}{self.leaf(p.get("translation"), "p", "tr")}'
                             f'</div>{self.blocks(p.get("rest"))}</div>')
            else:
                turns.append(self.block(t))
        return (f'<div class="dialogue">{self.leaf(d.get("title"), "h5")}{self.leaf(d.get("context"), "p", "ctx")}'
                f'{"".join(turns)}{self.blocks(d.get("more"))}</div>')

    def codeblock(self, c) -> str:
        out = self.leaf(c)
        lines = (c.get("text") or "").count("\n") + 1 if c.get("kind") == "code" else 0
        if lines > 40:
            return f'<details class="longcode"><summary>Show the program ({lines} lines)</summary>{out}</details>'
        return out

    def k_lab(self, b, d):
        kind = {"execution_labs": "Run it", "learning_studios": "Studio", "implementation_labs": "Build it"}.get(
            d.get("lab_kind"), "Lab")
        code = "".join(self.codeblock(c) for c in d.get("code", []))
        return (f'<div class="lab"><p class="labkind">{esc(kind)}</p>{self.leaf(d.get("title"), "h5")}'
                f'{self.blocks(d.get("body"))}{code}{self.blocks(d.get("checks"))}{self.blocks(d.get("more"))}</div>')

    def _wrap_first(self, fragment: str, e) -> str | None:
        needle = esc(e.get("text", ""))
        if not needle.strip():
            return None
        pieces = re.split(r"(<[^>]*>)", fragment)
        in_math = 0
        for i, piece in enumerate(pieces):
            if piece.startswith("<"):
                if re.match(r"<math\b", piece):
                    in_math += 1
                elif piece.startswith("</math"):
                    in_math = max(in_math - 1, 0)
                continue
            if in_math:               # R16 H5b: never inside a formula (or its annotation)
                continue
            pos = piece.find(needle)
            if pos >= 0:
                role = (e.get("data") or {}).get("role")
                cls = f"em role-{role}" if role else "em"
                pieces[i] = (piece[:pos] + f'<mark class="{cls}"{self.atom_attr(e)}>{needle}</mark>'
                             + piece[pos + len(needle):])
                return "".join(pieces)
        return None

    def k_reading(self, b, d):
        cover = d.get("cover")
        chunks = []
        for c in d.get("chunks", []):
            p = c.get("data") or {}
            body = self.leaf(p.get("body"), "div", "chunk-text") if p.get("body") else ""
            loose = []
            for e in p.get("emphasis", []):
                if e.get("kind") == "ref":
                    loose.append(e)
                    continue
                new = self._wrap_first(body, e)
                if new is None:
                    loose.append(e)
                else:
                    body = new
            extra = "".join(self.leaf(e, "span", "em") for e in loose)
            extra = f'<p class="ems">{extra}</p>' if extra else ""
            chunks.append(f'<section class="chunk">{self.leaf(p.get("title"), "h5")}{body}{extra}'
                          f'{self.blocks(p.get("note"))}{self.blocks(p.get("rest"))}</section>')
        return f'<div class="reading"{self.atom_attr(cover) if cover else ""}>{"".join(chunks)}</div>'

    # ---- diagrams
    def k_visual(self, b, d):
        svg = ""
        eng = self.eng.get("svg")
        if eng:
            try:
                out = _safe_svg(eng.render(d.get("spec") or {}))
                if out and out.lstrip().startswith("<svg"):
                    svg = out
            except Exception:  # noqa: BLE001 - UnsupportedVisual or any failure: text version only
                svg = ""
        tv = self.leaf(d.get("alt"), "p", "alt") + self.blocks(d.get("textalt"))
        tv = (f'<details class="textalt"{"" if svg else " open"}><summary>Text version of the diagram</summary>'
              f'{tv}</details>') if tv else ""
        vid = f' id="v-{_slug(d["vid"])}"' if d.get("vid") else ""
        return (f'<figure class="visual"{vid}><figcaption>{self.leaf(d.get("title"), "span", "vt")}</figcaption>'
                f'{f"<div class=svg>{svg}</div>" if svg else ""}{self.leaf(d.get("caption"), "p", "cap")}{tv}'
                f'{self.block(d.get("qa"))}</figure>')

    # ---- lists of entries
    def ap_attr(self, ptr: str) -> str:
        if self.ap and ptr.startswith(self.ap + "/"):
            return f' data-ap="{attr_id(ptr[len(self.ap) + 1:])}"'
        return f' data-ap="{attr_id(ptr)}"'

    def k_hoisted(self, b, d):
        n, of, where = d.get("count"), d.get("of"), d.get("where")
        if where:
            shown = ", ".join(esc(w) for w in where[:16]) + (", …" if len(where) > 16 else "")
            scope = f"{n} entries, in {len(where)} places: {shown}"
        else:
            scope = f"all {n} entries" if n == of else f"{n} of {of} entries"
        return (f'<p class="hoisted" data-pattern="{" ".join(self.rel(p) for p in d.get("pattern", "").split())}"><b class="k">'
                f'{esc(d.get("label") or "")}</b> <span class="v">{self.prose(b.get("text", ""))}</span>'
                f' <span class="n">· {scope}</span></p>')

    def k_records(self, b, d):
        base = d.get("base") or ""
        attr = self.ap_attr(base) if base else ""

        def body():
            hoisted = "".join(self.k_hoisted(h, h.get("data") or {}) for h in d.get("hoisted", []))
            rows = d.get("rows", [])
            return hoisted + (self._table_rows(rows) if d.get("layout") == "table" else self._cards(rows))
        inner = self.with_ap(base, body)
        return f'<section class="records"{attr}>{self.title(d.get("title"))}{inner}</section>'

    def _table_rows(self, rows) -> str:
        cols, labels = [], {}
        for r in rows:
            for f in r["data"]["facts"]:
                col = (f.get("data") or {}).get("col", "")
                if col not in labels:
                    cols.append(col)
                    labels[col] = (f.get("data") or {}).get("label") or ""
        head = "".join(f"<th>{esc(labels[c])}</th>" for c in cols)
        out = []
        for r in rows:
            anchor = r["data"].get("anchor", "")

            def row(r=r):
                by = {(f.get("data") or {}).get("col", ""): f for f in r["data"]["facts"]}
                return "".join(self.leaf(by[c], "td", label="") if c in by else "<td></td>" for c in cols)
            out.append(f"<tr{self.ap_attr(anchor)}>{self.with_ap(anchor, row)}</tr>")
        return (f'<div class="scroll"><table class="rec"><thead><tr>{head}</tr></thead>'
                f'<tbody>{"".join(out)}</tbody></table></div>')

    def _cards(self, rows) -> str:
        out = []
        for r in rows:
            anchor = r["data"].get("anchor", "")

            def card(r=r):
                parts = []
                for f in r["data"]["facts"]:
                    if f["kind"] == "head":
                        parts.append(self.leaf(f, "h5", "head", label=""))
                    else:
                        lab = (f.get("data") or {}).get("label") or ""
                        parts.append(f'<div><dt>{esc(lab)}</dt>{self.leaf(f, "dd", label="")}</div>')
                heads = [p for p in parts if p.startswith("<h5")]
                rest = [p for p in parts if not p.startswith("<h5")]
                return "".join(heads) + (f'<dl class="facts">{"".join(rest)}</dl>' if rest else "")
            out.append(f'<div class="card"{self.ap_attr(anchor)}>{self.with_ap(anchor, card)}</div>')
        return f'<div class="cards">{"".join(out)}</div>'


    # ---- page structure
    def title_leaf(self, atom, text, tag="span", cls="") -> str:
        if not text:
            return ""
        if not atom:
            return f'<{tag} class="{cls}">{esc(text)}</{tag}>'
        zone, self.zone = self.zone, "title"
        try:
            return self.leaf({"atom": atom, "kind": "title", "text": text}, tag, cls, label="")
        finally:
            self.zone = zone

    def lesson_html(self, s) -> str:
        sid = esc(s.get("id") or "")
        ptr = s.get("ptr") or ""

        def body():
            num = self.title_leaf(s.get("number_atom"), s.get("number"), "span", "num")
            title = self.title_leaf(s.get("title_atom"), s.get("title"), "span", "ttl")
            return (f'<header class="lh"><h3>{num} {title}</h3><label class="done"><input type="checkbox" '
                    f'data-done="{sid}"> Done</label></header>{self.blocks(s.get("blocks"))}')
        attr = self.ap_attr(ptr) if ptr else ""
        cls = kinds.node_classes(self.view, s, "lesson")
        return f'<article class="lesson{cls}" id="{sid}"{attr}>{self.with_ap(ptr, body)}</article>'

    def part_html(self, u, kind="unit") -> str:
        ptr = u.get("ptr") or ""

        def body():
            num = self.title_leaf(u.get("number_atom"), u.get("number"), "span", "num")
            prefix = f'<span class="lbl">Unit</span> {num} · ' if (kind == "unit" and num) else ""
            title = self.title_leaf(u.get("title_atom"), u.get("title"), "span", "ttl")
            secs = "".join(self.lesson_html(s) for s in u.get("sections", []))
            return f'<h2>{prefix}{title}</h2>{self.blocks(u.get("blocks"))}{secs}{self.blocks(u.get("end"))}'
        attr = self.ap_attr(ptr) if ptr else ""
        cls = kinds.node_classes(self.view, u, kind)
        return f'<section class="{kind}{cls}" id="{esc(u.get("id") or "")}"{attr}>{self.with_ap(ptr, body)}</section>'

    def nav(self) -> str:
        """Contents pane (G3): collapsible units, 1 / 1.1 numbering, priority badges, done counts.

        Plain text only (no ``data-atom``), so the coverage gate never counts the index; guide.js
        adds the ticks, the counts, the current-section highlight and the filter."""
        def entry(href, num, title, sid="", prio=None, cls="tl"):
            data = f' data-sid="{esc(sid)}"' if sid else ""
            badge = ""
            if prio:
                badge = (f'<span class="tp tp-{prio[0]}" title="{prio[1]} priority">{prio[1]}'
                         f'<span class="sr"> priority</span></span>')
            return (f'<a class="{cls}" href="#{esc(href)}"{data}><span class="tn">{esc(num)}</span>'
                    f'<span class="tt">{esc(title)}</span>{badge}</a>')

        def part(u, i, unit):
            uid = esc(u.get("id") or "")
            num = str(u.get("number") or (i + 1 if unit else "")).strip()
            title = (u.get("title") or "").strip()
            secs = u.get("sections", [])
            rows = []
            for j, s in enumerate(secs):
                snum = str(s.get("number") or (f"{num}.{j + 1}" if unit and num else "")).strip()
                rows.append("<li>" + entry(s["id"], snum, (s.get("title") or "").strip(), sid=s["id"],
                                           prio=_priority(s.get("priority"))) + "</li>")
            cls = "tu" if unit else "tu tb"
            lbl = "tt" if unit else "tt toc-lbl"
            head = entry(u.get("id") or "", num, title, prio=_priority(u.get("priority")) if unit else None)
            head = head.replace('<span class="tt">', f'<span class="{lbl}">', 1)
            if not rows:
                return f'<li class="{cls} tu-leaf"><div class="tr"><span class="tx-none"></span>{head}</div></li>'
            name = (f"Unit {num}: " if unit and num else "") + title
            count = (f'<span class="tc" data-total="{len(rows)}"><span class="tcn">{len(rows)}</span>'
                     f'<span class="sr"> lessons</span></span>')
            return (f'<li class="{cls}" data-unit="{uid}"><div class="tr"><button type="button" class="tx" '
                    f'aria-expanded="true" aria-controls="toc-{uid}"><span class="sr">{esc(name)}</span></button>'
                    f'{head}{count}</div><ol class="ts" id="toc-{uid}">{"".join(rows)}</ol></li>')

        def leaf(href, label):
            return (f'<li class="tu tb tu-leaf"><div class="tr"><span class="tx-none"></span><a class="tl" '
                    f'href="#{href}"><span class="tn"></span><span class="tt toc-lbl">{label}</span></a></div></li>')

        items = [part(u, i, True) for i, u in enumerate(self.view.get("units", []))]
        back = [part(p, i, False) for i, p in enumerate(self.view.get("back", []))]
        if self.view.get("glossary"):
            back.append(leaf("glossary", "Glossary"))
        if self.view.get("appendix"):
            back.append(leaf("appendix", "About this guide"))
        if back and items:
            back[0] = back[0].replace('<li class="tu tb', '<li class="tu tb tb-first', 1)
        return ('<nav class="toc" id="toc" aria-label="Contents"><div class="toc-head">'
                '<input type="search" id="toc-q" placeholder="Filter lessons" aria-label="Filter lessons" '
                'aria-describedby="toc-n" autocomplete="off"><button type="button" id="toc-all" hidden>'
                'Collapse all</button></div><p class="toc-n" id="toc-n" role="status" aria-live="polite"></p>'
                f'<ol class="toc-list">{"".join(items + back)}</ol></nav>')

    def main(self) -> str:
        v = self.view
        out = [f'<section class="front" id="start">{self.blocks(v.get("front"))}</section>']
        out += [self.part_html(u, "unit") for u in v.get("units", [])]
        out += [self.part_html(p, "part") for p in v.get("back", [])]
        self.zone = "glossary"
        if v.get("glossary"):
            out.append(f'<section class="glossary" id="glossary"><h2>Glossary</h2><dl class="gl-list">'
                       f'{self.blocks(v["glossary"])}</dl></section>')
        self.zone = "appendix"
        if v.get("appendix"):
            out.append('<section class="appendix" id="appendix"><details class="app"><summary><h2>About this guide: '
                       'evidence, sources and AI-tutor notes</h2></summary><p class="app-note">Kept out of the '
                       f'lessons on purpose; nothing here is needed to study.</p>{self.blocks(v["appendix"])}'
                       '</details></section>')
        self.zone = "flow"
        return "".join(out)


def _safe_svg(fragment) -> str | None:
    if not isinstance(fragment, str):
        return None
    # An SVG may carry its own <style> (class-scoped CSS); anything that could load a resource is refused.
    bad = re.search(r"<\s*(?:script|foreignObject|image|iframe|link)\b|\son[a-z]+\s*=|javascript:|@import"
                    r"|(?:xlink:)?href\s*=\s*(['\"])(?!#)|url\((?!['\"]?#)", fragment, re.I)
    return None if bad else fragment


def _asset(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


_UNSAFE_CSS = re.compile(r"@import|url\(\s*['\"]?(?!data:|#)|</\s*style|expression\(", re.I)


def extra_css(folder: Path | None = None) -> str:
    """Every ``extra/*.css`` (sorted by name), inlined after guide.css; course-view styles live there.

    A file that could load anything (``@import``, ``url(`` other than data:/#, ``</style``) is left
    out with a warning on stderr, so the guide stays one offline file."""
    folder = HERE / "extra" if folder is None else Path(folder)
    if not folder.is_dir():
        return ""
    out = []
    for path in sorted(folder.glob("*.css"), key=lambda q: q.name):
        text = path.read_text(encoding="utf-8")
        if _UNSAFE_CSS.search(text):
            print(f"guide_html: skipped {path.name}: it could load an external resource", file=sys.stderr)
            continue
        out.append(f"\n/* extra/{path.name} */\n{text}")
    return "".join(out)


def render_guide(view: dict, *, engines: dict | None = None) -> str:
    """F3: the whole guide as one self-contained HTML document."""
    r = Renderer(view, engines)
    main = r.main()
    meta = view.get("meta") or {}
    title = meta.get("title") or "Study guide"
    page = _asset("template.html")
    fills = {"{{LANG}}": esc(_lang(meta.get("language"))), "{{TITLE}}": esc(title), "{{CSP}}": CSP,
             "{{COURSE}}": esc(_slug(meta.get("course_code") or title)), "{{CSS}}": _asset("guide.css") + extra_css(),
             "{{NAV}}": r.nav(), "{{MAIN}}": main, "{{JS}}": _asset("guide.js")}
    kinds.page(view, fills)                 # course-type views may adjust the fills (B3)
    for key in ("{{LANG}}", "{{TITLE}}", "{{CSP}}", "{{COURSE}}", "{{CSS}}", "{{NAV}}", "{{JS}}"):
        page = page.replace(key, fills[key])
    return page.replace("{{MAIN}}", fills["{{MAIN}}"])


def _lang(value) -> str:
    """A BCP 47 tag for <html lang>; free text such as 'German with English teaching support' -> en."""
    v = str(value or "").strip()
    return v if re.fullmatch(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*", v) else "en"


def render_section(view: dict, section_id: str, *, engines: dict | None = None) -> str:
    """F3: one lesson (unit section or back-matter section) as an HTML fragment."""
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        for s in part.get("sections", []):
            if s.get("id") == section_id:
                return Renderer(view, engines).lesson_html(s)
    raise KeyError(f"no section {section_id!r}")


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Render study_package.json to one offline HTML guide.")
    ap.add_argument("contract")
    ap.add_argument("--out", required=True)
    ap.add_argument("--course-type", default=None)
    ap.add_argument("--split-levels", action="store_true",
                    help="language programme: write index.html + one file per CEFR level into the --out folder")
    args = ap.parse_args(argv)
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
    if args.split_levels:
        from .kinds import language
        manifest = language.render_program(contract, Path(args.out), course_type=args.course_type)
        for f in manifest["files"]:
            print(f"wrote {f['html']} bytes={f['bytes']} atoms={f['atoms']}")
        sp = manifest["split"]
        print(f"split text_leaves={sp['text_leaves']} covered={sp['covered']} missing={sp['missing']} "
              f"changed={sp['changed']} in_several_files={sp['in_several_files']}")
        return 0 if sp["ok"] else 1
    view = learner_view(contract, course_type=args.course_type)
    page = render_guide(view)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {out} bytes={len(page.encode('utf-8'))} atoms={view['meta']['atoms']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
