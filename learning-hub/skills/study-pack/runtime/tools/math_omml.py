#!/usr/bin/env python3
"""Small, dependency-free LaTeX subset renderer for native Word equations.

The course harness uses this module to create Office Math Markup Language (OMML)
objects.  It intentionally supports the notation used in university mathematics,
statistics, physics, and quantitative computing materials without requiring a
system Pandoc or a Microsoft Office stylesheet.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable

try:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
except ImportError:
    OxmlElement = qn = None


GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "epsilon": "ε", "varepsilon": "ϵ", "zeta": "ζ", "eta": "η",
    "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "omicron": "ο",
    "pi": "π", "varpi": "ϖ", "rho": "ρ", "varrho": "ϱ", "sigma": "σ",
    "varsigma": "ς", "tau": "τ", "upsilon": "υ", "phi": "φ",
    "varphi": "ϕ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Upsilon": "Υ",
    "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}

SYMBOLS = {
    "infty": "∞", "partial": "∂", "nabla": "∇", "ell": "ℓ",
    "pm": "±", "mp": "∓", "times": "×", "cdot": "·", "div": "÷",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠",
    "neq": "≠", "approx": "≈", "equiv": "≡", "propto": "∝",
    "to": "→", "rightarrow": "→", "leftarrow": "←",
    "Rightarrow": "⇒", "Leftarrow": "⇐", "leftrightarrow": "↔",
    "Longrightarrow": "⇒", "Longleftarrow": "⇐",
    "Leftrightarrow": "⇔", "Longleftrightarrow": "⇔",
    "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆",
    "setminus": "∖",
    "supset": "⊃", "supseteq": "⊇", "cup": "∪", "cap": "∩",
    "forall": "∀", "exists": "∃", "neg": "¬", "land": "∧", "lor": "∨",
    "mid": "|", "vert": "|", "lvert": "|", "rvert": "|",
    "Vert": "‖", "lVert": "‖", "rVert": "‖", "angle": "∠",
    "circ": "∘", "degree": "°", "prime": "′", "ast": "∗",
    "cdots": "⋯", "ldots": "…", "dots": "…",
    "quad": "  ", "qquad": "    ", "colon": ":",
}

FUNCTIONS = {
    "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos",
    "arctan", "sinh", "cosh", "tanh", "ln", "log", "exp", "min",
    "max", "argmin", "argmax", "det", "dim", "gcd", "Pr",
}

NARY = {"int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮", "sum": "∑",
        "prod": "∏", "coprod": "∐", "bigcup": "⋃", "bigcap": "⋂"}
ACCENTS = {
    "hat": "̂", "widehat": "̂", "bar": "̅", "overline": "̅", "vec": "⃗",
    "overrightarrow": "⃗", "overleftarrow": "⃖", "tilde": "̃", "widetilde": "̃",
    "dot": "̇", "ddot": "̈", "check": "̌", "breve": "̆",
}

DOUBLE_STRUCK = {
    "A": "𝔸", "B": "𝔹", "C": "ℂ", "D": "𝔻", "E": "𝔼", "F": "𝔽",
    "G": "𝔾", "H": "ℍ", "I": "𝕀", "J": "𝕁", "K": "𝕂", "L": "𝕃",
    "M": "𝕄", "N": "ℕ", "O": "𝕆", "P": "ℙ", "Q": "ℚ", "R": "ℝ",
    "S": "𝕊", "T": "𝕋", "U": "𝕌", "V": "𝕍", "W": "𝕎", "X": "𝕏",
    "Y": "𝕐", "Z": "ℤ",
}

# Operators and visible delimiters must use upright math styling.  In particular,
# LibreOffice is far less forgiving than Word when relation symbols are emitted as
# italic variable runs; treating them as plain operators avoids red replacement
# glyphs in converted PDFs.
PLAIN_CHARS = set("=+-*/<>≤≥≠≈≡→←⇒⇐⇔∈∉∪∩:;,!?()[]{}|")


def _math_run(text: str, *, plain: bool = False, size_half_points: int = 24,
              color: str = "243447"):
    run = OxmlElement("m:r")
    if plain:
        math_rpr = OxmlElement("m:rPr")
        style = OxmlElement("m:sty")
        style.set(qn("m:val"), "p")
        math_rpr.append(style)
        run.append(math_rpr)
    word_rpr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Cambria Math")
    fonts.set(qn("w:hAnsi"), "Cambria Math")
    word_rpr.append(fonts)
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), str(size_half_points))
    word_rpr.append(size)
    size_cs = OxmlElement("w:szCs")
    size_cs.set(qn("w:val"), str(size_half_points))
    word_rpr.append(size_cs)
    shade = OxmlElement("w:color")
    shade.set(qn("w:val"), color)
    word_rpr.append(shade)
    run.append(word_rpr)
    text_node = OxmlElement("m:t")
    text_node.text = text
    run.append(text_node)
    return run


def _container(tag: str, child_tag: str, children: Iterable):
    node = OxmlElement(tag)
    child = OxmlElement(child_tag)
    for item in children:
        child.append(item)
    node.append(child)
    return node


def _script(base: list, sub: list | None, sup: list | None):
    if sub is not None and sup is not None:
        node = OxmlElement("m:sSubSup")
        node.append(OxmlElement("m:sSubSupPr"))
        names = (("m:e", base), ("m:sub", sub), ("m:sup", sup))
    elif sub is not None:
        node = OxmlElement("m:sSub")
        node.append(OxmlElement("m:sSubPr"))
        names = (("m:e", base), ("m:sub", sub))
    elif sup is not None:
        node = OxmlElement("m:sSup")
        node.append(OxmlElement("m:sSupPr"))
        names = (("m:e", base), ("m:sup", sup))
    else:
        return base
    for tag, values in names:
        part = OxmlElement(tag)
        for value in values:
            part.append(value)
        node.append(part)
    return [node]


def _fraction(num: list, den: list):
    node = OxmlElement("m:f")
    props = OxmlElement("m:fPr")
    frac_type = OxmlElement("m:type")
    frac_type.set(qn("m:val"), "bar")
    props.append(frac_type)
    node.append(props)
    for tag, values in (("m:num", num), ("m:den", den)):
        part = OxmlElement(tag)
        for value in values:
            part.append(value)
        node.append(part)
    return node


def _binom(top: list, bottom: list):
    """A binomial coefficient: parentheses around a bar-less stacked fraction."""
    frac = OxmlElement("m:f")
    props = OxmlElement("m:fPr")
    frac_type = OxmlElement("m:type")
    frac_type.set(qn("m:val"), "noBar")
    props.append(frac_type)
    frac.append(props)
    for tag, values in (("m:num", top), ("m:den", bottom)):
        part = OxmlElement(tag)
        for value in values:
            part.append(value)
        frac.append(part)
    return _delimiter([frac], "(", ")")


def _radical(content: list, degree: list | None):
    node = OxmlElement("m:rad")
    props = OxmlElement("m:radPr")
    if not degree:
        hide = OxmlElement("m:degHide")
        hide.set(qn("m:val"), "1")
        props.append(hide)
    node.append(props)
    deg = OxmlElement("m:deg")
    for value in degree or []:
        deg.append(value)
    node.append(deg)
    body = OxmlElement("m:e")
    for value in content:
        body.append(value)
    node.append(body)
    return node


def _accent(content: list, char: str):
    node = OxmlElement("m:acc")
    props = OxmlElement("m:accPr")
    marker = OxmlElement("m:chr")
    marker.set(qn("m:val"), char)
    props.append(marker)
    node.append(props)
    body = OxmlElement("m:e")
    for value in content:
        body.append(value)
    node.append(body)
    return node


def _delimiter(content: list, begin: str, end: str):
    node = OxmlElement("m:d")
    props = OxmlElement("m:dPr")
    left = OxmlElement("m:begChr")
    left.set(qn("m:val"), begin)
    right = OxmlElement("m:endChr")
    right.set(qn("m:val"), end)
    props.extend((left, right))
    node.append(props)
    body = OxmlElement("m:e")
    for value in content:
        body.append(value)
    node.append(body)
    return node


def _matrix(rows: list[list[list]], begin: str | None, end: str | None):
    matrix = OxmlElement("m:m")
    for row_values in rows:
        row = OxmlElement("m:mr")
        for cell_values in row_values:
            cell = OxmlElement("m:e")
            for value in cell_values:
                cell.append(value)
            row.append(cell)
        matrix.append(row)
    if begin is None:
        return matrix
    return _delimiter([matrix], begin, end or "")


@dataclass
class _Atom:
    nodes: list
    kind: str = ""


class LatexParser:
    def __init__(self, source: str, *, size_half_points: int = 24,
                 color: str = "243447"):
        self.source = source
        self.pos = 0
        self.size_half_points = size_half_points
        self.color = color

    def run(self, text: str, *, plain: bool = False):
        return _math_run(
            text,
            plain=plain,
            size_half_points=self.size_half_points,
            color=self.color,
        )

    def parse(self, stop: str | None = None) -> list:
        output = []
        while self.pos < len(self.source):
            if stop and self.source.startswith(stop, self.pos):
                self.pos += len(stop)
                break
            char = self.source[self.pos]
            if char == "}":
                if stop == "}":
                    self.pos += 1
                    break
                # A stray closing brace at the top level (or inside a non-brace stop
                # context): render it literally and keep going, rather than silently
                # dropping the rest of the expression.
                self.pos += 1
                output.append(self.run("}", plain=True))
                continue
            atom = self._atom()
            if atom.nodes:
                output.extend(self._with_scripts(atom))
        return output

    def _skip_spaces(self):
        while self.pos < len(self.source) and self.source[self.pos].isspace():
            self.pos += 1

    def _read_command(self) -> str:
        self.pos += 1
        start = self.pos
        while self.pos < len(self.source) and self.source[self.pos].isalpha():
            self.pos += 1
        if start == self.pos and self.pos < len(self.source):
            self.pos += 1
        return self.source[start:self.pos]

    def _read_braced_raw(self) -> str:
        self._skip_spaces()
        if self.pos >= len(self.source) or self.source[self.pos] != "{":
            return ""
        self.pos += 1
        start = self.pos
        depth = 1
        while self.pos < len(self.source) and depth:
            char = self.source[self.pos]
            if char == "{" and (self.pos == 0 or self.source[self.pos - 1] != "\\"):
                depth += 1
            elif char == "}" and (self.pos == 0 or self.source[self.pos - 1] != "\\"):
                depth -= 1
                if depth == 0:
                    raw = self.source[start:self.pos]
                    self.pos += 1
                    return raw
            self.pos += 1
        return self.source[start:self.pos]

    def _group(self) -> list:
        self._skip_spaces()
        if self.pos < len(self.source) and self.source[self.pos] == "{":
            self.pos += 1
            return self.parse("}")
        if self.pos < len(self.source):
            atom = self._atom()
            return self._with_scripts(atom)
        return []

    def _optional_group(self, begin: str, end: str) -> list | None:
        self._skip_spaces()
        if self.pos >= len(self.source) or self.source[self.pos] != begin:
            return None
        self.pos += 1
        return self.parse(end)

    def _visible_delimiter_match(self, start: int) -> tuple[int, str] | None:
        """Find a balanced visible group, including mixed interval endpoints.

        OMML supports a delimiter object whose beginning and ending characters
        differ, which is exactly what mathematical intervals require: ``(a,b]``
        and ``[a,b)``.  Emitting unmatched bracket runs makes LibreOffice show red
        replacement glyphs, so top-level mixed endpoints are accepted only when a
        comma has identified interval/tuple notation.  Nested groups still require
        strict matching.
        """
        if start >= len(self.source) or self.source[start] not in "([":
            return None
        opens = {"(": ")", "[": "]"}
        closes = {")": "(", "]": "["}
        stack = [self.source[start]]
        top_level_comma = False
        escaped = False
        for idx in range(start + 1, len(self.source)):
            char = self.source[idx]
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char in opens:
                stack.append(char)
                continue
            if char == "," and len(stack) == 1:
                top_level_comma = True
                continue
            if char not in closes:
                continue
            if len(stack) > 1:
                if stack[-1] != closes[char]:
                    return None
                stack.pop()
                continue
            expected = opens[stack[-1]]
            if char == expected or top_level_comma:
                return idx, char
            return None
        return None

    def _matching_bare_bar(self) -> bool:
        # A conditional bar in P(A|B) cannot pair across the closing parenthesis
        # with a later P(C|D). Nested groups inside |(x+1)| remain supported.
        stack = []
        pairs = {"(": ")", "[": "]", "{": "}"}
        escaped = False
        for char in self.source[self.pos + 1:]:
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
            elif char in pairs:
                stack.append(pairs[char])
            elif char in ")]}":
                if not stack or stack.pop() != char:
                    return False
            elif char == "|" and not stack:
                return True
        return False

    def _matrix_atom(self) -> _Atom:
        env = self._read_braced_raw()
        end_token = f"\\end{{{env}}}"
        end_at = self.source.find(end_token, self.pos)
        if end_at < 0:
            body = self.source[self.pos:]
            self.pos = len(self.source)
        else:
            body = self.source[self.pos:end_at]
            self.pos = end_at + len(end_token)
        row_texts = re.split(r"\\\\", body)
        rows = []
        for row_text in row_texts:
            if not row_text.strip():
                continue
            cells = []
            for cell_text in row_text.split("&"):
                cells.append(
                    LatexParser(
                        cell_text.strip(),
                        size_half_points=self.size_half_points,
                        color=self.color,
                    ).parse()
                )
            rows.append(cells)
        delimiters = {
            "pmatrix": ("(", ")"),
            "bmatrix": ("[", "]"),
            "Bmatrix": ("{", "}"),
            "vmatrix": ("|", "|"),
            "Vmatrix": ("‖", "‖"),
            "cases": ("{", ""),
            "matrix": (None, None),
        }
        begin, end = delimiters.get(env, (None, None))
        return _Atom([_matrix(rows, begin, end)])

    def _atom(self) -> _Atom:
        if self.pos >= len(self.source):
            return _Atom([])
        char = self.source[self.pos]
        if char.isspace():
            self._skip_spaces()
            return _Atom([self.run(" ", plain=True)])
        if char == "{":
            self.pos += 1
            return _Atom(self.parse("}"))
        if char in "([":
            match = self._visible_delimiter_match(self.pos)
            # Treat a visible group as one mathematical atom so a following script
            # applies to the complete expression.  Mixed interval endpoints become
            # a valid OMML delimiter object rather than unmatched bracket runs.
            if match is not None:
                _, closing = match
                self.pos += 1
                return _Atom([_delimiter(self.parse(closing), char, closing)], "delimiter")
        if char == "|":
            # A paired plain bar is an absolute-value delimiter.  A lone bar is
            # retained as an upright relation symbol (for set-builder notation,
            # divisibility, or imperfect source text).
            if self._matching_bare_bar():
                self.pos += 1
                return _Atom([_delimiter(self.parse("|"), "|", "|")])
            self.pos += 1
            return _Atom([self.run("|", plain=True)])
        if char == "\\":
            command = self._read_command()
            if command in GREEK:
                return _Atom([self.run(GREEK[command])])
            if command in {"lvert", "lVert"}:
                end_command = "rvert" if command == "lvert" else "rVert"
                end_token = "\\" + end_command
                begin = "|" if command == "lvert" else "‖"
                if self.source.find(end_token, self.pos) >= 0:
                    self._skip_spaces()
                    return _Atom([_delimiter(self.parse(end_token), begin, begin)])
                return _Atom([self.run(begin, plain=True)])
            if command in {"rvert", "rVert"}:
                return _Atom([self.run("|" if command == "rvert" else "‖", plain=True)])
            if command in SYMBOLS:
                return _Atom([self.run(SYMBOLS[command], plain=True)])
            if command in FUNCTIONS:
                return _Atom([self.run(command, plain=True)], "function")
            if command in NARY:
                return _Atom([self.run(NARY[command], plain=True)], "nary")
            if command == "lim":
                return _Atom([self.run("lim", plain=True)], "lim")
            if command in {"frac", "dfrac", "tfrac"}:
                return _Atom([_fraction(self._group(), self._group())])
            if command in {"binom", "dbinom", "tbinom", "choose"}:
                return _Atom([_binom(self._group(), self._group())])
            if command == "sqrt":
                degree = self._optional_group("[", "]")
                return _Atom([_radical(self._group(), degree)])
            if command in ACCENTS:
                return _Atom([_accent(self._group(), ACCENTS[command])])
            if command in {"text", "textrm", "mathrm", "operatorname"}:
                return _Atom([self.run(self._read_braced_raw(), plain=True)])
            if command in {"mathbf", "mathit"}:
                return _Atom(self._group())
            if command == "mathbb":
                raw = self._read_braced_raw()
                text = "".join(DOUBLE_STRUCK.get(ch, ch) for ch in raw)
                return _Atom([self.run(text, plain=True)])
            if command in {"left", "right"}:
                self._skip_spaces()
                if self.pos < len(self.source):
                    if self.source[self.pos] == "\\":
                        delimiter = self._read_command()
                        value = SYMBOLS.get(delimiter, GREEK.get(delimiter, delimiter))
                    else:
                        value = self.source[self.pos]
                        self.pos += 1
                    if value == ".":
                        return _Atom([])
                    return _Atom([self.run(value, plain=True)])
                return _Atom([])
            if command == "begin":
                return self._matrix_atom()
            if command in {",", ";", ":", "!"}:
                return _Atom([self.run(" ", plain=True)])
            return _Atom([self.run(command, plain=True)])
        if char in "_^":
            self.pos += 1
            return _Atom([self.run(char, plain=True)])
        # Tokenize ordinary mathematical text into true atoms.  Scripts in OMML
        # attach to the immediately preceding atom, so a run such as ``=e`` or
        # ``+x`` must never be emitted as one node: otherwise ``=e^x`` becomes
        # the malformed structure ``(=e)^x`` and LibreOffice renders a red
        # placeholder.  Numbers may stay together; variables and operators are
        # emitted separately.
        if char.isdigit() or (char == "." and self.pos + 1 < len(self.source)
                              and self.source[self.pos + 1].isdigit()):
            start = self.pos
            saw_dot = False
            while self.pos < len(self.source):
                value = self.source[self.pos]
                if value.isdigit():
                    self.pos += 1
                    continue
                if value == "." and not saw_dot:
                    saw_dot = True
                    self.pos += 1
                    continue
                break
            return _Atom([self.run(self.source[start:self.pos], plain=True)])
        self.pos += 1
        return _Atom([self.run(char, plain=char in PLAIN_CHARS)])

    def _script_value(self) -> list:
        self._skip_spaces()
        if self.pos < len(self.source) and self.source[self.pos] == "{":
            self.pos += 1
            return self.parse("}")
        if self.pos < len(self.source):
            if self.source[self.pos] == "\\":
                atom = self._atom()
                return self._with_scripts(atom)
            value = self.source[self.pos]
            self.pos += 1
            return [self.run(value)]
        return []

    def _with_scripts(self, atom: _Atom) -> list:
        sub = None
        sup = None
        while self.pos < len(self.source) and self.source[self.pos] in "_^":
            marker = self.source[self.pos]
            self.pos += 1
            value = self._script_value()
            if marker == "_":
                sub = value
            else:
                sup = value
        if atom.kind == "lim" and sub is not None and sup is None:
            node = OxmlElement("m:limLow")
            node.append(OxmlElement("m:limLowPr"))
            base = OxmlElement("m:e")
            for value in atom.nodes:
                base.append(value)
            limit = OxmlElement("m:lim")
            for value in sub:
                limit.append(value)
            node.extend((base, limit))
            return [node]
        return _script(atom.nodes, sub, sup)


def normalize_math(source: str) -> str:
    """Normalize legacy course-package notation into the supported LaTeX subset."""
    from tools.math_literal_guard import protect_literals
    text, literal_blocks = protect_literals(str(source).strip())
    if text.startswith("$$") and text.endswith("$$"):
        text = text[2:-2].strip()
    elif text.startswith("$") and text.endswith("$"):
        text = text[1:-1].strip()
    text = text.replace("**", "^")
    # Normalize common ASCII arrows before the shorter ``->`` replacement.
    text = text.replace("<=>", r"\Leftrightarrow ")
    text = text.replace("=>", r"\Rightarrow ")
    # Convert scalable absolute-value notation into paired commands understood by
    # the parser.  Other ``\left``/``\right`` delimiters remain supported as
    # literal upright characters.
    text = re.sub(r"\\left\s*(?:\\vert|\|)", r"\\lvert ", text)
    text = re.sub(r"\\right\s*(?:\\vert|\|)", r"\\rvert ", text)
    text = re.sub(r"\\left\s*\\lVert", r"\\lVert ", text)
    text = re.sub(r"\\right\s*\\rVert", r"\\rVert ", text)
    text = re.sub(
        r"\\(?:dfrac|tfrac|frac)\s*([A-Za-z0-9])\s*([A-Za-z0-9])",
        r"\\frac{\1}{\2}",
        text,
    )
    text = re.sub(r"\\mathbb\s*([A-Z])", r"\\mathbb{\1}", text)
    text = re.sub(r"_\(([^()]*)\)", r"_{\1}", text)
    text = re.sub(r"\^\(([^()]*)\)", r"^{\1}", text)
    text = re.sub(r"_\*", r"_{\\ast}", text)
    text = re.sub(r"\^\*", r"^{\\ast}", text)
    # Legacy authoring frequently writes decimal or multi-digit scripts without
    # braces (e.g. e^0.5 or a_10).  LaTeX would attach only the next character;
    # normalize the intended complete token before parsing.
    text = re.sub(r"\^(?!\{)(-?\d+(?:\.\d+)?)", r"^{\1}", text)
    text = re.sub(r"_(?!\{)(\d{2,})", r"_{\1}", text)
    text = re.sub(r"\bsqrt\(([^()]*)\)", r"\\sqrt{\1}", text)
    for _ in range(3):
        updated = re.sub(
            r"\(([^()]+)\)\s*/\s*\(([^()]+)\)(?!\s*[\^_⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺])",
            r"\\frac{\1}{\2}",
            text,
        )
        if updated == text:
            break
        text = updated
    text = text.replace("<=", r"\le ").replace(">=", r"\ge ")
    text = text.replace("!=", r"\ne ").replace("->", r"\to ")
    for name in sorted(GREEK, key=len, reverse=True):
        text = re.sub(
            rf"(?<!\\)\b{re.escape(name)}\b",
            rf"\\{name}",
            text,
        )
    for name in sorted(FUNCTIONS, key=len, reverse=True):
        text = re.sub(
            rf"(?<!\\)\b{re.escape(name)}\b",
            rf"\\{name}",
            text,
        )
    text = re.sub(r"(?<!\\)\binfinity\b", r"\\infty", text)
    text = re.sub(r"(?<!\\)\bapprox\b", r"\\approx", text)
    text = re.sub(r"(?<!\\)\blim(?=\b|_)", r"\\lim", text)
    text = re.sub(r"(?<!\\)\bint(?=\b|_)", r"\\int", text)
    text = re.sub(r"(?<!\\)\bsum(?=\b|_)", r"\\sum", text)
    text = re.sub(r"\s+in\s+", r" \\in ", text)
    atom = r"(?:\d*\\[A-Za-z]+|[A-Za-z]|[+-]?(?:\d+(?:\.\d*)?|\.\d+))"
    text = re.sub(
        rf"(?<![A-Za-z0-9.}}^_])({atom})\s*/\s*({atom})(?![A-Za-z0-9.{{^_⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺])",
        r"\\frac{\1}{\2}",
        text,
    )
    for token, original in literal_blocks.items():
        text = text.replace(token, original)
    return text


def math_nodes(source: str, *, size_pt: float = 12, color: str = "243447") -> list:
    normalized = normalize_math(source)
    return LatexParser(
        normalized,
        size_half_points=max(2, int(round(size_pt * 2))),
        color=color,
    ).parse()


def append_inline_math(paragraph, source: str, *, size_pt: float = 11,
                       color: str = "243447"):
    equation = OxmlElement("m:oMath")
    for node in math_nodes(source, size_pt=size_pt, color=color):
        equation.append(node)
    paragraph._p.append(equation)
    return equation


def append_display_math(paragraph, source: str, *, size_pt: float = 12,
                        color: str = "243447"):
    math_para = OxmlElement("m:oMathPara")
    props = OxmlElement("m:oMathParaPr")
    justification = OxmlElement("m:jc")
    justification.set(qn("m:val"), "centerGroup")
    props.append(justification)
    math_para.append(props)
    equation = OxmlElement("m:oMath")
    for node in math_nodes(source, size_pt=size_pt, color=color):
        equation.append(node)
    math_para.append(equation)
    paragraph._p.append(math_para)
    return math_para


# The plain-text math detector moved to tools/guide_html/mathdetect.py (R16 H5b) so the HTML
# guide uses the same rules; re-exported here for the DOCX builder and the existing importers.
from tools.guide_html.mathdetect import (  # noqa: E402,F401
    INLINE_MATH_RE,
    looks_like_math,
    split_legacy_math,
    split_mixed_text,
)
