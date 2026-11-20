"""Shared SVG builder for the teaching diagrams: text measuring and wrapping, cards, arrows,
the ``<svg>`` wrapper with ``<title>``/``<desc>``, and the theme stylesheet.

Colours: text and lines use ``currentColor``; fills use CSS variables with fallbacks that
read on light and dark pages: ``--lhv-card``, ``--lhv-line``, ``--lhv-accent``,
``--lhv-accent-2``, ``--lhv-on-accent``, ``--lhv-tint``, ``--lhv-tint-2``.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata

WIDTH = 720
FONT = "system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
BODY, LABEL, NOTE = 15, 16, 13

STYLE = (
    ".lhv{font-family:" + FONT + "}"
    ".lhv text{fill:currentColor;font-size:15px}"
    ".lhv text.s11{font-size:11px}.lhv text.s12{font-size:12px}.lhv text.s13{font-size:13px}"
    ".lhv text.s14{font-size:14px}.lhv text.s16{font-size:16px}.lhv text.s18{font-size:18px}"
    ".lhv text.s20{font-size:20px}.lhv text.s24{font-size:24px}"
    ".lhv .b{font-weight:650}"
    ".lhv .m{opacity:.8}"
    ".lhv .n{opacity:.78}"
    ".lhv .mono{font-family:" + MONO + "}"
    ".lhv .card{fill:var(--lhv-card,rgba(127,127,127,.08));stroke:var(--lhv-line,currentColor);"
    "stroke-opacity:.38;stroke-width:1.25}"
    ".lhv .card2{fill:var(--lhv-tint-2,rgba(43,122,111,.14));stroke:var(--lhv-accent-2,#2b7a6f);"
    "stroke-width:1.4}"
    ".lhv .tint{fill:var(--lhv-tint,rgba(180,83,26,.14));stroke:var(--lhv-accent,#b4531a);"
    "stroke-width:1.4}"
    ".lhv .acc{fill:var(--lhv-accent,#b4531a)}"
    ".lhv .acc2{fill:var(--lhv-accent-2,#2b7a6f)}"
    ".lhv text.on{fill:var(--lhv-on-accent,#fff)}"
    ".lhv .edge{stroke:currentColor;stroke-opacity:.6;stroke-width:1.6;fill:none}"
    ".lhv .hot{stroke:var(--lhv-accent,#b4531a);stroke-width:2.2;fill:none}"
    ".lhv .hot2{stroke:var(--lhv-accent-2,#2b7a6f);stroke-width:2.2;fill:none}"
    ".lhv .dash{stroke-dasharray:6 5}"
    ".lhv .grid{stroke:currentColor;stroke-opacity:.14;stroke-width:1}"
    ".lhv .nn-edge{stroke:currentColor;stroke-opacity:.26;stroke-width:1.1}"
    ".lhv .axis{stroke:currentColor;stroke-opacity:.7;stroke-width:1.3}"
    ".lhv .ink{stroke:currentColor;stroke-width:1.6;fill:none}"
    ".lhv .dark{fill:var(--lhv-ink,#1f1b18)}"
    ".lhv .fg{fill:currentColor}"
    ".lhv .paper{fill:var(--lhv-paper,#f4efe8)}.lhv .shade{fill:var(--lhv-shade,#a7b39a)}.lhv .stone{fill:var(--lhv-stone,#b8b1a7)}"
    ".lhv .pinkt{fill:var(--lhv-pinkt,#f5d7cc)}.lhv .greent{fill:var(--lhv-greent,#dce8d9)}.lhv .bluet{fill:var(--lhv-bluet,#dde6f0)}"
    ".lhv text.ondark{fill:var(--lhv-ondark,#1f1b18)}"
)

_NARROW = set("il.,;:!|'`ıjI()[]{}")
_WIDE = set("mwMW@%")

_SVG_MATH_SYMBOLS = (
    ("<->", "↔"),
    ("<=>", "⇔"),
    ("==>", "⟹"),
    ("->", "→"),
    ("<=", "≤"),
    (">=", "≥"),
    ("!=", "≠"),
    ("+-", "±"),
)

_SVG_LATEX_WORDS = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "lambda": "λ",
    "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Delta": "Δ", "Gamma": "Γ", "Theta": "Θ", "Lambda": "Λ", "Sigma": "Σ",
    "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω", "Pi": "Π",
    "infty": "∞", "forall": "∀", "exists": "∃", "in": "∈", "notin": "∉",
    "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩", "emptyset": "∅",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠",
    "approx": "≈", "equiv": "≡", "sim": "∼", "propto": "∝", "perp": "⊥",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "leftrightarrow": "↔",
    "implies": "⟹", "iff": "⟺", "cdot": "·", "times": "×", "pm": "±",
    "mp": "∓", "partial": "∂", "nabla": "∇", "sum": "∑", "prod": "∏",
    "int": "∫", "sqrt": "√", "ldots": "…", "dots": "…", "cdots": "⋯",
    "mapsto": "↦", "setminus": "∖", "gg": "≫", "ll": "≪", "asymp": "≍",
    "neg": "¬", "land": "∧", "lor": "∨", "circ": "∘", "top": "⊤", "ell": "ℓ",
}

_SVG_BB = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ", "E": "𝔼", "P": "ℙ"}
_SVG_LATEX_RE = re.compile(r"\\mathbb\{([A-Z])\}|\\([A-Za-z]+)")
_SVG_SCRIPT_RE = re.compile(
    r"(?P<sub_p>\b[A-Za-zΑ-Ωα-ω0-9]+_\((?P<sub_pv>[^()]{1,24})\))"
    r"|(?P<sub_b>\b[A-Za-zΑ-Ωα-ω0-9]+_\{(?P<sub_bv>[^{}]{1,24})\})"
    r"|(?P<sub_s>\b(?P<sub_sh>[A-Za-zΑ-Ωα-ω])_(?P<sub_st>[0-9]+|[A-Za-z])(?![A-Za-z0-9_]))"
    r"|(?P<sup_p>(?P<sup_ph>[A-Za-z0-9α-ωΑ-Ω\)\]])\^\((?P<sup_pv>[^()]{1,24})\))"
    r"|(?P<sup_b>(?P<sup_bh>[A-Za-z0-9α-ωΑ-Ω\)\]])\^\{(?P<sup_bv>[^{}]{1,24})\})"
    r"|(?P<sup_s>(?P<sup_sh>[A-Za-z0-9α-ωΑ-Ω\)\]])\^(?P<sup_st>-?[A-Za-z0-9]{1,4})(?![A-Za-z0-9]))"
)
_SVG_CHAINED_SUP_RE = re.compile(r"^(?:\^\(([^()]{1,24})\)|\^\{([^{}]{1,24})\}|\^(-?[A-Za-z0-9]{1,4})(?![A-Za-z0-9]))")


def _normalize_svg_math(text: str) -> str:
    """Convert common LaTeX/ASCII operators to clean Unicode before SVG text layout."""
    s = str(text)
    if "\\" in s:
        def _repl_latex(m):
            if m.group(1):
                return _SVG_BB.get(m.group(1), m.group(1))
            w = m.group(2)
            return _SVG_LATEX_WORDS.get(w, "\\" + w)
        s = _SVG_LATEX_RE.sub(_repl_latex, s)
    s = re.sub(r"\b([A-Z])\s+cap\s+([A-Z])\b", r"\1 ∩ \2", s)
    s = re.sub(r"\b([A-Z])\s+cup\s+([A-Z])\b", r"\1 ∪ \2", s)
    s = re.sub(r"\bOmega\b", "Ω", s)
    for src, dst in _SVG_MATH_SYMBOLS:
        s = s.replace(src, dst)
    return s


def _render_svg_line(line: str, mono: bool = False) -> str:
    """Render one SVG line with Unicode operators and true <tspan> subscripts/superscripts.

    Plain segments adjacent to sub/super spans are wrapped in <tspan> (never trailing .tail
    text) so ElementTree visible-text extraction and browser rendering both keep every rune.
    """
    if mono:
        return esc(line)
    norm = _normalize_svg_math(line)
    parts: list[tuple[str, str]] = []
    pos = 0
    while pos < len(norm):
        m = _SVG_SCRIPT_RE.search(norm, pos)
        if not m:
            break
        if m.start() > pos:
            parts.append(("plain", norm[pos:m.start()]))
        was_sub = False
        if m.group("sub_p"):
            head, _ = m.group("sub_p").split("_(", 1)
            parts.append(("plain", head))
            parts.append(("sub", m.group("sub_pv")))
            was_sub = True
        elif m.group("sub_b"):
            head, _ = m.group("sub_b").split("_{", 1)
            parts.append(("plain", head))
            parts.append(("sub", m.group("sub_bv")))
            was_sub = True
        elif m.group("sub_s"):
            parts.append(("plain", m.group("sub_sh")))
            parts.append(("sub", m.group("sub_st")))
            was_sub = True
        elif m.group("sup_p"):
            parts.append(("plain", m.group("sup_ph")))
            parts.append(("sup", m.group("sup_pv")))
        elif m.group("sup_b"):
            parts.append(("plain", m.group("sup_bh")))
            parts.append(("sup", m.group("sup_bv")))
        elif m.group("sup_s"):
            parts.append(("plain", m.group("sup_sh")))
            parts.append(("sup", m.group("sup_st")))
        pos = m.end()
        if was_sub:
            cm = _SVG_CHAINED_SUP_RE.match(norm[pos:])
            if cm:
                parts.append(("sup", next(g for g in cm.groups() if g is not None)))
                pos += cm.end()
    if pos == 0:
        return esc(norm)
    if pos < len(norm):
        parts.append(("plain", norm[pos:]))
    # Merge consecutive plain runs and wrap every chunk in a <tspan> so nothing falls into .tail
    out = []
    buf = []
    for kind, txt in parts:
        if kind == "plain":
            buf.append(txt)
        else:
            if buf:
                out.append(f"<tspan>{esc(''.join(buf))}</tspan>")
                buf = []
            shift = "sub" if kind == "sub" else "super"
            out.append(f'<tspan baseline-shift="{shift}" font-size="75%">{esc(txt)}</tspan>')
    if buf:
        out.append(f"<tspan>{esc(''.join(buf))}</tspan>")
    return "".join(out)


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def text_width(text: str, size: float = BODY, bold: bool = False) -> float:
    """A conservative width estimate (no font metrics are available at build time)."""
    total = 0.0
    for ch in str(text):
        if ch == " ":
            total += 0.30
        elif ch in _NARROW:
            total += 0.32
        elif ch in _WIDE:
            total += 0.90
        elif unicodedata.east_asian_width(ch) in "WF":
            total += 1.0
        elif ch.isupper():
            total += 0.68
        elif ch.isdigit():
            total += 0.57
        else:
            total += 0.55
    return total * size * (1.07 if bold else 1.0)


def _split_wrap_words(text: str) -> list[str]:
    """Split on spaces except inside grouped script blocks like a_{n + 1} or x^(k - 1)."""
    clean = re.sub(r"\s+", " ", _normalize_svg_math(text)).strip()
    if not clean:
        return []
    words, buf, depth_b, depth_p = [], [], 0, 0
    for ch in clean:
        if ch == "{":
            depth_b += 1
        elif ch == "}" and depth_b > 0:
            depth_b -= 1
        elif ch == "(":
            depth_p += 1
        elif ch == ")" and depth_p > 0:
            depth_p -= 1
        if ch == " " and depth_b == 0 and depth_p == 0:
            words.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        words.append("".join(buf))
    return words


def wrap(text: str, width: float, size: float = BODY, bold: bool = False) -> list[str]:
    """Break ``text`` into lines no wider than ``width``; long words split by character."""
    words = _split_wrap_words(text)
    lines, cur = [], ""
    for word in words:
        if not word:
            continue
        trial = (cur + " " + word).strip()
        if text_width(trial, size, bold) <= width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
            cur = ""
        while text_width(word, size, bold) > width and len(word) > 1:
            cut = 1
            while cut < len(word) and text_width(word[:cut + 1], size, bold) <= width:
                cut += 1
            lines.append(word[:cut])
            word = word[cut:]
        cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def node_text(node) -> tuple[str, str]:
    if isinstance(node, dict):
        return str(node.get("label", "")), str(node.get("detail", "") or "")
    return str(node), ""


class Svg:
    """Accumulates SVG elements for one spec; ``finish`` wraps them accessibly."""

    def __init__(self, spec: dict, width: int = WIDTH):
        self.spec, self.width, self.parts = spec, width, []
        raw = json.dumps(spec, sort_keys=True, ensure_ascii=False, default=str)
        slug = re.sub(r"[^a-z0-9]+", "-", str(spec.get("id", "visual")).lower()).strip("-")[:40]
        self.uid = f"lhv-{slug or 'v'}-{hashlib.sha256(raw.encode()).hexdigest()[:6]}"

    @property
    def arrow(self) -> str:
        return f"url(#{self.uid}-a)"

    def add(self, markup: str) -> None:
        self.parts.append(markup)

    def text(self, x, y, lines, *, size=BODY, cls="", anchor="start", lh=None, mono=False):
        """Lines of text whose first baseline is ``y``; returns the block height."""
        lh = lh or round(size * 1.38, 1)
        names = [c for c in cls.split() if c]
        if size != BODY:
            names.append(f"s{int(size)}")
        if mono:
            names.append("mono")
        attr = f' class="{" ".join(names)}"' if names else ""
        anchor_attr = "" if anchor == "start" else f' text-anchor="{anchor}"'
        spans = "".join(
            f'<tspan x="{x:g}" dy="{0 if k == 0 else lh:g}">{_render_svg_line(line, mono=mono)}</tspan>'
            for k, line in enumerate(lines))
        self.add(f'<text x="{x:g}" y="{y:g}"{attr}{anchor_attr}>{spans}</text>')
        return lh * len(lines)

    def rect(self, x, y, w, h, cls="card", rx=10, extra=""):
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{rx:g}" '
                 f'class="{cls}"{extra}/>')

    def line(self, x1, y1, x2, y2, cls="edge", arrow=False, dashed=False):
        classes = cls + (" dash" if dashed else "")
        marker = f' marker-end="{self.arrow}"' if arrow else ""
        self.add(f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" class="{classes}"{marker}/>')

    def path(self, d, cls="edge", arrow=False, dashed=False, extra=""):
        classes = cls + (" dash" if dashed else "")
        marker = f' marker-end="{self.arrow}"' if arrow else ""
        self.add(f'<path d="{d}" class="{classes}"{marker}{extra}/>')

    def badge(self, cx, cy, label, r=14, cls="acc"):
        self.add(f'<circle cx="{cx:g}" cy="{cy:g}" r="{r:g}" class="{cls}"/>')
        self.add(f'<text x="{cx:g}" y="{cy + 5:g}" text-anchor="middle" class="on b s14">'
                 f"{esc(label)}</text>")

    def note(self, y, text) -> float:
        """A small caveat line 10px below ``y``; returns the height used including the gap."""
        lines = wrap(text, self.width - 32, NOTE)
        return 10 + self.text(16, y + 10, lines, size=NOTE, cls="n")

    def finish(self, height: float, defs: str = "") -> str:
        spec = self.spec
        title = str(spec.get("title") or spec.get("kind") or "Diagram")
        desc = str(spec.get("alt_text") or spec.get("caption") or title)
        h = int(round(height))
        marker = (f'<marker id="{self.uid}-a" viewBox="0 0 10 10" refX="9" refY="5" '
                  'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                  '<path d="M0 0L10 5L0 10z" fill="currentColor"/></marker>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" class="lhv lhv-{esc(spec.get("kind", ""))}" '
                f'viewBox="0 0 {self.width} {h}" width="{self.width}" height="{h}" role="img" '
                f'aria-labelledby="{self.uid}-t {self.uid}-d" style="max-width:100%;height:auto">'
                f'<title id="{self.uid}-t">{esc(title)}</title>'
                f'<desc id="{self.uid}-d">{esc(desc)}</desc>'
                f"<defs>{marker}{defs}</defs><style>{STYLE}</style>"
                + "".join(self.parts) + "</svg>")
