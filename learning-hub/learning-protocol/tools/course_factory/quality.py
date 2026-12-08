"""``aion course quality <slug>``: the course-factory scorecard -- the six gates plus the rubric.

``scorecard(contract, slug=..., course_dir=..., output_dir=..., manifest=...)`` runs:

* the six gates, by calling ``gates.run_gates`` (coverage, structure, priorities, exam_signals,
  diagrams, method_cards) -- the same code ``aion course gates`` runs, never a copy;
* the rubric of ``skills/course-factory/references/quality-rulebook.md``:

  validation      ``validation.validate_contract`` (the contract validator); ``not-available``
                  when matplotlib is missing, because the visual content checks then cannot run
  key_points      every section has at least two key points
  glossary        a glossary exists and every entry has a term and a definition
  math_delimited  no plain-text math in prose: in the fields the guide reads for math
                  (``render.plain_math_field`` / ``plain_math_course``), every span the shared math
                  detector ``tools/guide_html/mathdetect.auto_math_segments`` finds is either inside
                  ``$..$`` or rendered as math in the published Study_Guide.html (``<math class="am">``,
                  R16 H5b); one left raw, or explicit math shown as ``<code class="tex">``, fails. With
                  no published guide the row keeps the input rule: nothing outside ``$..$`` (R17 K7)
  teaching_depth  the validator's own thin-prose and empty-language-section findings
  python_checks   every worked example with a number has a current, passing Python check
                  (``tools.method_cards``: ``check_coverage`` + a fresh ``build``, as PYTHON CHECKS)
  renderer_sync   the portable study-pack renderer equals the canonical one
                  (``tools/sync_portable_visuals.prepare``, as ``--check``)

Every miss carries a named fix: where it is, what to change, and the rulebook heading to read, e.g.
``unit 3: no diagram -> add a visual to units[2].visuals, see references/quality-rulebook.md#diagrams``.
The verdict is QUALITY OK only when every row passes; QUALITY INCOMPLETE when nothing failed but a
row could not run here; otherwise QUALITY FAILED.  Nothing here writes the contract.  The scorecard
reads the HTML guide only: HTML is the one maintained guide format, and DOCX is an older export that
is not maintained, so no row builds or checks it.
"""
from __future__ import annotations

import importlib
import re
from pathlib import Path

from tools.guide_html.mathdetect import auto_math_segments, plain_tex

from . import GATES, gates, validation

PASS, FAIL, NOT_AVAILABLE = gates.PASS, gates.FAIL, gates.NOT_AVAILABLE
RUBRIC = ("validation", "key_points", "glossary", "math_delimited", "teaching_depth", "python_checks",
          "renderer_sync")
ROWS = GATES + RUBRIC
RULEBOOK = "references/quality-rulebook.md"
#: The rulebook heading each row's fixes point to (a GitHub-style anchor of a ``##``/``###`` heading).
ANCHORS = {
    "coverage": "coverage", "structure": "structure", "priorities": "priorities",
    "exam_signals": "exam-signals", "diagrams": "diagrams", "method_cards": "method-cards",
    "validation": "validation", "key_points": "key-points", "glossary": "glossary",
    "math_delimited": "math", "teaching_depth": "readability", "python_checks": "python-checks",
    "renderer_sync": "renderer-sync",
}
MIN_KEY_POINTS = 2
FIX_LIMIT = 25


def see(name: str) -> str:
    return f"see {RULEBOOK}#{ANCHORS[name]}"


def path_of(pointer: str) -> str:
    """``/units/2/sections/0/key_points/1`` -> ``units[2].sections[0].key_points[1]``."""
    out = ""
    for part in str(pointer).strip("/").split("/"):
        if part.isdigit():
            out += f"[{part}]"
        elif part:
            out += ("." if out else "") + part
    return out


def row(name: str, status: str, reason: str, fixes=(), kind="rubric", **details) -> dict:
    fixes = list(fixes)
    if len(fixes) > FIX_LIMIT:
        more = f"; {see(name)}" if name in ANCHORS else ""
        fixes = fixes[:FIX_LIMIT] + [f"(+{len(fixes) - FIX_LIMIT} more findings{more})"]
    return {"name": name, "kind": kind, "status": status, "reason": reason, "fixes": fixes, "details": details}


def _units(contract):
    return [u for u in contract.get("units") or [] if isinstance(u, dict)]


def _where(contract):
    """Unit number -> its index, and section number -> (unit index, section index)."""
    units, sections = {}, {}
    for ui, unit in enumerate(_units(contract)):
        units[str(unit.get("number", "")).strip()] = ui
        for si, section in enumerate(unit.get("sections") or []):
            if isinstance(section, dict):
                sections[str(section.get("number", "")).strip()] = (ui, si)
    return units, sections


# ---------------------------------------------------------------- fixes for the six gates
def _gate_fixes(g: dict, contract: dict, slug: str) -> list[str]:
    name, details, problems = g["gate"], g.get("details") or {}, (g.get("details") or {}).get("problems") or []
    if name == "pedagogy":
        return [fix.removeprefix("FIX ") for fix in details.get("fixes", ())]
    units, sections = _where(contract)
    rebuild = f"python aion.py course factory {slug} --from-stage validate"
    fixes = []
    if name == "coverage":
        if "no Study_Guide.html" in g["reason"]:
            return [f"no Study_Guide.html -> build it: {rebuild}, {see(name)}"]
        for aid in details.get("missing_ids") or []:
            fixes.append(f"{path_of(aid)} is not in Study_Guide.html -> rebuild ({rebuild}); if it stays missing "
                         f"the renderer drops that field: report it, never delete the point, {see(name)}")
        for aid in details.get("mismatched_ids") or []:
            fixes.append(f"{path_of(aid)} reads differently in Study_Guide.html -> rebuild ({rebuild}) so the "
                         f"guide shows the contract text exactly, {see(name)}")
        for item in details.get("unaccounted") or []:
            fixes.append(f"{item} reaches no learner atom -> rebuild; a field the renderer cannot show must be "
                         f"reported, {see(name)}")
        if "external reference" in g["reason"]:
            fixes.append(f"the guide has external references -> remove http(s) links and remote src from the "
                         f"contract so the guide opens offline, {see(name)}")
        for level in details.get("levels") or []:
            if not level.get("ok"):
                fixes.append(f"level file {level['name']} has no passing coverage report -> rebuild the levels, {see(name)}")
        return fixes or [f"{g['reason']} -> rebuild ({rebuild}), {see(name)}"]
    if name == "diagrams":
        for number in details.get("bare_units") or []:
            ui = units.get(str(number))
            target = f"units[{ui}].visuals" if ui is not None else "the unit's visuals"
            fixes.append(f"unit {number}: no diagram -> add a visual to {target}, {see(name)}")
        for failed in details.get("failed") or []:
            fixes.append(f"diagram {failed} does not draw -> use a drawable kind (tools/guide_html/svg KINDS), "
                         f"never image_asset, {see(name)}")
        if "<svg> element" in g["reason"]:
            fixes.append(f"the guide holds fewer <svg> than drawn diagrams -> rebuild ({rebuild}), {see(name)}")
        return fixes
    if name == "method_cards":
        if g["status"] == NOT_AVAILABLE:
            return [f"{g['reason']} -> run from a source checkout whose tools/method_cards imports, {see(name)}"]
        for key in details.get("missing") or []:
            fixes.append(f"{key}: no method card -> add a card whose covers holds \"{key}\" to "
                         f"input/{slug}/method_cards.json, {see(name)}")
        if "no method-card overlay" in g["reason"]:
            fixes.append(f"no input/{slug}/method_cards.json -> write the overlay (schema method-cards/1, label "
                         f"authored-R15, applies_to [meta.course_code]), {see(name)}")
        for cover in details.get("stale_covers") or []:
            fixes.append(f"card cover \"{cover}\" names no contract item -> fix the section title or remove it, {see(name)}")
        return fixes or [f"{g['reason']} -> {see(name)}"]
    for problem in problems or [g["reason"]]:
        fixes.append(_problem_fix(name, problem, units, sections))
    return fixes


def _problem_fix(name: str, problem: str, units: dict, sections: dict) -> str:
    m = re.match(r"unit (\S+) has no priority", problem)
    if m and m.group(1) in units:
        ui = units[m.group(1)]
        return (f"unit {m.group(1)}: no priority -> set units[{ui}].exam_priority to HIGH, MEDIUM or LOW with "
                f"units[{ui}].priority_rationale citing the source, {see(name)}")
    m = re.match(r"section (\S+) has a priority without priority_rationale", problem)
    if m and m.group(1) in sections:
        ui, si = sections[m.group(1)]
        return f"section {m.group(1)}: no rationale -> add units[{ui}].sections[{si}].priority_rationale, {see(name)}"
    m = re.match(r"(assessment\.\w+) is empty", problem)
    if m:
        return f"{m.group(1)} is empty -> fill {m.group(1)} from what the sources say about the exam, {see(name)}"
    return f"{problem} -> fix input study_package.json (or COURSE_PROJECT.md), {see(name)}"


# ---------------------------------------------------------------- rubric rows
def rubric_validation(report: dict, slug: str) -> dict:
    line = validation.validation_line(report)
    if report.get("valid") is False:
        fixes = [f"{e} -> fix input/{slug}/study_package.json, {see('validation')}" for e in report.get("errors") or []]
        return row("validation", FAIL, line, fixes)
    if report.get("valid") is None or report.get("mode") != "full":
        return row("validation", NOT_AVAILABLE, line,
                   [f"NOT CHECKED: {', '.join(report.get('not_checked') or ['validator'])} -> run with the locked "
                    f"toolchain python (it has matplotlib), {see('validation')}"])
    return row("validation", PASS, line)


def rubric_key_points(contract: dict) -> dict:
    fixes, sections = [], 0
    for ui, unit in enumerate(_units(contract)):
        for si, section in enumerate(unit.get("sections") or []):
            if not isinstance(section, dict):
                continue
            sections += 1
            points = [p for p in section.get("key_points") or [] if str(p).strip()]
            if len(points) < MIN_KEY_POINTS:
                fixes.append(f"section {section.get('number')}: {len(points)} key point(s) -> add short key points to "
                             f"units[{ui}].sections[{si}].key_points (at least {MIN_KEY_POINTS}), {see('key_points')}")
    if fixes:
        return row("key_points", FAIL, f"{len(fixes)} of {sections} sections have fewer than {MIN_KEY_POINTS} key points", fixes)
    return row("key_points", PASS, f"all {sections} sections have at least {MIN_KEY_POINTS} key points")


def rubric_glossary(contract: dict) -> dict:
    entries = contract.get("glossary") or []
    if not entries:
        return row("glossary", FAIL, "the contract has no glossary",
                   [f"glossary is empty -> add glossary[] entries {{term, definition}} for every term the sections "
                    f"rely on, from the sources, {see('glossary')}"])
    fixes = []
    for gi, entry in enumerate(entries):
        if not isinstance(entry, dict) or not str(entry.get("term", "")).strip() \
                or not str(entry.get("definition", "")).strip():
            fixes.append(f"glossary[{gi}] lacks a term or a definition -> give it both, {see('glossary')}")
    if fixes:
        return row("glossary", FAIL, f"{len(fixes)} of {len(entries)} glossary entries are incomplete", fixes)
    return row("glossary", PASS, f"{len(entries)} glossary terms, each with a definition")


def _leaves(value, pointer=""):
    """(JSON pointer, text) for every string leaf of the contract."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _leaves(item, f"{pointer}/{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _leaves(item, f"{pointer}/{i}")
    elif isinstance(value, str) and value.strip():
        yield pointer, value


_FENCED_CODE = re.compile(r"(?P<fence>`{3,})[^\n]*\n[\s\S]*?(?P=fence)")
_INLINE_CODE = re.compile(r"(?<![\\`])(?P<delimiter>`+)(?!`).*?(?<!`)(?P=delimiter)(?!`)", re.S)
_BARE_ARROWS = {"->", "→", "=>", "⇒"}


def _prose_segments(text: str) -> list[str]:
    """Split prose around fenced and inline code spans, which the HTML guide renders inside <code>."""
    return _INLINE_CODE.sub("\0", _FENCED_CODE.sub("\0", text)).split("\0")


def rubric_math(contract: dict, html: str | None = None) -> dict:
    """Plain-text math in the fields where the HTML guide reads it: the renderer's own
    ``plain_math_course`` / ``plain_math_field`` rules choose the fields, ``auto_math_segments`` (the
    shared detector) finds the math, and ``_explicit_spans`` is the guide's own ``$..$`` reader.

    With the published guide (``html``, R17 root ruling) the row reads the OUTPUT: a detected span counts
    when the guide renders it as math through the shared detector (``<math class="am">`` annotated with
    the span's own TeX, R16 H5b); a detected span left raw, or explicit math the engine could not draw
    (``<code class="tex">``), fails. Without a guide it keeps the input rule: nothing outside ``$..$``."""
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import _explicit_spans, plain_math_course, plain_math_field

    if not plain_math_course(learner_view(contract)):
        return row("math_delimited", PASS, "plain-text math is not read in this course (a language course, or one "
                                           "with execution or implementation labs): its text renders as written")
    if html is not None:
        return _rubric_math_output(contract, html, _explicit_spans, plain_math_field)
    fixes, read = [], 0
    for pointer, text in _leaves(contract):
        if not plain_math_field(pointer):
            continue
        read += 1
        for prose in _prose_segments(text):
            for kind, value in auto_math_segments(prose, split=_explicit_spans):
                if kind == "auto" and value.strip() not in _BARE_ARROWS:
                    where = path_of(pointer)
                    fixes.append(f"{where}: plain-text math '{value.strip()}' -> write the whole expression inside $..$ "
                                 f"(for example ${plain_tex(value.strip())}$) in study_package.json, {see('math_delimited')}")
    if fixes:
        return row("math_delimited", FAIL, f"{len(fixes)} plain-text math span(s) in {read} prose strings", fixes)
    return row("math_delimited", PASS, f"0 plain-text math spans in {read} prose strings: math is delimited at the source")


#: The guide's rendering of a detected span (R16 H5b) and of explicit math the engine could not draw.
AM_SPAN = re.compile(r'<math class="am"[^>]*>.*?<annotation encoding="application/x-tex">(.*?)</annotation>.*?</math>',
                     re.S)
TEX_FAILED = re.compile(r'<code class="tex">(.*?)</code>', re.S)
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_NOT_PROSE = {"math", "code", "pre", "script", "style", "svg", "annotation", "kbd", "samp", "template"}
_PROSE_BOUNDARY = {"br", "dd", "div", "dt", "li", "p", "td", "th", "tr"} | (_NOT_PROSE - {"math", "annotation"})


def _raw_math_in_page(page: str, plain_math_field, explicit_spans) -> list[tuple[str, str]]:
    """(data-atom, span) for every formula-like token the shared detector finds in the VISIBLE text of a
    published element whose atom is a field the guide reads for math -- text outside <math>, code and
    other non-prose elements, i.e. a formula the guide left raw."""
    from html.parser import HTMLParser

    found = []

    class Reader(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack = []  # [tag, atom-or-None, buffer-or-None, skip]

        def handle_starttag(self, tag, attrs):
            parent_skipped = bool(self.stack and self.stack[-1][3])
            if tag in _PROSE_BOUNDARY and not parent_skipped:
                self.separate_prose()
            if tag in _VOID:
                return
            attrs = dict(attrs)
            atom, buf = attrs.get("data-atom"), None
            in_lesson = any(t == "article" and a == "lesson" for t, a, _, _ in self.stack)
            if tag == "article" and "lesson" in (attrs.get("class") or "").split():
                atom = "lesson"
            elif atom:
                pointer = atom if atom.startswith("/") else ("/units/0/sections/0/" if in_lesson else "/units/0/") + atom
                buf = [] if plain_math_field(pointer) else None
            skip = tag in _NOT_PROSE or parent_skipped
            self.stack.append([tag, atom, buf, skip])

        def separate_prose(self):
            for _, _, parent_buf, _ in reversed(self.stack):
                if parent_buf is not None:
                    parent_buf.append("\0")
                    break

        def handle_endtag(self, tag):
            if not any(t == tag for t, *_ in self.stack):
                return
            while self.stack:
                t, atom, buf, _ = self.stack.pop()
                if buf is not None:
                    for text in "".join(buf).split("\0"):
                        found.extend((atom, v.strip()) for k, v in auto_math_segments(text, split=explicit_spans)
                                     if k == "auto" and v.strip() and v.strip() not in _BARE_ARROWS)
                if t == tag:
                    break
            if tag in _PROSE_BOUNDARY and not (self.stack and self.stack[-1][3]):
                self.separate_prose()

        def handle_data(self, data):
            if not self.stack or self.stack[-1][3]:
                return
            for _tag, atom, buf, _skip in reversed(self.stack):
                if buf is not None:
                    buf.append(data)
                    return
                if atom is not None and atom != "lesson":  # an element with a non-math atom owns its text
                    return

    Reader().feed(page)
    return found


def _rubric_math_output(contract: dict, page: str, explicit_spans, plain_math_field) -> dict:
    from html import unescape

    from tools.guide_html.mathdetect import merge_math_segments

    rendered = {unescape(tex) for tex in AM_SPAN.findall(page)}
    expected, read = [], 0
    for pointer, text in _leaves(contract):
        if not plain_math_field(pointer):
            continue
        read += 1
        # merged the way the guide merges them (render.plain_with_math), so a span is the guide's own unit
        for prose in _prose_segments(text):
            segs = merge_math_segments(auto_math_segments(prose, split=explicit_spans), math=("auto",), keep=("tex",))
            for kind, value in segs:
                if kind == "auto" and value.strip() and value.strip() not in _BARE_ARROWS:
                    expected.append((pointer, value.strip(), plain_tex(value.strip())))
    # 1. every formula the contract writes as plain text is drawn as math somewhere in the guide
    fixes = [f"{path_of(pointer)}: plain-text math '{core}' is left raw in Study_Guide.html -> write the whole "
             f"expression inside $..$ (for example ${tex}$) in study_package.json, {see('math_delimited')}"
             for pointer, core, tex in expected if tex not in rendered]
    # 2. no formula-like token is left raw in the visible text of the guide's math fields
    raw = _raw_math_in_page(page, plain_math_field, explicit_spans)
    fixes += [f"Study_Guide.html [data-atom={atom}]: plain-text math '{span}' is left raw in Study_Guide.html -> "
              f"write the whole expression inside $..$ (for example ${plain_tex(span)}$) in study_package.json, "
              f"{see('math_delimited')}" for atom, span in raw]
    # 3. explicit math the engine could not draw is shown as code, not math
    failed = [unescape(t) for t in TEX_FAILED.findall(page)]
    fixes += [f"Study_Guide.html shows explicit math the engine could not draw as <code class=\"tex\"> ({t[:80]}) "
              f"-> correct that TeX in study_package.json, {see('math_delimited')}" for t in failed]
    if fixes:
        missing = sum(tex not in rendered for _, _, tex in expected)
        return row("math_delimited", FAIL, f"{missing} detected span(s) never drawn as math, {len(raw)} raw formula(s) "
                                           f"in the guide's math fields, {len(failed)} explicit span(s) not drawn "
                                           f"({len(expected)} detected in {read} prose strings)", fixes)
    return row("math_delimited", PASS, f"0 plain-text math spans left raw: {len(expected)} detected span(s) in {read} "
                                       f"prose strings are rendered as math in Study_Guide.html")


THIN = re.compile(r"thin teaching prose|carries no vocabulary")


def rubric_teaching_depth(report: dict, contract: dict) -> dict:
    _, sections = _where(contract)
    fixes = []
    for warning in report.get("warnings") or []:
        if not THIN.search(str(warning)):
            continue
        m = re.match(r"Section (\S+) ", str(warning))
        where = f"units[{sections[m.group(1)][0]}].sections[{sections[m.group(1)][1]}]" \
            if m and m.group(1) in sections else "the section"
        fixes.append(f"{warning} -> teach in {where} (intuition, why_it_matters, explanation), {see('teaching_depth')}")
    if report.get("valid") is None:
        return row("teaching_depth", NOT_AVAILABLE, "the validator did not run, so the teaching depth was not read",
                   [f"NOT CHECKED -> run the validator, {see('teaching_depth')}"])
    if fixes:
        return row("teaching_depth", FAIL, f"{len(fixes)} section(s) teach too little", fixes)
    return row("teaching_depth", PASS, "no thin-prose or empty-language-section finding from the validator")


def rubric_python_checks(contract: dict, *, course_dir=None, slug: str = "", run_checks: bool = True) -> dict:
    course_type = str((contract.get("meta") or {}).get("course_type") or "").lower()
    if course_type == "language":
        return row("python_checks", PASS, "Language examples use counts and timings as prompts. Their responses are assessed with language rubrics.")
    try:
        cards = importlib.import_module("tools.method_cards")
    except ModuleNotFoundError as exc:
        return row("python_checks", NOT_AVAILABLE, f"tools.method_cards does not import here ({exc.name})",
                   [f"NOT CHECKED -> run from a source checkout, {see('python_checks')}"])
    own = Path(course_dir) / "method_cards.json" if course_dir else None
    try:
        data = cards.load(own) if own is not None and own.is_file() else cards.overlay_for(contract)
    except cards.MethodCardError as exc:
        return row("python_checks", FAIL, f"the method-card overlay is invalid: {exc}",
                   [f"fix input/{slug}/method_cards.json: {exc}, {see('python_checks')}"])
    examples = cards.check_coverage(contract, cards=data)["examples"]
    if not examples["found"]:
        if course_type == "procedural":
            return row("python_checks", FAIL, "a procedural course with no worked example that has a number",
                       [f"no numeric worked example -> add worked examples with numeric answers and a Python check "
                        f"for each, {see('python_checks')}"])
        return row("python_checks", PASS, "no worked example carries a number: nothing to check")
    fixes = []
    errors = []
    if run_checks and data:
        errors = cards.build(data, contract, write=False)["errors"]
        fixes += [f"{e} -> make the check code and the worked example agree, then python -B -m tools.method_cards "
                  f"build {slug} --write, {see('python_checks')}" for e in errors]
    for key in examples["missing"]:
        fixes.append(f"{key}: no passing Python check -> add a check {{id, section, example, code, claims}} to "
                     f"input/{slug}/method_cards.json, then python -B -m tools.method_cards build {slug} --write, "
                     f"{see('python_checks')}")
    line = (f"examples={examples['found']} verified={examples['verified']} unverified={len(examples['missing'])} "
            f"fresh_run={'errors=' + str(len(errors)) if run_checks else 'not run'}")
    return row("python_checks", FAIL if fixes else PASS, line, fixes)


def rubric_renderer_sync() -> dict:
    try:
        from tools.sync_portable_visuals import ADAPTER, prepare
    except ImportError as exc:
        return row("renderer_sync", NOT_AVAILABLE, f"tools/sync_portable_visuals does not import ({exc})")
    if not Path(ADAPTER).is_dir():
        return row("renderer_sync", NOT_AVAILABLE, f"no portable study-pack adapter at {ADAPTER}",
                   [f"NOT CHECKED -> run from a source checkout, {see('renderer_sync')}"])
    changes = prepare()
    if changes:
        names = sorted(Path(p).name for p in changes)
        return row("renderer_sync", FAIL, f"{len(changes)} portable file(s) drifted: {', '.join(names[:5])}",
                   [f"the portable study-pack renderer drifted -> python -B tools/sync_portable_visuals.py --apply, "
                    f"{see('renderer_sync')}"])
    return row("renderer_sync", PASS, "sync_portable_visuals --check: changed=[] removed=[]")


# ---------------------------------------------------------------- the scorecard
def scorecard(contract: dict, *, slug: str, course_dir=None, output_dir=None, manifest=None, manifest_path=None,
              figure_base_dirs=None, run_checks: bool = True, unit0_path=None) -> dict:
    gate_report = gates.run_gates(contract, course_dir=course_dir, output_dir=output_dir, manifest=manifest,
                                  unit0_path=unit0_path)
    rows = [row(g["gate"], g["status"], g["reason"], _gate_fixes(g, contract, slug) if g["status"] != PASS else (),
                kind="gate") for g in gate_report["gates"]]
    report = validation.validate_contract(contract, course_dir=course_dir, manifest_path=manifest_path,
                                          figure_base_dirs=figure_base_dirs)
    guide = Path(output_dir) / "Study_Guide.html" if output_dir else None
    page = guide.read_text(encoding="utf-8") if guide is not None and guide.is_file() else None
    rows += [rubric_validation(report, slug), rubric_key_points(contract), rubric_glossary(contract),
             rubric_math(contract, html=page), rubric_teaching_depth(report, contract),
             rubric_python_checks(contract, course_dir=course_dir, slug=slug, run_checks=run_checks),
             rubric_renderer_sync()]
    failed = [r["name"] for r in rows if r["status"] == FAIL]
    unavailable = [r["name"] for r in rows if r["status"] == NOT_AVAILABLE]
    passed = sum(r["status"] == PASS for r in rows)
    verdict = "QUALITY FAILED" if failed else "QUALITY INCOMPLETE" if unavailable else "QUALITY OK"
    return {"verdict": verdict, "ok": not failed and not unavailable, "score": f"{passed}/{len(rows)}",
            "failed": failed, "not_available": unavailable, "gates": [g["gate"] for g in gate_report["gates"]],
            "rubric": list(RUBRIC),
            "rows": rows}


def scorecard_lines(report: dict, slug: str = "") -> list[str]:
    head = f"COURSE QUALITY {slug}: {len(report['gates'])} gates + {len(report['rubric'])} rubric checks".rstrip()
    lines = [head]
    for r in report["rows"]:
        lines.append(f"QUALITY {r['name']}: {r['status']} - {r['reason']}")
        lines += [f"  FIX {fix}" for fix in r["fixes"]]
    tail = report["verdict"] + f" {report['score']}"
    if report["failed"]:
        tail = f"{report['verdict']} (failed: {', '.join(report['failed'])}) {report['score']}"
    elif report["not_available"]:
        tail = f"{report['verdict']} (not checked: {', '.join(report['not_available'])}) {report['score']}"
    return lines + [tail]
