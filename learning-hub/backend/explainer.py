"""The step-by-step explainer: a Create kind made here, offline (R17 K8, gap G1).

One guide section's worked example -- or, when the section has none, its exam procedure --
becomes one frame per step. Nothing is generated and no maker is involved: the steps are the
study package's own (``study_package.json`` found through B1's catalog resolver, read only),
the words are the learner view's stale-fixed atom texts when ``learner_view.py`` is present,
maths is A4's MathML and each frame's road map is A4's SVG engine, both through the render
bridge (``render_bridge.render_text`` and ``create_resources.draw``). No model, no
subprocess, no network.

* ``ordered_steps(example)`` -- worked example -> its steps in solving order. The ONE
  extraction of steps; G6's faded worked examples reuse it.
* ``section_steps(course, section_id, topic, prompt)`` -- the spec a creation keeps.
* ``frames_view(spec)`` -- what the card reads: the rendered frames, question and answer.

Bad input raises ``ValueError`` (the server's 400).
"""
from __future__ import annotations

import re
import threading

SOURCES = ("worked-example", "procedure")
WORK_KEYS = ("work", "write")             # what goes on the exam sheet
REASON_KEYS = ("reason", "action")        # why / what to do
MAX_STEPS = 20
MAX_TEXT = 2000
MAX_KNOWNS = 8
MAX_DETAIL = 56                           # characters of a step shown in the SVG road map
_WORD = re.compile(r"[^\W_]{3,}", re.U)
_NUMBERED = re.compile(r"^\s*(?:unit|section)?\s*\d+(?:\.\d+)*[.:)]?\s+")
_CACHE: dict = {}
_LOCK = threading.Lock()


def _clip(text, high=MAX_TEXT):
    return text if len(text) <= high else text[:high - 1].rstrip() + "\u2026"


def _norm(value):
    value = _NUMBERED.sub("", str(value or "").lower())
    return " ".join(re.sub(r"[^\w]+", " ", value).split())


def _pointer(parts):
    import practice
    return practice._ptr(parts)


def _atom(texts, parts, raw):
    """The guide's (stale-fixed) text for one atom, else the raw text; '' when there is none."""
    import practice
    found = practice._text(texts, tuple(parts), raw)
    return _clip(found.strip()) if found else ""


def ordered_steps(example, *, texts=None, pointer=()):
    """Worked example -> its steps in solving order: ``[{n, work, format, reason, pointer}]``.

    ``example`` is one ``worked_examples[]`` entry of a section (``{steps: [{work, format?,
    reason?}]}``) or a section's ``procedure`` list (``[{step, action, write}]``); a bare
    string step is its own work. The order is the list order, unless EVERY step carries a
    numeric ``step``: then that number. ``work`` is what is written on the exam sheet
    (``work``, else ``write``), ``reason`` why (``reason``, else ``action``); a step with only
    one of them shows that one as its work, and a step with neither is dropped. ``format``
    is ``"math"`` only when the package says so (the work is then one LaTeX expression);
    anything else is ``"text"`` (Markdown, with ``$...$`` inline maths). ``texts``
    (``learner_view.atom_texts``) and ``pointer`` (the JSON-pointer parts of ``example`` in
    the package) swap in the guide's stale-fixed text and give every step its atom pointer,
    which G6 uses as the step's item id. At most ``MAX_STEPS`` steps; [] when there are none.
    """
    if isinstance(example, dict):
        rows, base = example.get("steps"), tuple(pointer) + ("steps",)
    else:
        rows, base = example, tuple(pointer)
    if not isinstance(rows, list):
        return []
    numbered = [r.get("step") for r in rows if isinstance(r, dict)]
    if len(numbered) == len(rows) and all(str(v).strip().isdigit() for v in numbered):
        order = sorted(range(len(rows)), key=lambda i: int(str(rows[i]["step"]).strip()))
    else:
        order = list(range(len(rows)))
    out = []
    for i in order:
        row, parts = rows[i], base + (i,)
        if isinstance(row, str):
            work, reason, fmt, at = _atom(texts, parts, row), "", "text", parts
        elif isinstance(row, dict):
            wk = next((k for k in WORK_KEYS if isinstance(row.get(k), str) and row[k].strip()), None)
            rk = next((k for k in REASON_KEYS if isinstance(row.get(k), str) and row[k].strip()), None)
            work = _atom(texts, parts + (wk,), row[wk]) if wk else ""
            reason = _atom(texts, parts + (rk,), row[rk]) if rk else ""
            fmt = "math" if wk and row.get("format") == "math" else "text"
            if not work:
                work, reason = reason, ""
            at = parts
        else:
            continue
        if not work:
            continue
        out.append({"n": len(out) + 1, "work": work, "format": fmt, "reason": reason, "pointer": _pointer(at)})
        if len(out) >= MAX_STEPS:
            break
    return out


# ------------------------------------------------------------------ the course's sections

def _sections(course):
    """[(section id, title, pointer parts, section)] in guide order, plus the atom texts.

    Section ids are the learner view's (``practice.guide``), so ``section_id`` from the reader
    and from a practice scope name the same section here."""
    import practice
    root = practice.protocol_root()
    contract, _label, key = practice._load_contract(course, None, root)
    if not isinstance(contract, dict):
        raise ValueError("This course has no study guide in the configured Learning Protocol catalog.")
    module = practice.learner_view_module(root)
    cache_key = (course, key, id(module)) if key else None
    with _LOCK:
        if cache_key and cache_key in _CACHE:
            return _CACHE[cache_key]
    texts = None
    if module is not None:
        try:
            texts = module.atom_texts(module.learner_view(contract))
        except Exception:  # noqa: BLE001 - without the learner view the raw package text is shown
            texts = None
    index = practice.guide(course, root=root)
    ids = [[s.get("id") for s in u.get("sections", [])] for u in index.get("units", [])] \
        if index.get("state") == "ready" else []
    rows = []
    for upos, (ui, _uid, _unit, sections) in enumerate(practice._layout(contract)):
        for spos, (si, sid, section) in enumerate(sections):
            if upos < len(ids) and spos < len(ids[upos]) and ids[upos][spos]:
                sid = ids[upos][spos]
            title = section.get("title") if isinstance(section.get("title"), str) else ""
            rows.append((sid, title, ("units", ui, "sections", si), section))
    result = (rows, texts)
    if cache_key:
        with _LOCK:
            if len(_CACHE) >= 16:
                _CACHE.clear()
            _CACHE[cache_key] = result
    return result


def _find(rows, section_id, topic):
    if section_id:
        found = next((r for r in rows if r[0] == section_id), None)
        if found:
            return found
    wanted = _norm(topic)
    return next((r for r in rows if wanted and _norm(r[1]) == wanted), None)


def _score(focus, example):
    words = {w.lower() for w in _WORD.findall(focus or "")}
    if not words:
        return 0
    have = {w.lower() for w in _WORD.findall(" ".join(str(example.get(k) or "") for k in ("title", "question")))}
    return len(words & have)


def section_steps(course, section_id=None, topic="", prompt=""):
    """The explainer spec for one guide section, or None when it has nothing to step through.

    The section is ``section_id`` (a learner-view id such as ``s-1-2``), else the section
    whose title is ``topic``. Of its worked examples with steps, the one that best matches
    the learner's focus (``prompt``, or ``topic`` when it is not just the section title) is
    walked; with no focus, the one with the most steps (the fullest procedure; the earliest
    on a tie). With no worked example, the section's ``procedure`` is walked instead.
    Raises ``ValueError`` when the course has no guide or the section cannot be found."""
    rows, texts = _sections(course)
    found = _find(rows, section_id, topic)
    if found is None:
        raise ValueError("Open a section of the study guide first, then ask for a step-by-step explainer.")
    sid, title, parts, section = found
    focus = prompt or (topic if _norm(topic) != _norm(title) else "")
    candidates = []
    for i, example in enumerate(section.get("worked_examples") or []):
        if isinstance(example, dict):
            here = parts + ("worked_examples", i)
            steps = ordered_steps(example, texts=texts, pointer=here)
            if steps:
                candidates.append((_score(focus, example), len(steps), -i, i, example, here, steps))
    base = {"section_id": sid, "section_title": title}
    if candidates:
        _s, _n, _o, _i, example, here, steps = max(candidates, key=lambda c: c[:3])
        knowns = example.get("knowns") if isinstance(example.get("knowns"), list) else []
        return {**base, "source": "worked-example", "pointer": _pointer(here),
                "title": _atom(texts, here + ("title",), example.get("title")) or title,
                "question": _atom(texts, here + ("question",), example.get("question")),
                "knowns": [t for j, k in enumerate(knowns[:MAX_KNOWNS])
                           for t in [_atom(texts, here + ("knowns", j), k)] if t],
                "answer": _atom(texts, here + ("answer",), example.get("answer")),
                "exam_tip": _atom(texts, here + ("exam_tip",), example.get("exam_tip")),
                "steps": steps}
    here = parts + ("procedure",)
    steps = ordered_steps(section.get("procedure"), texts=texts, pointer=here)
    if not steps:
        return None
    return {**base, "source": "procedure", "pointer": _pointer(here), "title": f"How to solve it: {title}".strip(),
            "question": "", "knowns": [], "answer": "", "exam_tip": "", "steps": steps}


# ------------------------------------------------------------------ what the card reads

def _html(text, *, math=False):
    """One text through the render bridge: MathML for a ``math`` step, else Markdown."""
    import render_bridge
    if not text:
        return ""
    if math:
        return render_bridge.render_text(text, kind="math", display=True)["html"]
    return render_bridge.render_text(text, kind="markdown")["html"]


def _detail(step):
    text = " ".join((step["reason"] or step["work"]).replace("$", "").replace("\\", " ").split())
    return _clip(text, MAX_DETAIL)


def road_map(spec, k):
    """The visual spec of frame ``k``: every step as a box, the first ``k`` with their words."""
    steps = spec["steps"]
    return {"kind": "sequence", "title": f"Road map: step {k} of {len(steps)}",
            "alt_text": f"Step {k} of {len(steps)}: {_detail(steps[k - 1])}",
            "nodes": [{"label": f"Step {s['n']}", "detail": _detail(s) if s["n"] <= k else ""} for s in steps]}


def frames_view(spec):
    """The card's fields for a kept spec: ``frames`` ([{n, work_html, reason_html, figure_html}]),
    ``question_html``, ``knowns_html``, ``answer_html``, ``tip_html``, ``title`` and ``source``.
    Every fragment is the render bridge's (escape-first engines, ``safe_fragment``-checked); a
    road map the SVG engine cannot draw is left out, never shown broken."""
    from create_resources import draw  # lazy: create_resources imports this module lazily too
    steps = spec.get("steps") if isinstance(spec.get("steps"), list) else []
    frames = []
    for step in steps[:MAX_STEPS]:
        k = len(frames) + 1
        frames.append({"n": k, "work_html": _html(step["work"], math=step.get("format") == "math"),
                       "reason_html": _html(step.get("reason") or ""), "figure_html": draw(road_map(spec, k)) or ""})
    knowns = spec.get("knowns") or []
    return {"title": str(spec.get("title") or spec.get("section_title") or "")[:300],
            "source": spec.get("source") if spec.get("source") in SOURCES else "worked-example",
            "frames": frames, "question_html": _html(spec.get("question") or ""),
            "knowns_html": _html("\n".join(f"- {k}" for k in knowns)) if knowns else "",
            "answer_html": _html(spec.get("answer") or ""), "tip_html": _html(spec.get("exam_tip") or "")}
