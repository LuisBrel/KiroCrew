"""Turn the number or expression a card shows (LaTeX-lite text) into a value, and compare it with a
computed one.  Stdlib for numbers; SymPy (a declared dependency) only for expressions.

    to_value("121/81")            -> ("num", Fraction(121, 81), None)
    to_value("0.4231")            -> ("num", Fraction("0.4231"), 4)      # 4 decimals: rounding tolerance
    to_value("50{,}400")          -> ("num", Fraction(50400), None)
    to_value("4x^3-6x")           -> ("expr", 4*x**3 - 6*x, None)
    to_value("\\frac{x+5}{3}")    -> ("expr", x/3 + 5/3, None)
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

_THOUSANDS = re.compile(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?")
_NUM = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_FRAC = re.compile(r"([+-]?\d+)\s*/\s*(\d+)")


def _clean(text: str) -> str:
    t = str(text).strip().strip("$").strip()
    for a, b in (("{,}", ","), ("\\,", ""), ("\\;", ""), ("\\!", ""), ("\\left", ""), ("\\right", ""),
                 ("\\dfrac", "\\frac"), ("\\tfrac", "\\frac"), ("\\%", "%"), ("\u2212", "-"), ("\\approx", "")):
        t = t.replace(a, b)
    t = t.strip().rstrip("%").strip()
    m = re.fullmatch(r"[A-Za-z][A-Za-z0-9_{}]*\s*=\s*(.+)", t)    # 'r=2', 'a_{12}=38': the value side
    t = m.group(1).strip() if m else t
    m = re.fullmatch(r"[A-Za-z][A-Za-z\- ]*\s([-+]?\d[\d,]*(?:\.\d+)?)", t)   # 'Max 6', 'total cost 3'
    return m.group(1) if m else t


def _number(t: str):
    s = t.replace(" ", "")
    m = re.fullmatch(r"([+-]?\d+(?:\.(\d+))?)(?:\\times|\*|\\cdot)10\^\{?([+-]?\d+)\}?", s)
    if m:                                    # 2.84\times10^{-4}: rounding tolerance follows the mantissa
        exp = int(m.group(3))
        return Fraction(m.group(1)) * Fraction(10) ** exp, len(m.group(2) or "") - exp
    if _THOUSANDS.fullmatch(s):
        s = s.replace(",", "")
    m = _FRAC.fullmatch(s)
    if m:
        return Fraction(int(m.group(1)), int(m.group(2))), None
    m = re.fullmatch(r"\\frac\{?([+-]?\d+)\}?\{?(\d+)\}?", s)
    if m and len(m.group(1)) + len(m.group(2)) <= 6:
        return Fraction(int(m.group(1)), int(m.group(2))), None
    if _NUM.fullmatch(s):
        digits = len(s.split(".")[1].split("e")[0].split("E")[0]) if "." in s and "e" not in s.lower() else None
        return Fraction(s), (digits or None)
    return None


def _arg(s: str, i: int):
    """(argument text, next index) for a TeX argument at s[i]: {...} or one character."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i < len(s) and s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            if depth == 0:
                return s[i + 1:j], j + 1
            j += 1
        raise ValueError("unbalanced braces")
    return (s[i], i + 1) if i < len(s) else ("", i)


def tex_to_py(t: str) -> str:
    """LaTeX-lite -> SymPy-parsable text (frac, sqrt, pi, infinity, functions, ^, braces)."""
    out, i = [], 0
    while i < len(t):
        if t.startswith("\\frac", i):
            a, i = _arg(t, i + 5)
            b, i = _arg(t, i)
            out.append(f"(({tex_to_py(a)})/({tex_to_py(b)}))")
        elif t.startswith("\\sqrt", i):
            j = i + 5
            if j < len(t) and t[j] == "[":
                k = t.index("]", j)
                n = t[j + 1:k]
                a, i = _arg(t, k + 1)
                out.append(f"(({tex_to_py(a)})**(1/({n})))")
            else:
                a, i = _arg(t, j)
                out.append(f"sqrt({tex_to_py(a)})")
        elif t[i] == "\\":
            m = re.match(r"\\([A-Za-z]+)", t[i:])
            name = m.group(1) if m else ""
            i += len(name) + 1
            fn = {"ln": "log", "log": "log", "sin": "sin", "cos": "cos", "tan": "tan", "exp": "exp"}.get(name)
            if fn:                                   # \ln2 -> log(2), \sin x -> sin(x), \cos(..) -> cos(..)
                while i < len(t) and t[i] == " ":
                    i += 1
                if i < len(t) and t[i] in "({":
                    out.append(" " + fn)
                else:
                    m2 = re.match(r"\d+(?:\.\d+)?|[A-Za-z]", t[i:])
                    tok = m2.group(0) if m2 else ""
                    i += len(tok)
                    out.append(f" {fn}({tok})")
                continue
            out.append({"pi": " pi ", "infty": " oo ", "cdot": "*", "times": "*", "e": " E ",
                        "lambda": " lamda "}.get(name, " " + name + " "))
        elif t[i] in "{}":
            out.append("(" if t[i] == "{" else ")")
            i += 1
        else:
            out.append(t[i])
            i += 1
    return "".join(out)


def to_value(text: str):
    """("num", Fraction, decimals) or ("expr", sympy object, None)."""
    t = _clean(text)
    n = _number(t)
    if n is not None:
        return ("num",) + n
    import sympy as sp
    from sympy.parsing.sympy_parser import (convert_xor, implicit_multiplication_application,
                                            parse_expr, standard_transformations)
    names = {k: sp.Symbol(k) for k in "abcdfghkmnpqrstuvwxyzABCDFGHKLMNPQRSTUVWXYZ"}
    names.update({g: sp.Symbol(g) for g in ("alpha", "beta", "delta", "theta", "lamda", "mu", "sigma", "rho",
                                            "tau", "nu", "kappa", "omega")})
    names.update({"e": sp.E, "E": sp.E, "pi": sp.pi, "oo": sp.oo, "sqrt": sp.sqrt, "log": sp.log,
                  "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "exp": sp.exp})
    tr = standard_transformations + (implicit_multiplication_application, convert_xor)
    return "expr", parse_expr(tex_to_py(t), local_dict=names, transformations=tr), None


def _exact(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, Fraction)):
        return Fraction(v)
    try:
        import sympy as sp
        if isinstance(v, sp.Basic) and v.is_Rational:
            return Fraction(int(v.p), int(v.q))
    except ImportError:
        pass
    return None


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def same(computed, text: str) -> tuple[bool, str]:
    """Does the computed value equal what the card shows?  Returns (ok, why)."""
    kind, val, digits = to_value(text)
    if kind == "num":
        ex = _exact(computed)
        if digits is not None:
            f = _float(computed)
            ok = f is not None and abs(f - float(val)) <= 0.5 * 10 ** -digits * (1 + 1e-9) + 1e-12
            return ok, f"{f!r} rounds to {text}" if ok else f"{f!r} does not round to {text}"
        if ex is not None:
            return ex == val, f"{ex} {'==' if ex == val else '!='} {val}"
        f = _float(computed)
        ok = f is not None and math.isclose(f, float(val), rel_tol=1e-9, abs_tol=1e-12)
        return ok, f"{f!r} {'==' if ok else '!='} {val}"
    import sympy as sp
    try:
        c = sp.sympify(computed)
        val = val.subs({sp.Symbol(s.name): s for s in c.free_symbols if isinstance(s, sp.Symbol)})
        diff = sp.simplify(c - val)
        ok = diff == 0 or sp.simplify(sp.expand_log(diff, force=True)) == 0 or bool(c.equals(val))
    except (TypeError, ValueError, sp.SympifyError) as exc:
        return False, f"cannot compare: {exc}"
    return ok, f"{c} {'==' if ok else '!='} {val}"
