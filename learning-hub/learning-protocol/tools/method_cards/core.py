"""Coverage, build and freshness logic shared by the CLI, the guide renderer and the tutor."""

from __future__ import annotations

import platform
import re

from . import discover, overlay as ov, verify

_WS = re.compile(r"\s+")


def norm(text: str) -> str:
    """Whitespace-free, dollar-free text for 'does the card show this claim' checks."""
    t = str(text or "")
    for a, b in (("{,}", ","), ("\\dfrac", "\\frac"), ("\\tfrac", "\\frac"), ("\\left", ""), ("\\right", ""),
                 ("\\,", ""), ("\\;", ""), ("\\!", ""), ("$", ""), ("\u2212", "-")):
        t = t.replace(a, b)
    return _WS.sub("", t)


def check_coverage(contract: dict, cards: dict | None = None) -> dict:
    """{"found", "carded", "missing"} for formulas/procedures/rules, plus the examples and labs view.

    ``cards`` is an overlay dict; when omitted the overlay is found by the contract's course code.
    Pure and fast: nothing is executed (``build`` does that)."""
    found = discover.items(contract)
    data = cards if cards is not None else ov.overlay_for(contract)
    covers = set()
    for c in (data or {}).get("cards") or []:
        covers.update(c.get("covers") or [])
    keys = [f["key"] for f in found]
    missing = [k for k in keys if k not in covers]
    exs = discover.examples(contract)
    good = verified_examples(data, contract)
    labs = discover.labs(contract)
    lab_state = {x.get("key"): x for x in (data or {}).get("labs") or []}
    home = str(((data or {}).get("applies_to") or [""])[0])
    code = str((contract.get("meta") or {}).get("course_code") or "")
    stale = sorted(covers - set(keys)) if code == home else []     # shared overlays cover other contracts too
    return {"found": len(keys), "carded": len(keys) - len(missing), "missing": missing,
            "overlay": (data or {}).get("_path"), "course_code": (contract.get("meta") or {}).get("course_code"),
            "examples": {"found": len(exs), "verified": sum(e["key"] in good for e in exs),
                         "missing": [e["key"] for e in exs if e["key"] not in good]},
            "labs": {"found": len(labs), "matched": sum(lab_state.get(x["key"], {}).get("status") == "ok" for x in labs),
                     "skipped": sum(str(lab_state.get(x["key"], {}).get("status", "")).startswith("skipped")
                                    for x in labs)},
            "stale_covers": stale}


def check_key(chk: dict) -> str:
    return f"{chk['section']}#example:{chk['example']}"


def verified_examples(data: dict | None, contract: dict) -> set:
    """Example keys with a stored, current, passing check whose claims are shown by the contract."""
    out = set()
    for chk in (data or {}).get("checks") or []:
        if chk.get("status") != "ok" or chk.get("code_sha256") != ov.code_sha(chk["code"]):
            continue
        w = discover.find_example(contract, chk["section"], chk["example"])
        if w is not None and not tie_problems(chk, discover.example_text(w)):
            out.add(check_key(chk))
    return out


def tie_problems(chk: dict, shown: str) -> list[str]:
    """Each claim's text must be what the card shows: a substring of the answer or worked steps."""
    have = norm(shown)
    return [f"{chk['id']}: claim {cl['text']!r} is not shown in the example"
            for cl in chk.get("claims") or [] if norm(cl["text"]) not in have]


def items_for(data: dict, contract: dict | None) -> list[dict]:
    items = [{"id": c["id"], "mode": "check", "code": c["code"], "claims": c["claims"]} for c in data.get("checks") or []]
    if contract is not None and data.get("run_labs"):
        for lab in discover.labs(contract):
            items.append({"id": "lab:" + lab["key"], "mode": "lab", "code": lab["code"], "expected": lab["expected"],
                          "key": lab["key"], "n": lab["n"]})
    return items


def build(data: dict, contract: dict, *, write: bool = False) -> dict:
    """Run every check (and lab) now; compare with the cards; optionally store the outputs."""
    items = items_for(data, contract)
    res = verify.run(items)
    errors, rows = [], []
    for chk in data.get("checks") or []:
        r = res.get(chk["id"]) or {"ok": False, "error": "not run", "stdout": "", "claims": []}
        w = discover.find_example(contract, chk["section"], chk["example"])
        probs = ["{}: no worked example {!r} in {!r}".format(chk["id"], chk["example"], chk["section"])] if w is None \
            else tie_problems(chk, discover.example_text(w))
        if not r.get("ok"):
            bad = [f"{c['text']!r}: {c.get('why')}" for c in r.get("claims") or [] if not c.get("ok")]
            probs.append(f"{chk['id']}: " + (r.get("error") or "; ".join(bad) or "failed"))
        if not write:
            cur_sha = ov.code_sha(chk["code"])
            if chk.get("output") is None:
                probs.append(f"{chk['id']}: check has not been built yet (missing recorded output)")
            elif chk.get("code_sha256") != cur_sha:
                probs.append(f"{chk['id']}: code modified since last build (code sha mismatch)")
            elif chk.get("output") != r.get("stdout"):
                probs.append(f"{chk['id']}: output changed since the last recorded build")
        errors += probs
        rows.append({"id": chk["id"], "ok": not probs, "stdout": r.get("stdout", ""), "claims": r.get("claims", [])})
        if write:
            chk["output"] = r.get("stdout", "")
            chk["code_sha256"] = ov.code_sha(chk["code"])
            chk["status"] = "ok" if not probs else "failed"
            chk["result"] = [{"var": c["var"], "text": c["text"], "ok": c.get("ok"), "computed": c.get("computed")}
                             for c in r.get("claims") or []]
    labs = []
    recorded_labs = {x["key"]: x for x in (data.get("labs") or [])}
    for it in items:
        if it["mode"] != "lab":
            continue
        r = dict(res.get(it["id"]) or {}, mode="lab")
        skip = verify.skipped(r)
        status = "ok" if r.get("ok") else (f"skipped: {skip}" if skip else "failed")
        if status == "failed":
            errors.append(f"{it['key']}: {r.get('error') or 'failed'}")
        if not write and data.get("run_labs"):
            rec = recorded_labs.get(it["key"])
            cur_sha = ov.code_sha(it["code"])
            if not rec:
                errors.append(f"{it['key']}: lab has not been recorded in build")
            elif rec.get("code_sha256") != cur_sha:
                errors.append(f"{it['key']}: lab code modified since last build")
            elif rec.get("status") == "ok" and status == "ok" and rec.get("stdout") != r.get("stdout"):
                errors.append(f"{it['key']}: lab output changed since last build")
        labs.append({"key": it["key"], "n": it["n"], "code_sha256": ov.code_sha(it["code"]), "status": status,
                     "stdout": r.get("stdout", "")})
    if write:
        if data.get("run_labs"):
            data["labs"] = labs
        data["built_with"] = {"python": platform.python_version(), "sympy": _version("sympy")}
        ov.write(data)
    return {"checks": len(rows), "passed": sum(r["ok"] for r in rows), "errors": errors, "rows": rows,
            "labs": {"run": len(labs), "matched": sum(x["status"] == "ok" for x in labs),
                     "skipped": sum(x["status"].startswith("skipped") for x in labs)}}


def _version(mod: str) -> str:
    try:
        return __import__(mod).__version__
    except Exception:  # noqa: BLE001
        return "absent"
