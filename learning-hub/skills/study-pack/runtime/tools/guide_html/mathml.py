"""LaTeX subset -> presentation MathML (frozen interface F2). Stdlib only.

``latex_to_mathml(tex, display=False) -> str`` returns one ``<math>`` element whose first
child renders natively in every current browser (MathML Core) and whose ``<annotation>``
keeps the original TeX for copy and search. It raises ``MathError`` for anything outside
the supported subset; callers then show escaped text.

Reuse: the notation normaliser ``normalize_math`` and the symbol tables (Greek, symbols,
functions, n-ary operators, double-struck letters) come read-only from
``tools/math_omml.py``. That module builds Word OMML through python-docx, so it is
imported when python-docx is present and otherwise its pure-text definitions are
compiled from its own source with ``ast`` (no copy of its code lives here).

Supported: numbers, letters, Greek, operators and relations, ``\\frac \\dfrac \\tfrac``,
``\\binom``, ``\\sqrt[n]{}``, sub/superscripts, ``\\sum \\prod \\int \\lim \\max``... with
limits, accents (``\\hat \\bar \\vec \\overline``...), ``\\text \\mathrm \\operatorname``,
``\\mathbb \\mathcal \\mathbf``, ``\\left...\\right``, ``\\big``-family sizes, spacing
commands, ``\\stackrel \\overset \\underset \\xrightarrow``, ``\\not``, ``\\pmod``, and the
environments ``matrix pmatrix bmatrix Bmatrix vmatrix Vmatrix smallmatrix psmallmatrix
cases aligned gathered array``.
"""
from __future__ import annotations

import ast
import html
import unicodedata
from pathlib import Path

__all__ = ["MathError", "latex_to_mathml", "MAX_TEX_CHARS"]

MAX_TEX_CHARS = 20000
MAX_DEPTH = 60
NS = "http://www.w3.org/1998/Math/MathML"
_OMML_NAMES = ("GREEK", "SYMBOLS", "FUNCTIONS", "NARY", "DOUBLE_STRUCK", "PLAIN_CHARS")


class MathError(ValueError):
    """The TeX is outside the supported subset or malformed."""


def _extract_omml_text_api():
    """Compile math_omml's pure-text definitions without importing python-docx."""
    source_path = Path(__file__).resolve().parents[1] / "math_omml.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    keep = [ast.Import(names=[ast.alias(name="re")])]
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id in _OMML_NAMES for t in node.targets):
            keep.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "normalize_math":
            keep.append(node)
    module = ast.Module(body=keep, type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict = {"__name__": "math_omml_text"}
    exec(compile(module, str(source_path), "exec"), namespace)  # noqa: S102 - our own file
    return {name: namespace[name] for name in _OMML_NAMES}, namespace["normalize_math"]


def _load_omml():
    try:
        from tools import math_omml as module  # needs python-docx
    except ImportError:
        return _extract_omml_text_api() + ("ast",)
    return {name: getattr(module, name) for name in _OMML_NAMES}, module.normalize_math, "import"


_TABLES, normalize_math, OMML_SOURCE = _load_omml()
GREEK = _TABLES["GREEK"]
FUNCTIONS = set(_TABLES["FUNCTIONS"]) | {"sup", "inf", "limsup", "liminf", "arg", "deg",
                                         "hom", "ker", "lg", "coth", "Var", "Cov"}
NARY = _TABLES["NARY"]
DOUBLE_STRUCK = _TABLES["DOUBLE_STRUCK"]

# MathML-specific overrides on top of math_omml's SYMBOLS (spacing glyphs, U+2223 for mid).
_EXTRA_SYMBOLS = {
    "nRightarrow": "⇏", "nLeftarrow": "⇍", "nLeftrightarrow": "⇎",
    "mid": "\u2223", "nmid": "\u2224", "sim": "\u223c", "simeq": "\u2243", "cong": "\u2245",
    "perp": "\u22a5", "parallel": "\u2225", "iff": "\u27fa", "implies": "\u27f9",
    "impliedby": "\u27f8", "mapsto": "\u21a6", "gets": "\u2190", "uparrow": "\u2191",
    "downarrow": "\u2193", "updownarrow": "\u2195", "longrightarrow": "\u27f6",
    "longleftarrow": "\u27f5", "longleftrightarrow": "\u27f7", "Longleftrightarrow": "\u27fa",
    "Longrightarrow": "\u27f9", "Longleftarrow": "\u27f8", "leftrightarrow": "\u2194",
    "Leftrightarrow": "\u21d4", "hookrightarrow": "\u21aa", "star": "\u22c6",
    "bullet": "\u2219", "oplus": "\u2295", "otimes": "\u2297", "ominus": "\u2296",
    "odot": "\u2299", "wedge": "\u2227", "vee": "\u2228", "ll": "\u226a", "gg": "\u226b",
    "prec": "\u227a", "succ": "\u227b", "preceq": "\u2aaf", "succeq": "\u2ab0",
    "ni": "\u220b", "owns": "\u220b", "subsetneq": "\u228a", "supsetneq": "\u228b",
    "sqsubseteq": "\u2291", "sqcup": "\u2294", "sqcap": "\u2293", "models": "\u22a8",
    "vdash": "\u22a2", "lnot": "\u00ac", "therefore": "\u2234", "because": "\u2235",
    "langle": "\u27e8", "rangle": "\u27e9", "lfloor": "\u230a", "rfloor": "\u230b",
    "lceil": "\u2308", "rceil": "\u2309", "lbrace": "{", "rbrace": "}",
    "backslash": "\\", "setminus": "\u2216", "smallsetminus": "\u2216", "colon": ":",
    "dagger": "\u2020", "ddagger": "\u2021", "wr": "\u2240", "amalg": "\u2a3f",
    "doteq": "\u2250", "asymp": "\u224d", "lesssim": "\u2272", "gtrsim": "\u2273",
    "lessgtr": "\u2276", "gtrless": "\u2277", "lesseqgtr": "\u22da", "gtreqless": "\u22db",
    "leqslant": "\u2a7d", "geqslant": "\u2a7e", "neq": "\u2260", "ne": "\u2260",
    "to": "\u2192", "vdots": "\u22ee", "ddots": "\u22f1", "cdotp": "\u00b7",
    "lvert": "|", "rvert": "|", "lVert": "\u2016", "rVert": "\u2016", "Vert": "\u2016",
    "triangleq": "\u225c", "circeq": "\u2257", "propto": "\u221d", "complement": "\u2201",
    "searrow": "\u2198", "nearrow": "\u2197", "nwarrow": "\u2196", "swarrow": "\u2199",
}
SYMBOLS = {**{k: v for k, v in _TABLES["SYMBOLS"].items()
              if k not in {"quad", "qquad"}}, **_EXTRA_SYMBOLS}
# Ordinary (identifier-like) symbols render as <mi>, not as spaced operators.
ORDINARY = {"infty": "\u221e", "partial": "\u2202", "nabla": "\u2207", "ell": "\u2113",
            "emptyset": "\u2205", "varnothing": "\u2205", "hbar": "\u210f", "aleph": "\u2135",
            "Re": "\u211c", "Im": "\u2111", "top": "\u22a4", "bot": "\u22a5", "wp": "\u2118",
            "triangle": "\u25b3", "square": "\u25a1", "angle": "\u2220", "degree": "\u00b0",
            "prime": "\u2032", "imath": "\u0131", "jmath": "\u0237", "forall": "\u2200",
            "exists": "\u2203", "nexists": "\u2204", "neg": "\u00ac", "dots": "\u2026",
            "ldots": "\u2026", "cdots": "\u22ef", "vdots": "\u22ee", "ddots": "\u22f1",
            "checkmark": "\u2713", "S": "\u00a7", "P": "\u00b6", "dag": "\u2020"}
SPACES = {",": "0.1667em", ":": "0.2222em", ">": "0.2222em", ";": "0.2778em",
          "!": "-0.1667em", " ": "0.25em", "quad": "1em", "qquad": "2em",
          "thinspace": "0.1667em", "medspace": "0.2222em", "thickspace": "0.2778em",
          "enspace": "0.5em", "negthinspace": "-0.1667em"}
LITERAL_ESCAPES = {"{": "{", "}": "}", "%": "%", "$": "$", "#": "#", "&": "&", "_": "_",
                   "|": "\u2016"}
LIMIT_OPERATORS = {"lim", "limsup", "liminf", "max", "min", "sup", "inf", "argmax",
                   "argmin", "det", "gcd", "Pr"}
INTEGRALS = {"int", "iint", "iiint", "oint"}
# Spacing (non-combining) accent glyphs for <mover>; the flag marks stretchy wide forms.
ACCENT_GLYPHS = {"hat": ("^", False), "widehat": ("^", True), "bar": ("\u00af", False),
                 "overline": ("\u203e", True), "vec": ("\u2192", False),
                 "overrightarrow": ("\u2192", True), "overleftarrow": ("\u2190", True),
                 "tilde": ("\u02dc", False), "widetilde": ("\u02dc", True),
                 "dot": ("\u02d9", False), "ddot": ("\u00a8", False),
                 "check": ("\u02c7", False), "breve": ("\u02d8", False),
                 "acute": ("\u00b4", False), "grave": ("`", False), "mathring": ("\u02da", False)}
BIG_SIZES = {"big": "1.2em", "Big": "1.623em", "bigg": "2.047em", "Bigg": "2.470em"}
DELIMITER_COMMANDS = {"{": "{", "}": "}", "|": "\u2016", "vert": "|", "Vert": "\u2016",
                      "lvert": "|", "rvert": "|", "lVert": "\u2016", "rVert": "\u2016",
                      "langle": "\u27e8", "rangle": "\u27e9", "lfloor": "\u230a",
                      "rfloor": "\u230b", "lceil": "\u2308", "rceil": "\u2309",
                      "lbrace": "{", "rbrace": "}", "backslash": "\\", "uparrow": "\u2191",
                      "downarrow": "\u2193"}



def _esc(text: str) -> str:
    return html.escape(text, quote=False)


def _attr(text: str) -> str:
    return html.escape(text, quote=True)


def _row(items: list[str]) -> str:
    items = [item for item in items if item]
    if len(items) == 1:
        return items[0]
    return "<mrow>" + "".join(items) + "</mrow>"


def _mo(char: str, **attrs) -> str:
    extra = "".join(f' {k.replace("_", "")}="{_attr(str(v))}"' for k, v in attrs.items())
    return f"<mo{extra}>{_esc(char)}</mo>"


def _mi(text: str, normal: bool = False) -> str:
    variant = ' mathvariant="normal"' if normal and len(text) == 1 else ""
    return f"<mi{variant}>{_esc(text)}</mi>"


def _mtext(text: str) -> str:
    # Token whitespace is trimmed by MathML; keep edge spaces visible as NBSP.
    stripped = text.strip(" ")
    lead = "\u00a0" if text[:1] == " " else ""
    trail = "\u00a0" if text[-1:] == " " and stripped else ""
    return f"<mtext>{_esc(lead + stripped + trail)}</mtext>"


def _styled_letters(raw: str, base_upper: int, base_lower: int | None,
                    exceptions: dict[str, str], digits: int | None = None) -> str:
    out = []
    for ch in raw:
        if ch in exceptions:
            out.append(exceptions[ch])
        elif "A" <= ch <= "Z":
            out.append(chr(base_upper + ord(ch) - 65))
        elif "a" <= ch <= "z" and base_lower is not None:
            out.append(chr(base_lower + ord(ch) - 97))
        elif "0" <= ch <= "9" and digits is not None:
            out.append(chr(digits + ord(ch) - 48))
        else:
            out.append(ch)
    return "".join(out)


_SCRIPT_EXC = {"B": "\u212c", "E": "\u2130", "F": "\u2131", "H": "\u210b", "I": "\u2110",
               "L": "\u2112", "M": "\u2133", "R": "\u211b", "e": "\u212f", "g": "\u210a",
               "o": "\u2134"}


class _Unit:
    """One parsed atom: its MathML and how scripts attach (plain/function/nary/limit/int)."""

    __slots__ = ("xml", "kind", "text")

    def __init__(self, xml: str, kind: str = "", text: str = ""):
        self.xml, self.kind, self.text = xml, kind, text


class _Parser:
    def __init__(self, src: str, depth: int = 0):
        if depth > MAX_DEPTH:
            raise MathError("expression nests too deeply")
        self.src, self.pos, self.depth = src, 0, depth

    # -- low-level reading ---------------------------------------------------------
    def _peek(self) -> str:
        return self.src[self.pos] if self.pos < len(self.src) else ""

    def _skip_ws(self) -> None:
        while self.pos < len(self.src) and self.src[self.pos].isspace():
            self.pos += 1

    def _command(self) -> str:
        self.pos += 1  # backslash
        start = self.pos
        while self.pos < len(self.src) and self.src[self.pos].isalpha():
            self.pos += 1
        if self.pos == start:
            if self.pos >= len(self.src):
                raise MathError("trailing backslash")
            self.pos += 1
        return self.src[start:self.pos]

    def _braced_raw(self) -> str:
        self._skip_ws()
        if self._peek() != "{":
            raise MathError("expected a braced argument")
        depth, start = 0, self.pos + 1
        while self.pos < len(self.src):
            ch = self.src[self.pos]
            if ch == "\\":
                self.pos += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    self.pos += 1
                    return self.src[start:self.pos - 1]
            self.pos += 1
        raise MathError("unbalanced {")

    def _sub(self, text: str) -> str:
        return _row(_Parser(text, self.depth + 1).parse())

    def _arg(self) -> str:
        """A required argument: a braced group or one token."""
        self._skip_ws()
        ch = self._peek()
        if not ch:
            raise MathError("missing argument")
        if ch == "{":
            return self._sub(self._braced_raw())
        unit = self._atom()
        if unit is None:
            raise MathError("missing argument")
        return unit.xml

    def _optional_raw(self) -> str | None:
        self._skip_ws()
        if self._peek() != "[":
            return None
        depth, start = 0, self.pos
        while self.pos < len(self.src):
            ch = self.src[self.pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            elif ch == "]" and depth == 0:
                self.pos += 1
                return self.src[start + 1:self.pos - 1]
            self.pos += 1
        raise MathError("unbalanced [")

    # -- sequence ----------------------------------------------------------------------
    def parse(self, stop: str | None = None) -> list[str]:
        out: list[str] = []
        while True:
            self._skip_ws()
            if self.pos >= len(self.src):
                if stop is not None:
                    raise MathError(f"missing {stop}")
                return out
            ch = self.src[self.pos]
            if stop == "}" and ch == "}":
                self.pos += 1
                return out
            if ch == "}":
                raise MathError("unbalanced }")
            if ch == "\\":
                save = self.pos
                name = self._command()
                if stop is not None and name == stop:
                    return out  # the closing command (right / rvert / rVert) is consumed
                if name in {"displaystyle", "textstyle"}:
                    flag = "true" if name == "displaystyle" else "false"
                    rest = self.parse(stop)
                    out.append(f'<mstyle displaystyle="{flag}">{_row(rest)}</mstyle>')
                    return out
                if name == "right":
                    raise MathError("\\right without \\left")
                self.pos = save
            unit = self._atom()
            if unit is not None:
                out.append(self._scripts(unit))

    # -- atoms -------------------------------------------------------------------------
    def _matching_close(self, start: int) -> int | None:
        """Index of the bracket closing src[start] ('(' or '['); intervals may mix ends."""
        opens = {"(": ")", "[": "]", "{": "}"}
        stack, comma, i = [self.src[start]], False, start + 1
        while i < len(self.src):
            ch = self.src[i]
            if ch == "\\":
                i += 2
                continue
            if ch in opens:
                stack.append(ch)
            elif ch == "," and len(stack) == 1:
                comma = True
            elif ch in ")]}":
                if len(stack) == 1:
                    if ch == opens[stack[0]] or (comma and ch in ")]"):
                        return i
                    return None
                if opens[stack[-1]] != ch:
                    return None
                stack.pop()
            i += 1
        return None

    def _matching_bar(self, start: int) -> int | None:
        """Index of the next '|' at the bracket depth of src[start] (a '|'), with something between."""
        depth, i = 0, start + 1
        while i < len(self.src):
            ch = self.src[i]
            if ch == "\\":
                i += 2
                continue
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                if depth == 0:
                    return None
                depth -= 1
            elif ch == "|" and depth == 0:
                return i if self.src[start + 1:i].strip() else None
            i += 1
        return None

    def _atom(self) -> _Unit | None:
        self._skip_ws()
        if self.pos >= len(self.src):
            return None
        ch = self.src[self.pos]
        if ch == "{":
            items = _Parser(self._braced_raw(), self.depth + 1).parse()
            if len(items) == 1 and items[0].startswith("<mo>"):
                items = ['<mo lspace="0" rspace="0">' + items[0][4:]]  # {,} is ordinary
            return _Unit(_row(items) or "<mrow></mrow>")
        if ch in "_^":
            return _Unit("<mrow></mrow>")  # empty base: {}^{14}C
        if ch == "\\":
            return self._command_atom()
        nxt = self.src[self.pos + 1] if self.pos + 1 < len(self.src) else ""
        if ch.isdigit() or (ch == "." and nxt.isdigit()):
            start, dot = self.pos, False
            while self.pos < len(self.src):
                c = self.src[self.pos]
                if c.isdigit():
                    self.pos += 1
                elif c == "." and not dot and self.pos + 1 < len(self.src) \
                        and self.src[self.pos + 1].isdigit():
                    dot = True
                    self.pos += 1
                else:
                    break
            return _Unit(f"<mn>{self.src[start:self.pos]}</mn>")
        if ch in "([":
            close = self._matching_close(self.pos)
            if close is not None:
                inner = self.src[self.pos + 1:close]
                end = self.src[close]
                self.pos = close + 1
                return _Unit("<mrow>" + _mo(ch) + self._sub(inner) + _mo(end) + "</mrow>")
        if ch == "|":
            # R16 H5b: |r| is a fence pair, as \lvert r \rvert is; a bare infix bar was spaced on both
            # sides ("|r |  < 1"). A lone bar (the conditional bar in P(A|B)) stays infix below.
            close = self._matching_bar(self.pos)
            if close is not None:
                inner = self.src[self.pos + 1:close]
                self.pos = close + 1
                return _Unit("<mrow>" + self._fence("|", "prefix") + self._sub(inner)
                             + self._fence("|", "postfix") + "</mrow>")
        self.pos += 1
        if ch.isalpha():
            return _Unit(_mi(ch))
        if ch == "'":
            count = 1
            while self._peek() == "'":
                count += 1
                self.pos += 1
            return _Unit(_mo({1: "\u2032", 2: "\u2033", 3: "\u2034"}.get(count, "\u2032" * count)))
        if ch == "~":
            return _Unit('<mspace width="0.25em"></mspace>')
        if ch == "&":
            raise MathError("& outside an environment")
        if ch == "#":
            raise MathError("# is not mathematics")
        mapped = {"-": "\u2212", "*": "\u2217"}.get(ch, ch)
        if unicodedata.category(ch).startswith(("L", "N")):
            return _Unit(_mi(ch))
        return _Unit(_mo(mapped))

    def _script_arg(self) -> str:
        self._skip_ws()
        ch = self._peek()
        if not ch:
            raise MathError("missing script")
        if ch == "{":
            return self._sub(self._braced_raw())
        if ch == "\\":
            unit = self._command_atom()
            if unit is None:
                raise MathError("missing script")
            return unit.xml
        self.pos += 1
        if ch.isdigit():
            return f"<mn>{ch}</mn>"
        if ch.isalpha():
            return _mi(ch)
        return _mo({"-": "\u2212", "*": "\u2217"}.get(ch, ch))

    def _scripts(self, unit: _Unit) -> str:
        sub = sup = None
        while True:
            save = self.pos
            self._skip_ws()
            ch = self._peek()
            if ch in ("_", "^") and ch:
                self.pos += 1
                value = self._script_arg()
                if ch == "_":
                    sub = value
                else:
                    sup = value
                continue
            if ch == "\\" and self.src.startswith(("\\limits", "\\nolimits"), self.pos):
                self._command()
                continue
            self.pos = save
            break
        base, kind = unit.xml, unit.kind
        if kind in ("nary", "limit") and (sub or sup):
            if kind == "limit":
                base = f'<mo movablelimits="true" form="prefix">{_esc(unit.text)}</mo>'
            if sub and sup:
                xml = f"<munderover>{base}{sub}{sup}</munderover>"
            elif sub:
                xml = f"<munder>{base}{sub}</munder>"
            else:
                xml = f"<mover>{base}{sup}</mover>"
        elif sub and sup:
            xml = f"<msubsup>{base}{sub}{sup}</msubsup>"
        elif sub:
            xml = f"<msub>{base}{sub}</msub>"
        elif sup:
            xml = f"<msup>{base}{sup}</msup>"
        else:
            xml = base
        if kind in ("function", "limit"):
            xml += "<mo>&#x2061;</mo>"  # invisible function application
        return xml


    # -- commands ------------------------------------------------------------------------
    def _delimiter_token(self) -> str:
        """Read the delimiter after \\left, \\right, \\middle or \\big: '' for '.'."""
        self._skip_ws()
        ch = self._peek()
        if not ch:
            raise MathError("missing delimiter")
        if ch == "\\":
            name = self._command()
            if name in DELIMITER_COMMANDS:
                return DELIMITER_COMMANDS[name]
            raise MathError(f"unsupported delimiter \\{name}")
        self.pos += 1
        if ch == ".":
            return ""
        if ch in "()[]|/<>":
            return {"<": "\u27e8", ">": "\u27e9"}.get(ch, ch)
        raise MathError(f"unsupported delimiter {ch}")

    def _fence(self, char: str, form: str) -> str:
        if not char:
            return ""
        return _mo(char, fence="true", stretchy="true", symmetric="true", form=form)

    def _command_atom(self) -> _Unit | None:
        name = self._command()
        if name in SPACES:
            return _Unit(f'<mspace width="{SPACES[name]}"></mspace>')
        if len(name) == 1 and name in LITERAL_ESCAPES:
            return _Unit(_mo(LITERAL_ESCAPES[name]))
        if name == "\\":
            raise MathError("line break outside an environment")
        if name in GREEK:
            return _Unit(_mi(GREEK[name], normal=name[:1].isupper()))
        if name in ORDINARY:
            return _Unit(_mi(ORDINARY[name]))
        if name in {"lvert", "lVert"}:
            closer = "rvert" if name == "lvert" else "rVert"
            bar = DELIMITER_COMMANDS[name]
            inner = self.parse(closer)
            return _Unit("<mrow>" + self._fence(bar, "prefix") + _row(inner)
                         + self._fence(bar, "postfix") + "</mrow>")
        if name == "lim" or name in FUNCTIONS:
            kind = "limit" if name in LIMIT_OPERATORS or name == "lim" else "function"
            return _Unit(_mi(name), kind, name)
        if name in NARY:
            kind = "int" if name in INTEGRALS else "nary"
            return _Unit(_mo(NARY[name], largeop="true"), kind)
        if name in SYMBOLS:
            char = SYMBOLS[name]
            if name == "mid":
                return _Unit(_mo(char, lspace="0.2778em", rspace="0.2778em"))
            return _Unit(_mo(char))
        if name in {"frac", "dfrac", "tfrac", "cfrac"}:
            num, den = self._arg(), self._arg()
            xml = f"<mfrac>{num}{den}</mfrac>"
            if name in {"dfrac", "cfrac"}:
                xml = f'<mstyle displaystyle="true">{xml}</mstyle>'
            elif name == "tfrac":
                xml = f'<mstyle displaystyle="false">{xml}</mstyle>'
            return _Unit(xml)
        if name in {"binom", "dbinom", "tbinom"}:
            top, bottom = self._arg(), self._arg()
            xml = ("<mrow>" + _mo("(") + f'<mfrac linethickness="0">{top}{bottom}</mfrac>'
                   + _mo(")") + "</mrow>")
            if name == "dbinom":
                xml = f'<mstyle displaystyle="true">{xml}</mstyle>'
            return _Unit(xml)
        if name == "sqrt":
            degree = self._optional_raw()
            body = self._arg()
            if degree:
                return _Unit(f"<mroot>{body}{self._sub(degree)}</mroot>")
            return _Unit(f"<msqrt>{body}</msqrt>")
        if name in ACCENT_GLYPHS:
            glyph, wide = ACCENT_GLYPHS[name]
            body = self._arg()
            stretch = "true" if wide else "false"
            return _Unit(f'<mover accent="true">{body}'
                         f'{_mo(glyph, stretchy=stretch)}</mover>')
        if name in {"underline", "underbar"}:
            body = self._arg()
            return _Unit(f'<munder accentunder="true">{body}{_mo("_", stretchy="true")}</munder>')
        if name in {"text", "textrm", "textit", "textbf", "textsf", "texttt", "textnormal",
                    "mbox", "hbox", "textup"}:
            raw = self._braced_raw()
            for src, dst in (("\\%", "%"), ("\\&", "&"), ("\\$", "$"), ("\\#", "#"),
                             ("\\_", "_"), ("\\{", "{"), ("\\}", "}"), ("\\,", "\u2009"),
                             ("\\ ", " "), ("~", "\u00a0")):
                raw = raw.replace(src, dst)
            if "\\" in raw:
                raise MathError("unsupported command inside \\text")
            return _Unit(_mtext(raw))
        if name in {"mathrm", "operatorname", "mathup", "rm"}:
            raw = self._braced_raw() if name != "rm" else ""
            if raw and "\\" not in raw and "{" not in raw and "_" not in raw and "^" not in raw:
                text = raw.replace(" ", "")
                xml = _mi(text, normal=True)
            else:
                xml = self._sub(raw)
            if name == "operatorname":
                return _Unit(xml, "function", raw)
            return _Unit(xml)
        if name in {"mathbb", "Bbb"}:
            raw = self._braced_raw()
            return _Unit(_mi("".join(DOUBLE_STRUCK.get(ch, ch) for ch in raw)))
        if name in {"mathcal", "mathscr"}:
            raw = self._braced_raw()
            return _Unit(_mi(_styled_letters(raw, 0x1D49C, 0x1D4B6, _SCRIPT_EXC)))
        if name in {"mathbf", "bf"}:
            raw = self._braced_raw()
            if raw.isalnum():
                return _Unit(_mi(_styled_letters(raw, 0x1D400, 0x1D41A, {}, 0x1D7CE)))
            return _Unit(self._sub(raw))
        if name in {"boldsymbol", "bm"}:
            raw = self._braced_raw()
            if raw.isalpha() and raw.isascii():
                return _Unit(_mi(_styled_letters(raw, 0x1D468, 0x1D482, {})))
            return _Unit(self._sub(raw))
        if name in {"mathit", "mathsf", "mathtt", "mathnormal", "mathsfit"}:
            return _Unit(self._arg())
        return self._structure_atom(name)

    def _structure_atom(self, name: str) -> _Unit | None:
        if name == "left":
            opener = self._delimiter_token()
            inner = self.parse("right")
            closer = self._delimiter_token()
            return _Unit("<mrow>" + self._fence(opener, "prefix") + "".join(inner)
                         + self._fence(closer, "postfix") + "</mrow>")
        if name == "middle":
            return _Unit(_mo(self._delimiter_token(), stretchy="true", lspace="0.1667em",
                             rspace="0.1667em"))
        base = name.rstrip("lrm") if name.rstrip("lrm") in BIG_SIZES else name
        if base in BIG_SIZES:
            size = BIG_SIZES[base]
            char = self._delimiter_token()
            return _Unit(_mo(char, stretchy="true", symmetric="true", minsize=size,
                             maxsize=size) if char else "")
        if name in {"stackrel", "overset"}:
            top, body = self._arg(), self._arg()
            return _Unit(f"<mover>{body}{top}</mover>")
        if name == "underset":
            bottom, body = self._arg(), self._arg()
            return _Unit(f"<munder>{body}{bottom}</munder>")
        if name == "underbrace":
            body = self._arg()
            return _Unit(f'<munder accentunder="true">{body}{_mo("\u23df", stretchy="true")}</munder>', kind="nary")
        if name == "overbrace":
            body = self._arg()
            return _Unit(f'<mover accent="true">{body}{_mo("\u23de", stretchy="true")}</mover>', kind="nary")
        if name in {"xrightarrow", "xleftarrow"}:
            below = self._optional_raw()
            above = self._arg()
            arrow = _mo("\u2192" if name == "xrightarrow" else "\u2190", stretchy="true")
            if below:
                return _Unit(f"<munderover>{arrow}{self._sub(below)}{above}</munderover>")
            return _Unit(f"<mover>{arrow}{above}</mover>")
        if name == "not":
            self._skip_ws()
            if self.src.startswith("\\in", self.pos) and not self.src[self.pos + 3:self.pos + 4].isalpha():
                self.pos += 3
                return _Unit(_mo("\u2209"))
            if self._peek() == "=":
                self.pos += 1
                return _Unit(_mo("\u2260"))
            unit = self._atom()
            if unit is None or not unit.xml.startswith("<mo"):
                raise MathError("\\not needs a relation")
            return _Unit(unit.xml.replace("</mo>", "\u0338</mo>", 1))
        if name in {"pmod", "bmod", "mod"}:
            if name == "bmod":
                return _Unit(_mo("mod", lspace="0.2222em", rspace="0.2222em"))
            body = self._arg()
            space = '<mspace width="1em"></mspace>' if name == "pmod" else '<mspace width="0.5em"></mspace>'
            inner = _mi("mod") + '<mspace width="0.3333em"></mspace>' + body
            if name == "pmod":
                inner = _mo("(") + inner + _mo(")")
            return _Unit("<mrow>" + space + inner + "</mrow>")
        if name == "begin":
            return self._environment()
        if name == "end":
            raise MathError("\\end without \\begin")
        if name in {"limits", "nolimits", "nonumber", "notag", "allowbreak"}:
            return None
        if name in {"phantom", "hphantom", "vphantom"}:
            return _Unit(f"<mphantom>{self._arg()}</mphantom>")
        if name == "color":
            self._braced_raw()
            return None
        if name == "textcolor":
            self._braced_raw()
            return _Unit(self._arg())
        if name == "boxed":
            return _Unit(f'<mrow style="border:1px solid;padding:0.15em 0.3em">{self._arg()}</mrow>')
        raise MathError(f"unsupported command \\{name}")

    # -- environments ----------------------------------------------------------------------
    def _environment_body(self, env: str) -> str:
        depth, i = 1, self.pos
        while i < len(self.src):
            if self.src.startswith("\\begin{", i):
                depth += 1
                i += 7
                continue
            if self.src.startswith("\\end{", i):
                depth -= 1
                if depth == 0:
                    close = self.src.find("}", i)
                    if close < 0 or self.src[i + 5:close].strip() != env:
                        raise MathError(f"\\begin{{{env}}} closed by a different \\end")
                    body = self.src[self.pos:i]
                    self.pos = close + 1
                    return body
                i += 5
                continue
            if self.src[i] == "\\":
                i += 2
                continue
            i += 1
        raise MathError(f"missing \\end{{{env}}}")

    @staticmethod
    def _split_cells(body: str) -> list[list[str]]:
        rows, cells, cur, depth, i = [], [], [], 0, 0
        while i < len(body):
            if body.startswith("\\begin{", i):
                depth += 1
            elif body.startswith("\\end{", i):
                depth -= 1
            ch = body[i]
            if ch == "\\" and i + 1 < len(body):
                if body[i + 1] == "\\" and depth == 0:
                    cells.append("".join(cur))
                    rows.append(cells)
                    cells, cur = [], []
                    i += 2
                    while i < len(body) and body[i].isspace():
                        i += 1
                    if i < len(body) and body[i] == "[":  # \\[2pt] row spacing
                        end = body.find("]", i)
                        i = end + 1 if end > 0 else i
                    continue
                cur.append(body[i:i + 2])
                i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            if ch == "&" and depth == 0:
                cells.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
            i += 1
        cells.append("".join(cur))
        rows.append(cells)
        cleaned = []
        for row in rows:
            row = [cell.replace("\\hline", "") for cell in row]
            if any(cell.strip() for cell in row):
                cleaned.append(row)
        return cleaned

    def _environment(self) -> _Unit:
        env = self._braced_raw().strip()
        spec = ""
        if env == "array":
            spec = self._braced_raw()
        known = {"matrix", "pmatrix", "bmatrix", "Bmatrix", "vmatrix", "Vmatrix",
                 "smallmatrix", "psmallmatrix", "bsmallmatrix", "cases", "dcases",
                 "aligned", "aligned*", "align", "align*", "alignedat", "gathered", "gathered*", "gather", "gather*",
                 "equation", "equation*", "split", "array", "eqnarray", "eqnarray*"}
        if env not in known:
            raise MathError(f"unsupported environment {env}")
        rows = self._split_cells(self._environment_body(env))
        if env in {"cases", "dcases"}:
            aligns = ["left", "left"]
        elif env in {"aligned", "aligned*", "align", "align*", "alignedat", "split", "eqnarray", "eqnarray*"}:
            aligns = ["right", "left"] * 8
        elif env == "array":
            aligns = [{"l": "left", "r": "right", "c": "center"}[c] for c in spec if c in "lrc"]
        else:
            aligns = ["center"]
        out = []
        for row in rows:
            tds = []
            for col, cell in enumerate(row):
                align = aligns[col] if col < len(aligns) else aligns[-1]
                style = "" if align == "center" else f' style="text-align:{align}"'
                tds.append(f"<mtd{style}>{self._sub(cell.strip())}</mtd>")
            out.append("<mtr>" + "".join(tds) + "</mtr>")
        display = ' displaystyle="true"' if env in {"dcases", "aligned", "aligned*", "align", "align*",
                                                     "gathered", "gathered*", "gather", "gather*",
                                                     "equation", "equation*", "split"} else ""
        table_class = ' class="md-math-cases"' if env in {"cases", "dcases"} else ""
        table = f"<mtable{table_class}{display}>" + "".join(out) + "</mtable>"
        if env.endswith("smallmatrix"):
            table = f'<mstyle scriptlevel="1">{table}</mstyle>'
        fences = {"pmatrix": ("(", ")"), "psmallmatrix": ("(", ")"), "bmatrix": ("[", "]"),
                  "bsmallmatrix": ("[", "]"), "Bmatrix": ("{", "}"), "vmatrix": ("|", "|"),
                  "Vmatrix": ("\u2016", "\u2016"), "cases": ("{", ""), "dcases": ("{", "")}
        if env in fences:
            left, right = fences[env]
            table = ("<mrow>" + self._fence(left, "prefix") + table
                     + self._fence(right, "postfix") + "</mrow>")
        return _Unit(table)


def latex_to_mathml(tex: str, display: bool = False) -> str:
    """Render one TeX formula (without ``$`` delimiters) as a ``<math>`` element."""
    if not isinstance(tex, str):
        raise MathError("TeX must be text")
    source = tex.strip()
    if not source:
        raise MathError("empty formula")
    if len(source) > MAX_TEX_CHARS:
        raise MathError(f"formula longer than {MAX_TEX_CHARS} characters")
    try:
        normalized = normalize_math(source)
    except Exception as exc:  # the normaliser is tolerant; anything else is a bug report
        raise MathError(f"could not normalise: {exc}") from exc
    try:
        items = _Parser(normalized).parse()
    except RecursionError as exc:
        raise MathError("expression nests too deeply") from exc
    block = ' display="block"' if display else ""
    return (f'<math xmlns="{NS}"{block}><semantics><mrow>{"".join(items)}</mrow>'
            f'<annotation encoding="application/x-tex">{_esc(source)}</annotation>'
            "</semantics></math>")
