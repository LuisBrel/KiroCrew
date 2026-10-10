"""Find every formula, procedure and grammar rule a contract teaches, and the worked examples
whose answers carry numbers.

Items are keyed by the section TITLE (stable across contract excerpts and the German level
contracts, which renumber the same lessons), never by a JSON pointer index:

    "<section title>#formula:<formula name>"
    "<section title>#procedure"
    "<section title>#rule"                    (language contracts: a lesson with paradigm tables)
    "<section title>#example:<example title>" (worked example whose answer contains a digit)
    "<section title>#lab:<lab id>"            (execution lab with code and expected stdout)
"""

from __future__ import annotations

import re

_DIGIT = re.compile(r"\d")


def sections(contract: dict):
    """(pointer, section) for every unit lesson, in order."""
    for ui, u in enumerate(contract.get("units") or []):
        for si, s in enumerate(u.get("sections") or []):
            if isinstance(s, dict):
                yield f"/units/{ui}/sections/{si}", s


def course_type(contract: dict) -> str:
    return str((contract.get("meta") or {}).get("course_type") or "").strip().lower()


def items(contract: dict) -> list[dict]:
    """Formulas, procedures and grammar rules found in the contract (what needs a method card)."""
    out = []
    lang = course_type(contract) == "language"
    for ptr, s in sections(contract):
        title = str(s.get("title") or "").strip()
        num = str(s.get("number") or "")
        base = {"number": num, "title": title}
        for fi, f in enumerate(s.get("formulas") or []):
            if isinstance(f, dict) and f.get("expression"):
                name = str(f.get("name") or f"formula {fi + 1}").strip()
                out.append(dict(base, key=f"{title}#formula:{name}", kind="formula", name=name,
                                ptr=f"{ptr}/formulas/{fi}", expression=f["expression"]))
        if s.get("procedure"):
            out.append(dict(base, key=f"{title}#procedure", kind="procedure", name="procedure",
                            ptr=f"{ptr}/procedure"))
        if lang and s.get("paradigms"):
            out.append(dict(base, key=f"{title}#rule", kind="rule", name="grammar rule",
                            ptr=f"{ptr}/paradigms"))
    return out


def examples(contract: dict) -> list[dict]:
    """Worked examples whose answer contains a number: each needs a build-time Python check."""
    out = []
    for ptr, s in sections(contract):
        title = str(s.get("title") or "").strip()
        for wi, w in enumerate(s.get("worked_examples") or []):
            if not isinstance(w, dict):
                continue
            ans = str(w.get("answer") or "")
            if _DIGIT.search(ans):
                et = str(w.get("title") or f"example {wi + 1}").strip()
                out.append({"key": f"{title}#example:{et}", "number": str(s.get("number") or ""),
                            "title": title, "example": et, "ptr": f"{ptr}/worked_examples/{wi}",
                            "text": example_text(w)})
    return out


def example_text(w: dict) -> str:
    """The text a claim must appear in: the answer and the worked steps (not the question)."""
    parts = [str(w.get("answer") or "")]
    for st in w.get("steps") or []:
        if isinstance(st, dict):
            parts.append(str(st.get("work") or ""))
        elif isinstance(st, (list, tuple)) and st:
            parts.append(str(st[0]))
    return "\n".join(parts)


def labs(contract: dict) -> list[dict]:
    """Execution labs with code and an expected stdout (run at build time, compared exactly)."""
    out = []
    for ptr, s in sections(contract):
        title = str(s.get("title") or "").strip()
        for li, lab in enumerate(s.get("execution_labs") or []):
            if isinstance(lab, dict) and lab.get("code") and isinstance(lab.get("expected_stdout"), str):
                lid = str(lab.get("id") or f"lab {li + 1}")
                out.append({"key": f"{title}#lab:{lid}", "number": str(s.get("number") or ""),
                            "title": title, "id": lid, "n": li, "ptr": f"{ptr}/execution_labs/{li}",
                            "code": lab["code"], "expected": lab["expected_stdout"]})
    return out


def find_example(contract: dict, section_title: str, example_title: str) -> dict | None:
    for _, s in sections(contract):
        if str(s.get("title") or "").strip() == section_title:
            for w in s.get("worked_examples") or []:
                if isinstance(w, dict) and str(w.get("title") or "").strip() == example_title:
                    return w
    return None
