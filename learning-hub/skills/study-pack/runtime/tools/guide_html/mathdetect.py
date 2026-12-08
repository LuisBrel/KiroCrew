"""Plain-text math detection shared by the DOCX builder and the HTML guide (R16 H5b). Stdlib only.

One detector, two outputs: ``tools/gen_utils.add_rich_text(auto_math=True)`` turns the segments into
Word equations and ``guide_html/render.Renderer.plain_with_math(auto=True)`` turns them into MathML.
The rules were written for the DOCX builder (``tools/math_omml.py`` held them until R16, and still
re-exports them). R16 H5b tightened them where they read prose as math -- enumeration labels such as
(a) and (1.3), ML/AI, IaaS -> PaaS, Create=POST, 2nd, 1D, "log into", file names, URLs, placeholders
and code identifiers -- and stopped a formula from ending on a stray bracket.

``auto_math_segments(text, split=split_mixed_text) -> [(kind, value)]``
    kind ``"text"`` (prose), ``"tex"`` (an explicitly delimited span from ``split``) or ``"auto"``
    (a token run the legacy rules read as math). A text with no explicit span that
    ``looks_like_math`` as a whole is one ``"auto"`` segment.
``merge_math_segments(segments, math=(True,), keep=())``
    joins adjacent equation fragments and operator-only bridges (``=``, ``(``, ``)``...).
``plain_tex(span)``
    a detected span as TeX: a brace that is not a TeX group is a literal set brace and is escaped,
    so ``A={2,4,6}`` keeps its braces (both parsers otherwise read them as a group and drop them).
"""

from __future__ import annotations

import re

__all__ = ["INLINE_MATH_RE", "split_mixed_text", "split_legacy_math", "looks_like_math",
           "merge_math_segments", "auto_math_segments", "plain_tex"]


INLINE_MATH_RE = re.compile(
    r"(\$\$.*?\$\$|\\\[.*?\\\]|\\\(.*?\\\)|(?<!\\)\$(?!\s)(?:[^$\\]|\\.)+?(?<!\s)(?<!\\)\$)",
    re.DOTALL,
)

_FUNCTIONS = frozenset({"lim", "int", "sqrt", "sin", "cos", "tan", "ln", "log", "exp",
                        "arcsin", "arccos", "arctan"})
_GREEK = frozenset({"alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta",
                    "vartheta", "iota", "kappa", "lambda", "mu", "nu", "xi", "pi", "rho", "sigma", "tau",
                    "upsilon", "phi", "varphi", "chi", "psi", "omega"})
# Names a formula may contain as a word; anything else of three or more letters is prose.
_MATH_WORDS = _FUNCTIONS | _GREEK | frozenset({"infinity", "min", "max", "sum", "prod", "det", "var", "cov",
                                               "sup", "inf", "mod", "gcd", "approx", "integral"})
_OPERATORS = frozenset({"->", "=>", "<=>", "<=", ">=", "!=", "≤", "≥", "≠", "≈", "∈"})
# R16 H5b: symbols that only ever appear in a formula (a token holding one is math: P(A)≥0, A∩B≠∅).
_MATH_SYMBOLS = ("≤", "≥", "≠", "≈", "∩", "∪", "∅", "∈", "∉", "⊂", "⊆", "∞", "∏", "∑")
_CURRENCY = frozenset({"EUR", "USD", "GBP", "CHF", "$", "€", "£"})
_EXTENSIONS = re.compile(r"\.(?:json|py|pdf|docx|pptx|xlsx|md|txt|csv|html?|ya?ml|ipynb|pkl|joblib|onnx|h5|js|ts|"
                         r"sh|zip|png|jpe?g|svg|parquet)$")
_WINDOWS_PATH = re.compile(r"(?<![\w\\])(?:[A-Za-z]:|\.{1,3}|\.[A-Za-z0-9_-]+|~|\\\\[A-Za-z0-9_.-]+)\\(?=[\w.<])")
_SHELL_REDIRECTION = re.compile(r"(?:\d+[<>]&(?:\d+|-)|&>>?|>>|<<-?)")
_LITERAL_ESCAPE = re.compile(r"(?:\\[nrtb]|\\){1,4}")
_BRACKET_LABEL = re.compile(r"\d+(?:\.\d+)+(?:-\d+(?:\.\d+)+)?|[A-Z]{1,3}\d+(?:-[A-Z]{0,3}\d+)?|[A-Z]{2,}"
                            r"|\d{4}(?:/\d{2,4})+|\d+(?:/\d+){2,}|[A-Za-z]+(?:/[A-Za-z]+){2,}")
_FUNC_OPEN = re.compile(r"[\[({]*[A-Za-z]{1,3}\(")
_OPEN, _CLOSE = "([{", ")]}"
# Two-letter English words a formula does not take in when closing a bracket ("(or E[X]/t>=1)").
_SHORT_WORDS = frozenset({"or", "of", "is", "as", "to", "on", "if", "an", "at", "be", "by", "it", "we",
                          "so", "do", "eg", "ie"})


def split_mixed_text(text: str) -> list[tuple[bool, str]]:
    """Return (is_math, content) segments for LaTeX-delimited prose."""
    source = str(text)
    output = []
    cursor = 0
    for match in INLINE_MATH_RE.finditer(source):
        if match.start() > cursor:
            output.append((False, source[cursor:match.start()]))
        value = match.group(0)
        if value.startswith("$$"):
            value = value[2:-2]
        elif value.startswith("$"):
            value = value[1:-1]
        else:
            value = value[2:-2]
        output.append((True, value))
        cursor = match.end()
    if cursor < len(source):
        output.append((False, source[cursor:]))
    return output or [(False, source)]


def _core(value: str) -> str:
    return value.strip(".,;:!?")


def _bare(item: str) -> str:
    return item.strip("()[]{}'\"`")


def _prose_word(word: str) -> bool:
    """An ordinary word of three or more letters (not a function, Greek letter or operator name)."""
    return bool(re.fullmatch(r"[A-Za-z]{3,}", word)) and word.lower() not in _MATH_WORDS


def _wordy(piece: str) -> bool:
    """A word or acronym of two or more letters that a formula would not contain."""
    word = piece.strip("()[]{}'\"`.,;:!?")
    return bool(re.fullmatch(r"[A-Za-z]{2,}", word)) and word.lower() not in _MATH_WORDS


def _greek(item: str) -> bool:
    return item.lower() in _GREEK or bool(re.fullmatch(r"[\u0391-\u03c9]", item))


def _prose_token(item: str) -> bool:
    """R16 H5b: a token that carries a math mark but is prose, code or a label."""
    bare = _bare(item)
    if bare in {"^", "<#>"} or _SHELL_REDIRECTION.fullmatch(bare) or _LITERAL_ESCAPE.fullmatch(bare):
        return True
    if re.fullmatch(r"[_＿]+|(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*_", bare):
        return True
    if _EXTENSIONS.search(bare.lower()):                              # model_1.pkl, (requirements.txt)
        return True
    if "://" in item or re.search(r"[?&][A-Za-z_]\w*=", item):        # URLs and query strings
        return True
    if re.search(r"<[A-Za-z][\w-]+>", item):                         # '<provider>', <image>
        return True
    if re.search(r"(?<![\\\w])[A-Za-z][A-Za-z0-9]+_[A-Za-z]{3,}", item):   # RF_classification, l1_ratio
        return True
    if re.fullmatch(r"\d+(?:st|nd|rd|th)|\d[Dd]|\d+(?:\.\d+)?[MGTB]|\d+[A-Z]{2,}", bare):   # 2nd, 1D, 1M
        return True
    if re.search(r"->|=>", item) and any(_wordy(p) for op in re.split(r"<=>|->|=>", item)
                                         for p in op.split("/")):   # VM->container, IaaS->PaaS
        return True
    m = re.fullmatch(r"([A-Za-z][A-Za-z0-9]*)?=([A-Za-z][A-Za-z0-9]*)", bare)
    if m and (_prose_word(m.group(2)) or (len(m.group(1) or "") >= 2 and len(m.group(2)) >= 2
                                          and _prose_word(m.group(1)))):    # Create=POST, X=number
        return True
    parts = bare.split("/")
    if len(parts) >= 2 and all(re.fullmatch(r"[A-Za-z]+", p) for p in parts) \
            and not all(p.lower() in _MATH_WORDS for p in parts):            # ML/AI, CI/CD, w/o
        if bare.lower() in {"w/o", "n/a"}:
            return True
        if len(parts) >= 3:
            return any(len(p) >= 2 for p in parts) or all(p.isupper() for p in parts)
        return all(len(p) >= 2 for p in parts) and any(len(p) >= 3 or p[0].isupper() for p in parts)
    return False


def _bracket_label(item: str) -> bool:
    """R16 H5b: a bracketed label or aside -- (a), (1.3), (Q19), (2006), (no-code) -- not a group."""
    inner = item[1:-1]
    neg = inner.startswith("-")
    body = inner[1:] if neg else inner
    if re.fullmatch(r"[A-Za-z]|(?i:[ivx]{1,4})", body):
        return True
    if not neg and re.fullmatch(r"\d+", body):
        return True
    if _BRACKET_LABEL.fullmatch(body):
        return True
    return any(w.lower() not in _MATH_WORDS for w in re.findall(r"[A-Za-z]{3,}", body))


def _balance(text: str) -> int:
    """Open minus closing brackets, escaped braces ignored."""
    text = re.sub(r"\\[{}]", "", text)
    return sum(text.count(c) for c in _OPEN) - sum(text.count(c) for c in _CLOSE)


def _well_formed(text: str) -> bool:
    """Every bracket closes the one opened last; ( and [ may close each other (intervals [0,1))."""
    stack = []
    for c in re.sub(r"\\[{}]", "", text):
        if c in _OPEN:
            stack.append(c)
        elif c in _CLOSE:
            if not stack or (c == "}") != (stack[-1] == "{"):
                return False
            stack.pop()
    return not stack


def _mathy_piece(piece: str) -> bool:
    """A piece a formula can absorb to close its bracket: no word of three letters but math names,
    and not the end of a sentence or an abbreviation such as ``(i.e.``."""
    core = _core(piece)
    return not piece.strip().rstrip(",;:").endswith(".") and all(
        (len(w) <= 2 and w.lower() not in _SHORT_WORDS) or w.lower() in _MATH_WORDS
        for w in re.findall(r"[A-Za-z]+", core))


def _close_brackets(pieces: list, flags: list) -> tuple[list, list]:
    """R16 H5b: a formula that ends on a stray bracket takes in the nearby piece that opens (or closes)
    it -- ``{A, A^c}:`` or ``P(six on one roll)=1/6`` -- else splits the stray bracket off its edge,
    else lets the formula go."""
    for _ in range(12):
        words = [i for i, p in enumerate(pieces) if not p.isspace()]
        runs, cur = [], []
        for i in words:
            if flags[i]:
                cur.append(i)
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        changed = False
        for run in runs:
            text = "".join(pieces[i] for i in run)
            if _well_formed(text):
                continue
            bal = _balance(text)
            if bal != 0:
                back = bal < 0
                need = _OPEN if back else _CLOSE
                pos = words.index(run[0] if back else run[-1])
                func = any(_FUNC_OPEN.match(pieces[i]) for i in run)
                taken, found = [], None
                for k in range(1, 5):
                    j = pos + (-k if back else k)
                    if not 0 <= j < len(words):
                        break
                    piece = pieces[words[j]]
                    if any(c in re.sub(r"\\[{}]", "", piece) for c in need):
                        found = words[j]
                        break
                    taken.append(words[j])
                if found is not None:
                    span = sorted(run + taken + [found])
                    joined = "".join(pieces[i] for i in range(span[0], span[-1] + 1))
                    opener_ok = _mathy_piece(pieces[found]) or (back and _FUNC_OPEN.match(pieces[found]))
                    inner_ok = all(_mathy_piece(pieces[i]) for i in taken) or func \
                        or (back and _FUNC_OPEN.match(pieces[found]))
                    if opener_ok and inner_ok and abs(_balance(joined)) < abs(bal):
                        for i in taken + [found]:
                            flags[i] = True
                        changed = True
                        continue
                if _peel(pieces, flags, run, bal):
                    changed = True
                    break                      # pieces changed: recompute the runs
            for i in run:
                flags[i] = False
            changed = True
        if not changed:
            break
    return pieces, flags


def _peel(pieces: list, flags: list, run: list, bal: int) -> bool:
    """Cut a formula at its stray bracket -- ``1/4=0.25).`` -> ``1/4=0.25`` + ``).``, ``t=10) gamma`` ->
    ``t=10`` + ``) gamma``, ``moment)/sigma^3`` -> ``moment)`` + ``/sigma^3`` -- keeping as math each side
    that is a well-formed formula and the bracket itself as text. False when nothing was cut."""
    lo, hi = run[0], run[-1]
    stack, stray = [], None
    for p in range(lo, hi + 1):
        piece, k = pieces[p], 0
        while k < len(piece):
            c = piece[k]
            if c == "\\":
                k += 2
                continue
            if c in _OPEN:
                stack.append((p, k))
            elif c in _CLOSE:
                if stack:
                    stack.pop()
                elif stray is None:
                    stray = (p, k)
            k += 1
    if stray is None and stack:
        stray = stack[-1] if bal > 0 else stack[0]
    if stray is None:
        return False
    p, k = stray
    piece = pieces[p]
    m = re.match(r"[.,;:!?'\"]*", piece[k + 1:])
    left, mid, right = piece[:k], piece[k:k + 1 + m.end()], piece[k + 1 + m.end():]
    before = "".join(pieces[lo:p]) + left
    after = right + "".join(pieces[p + 1:hi + 1])

    def keep(text):
        return bool(text.strip()) and _well_formed(text) and bool(
            re.search(r"[=^_<>\\Σ√∫]|\w\s*[+\-*/]\s*\w|[A-Za-z]\(|^\s*[+\-*/]\s*\w", text))
    kl, kr = keep(before), keep(after)
    new = [(x, f) for x, f in ((left, kl), (mid, False), (right, kr)) if x]
    pieces[p:p + 1] = [x for x, _ in new]
    flags[p:p + 1] = [f for _, f in new]
    shift = len(new) - 1
    for j in range(lo, p):
        if not pieces[j].isspace():
            flags[j] = kl
    for j in range(p + len(new), hi + 1 + shift):
        if not pieces[j].isspace():
            flags[j] = kr
    return True


def split_legacy_math(text: str) -> list[tuple[bool, str]]:
    """Conservatively isolate legacy math tokens embedded in ordinary prose."""
    pieces = re.findall(r"\s+|\S+", str(text))
    if not pieces:
        return [(False, str(text))]
    flags = [False] * len(pieces)
    variables = {
        "x", "y", "z", "n", "m", "k", "t", "u", "v", "w", "r", "d",
        "dx", "dy", "dt", "du", "dv", "R", "C", "K", "L", "V", "P",
        "f", "g", "h",                    # R16 H5b: function names ("pi int f", "f o g")
    }
    core = _core

    def strong(value: str) -> bool:
        item = core(value)
        lower = item.lower()
        if not item or _WINDOWS_PATH.search(value):
            return False
        # Computing prose uses I/O for input/output, not a stacked algebraic ratio.
        # Explicit $I/O$ remains math because explicit spans bypass this heuristic.
        if item.strip("()`") == "I/O":
            return False
        # Photographic f/4 and f/8 are aperture-setting labels, not f divided
        # by four in prose. Explicit $f/4$ still bypasses this heuristic.
        if re.fullmatch(r"f/\d+(?:\.\d+)?", item.strip("()`")):
            return False
        # Exercise blanks such as ``___`` are prose placeholders, not malformed
        # subscripts.  Treat all-underscore/full-width-underscore tokens as text.
        if re.search(r"\.(?:json|py|pdf|docx|pptx|xlsx|md|txt)$", lower):
            return False
        if re.fullmatch(r"[A-Za-z]{3,}_[A-Za-z]{3,}", item):
            return False
        # Parenthesized lexical items and language stems such as ``(spielen)``
        # or ``(spiel-)`` are prose, not algebraic groups.
        if re.fullmatch(r"\([A-Za-zÀ-ÖØ-öø-ÿß]{2,}-?\)", item):
            return False
        if _prose_token(item):
            return False
        # A function name is math when a formula follows it (first pass below), not as a word.
        if lower in {"pi", "infinity"}:
            return True
        # A standalone equals sign is common in prose lists and comparisons. Treat it
        # as mathematics only when both neighboring tokens are mathematical atoms
        # (handled below); compact forms such as ``x=3`` remain strong signals.
        if any(mark in item for mark in (
            "_", "^", "->", "=>", "<=", ">=", "!=", "\\", "∫", "Σ", "√",
        ) + _MATH_SYMBOLS) or ("=" in item and item != "="):
            return True
        if ("<" in item or ">" in item) and item not in {"<", ">"}:
            return True
        if re.fullmatch(r"\([^()]+\)/\([^()]+\)", item):
            return True
        if re.fullmatch(r"[\[({|]?-?\d*[A-Za-z]{1,2}(?:/\d*[A-Za-z0-9]{1,2})+[\])}|]?", item):
            return True
        if re.fullmatch(r"[\[({]-?[0-9A-Za-z.+\-/]+[\])}]", item):
            return not _bracket_label(item)
        if re.fullmatch(r"[A-Za-z]{1,3}\([^)]*\)", item):
            return True
        if re.fullmatch(r"(?:[A-Za-z]{1,3}\([^()]*\)){2,}", item):   # R16 H5b: P(B|Ai)P(Ai), f(x)g(x)
            return True
        if re.fullmatch(r"[A-Za-z]{1,3}\([^()]*\)(?:[+\-−·×*/][A-Za-z]{1,3}\([^()]*\))+", item):   # P(A)+P(B)
            return True
        if re.fullmatch(r"-?\d+(?:\.\d+)?[A-Za-z]+", item):
            return True
        if re.fullmatch(r"[fghuvyFG]'{1,3}", item):                  # f', y'' (a lone B' is a quote)
            return True
        return False

    def atom_like(value: str) -> bool:
        item = core(value)
        return bool(
            item in variables
            or re.fullmatch(r"-?\d+(?:\.\d+)?", item)
            or _greek(item)
            or item.lower() in _FUNCTIONS
            or (item != "=" and item not in _OPERATORS and strong(item))
        )

    def neighbour(idx: int, step: int) -> str:
        j = idx + step
        while 0 <= j < len(pieces):
            if not pieces[j].isspace():
                return pieces[j]
            j += step
        return ""

    def strong_atom(value: str) -> bool:
        item = core(value)
        return bool(item) and item != "=" and item not in _OPERATORS and strong(value)

    for idx, value in enumerate(pieces):
        if value.isspace():
            continue
        item = core(value)
        op = item.strip("()[]{}") if re.fullmatch(r"[\[({]+[=<>!\-]+[\])}]*|[=<>!\-]+[\])}]+", item) else item
        if op == "=":                 # also "(=" in "the second moment (= variance)"
            flags[idx] = atom_like(neighbour(idx, -1)) and atom_like(neighbour(idx, 1))
        elif op in _OPERATORS:
            # R16 H5b: an arrow or comparison standing alone between words is prose (IaaS -> PaaS);
            # before a math atom, or next to a formula, it is part of the formula (a_n -> 0, the
            # bound -> 0); at the end of the text the left neighbour decides ("... y <=").
            left, right = neighbour(idx, -1), neighbour(idx, 1)
            target = core(right)
            # a capitalised Greek name after an arrow is a product name ("-> Lambda" is AWS Lambda)
            right_atom = bool(right) and atom_like(right) and not (target[:1].isupper() and target.lower() in _GREEK)
            flags[idx] = right_atom or (not right and bool(left) and atom_like(left)) \
                or strong_atom(left) or strong_atom(right)
        elif item.lower() in _FUNCTIONS:
            nxt = neighbour(idx, 1)
            flags[idx] = bool(nxt) and atom_like(nxt)               # "sin x" yes, "log into" no
        elif re.fullmatch(r"[\[({]-?[A-Za-z][\])}]", item):
            # (a) is a label, (v) next to a formula is the vector v: "Sigma^{-1} (v) where"
            left, right = neighbour(idx, -1), neighbour(idx, 1)
            flags[idx] = (strong_atom(left) and left == core(left)) or (value == item and strong_atom(right))
        elif strong(value):
            flags[idx] = not (re.fullmatch(r"-?\d+(?:\.\d+)?[A-Za-z]+", item)
                              and core(neighbour(idx, -1)) in _CURRENCY)          # EUR 20m

    for _ in range(3):
        changed = False
        for idx, value in enumerate(pieces):
            if value.isspace() or flags[idx]:
                continue
            item = core(value)
            prev_math = idx >= 2 and pieces[idx - 1].isspace() and flags[idx - 2]
            next_math = (
                idx + 2 < len(pieces)
                and pieces[idx + 1].isspace()
                and flags[idx + 2]
            )
            if (item in variables or re.fullmatch(r"-?\d+(?:\.\d+)?", item) or _greek(item)) and (prev_math or next_math):
                flags[idx] = True
                changed = True
            elif item in {"in", "+", "-", "±", "·", "×"} and prev_math and next_math:
                flags[idx] = True
                changed = True
        if not changed:
            break

    pieces, flags = _close_brackets(pieces, flags)

    for idx, value in enumerate(pieces):
        if not value.isspace():
            continue
        prev_math = idx > 0 and flags[idx - 1]
        next_math = idx + 1 < len(pieces) and flags[idx + 1]
        flags[idx] = prev_math and next_math

    output = []
    for flag, value in zip(flags, pieces):
        if output and output[-1][0] == flag:
            output[-1] = (flag, output[-1][1] + value)
        else:
            output.append((flag, value))
    return output


def looks_like_math(text: str) -> bool:
    """Conservative legacy fallback for cells, known-value bullets, and short answers."""
    source = str(text).strip().rstrip(".")
    if not source or len(source) > 180:
        return False
    if _WINDOWS_PATH.search(source):
        return False
    if _prose_token(source):
        return False
    if re.search(r"(?<![A-Za-z])f/\d+(?:\.\d+)?(?![A-Za-z0-9])", source):
        return False
    indicators = (
        "=", "_", "^", "\\frac", "\\int", "\\sum", "lim_",
        "sqrt(", "<=", ">=", "!=", "->", "=>", "∫", "Σ", "√",
    )
    if not any(item in source for item in indicators):
        return False
    prose_words = [
        word for word in re.findall(r"[A-Za-z]{3,}", source)
        if word.lower() not in {
            "sin", "cos", "tan", "log", "ln", "lim", "sqrt", "exp",
            "pi", "infinity", "delta", "approx",
        }
    ]
    # A label or unit is prose even when it is the only ordinary word.
    # A genuine short formula may use one connective, but instructions such as
    # "Rearrange to" and units such as "dioptres" must remain outside OMML.
    return not prose_words or (len(prose_words) == 1 and prose_words[0].lower() in {"for", "where"})


def merge_math_segments(segments, *, math=(True,), keep=()):
    """Merge adjacent equation fragments and operator-only bridges.

    ``math`` are the segment kinds that are equations: a bridge of operators between two of them,
    an opening bracket before one or a closing bracket after one, becomes part of that equation.
    Adjacent segments of the same kind are joined, except kinds in ``keep`` (the HTML guide keeps
    every explicitly delimited span on its own). The DOCX builder's call -- booleans, no ``keep``
    -- is the R15 behaviour of ``gen_utils._merge_math_segments``, unchanged."""
    values = list(segments)
    operator_bridge = re.compile(r"^\s*(?:[=+\-*/<>≤≥≠≈⇒⇔→←,:;]+)\s*$")
    opening_bridge = re.compile(r"^\s*[(\[|]+\s*$")
    closing_bridge = re.compile(r"^\s*[)\]|]+\s*$")
    for idx, (kind, value) in enumerate(list(values)):
        if kind in math or kind in keep:
            continue
        left = values[idx - 1][0] if idx > 0 else None
        right = values[idx + 1][0] if idx + 1 < len(values) else None
        if left in math and right in math and left == right and operator_bridge.fullmatch(value):
            values[idx] = (left, value)
        elif right in math and opening_bridge.fullmatch(value):
            values[idx] = (right, value)
        elif left in math and closing_bridge.fullmatch(value):
            values[idx] = (left, value)
    merged = []
    for kind, value in values:
        if not value:
            continue
        if merged and merged[-1][0] == kind and kind not in keep:
            merged[-1] = (kind, merged[-1][1] + value)
        else:
            merged.append((kind, value))
    return merged


def auto_math_segments(text: str, split=split_mixed_text) -> list[tuple[str, str]]:
    """The plain-text math reading of ``text`` as ``[(kind, value)]`` (see the module docstring).

    ``split(text) -> [(is_math, value)]`` finds the explicitly delimited spans; the DOCX builder
    uses ``split_mixed_text`` (values without delimiters), the HTML guide its own ``$..$`` reader."""
    source = str(text)
    segments = split(source)
    if not any(is_math for is_math, _ in segments) and looks_like_math(source):
        # Complete legacy formulas should enter the parser as one expression.
        # Token-by-token splitting can otherwise detach operators, bracketed
        # factors, or the right-hand side of an equality.
        return [("auto", source)]
    out = []
    for is_math, value in segments:
        if is_math:
            out.append(("tex", value))
        else:
            out.extend(("auto" if flag else "text", part) for flag, part in split_legacy_math(value))
    return out


def plain_tex(text: str) -> str:
    """A detected span as TeX: a brace after ``^``, ``_``, a command or another group is a TeX group;
    any other brace is a literal set brace and is escaped (``A={2,4,6}`` -> ``A=\\{2,4,6\\}``)."""
    source = str(text)
    out, stack, i = [], [], 0
    while i < len(source):
        c = source[i]
        if c == "\\" and i + 1 < len(source):
            m = re.match(r"\\(?:[A-Za-z]+|.)", source[i:], re.S)
            out.append(m.group(0))
            i += len(m.group(0))
            continue
        if c == "{":
            group = bool(re.search(r"(?:[\^_]|\\[A-Za-z]+|\})\s*$", "".join(out)))
            stack.append(group)
            out.append("{" if group else "\\{")
        elif c == "}":
            out.append("}" if (stack.pop() if stack else False) else "\\}")
        else:
            out.append(c)
        i += 1
    return "".join(out)
