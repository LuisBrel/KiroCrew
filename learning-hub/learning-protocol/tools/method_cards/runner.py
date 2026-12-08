"""Child process for build-time checks.  Reads one JSON request on stdin, writes one JSON reply.

Run by ``verify.run`` as ``python -I -B runner.py`` with a hard timeout; never imported by the
renderer.  Request: ``{"items": [{"id", "mode": "check"|"lab", "code", "claims"?, "expected"?}]}``.
Each item runs in a fresh namespace with its stdout captured.  A ``check`` then compares every
claim (the namespace variable ``var`` against the card text ``text``, see ``latexlite.same``); a
``lab`` compares its stdout with the contract's expected stdout exactly (line endings aside).
"""

import contextlib
import io
import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import latexlite  # noqa: E402


def _split(text: str):
    """Top-level comma split (outside brackets); '50,400' style thousands stay whole."""
    t = latexlite._clean(text)
    if latexlite._THOUSANDS.fullmatch(t.replace(" ", "")):
        return [t]
    parts, depth, cur = [], 0, ""
    if len(t) >= 2 and {"(": ")", "[": "]", "{": "}"}.get(t[0]) == t[-1]:
        t = t[1:-1]
    for ch in t:
        depth += ch in "({[" and 1 or ch in ")}]" and -1 or 0
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return [p.strip() for p in parts + [cur] if p.strip()]


def compare(computed, text):
    # A CLI result can intentionally contain several values in one string.
    # Preserve their exact order and spelling before attempting numerical comparison.
    if isinstance(computed, str) and computed.strip() == text.strip():
        return True, "literal output matches"
    if isinstance(computed, (list, tuple, set, frozenset)):
        want = _split(text)
        have = list(computed)
        if len(want) != len(have):
            return False, f"{len(have)} values computed, {len(want)} shown"
        expression = latexlite._clean(text)
        if isinstance(computed, (list, tuple)) and expression.startswith(("[", "(")):
            for index, (seen, shown) in enumerate(zip(have, want), 1):
                matches, why = compare(seen, shown)
                if not matches:
                    return False, f"position {index}: {why}"
            return True, f"{len(want)} values match in order"
        left = list(range(len(have)))
        for w in want:
            hit = next((i for i in left if latexlite.same(have[i], w)[0]), None)
            if hit is None:
                return False, f"{w} not among {have}"
            left.remove(hit)
        return True, f"{len(want)} values match"
    return latexlite.same(computed, text)


def short(v, n=200):
    s = repr(v)
    return s if len(s) <= n else s[:n] + "..."


def run_item(it):
    out = io.StringIO()
    ns = {"__name__": "__main__"}
    res = {"id": it["id"], "ok": False, "error": "", "claims": []}
    try:
        code = compile(it["code"], f"<{it['id']}>", "exec")
        with contextlib.redirect_stdout(out):
            exec(code, ns)  # noqa: S102 - policy-checked by the parent before this process starts
    except BaseException:  # noqa: BLE001 - every failure is reported, never raised
        res["error"] = traceback.format_exc(limit=2).strip().splitlines()[-1]
    res["stdout"] = out.getvalue().replace("\r\n", "\n")
    if res["error"]:
        return res
    if it.get("mode") == "lab":
        exp = (it.get("expected") or "").replace("\r\n", "\n")
        res["ok"] = res["stdout"] == exp
        if not res["ok"]:
            res["error"] = "stdout differs from the expected output"
        return res
    ok = True
    for cl in it.get("claims") or []:
        var = cl["var"]
        if var not in ns:
            c = {"var": var, "text": cl["text"], "ok": False, "why": f"variable {var!r} was not set"}
        else:
            try:
                if cl.get("expect") is True:     # a qualitative result: the code computes the condition
                    good = type(ns[var]).__name__ in ("bool", "bool_", "BooleanTrue") and bool(ns[var])
                    why = f"condition is {ns[var]!r}"
                else:
                    good, why = compare(ns[var], cl["text"])
            except Exception as exc:  # noqa: BLE001
                good, why = False, f"cannot compare: {type(exc).__name__}: {exc}"
            c = {"var": var, "text": cl["text"], "ok": bool(good), "why": why, "computed": short(ns[var])}
        ok = ok and c["ok"]
        res["claims"].append(c)
    res["ok"] = ok and bool(res["claims"])
    if not res["claims"]:
        res["error"] = "no claims"
    return res


def main():
    req = json.loads(sys.stdin.read() or "{}")
    if req.get("cwd"):
        os.chdir(req["cwd"])
    replies = [run_item(it) for it in req.get("items", [])]
    sys.stdout.write(json.dumps({"results": replies}, ensure_ascii=True))


if __name__ == "__main__":
    main()
