"""The step-by-step explainer: a Create kind made here, offline (R17 K8, gap G1).

One guide section's worked example, exam procedure, or key points become one frame per step.
Nothing is generated and no maker is involved: the steps are the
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

import json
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
        explicit_pointer = None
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
            if isinstance(row.get("pointer"), str) and row["pointer"].startswith("/"):
                explicit_pointer = row["pointer"]
        else:
            continue
        if not work:
            continue
        out.append({"n": len(out) + 1, "work": work, "format": fmt, "reason": reason,
                    "pointer": explicit_pointer or _pointer(at)})
        if len(out) >= MAX_STEPS:
            break
    return out


# ------------------------------------------------------------------ the course's sections

def _view_cell(cell):
    nodes = cell if isinstance(cell, list) else [cell]
    texts, atom, math = [], None, False
    for node in nodes:
        if not isinstance(node, dict):
            continue
        if isinstance(node.get("text"), str) and node["text"].strip():
            texts.append(node["text"].strip())
        if atom is None and isinstance(node.get("atom"), str):
            atom = node["atom"]
        math = math or node.get("kind") == "math"
    return " ".join(texts), atom, math


def _published_sections(course):
    """Contract-shaped section material from the learner view an installed guide ships."""
    import practice
    path = practice.published_view_path(course)
    try:
        if path.stat().st_size > 64 * 1024 * 1024:
            return None
        view = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(view, dict):
        return None
    rows = []
    for ui, unit in enumerate(view.get("units") or []):
        if not isinstance(unit, dict):
            continue
        for si, section in enumerate(unit.get("sections") or []):
            if not isinstance(section, dict) or not isinstance(section.get("id"), str):
                continue
            blocks = section.get("blocks") or []
            base_pointer = section.get("ptr") or f"/units/{ui}/sections/{si}"
            worked = []
            for node in practice._walk_view(blocks):
                if node.get("kind") != "worked" or not isinstance(node.get("data"), dict):
                    continue
                data = node["data"]
                base = f"{base_pointer}/worked_examples/{len(worked)}"
                steps = []
                for ri, cells in enumerate(data.get("steps") or []):
                    if not isinstance(cells, list) or not cells:
                        continue
                    work, atom, math = _view_cell(cells[0])
                    reason = _view_cell(cells[1])[0] if len(cells) > 1 else ""
                    if not work:
                        continue
                    pointer = atom.rsplit("/", 1)[0] if atom else f"{base}/steps/{ri}"
                    steps.append({"work": work, "reason": reason,
                                  "format": "math" if math else "text", "pointer": pointer})
                if not steps:
                    continue
                knowns = []
                for setup in data.get("setup") or []:
                    setup_data = setup.get("data") if isinstance(setup, dict) else {}
                    if not isinstance(setup_data, dict) or str(setup_data.get("label", "")).lower() != "knowns":
                        continue
                    knowns += [practice._view_text(item) for item in setup_data.get("items") or []
                               if practice._view_text(item)]
                answer = next((practice._view_text(node) for node in data.get("reveal") or []
                               if isinstance(node, dict) and str(node.get("atom", "")).endswith("/answer")), "")
                exam_tip = next((practice._view_text(node) for node in data.get("after") or []
                                 if isinstance(node, dict) and str(node.get("atom", "")).endswith("/exam_tip")), "")
                worked.append({
                    "title": practice._view_text(data.get("title")),
                    "question": practice._view_text(data.get("question")),
                    "knowns": knowns[:MAX_KNOWNS], "answer": answer, "exam_tip": exam_tip,
                    "steps": steps, "pointer": base,
                })
            procedure = []
            procedure_pointer = f"{base_pointer}/procedure"
            for node in practice._walk_view(blocks):
                data = node.get("data") if isinstance(node.get("data"), dict) else {}
                if node.get("kind") != "table" or str(data.get("title", "")).lower() != "procedure":
                    continue
                for ri, cells in enumerate(data.get("rows") or []):
                    if not isinstance(cells, list) or len(cells) < 3:
                        continue
                    step_text, step_atom, _ = _view_cell(cells[0])
                    action = _view_cell(cells[1])[0]
                    write, write_atom, _ = _view_cell(cells[2])
                    if not (action or write):
                        continue
                    atom = write_atom or step_atom
                    pointer = atom.rsplit("/", 1)[0] if atom else f"{procedure_pointer}/{ri}"
                    procedure.append({"step": step_text, "action": action, "write": write, "pointer": pointer})
            material = {"worked_examples": worked, "procedure": procedure,
                        "_procedure_pointer": procedure_pointer}
            if not worked and not procedure:
                atoms = {atom: text for node in practice._walk_view(blocks)
                         if (atom := practice._view_atom(node)) and (text := practice._view_text(node))}
                for field in ("key_points", "cando"):
                    pointer = f"{base_pointer}/{field}"
                    entries = [(atom, text) for atom, text in atoms.items() if atom.startswith(pointer + "/")]
                    material[field] = [text for _, text in entries]
                    if field == "key_points":
                        material["_key_points_pointer"] = pointer
                        material["_key_point_atoms"] = [atom for atom, _ in entries]
            rows.append((section["id"], practice._view_text(section.get("title")), (), material))
    return rows


def _sections(course):
    """[(section id, title, pointer parts, section)] in guide order, plus the atom texts.

    Section ids are the learner view's (``practice.guide``), so ``section_id`` from the reader
    and from a practice scope name the same section here."""
    import practice
    root = practice.protocol_root()
    contract, _label, key = practice._load_contract(course, None, root)
    if not isinstance(contract, dict):
        published = _published_sections(course)
        if published is not None:
            return published, None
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
    on a tie). With no worked example, use the section's ``procedure`` or key points.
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
        return {**base, "source": "worked-example", "pointer": example.get("pointer") or _pointer(here),
                "title": _atom(texts, here + ("title",), example.get("title")) or title,
                "question": _atom(texts, here + ("question",), example.get("question")),
                "knowns": [t for j, k in enumerate(knowns[:MAX_KNOWNS])
                           for t in [_atom(texts, here + ("knowns", j), k)] if t],
                "answer": _atom(texts, here + ("answer",), example.get("answer")),
                "exam_tip": _atom(texts, here + ("exam_tip",), example.get("exam_tip")),
                "steps": steps}
    here = parts + ("procedure",)
    steps = ordered_steps(section.get("procedure"), texts=texts, pointer=here)
    pointer = section.get("_procedure_pointer") or _pointer(here)
    if not steps:
        key_points = [kp for kp in (section.get("key_points") or []) if isinstance(kp, str) and kp.strip()]
        if key_points:
            here = parts + ("key_points",)
            cando = section.get("cando")
            reason_hint = cando[0].strip() if isinstance(cando, list) and cando and isinstance(cando[0], str) else ""
            raw_steps = [{"work": kp.strip(), "reason": reason_hint if idx == 0 else ""} for idx, kp in enumerate(key_points[:MAX_STEPS])]
            pointer = section.get("_key_points_pointer") or _pointer(here)
            for step, atom in zip(raw_steps, section.get("_key_point_atoms", [])):
                step["pointer"] = atom
            steps = ordered_steps(raw_steps, texts=None, pointer=here)
    if not steps:
        return None
    return {**base, "source": "procedure", "pointer": pointer,
            "title": f"How to solve it: {title}".strip(),
            "question": "", "knowns": [], "answer": "", "exam_tip": "", "steps": steps}


# ------------------------------------------------------------------ what the card reads

def _html(text, *, math=False):
    """One text through the render bridge: MathML for a ``math`` step, else Markdown."""
    import render_bridge
    if not text:
        return ""
    if math:
        return render_bridge.render_text(text, kind="math", display=True)["html"]
    return render_bridge.render_text(text, kind="markdown", auto_math=False)["html"]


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
