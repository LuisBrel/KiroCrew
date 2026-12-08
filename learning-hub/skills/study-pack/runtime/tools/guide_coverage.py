"""F4 coverage gate: prove every learner atom of a contract reaches the HTML guide.

``check(view, html, *, contract=None) -> report``

* Every atom of ``learner_view`` (``atoms(view)``) must be rendered: directly (an element whose
  ``data-atom`` lists it and whose text contains the atom's text), as a ``data-ref`` to elements
  that contain it, or by a ``data-pattern`` note whose text it equals.
* Math the renderer read from plain text (R16 H5b: ``<math class="am">``) is read by its
  ``<annotation>``, which is that text verbatim, so those atoms are compared word for word exactly
  as before they rendered as math; every other ``<math>`` counts as one ``mathseg`` token.
* With ``contract``, every text leaf of the contract must be either an atom with the same text
  (after the documented stale-prose rewrite) or a field on the reviewed ``EXCLUDED_FIELDS``
  allowlist, which is counted and printed.  Nothing can drop silently.

CLI (exits 1 on any missing, mismatched or unaccounted atom)::

    python -B tools/guide_coverage.py input/<slug>/study_package.json <guide>.html --out coverage.json
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

try:
    from .guide_html import learner_view as lv
except ImportError:  # run as a script: import the package the same way the tests do
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.guide_html import learner_view as lv

__all__ = ["check", "parse_guide", "tokens", "contains", "main"]

_MATH = lv.MATH_SPAN
_LIST_MARK = re.compile(r"(?m)^\s*(?:\d+[.)]|[-*+])\s+")
_FENCE = re.compile(r"(?m)^\s*```[^\n]*$")
_CODE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})[^\n]*\n(?P<body>[\s\S]*?)^\s*(?P=fence)[ \t]*$"
                   r"|(?<!`)(?P<ticks>`+)(?P<inline>[^\n]*?)(?P=ticks)(?!`)", re.M)
_STRONG = re.compile(r"(?<![\\\w*)\]])\*\*([^\s*](?:[^\n*]*?[^\s*])?)\*\*(?!\*)")
_CODE_LITERAL = str.maketrans({"$": "\ue000", "\\": "\ue001"})
_WORD = re.compile(r"[^\W_]+")
_VOID = {"br", "hr", "img", "input", "meta", "link", "wbr", "col", "source", "area", "base", "embed",
         "param", "track"}
_BLOCK = {"p", "div", "li", "td", "th", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd", "summary",
          "details", "pre", "table", "ul", "ol", "dl", "figcaption", "figure", "section", "article",
          "aside", "blockquote", "header", "footer", "main", "nav", "br", "hr"}
_SILENT = {"script", "style", "template", "svg"}


def tokens(text: str, *, expected: bool = True) -> list[str]:
    """Normalised word tokens; math spans become one ``mathseg`` token.

    List markers and code-fence lines are markup the renderer may turn into structure, so they
    are dropped from the expected (contract) side only."""
    text = str(text)
    if not expected:
        return _WORD.findall(_MATH.sub(" mathseg ", text).casefold())

    def prose(value):
        value = _FENCE.sub(" ", _LIST_MARK.sub(" ", value))
        value = _STRONG.sub(r"\1", value)
        return _WORD.findall(_MATH.sub(" mathseg ", value).casefold())

    result = []
    end = 0
    for code in _CODE.finditer(text):
        result.extend(prose(text[end:code.start()]))
        result.extend(_WORD.findall((code['body'] or code['inline'] or '').casefold()))
        end = code.end()
    result.extend(prose(text[end:]))
    return result


def _is_math_class(cls: str) -> bool:
    return any(c in ("tex", "katex") or c.startswith(("md-math", "math-")) for c in cls.split())


def contains(expected: str, have: str, *, have_tokens=None, verbatim: bool = False) -> bool:
    """True when the expected text's tokens appear, in order, inside ``have``."""
    e = _WORD.findall(expected.casefold()) if verbatim else tokens(expected)
    if not e:
        return True
    h = have_tokens if have_tokens is not None else tokens(have, expected=False)
    if f" {' '.join(e)} " in f" {' '.join(h)} ":
        return True
    it = iter(h)
    return all(any(t == x for x in it) for t in e)


class _Guide(HTMLParser):
    """Collects every coverage-bearing element with its resolved ids and text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, ap, collector|None, silent)
        self.open = []           # collectors receiving text
        self.direct = {}         # atom id -> text   (elements without data-ref)
        self.refs = {}           # atom id -> [target ids]
        self.patterns = []       # (pattern, text)
        self.external = 0
        self.tags = Counter()
        self.ids = set()
        self.am_depth = None     # stack depth of the open <math class="am">, whose annotation is text

    @staticmethod
    def resolve(token: str, ap: str) -> str:
        token = lv.parse_attr_id(token)
        if token.startswith("/"):
            return token
        return f"{ap}/{token}" if ap else "/" + token

    def _ap(self):
        return self.stack[-1][1] if self.stack else ""

    def _silent(self):
        return bool(self.stack) and self.stack[-1][3]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags[tag] += 1
        for k, v in attrs:
            if v is None:
                continue
            if k in ("src", "xlink:href", "action", "poster") or (k == "href" and not v.startswith("#")):
                self.external += 1
        if tag == "link" or (tag == "script" and "src" in a):
            self.external += 1
        if a.get("id"):
            self.ids.add(a["id"])
        if tag in _BLOCK:
            for c in self.open:
                c["t"].append(" ")
        if tag in _VOID:
            return
        parent_ap = self._ap()
        ap = parent_ap
        if a.get("data-ap") is not None:
            ap = self.resolve(a["data-ap"], parent_ap)
        silent = self._silent() or tag in _SILENT
        cls = a.get("class") or ""
        is_math = tag == "math" or (tag in ("code", "span", "div") and _is_math_class(cls))
        if is_math and not self._silent():
            if tag == "math" and "am" in cls.split() and self.am_depth is None:
                self.am_depth = len(self.stack)       # plain-text math: its annotation carries the words
            else:
                for c in self.open:
                    c["t"].append(" mathseg ")
            silent = True
        elif tag == "annotation" and self.am_depth is not None and len(self.stack) > self.am_depth:
            silent = False
        coll = None
        if a.get("data-atom") or a.get("data-pattern"):
            coll = {"t": [], "ap": ap,
                    "ids": [self.resolve(t, ap) for t in (a.get("data-atom") or "").split()],
                    "refs": [self.resolve(t, ap) for t in a["data-ref"].split()] if a.get("data-ref") else None,
                    "pattern": [self.resolve(t, ap) for t in a["data-pattern"].split()] if a.get("data-pattern") else None}
            if is_math:
                coll["t"].append(" mathseg ")
            self.open.append(coll)
        self.stack.append((tag, ap, coll, silent))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in _VOID:
            return
        if not any(t == tag for t, *_ in self.stack):
            return
        while self.stack:
            t, _, coll, _ = self.stack.pop()
            if coll is not None:
                self._close(coll)
            if t == tag:
                break
        if self.am_depth is not None and len(self.stack) <= self.am_depth:
            self.am_depth = None
        if tag in _BLOCK:
            for c in self.open:
                c["t"].append(" ")

    def _close(self, coll):
        if coll in self.open:
            self.open.remove(coll)
        text = "".join(coll["t"])
        if coll["pattern"]:
            self.patterns.extend((p, text) for p in coll["pattern"])
        for i, aid in enumerate(coll["ids"]):
            if coll["refs"] is None:
                self.direct[aid] = text
            else:
                refs = coll["refs"]
                self.refs[aid] = [refs[i]] if len(refs) == len(coll["ids"]) else list(refs)

    def handle_data(self, data):
        if self._silent() or not self.open:
            return
        if ("$" in data or "\\" in data) and any(tag == "code" for tag, *_ in self.stack):
            data = data.translate(_CODE_LITERAL)
        for c in self.open:
            c["t"].append(data)

    def close(self):
        super().close()
        while self.stack:
            _, _, coll, _ = self.stack.pop()
            if coll is not None:
                self._close(coll)


def parse_guide(html: str) -> _Guide:
    g = _Guide()
    g.feed(html)
    g.close()
    return g



def _pattern_index(patterns):
    """{literal prefix before the first '*': [(compiled pattern, text)]}; '*' matches one list index."""
    idx = defaultdict(list)
    for pat, text in patterns:
        segs = pat.split("/")
        if "*" not in segs:
            continue
        i = segs.index("*")
        rx = re.compile("/".join(r"\d+" if s == "*" else re.escape(s) for s in segs) + r"\Z")
        idx["/".join(segs[:i])].append((rx, text))
    return idx


def _pattern_texts(aid, idx):
    segs = aid.split("/")
    for i in range(1, len(segs)):
        if segs[i].isdigit():
            for rx, text in idx.get("/".join(segs[:i]), ()):
                if rx.match(aid):
                    yield text


def _expected(view):
    exp, kinds = {}, {}
    for aid, text, mode in lv.atom_entries(view):
        exp[aid] = (text, mode)
    for b in lv.iter_blocks(view):
        k = b["kind"] if b["kind"] != "ref" else (b.get("data") or {}).get("orig_kind", "ref")
        for aid in [b.get("atom")] + list((b.get("data") or {}).get("also", ())):
            if aid:
                kinds[aid] = k
    return exp, kinds


def check(view: dict, html: str, *, contract: dict | None = None) -> dict:
    """F4: coverage report; ``report["ok"]`` is False on any missing or changed atom."""
    g = parse_guide(html)
    exp, kinds = _expected(view)
    pidx = _pattern_index(g.patterns)
    tok_cache = {}

    def toks(aid):
        if aid not in tok_cache:
            tok_cache[aid] = tokens(g.direct.get(aid, ""), expected=False)
        return tok_cache[aid]

    ptok_cache = {}

    def ptoks(t):
        if t not in ptok_cache:
            ptok_cache[t] = tokens(t, expected=False)
        return ptok_cache[t]

    by_field = defaultdict(Counter)
    how = Counter()
    missing, mismatched = [], []
    for aid, (text, _mode) in exp.items():
        field = lv.field_pattern(aid)
        literal = kinds.get(aid) == "code"
        by_field[field]["atoms"] += 1
        status = None
        if aid in g.direct:
            if kinds.get(aid) == "math" and "mathseg" in toks(aid):
                status = "direct"
            else:
                status = "direct" if contains(text, "", have_tokens=toks(aid), verbatim=literal) else "mismatch"
        elif aid in g.refs:
            targets = g.refs[aid]
            if targets and all(t in g.direct for t in targets):
                joined = [w for t in targets for w in toks(t)]
                ok = contains(text, "", have_tokens=joined, verbatim=literal) or (kinds.get(aid) == "math" and "mathseg" in joined)
                status = "ref" if ok else "mismatch"
            else:
                status = "mismatch"
        else:
            texts = list(_pattern_texts(aid, pidx))
            if texts:
                status = "pattern" if any(contains(text, "", have_tokens=ptoks(t), verbatim=literal) for t in texts) else "mismatch"
        if status is None:
            missing.append(aid)
            by_field[field]["missing"] += 1
        elif status == "mismatch":
            mismatched.append(aid)
            by_field[field]["mismatched"] += 1
        else:
            how[status] += 1
            by_field[field]["rendered"] += 1
    unexpected = sorted((set(g.direct) | set(g.refs)) - set(exp))
    report = {
        "ok": not missing and not mismatched,
        "atoms": len(exp), "rendered": sum(how.values()), "missing": len(missing),
        "mismatched": len(mismatched), "how": dict(how),
        "missing_ids": missing[:200], "mismatched_ids": mismatched[:200],
        "unexpected_rendered_ids": unexpected[:50], "unexpected_count": len(unexpected),
        "by_field": {f: dict(c) for f, c in sorted(by_field.items())},
        "offline": {"external_references": g.external, "link_tags": g.tags.get("link", 0),
                    "csp_meta": 'http-equiv="Content-Security-Policy"' in html},
        "visuals_missing": (view.get("meta") or {}).get("visuals_missing", []),
        "stale_fixed": (view.get("meta") or {}).get("stale_fixed", []),
        "excluded": view.get("excluded", {}), "excluded_reasons": view.get("excluded_reasons", {}),
        "appendix_atoms": _appendix_atoms(view),
    }
    if contract is not None:
        report["contract"] = _contract_check(contract, exp)
        c = report["contract"]
        report["excluded"] = c["excluded"]
        report["ok"] = report["ok"] and not c["unaccounted"] and not c["changed"]
    return report


def _appendix_atoms(view) -> int:
    n = 0
    for part in view.get("appendix", []):
        for b in lv._walk_blocks([part]):
            n += bool(b.get("atom")) + len((b.get("data") or {}).get("also", ())) \
                + len((b.get("data") or {}).get("covers", ()))
    return n


def _contract_check(contract, exp) -> dict:
    leaves = text = 0
    excluded = Counter()
    unaccounted, changed = [], []
    for rel, val in lv._flatten(contract):
        leaves += 1
        if not isinstance(val, str):
            excluded["(non-text value)"] += 1
            continue
        if not val.strip():
            excluded["(empty text)"] += 1
            continue
        rule = lv.exclusion_rule(rel)
        if rule:
            excluded[rule] += 1
            continue
        text += 1
        ptr = lv.pointer(rel)
        if ptr not in exp:
            unaccounted.append(ptr)
        elif lv.norm_key(exp[ptr][0]) != lv.norm_key(lv.fix_stale(val)[0]):
            changed.append(ptr)
    return {"leaves": leaves, "text_leaves": text, "excluded": dict(sorted(excluded.items())),
            "unaccounted": unaccounted[:200], "unaccounted_count": len(unaccounted),
            "changed": changed[:200], "changed_count": len(changed)}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Coverage gate for an HTML study guide.")
    ap.add_argument("contract")
    ap.add_argument("html")
    ap.add_argument("--out", default=None, help="write the JSON report here")
    ap.add_argument("--course-type", default=None)
    args = ap.parse_args(argv)
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
    html = Path(args.html).read_text(encoding="utf-8")
    view = lv.learner_view(contract, course_type=args.course_type)
    rep = check(view, html, contract=contract)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    c = rep["contract"]
    print(f"atoms={rep['atoms']} rendered={rep['rendered']} missing={rep['missing']} mismatched={rep['mismatched']} "
          f"how={rep['how']} contract_text_leaves={c['text_leaves']} unaccounted={c['unaccounted_count']} "
          f"changed={c['changed_count']} external_refs={rep['offline']['external_references']} "
          f"visuals_missing={len(rep['visuals_missing'])}")
    print("EXCLUDED_FIELDS (allowlist, counts):")
    for rule, n in rep["excluded"].items():
        print(f"  {n:7d}  {rule}: {rep['excluded_reasons'].get(rule, '')}")
    for aid in rep["missing_ids"][:10]:
        print("  MISSING", aid)
    for aid in rep["mismatched_ids"][:10]:
        print("  MISMATCH", aid)
    for aid in c["unaccounted"][:10]:
        print("  UNACCOUNTED", aid)
    print("COVERAGE OK" if rep["ok"] else "COVERAGE FAILED")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
