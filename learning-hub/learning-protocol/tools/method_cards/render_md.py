"""A method card as Markdown: what ``show`` prints and what the course tutor reproduces on request.

Uses the tutor's own formatting rules: numbered steps, ``\\[...\\]`` for each displayed formula,
fenced ``python`` code, and the recorded build output (never re-run here)."""

from __future__ import annotations

from . import discover
from .viewside import stored_ok


def find_card(data: dict, ref: str) -> dict | None:
    ref = str(ref).strip()
    for c in data.get("cards") or []:
        if ref in (c.get("id"), c.get("section"), c.get("title")) or ref == c.get("lesson_title"):
            return c
    for c in data.get("cards") or []:
        if any(k.split("#", 1)[0] == ref for k in c.get("covers") or []):
            return c
    return None


def formulas(card: dict, contract: dict) -> list[tuple[str, str]]:
    """(name, LaTeX) of every contract formula the card covers, in contract order."""
    want = {k for k in card.get("covers") or [] if "#formula:" in k}
    return [(f["name"], f["expression"]) for f in discover.items(contract) if f["key"] in want]


def card_example(card: dict, data: dict, contract: dict):
    ex = card.get("example") or {}
    sec = ex.get("section") or next((k.split("#", 1)[0] for k in card.get("covers") or []), "")
    w = discover.find_example(contract, sec, ex.get("title", "")) if ex.get("title") else None
    chk = next((k for k in data.get("checks") or [] if k["section"] == sec and k["example"] == ex.get("title")), None)
    return ex, w, chk


def _bullets(items, numbered=False) -> list[str]:
    return [f"{i}. {t}" if numbered else f"- {t}" for i, t in enumerate(items or [], 1)]


def card_markdown(card: dict, data: dict, contract: dict) -> str:
    out = [f"## Method card: {card['title']}", f"*{data.get('label')} · lesson {card.get('section')}*", "",
           "**When to use it**", *_bullets(card.get("when")), ""]
    fs = formulas(card, contract)
    if fs or card.get("pattern"):
        out.append("**Formula**" if fs else "**Pattern**")
        for name, tex in fs:
            out += [f"{name}:", f"\\[{tex}\\]"]
        for p in card.get("pattern") or []:
            out.append(f"- `{p}`" if card.get("pattern_code") else f"- {p}")
        out.append("")
    out += ["**Steps**", *_bullets(card.get("steps"), True), "",
            "**Checks before you box the answer**", *_bullets(card.get("checks")), "",
            "**Pitfalls**", *_bullets(card.get("pitfalls")), ""]
    ex, w, chk = card_example(card, data, contract)
    out.append(f"**Worked example: {ex.get('title') or ex.get('task') or ''}**")
    if w is not None:
        out += [f"Question: {w.get('question', '')}", ""]
        for i, st in enumerate(w.get("steps") or [], 1):
            work = st.get("work", "") if isinstance(st, dict) else str(st)
            fmt = st.get("format") if isinstance(st, dict) else ""
            line = f"\\[{work}\\]" if fmt == "math" else work
            why = st.get("reason") if isinstance(st, dict) else ""
            out.append(f"{i}. {line}" + (f" — {why}" if why else ""))
        out += ["", f"Answer: {w.get('answer', '')}", ""]
    else:
        if ex.get("task"):
            out.append(f"Task: {ex['task']}")
        out += _bullets(ex.get("lines"), True)
        if ex.get("answer"):
            out.append(f"Answer: {ex['answer']}")
        out.append("")
    if chk is not None:
        out += ["Python check (run at build time):", "```python", chk["code"].rstrip(), "```"]
        if stored_ok(chk):
            out += ["Output:", "```", (chk.get("output") or "").rstrip() or "(no printed output)", "```"]
            out += [f"- `{r['var']}` = {r.get('computed')} matches the card's {r['text']}" for r in chk.get("result") or []]
        else:
            out.append("Output not recorded for this version: run `python -m tools.method_cards build <course> --write`.")
        out.append("")
    out += ["**On the exam sheet**", *_bullets(card.get("sheet"), True)]
    return "\n".join(out) + "\n"
