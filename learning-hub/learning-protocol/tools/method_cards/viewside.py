"""What the renderer needs: cards and checks indexed by lesson, and the build-time freshness gate."""

from __future__ import annotations

import hashlib
import json
import os

from . import overlay as ov
from .core import norm, tie_problems

_RUNS: dict = {}          # sha of all check codes -> fresh results (one execution per process)


def lessons(view: dict) -> dict:
    """{section ptr: (number, title)} for every lesson of a learner view."""
    out = {}
    for part in list(view.get("units", [])) + list(view.get("back", [])):
        for s in part.get("sections", []):
            if s.get("ptr"):
                out[s["ptr"]] = (str(s.get("number") or ""), str(s.get("title") or "").strip())
    return out


def lesson_of(atom: str, view: dict):
    """(number, title) of the lesson that holds ``atom`` (a contract pointer), or None."""
    best = None
    for ptr, nt in lessons(view).items():
        if atom == ptr or atom.startswith(ptr + "/"):
            if best is None or len(ptr) > len(best[0]):
                best = (ptr, nt)
    return best[1] if best else None


def atom_texts(view: dict) -> dict:
    from ..guide_html.learner_view import iter_blocks
    texts, refs = {}, {}
    for b in iter_blocks(view):
        a = b.get("atom")
        if not a:
            continue
        d = b.get("data") or {}
        if b.get("kind") == "ref" and d.get("refs"):
            refs[a] = d["refs"][0]
        if isinstance(b.get("text"), str):
            texts[a] = b["text"]
        for extra in d.get("also") or ():
            if isinstance(b.get("text"), str):
                texts.setdefault(extra, b["text"])
    for a, r in refs.items():
        if a not in texts or not texts[a]:
            texts[a] = texts.get(r, "")
    return texts


def shown_examples(view: dict) -> dict:
    """{(section title, example title): answer + worked steps text} for every worked example shown."""
    texts = atom_texts(view)
    out = {}
    for a, t in texts.items():
        if a.endswith("/title") and "/worked_examples/" in a:
            base = a[: -len("/title")]
            lesson = lesson_of(base, view)
            if not lesson:
                continue
            body = [v for k, v in texts.items() if k == base + "/answer" or k.startswith(base + "/steps/")]
            out[(lesson[1], t.strip())] = "\n".join(body)
    return out


def index(data: dict | None) -> dict:
    """{"cards": {section title: [card, ...]}, "checks": {(section, example): check}, "labs": {key: lab}}."""
    if not data:
        return {"cards": {}, "checks": {}, "labs": {}}
    cards = {}
    for c in data.get("cards") or []:
        seen_secs = set()
        for key in c.get("covers") or []:
            sec = key.split("#", 1)[0]
            if sec not in seen_secs:
                seen_secs.add(sec)
                cards.setdefault(sec, []).append(c)
    checks = {(k["section"], k["example"]): k for k in data.get("checks") or []}
    return {"cards": cards, "checks": checks, "labs": {x["key"]: x for x in data.get("labs") or []}}


def stored_ok(chk: dict) -> bool:
    return chk.get("status") == "ok" and chk.get("code_sha256") == ov.code_sha(chk["code"]) \
        and chk.get("output") is not None


def fresh_problems(data: dict, view: dict) -> list[str]:
    """The build gate for one guide: re-run every check now and compare with what the cards show.

    Fails on a claim that does not match its computed value, a claim the shown example does not
    contain, a check whose code changed since its output was recorded, or recorded output that
    differs from the fresh run.  ``METHOD_CARDS_RUN=0`` skips the execution (not the other checks)."""
    from . import verify
    probs = []
    if not data.get("checks"):
        return probs
    shown = shown_examples(view)
    checks = [c for c in data.get("checks") or [] if (c["section"], c["example"]) in shown]
    for c in checks:
        probs += tie_problems(c, shown[(c["section"], c["example"])])
        if not stored_ok(c):
            probs.append(f"{c['id']}: recorded output is missing or stale; run "
                         f"python -m tools.method_cards build <course> --write")
    if os.environ.get("METHOD_CARDS_RUN", "1") == "0" or not checks:
        return probs
    items = [{"id": c["id"], "mode": "check", "code": c["code"], "claims": c["claims"]} for c in checks]
    key = hashlib.sha256(json.dumps(items, sort_keys=True).encode("utf-8")).hexdigest()
    if key not in _RUNS:
        _RUNS[key] = verify.run(items)
    res = _RUNS[key]
    for c in checks:
        r = res.get(c["id"]) or {}
        if not r.get("ok"):
            bad = [f"{x['text']!r}: {x.get('why')}" for x in r.get("claims") or [] if not x.get("ok")]
            probs.append(f"{c['id']}: " + (r.get("error") or "; ".join(bad) or "failed"))
        elif c.get("output") is not None and r.get("stdout") != c["output"]:
            probs.append(f"{c['id']}: output differs from the recorded build output")
    return probs


__all__ = ["lessons", "lesson_of", "shown_examples", "index", "stored_ok", "fresh_problems", "norm"]
