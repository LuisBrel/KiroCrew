"""R16 H5b: the HTML guide reads plain-text math with the DOCX builder's own detector.

Outside the focus card the guides showed formulas written without ``$..$`` as raw text
("P(B)=Σ P(B|Ai)P(Ai)", "{A, A^c}") although the DOCX builder turns the same text into Word
equations through ``gen_utils.add_rich_text(auto_math=True)``. Now both outputs call one helper,
``tools/guide_html/mathdetect.py``:

* the detector moved there from ``math_omml`` unchanged; ``gen_utils`` and ``render`` both call it;
* the HTML applies it only in the fields where the DOCX does (``render.plain_math_field``), never
  to code, explicit ``$..$`` spans, language courses or programming courses;
* its prose false positives are fixed in the shared rule ((1.3), (Q19), ML/AI, IaaS -> PaaS,
  Create=POST, 2nd, 1D, log into, model_1.pkl ...), and set braces in a detected span are kept;
* the coverage gate reads a detected formula by its annotation (the span's own text), so those
  atoms are still compared word for word -- the last tests prove it fails on any drop or change.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from tools import guide_coverage as gc
from tools.guide_html import learner_view as lv
from tools.guide_html import mathdetect as md
from tools.guide_html import mathml, render

LP = Path(__file__).resolve().parents[1]
AM = re.compile(r'<math class="am"[^>]*>.*?<annotation encoding="application/x-tex">(.*?)</annotation>.*?</math>', re.S)


def contract(course):
    return json.loads((LP / "input" / course / "study_package.json").read_text(encoding="utf-8"))


def auto_spans(text):
    """The spans the shared detector reads as math, merged the way the HTML guide merges them."""
    segs = md.merge_math_segments(md.auto_math_segments(text), math=("auto",), keep=("tex",))
    return [v.strip() for k, v in segs if k == "auto"]


def visible(fragment):
    return re.sub(r"<[^>]+>", "", re.sub(r"<annotation\b.*?</annotation>", "", fragment, flags=re.S))


# ---------- one detector for both outputs ----------

def test_docx_and_html_share_one_detector():
    pytest.importorskip("docx")
    from tools import gen_utils, math_omml
    for name in ("split_legacy_math", "looks_like_math", "split_mixed_text", "INLINE_MATH_RE"):
        assert getattr(math_omml, name) is getattr(md, name), name
    assert gen_utils.auto_math_segments is md.auto_math_segments
    assert gen_utils.merge_math_segments is md.merge_math_segments
    assert render.auto_math_segments is md.auto_math_segments
    src = (LP / "tools" / "gen_utils.py").read_text(encoding="utf-8")
    assert "def _merge_math_segments" not in src and "def split_legacy_math" not in src


def test_docx_add_rich_text_emits_the_shared_segments(monkeypatch):
    pytest.importorskip("docx")
    from tools import gen_utils
    seen = []
    monkeypatch.setattr(gen_utils, "append_inline_math", lambda p, v, **k: seen.append((True, v)))
    monkeypatch.setattr(gen_utils, "_append_prose_runs", lambda p, v, **k: seen.append((False, v)))
    text = "For a fair die A={2,4,6} and P(A)=3/6; see (1.3) and the $\\sigma$ row."
    gen_utils.add_rich_text(None, text, auto_math=True)
    want = md.merge_math_segments([(k != "text", md.plain_tex(v) if k == "auto" else v)
                                   for k, v in md.auto_math_segments(text)])
    assert seen == want
    assert (True, "A=\\{2,4,6\\}") in seen and not any(m and "1.3" in v for m, v in seen)


# ---------- the shared rule: prose stays prose, math stays math ----------

PROSE = [
    "A type 1 (bare-metal) hypervisor runs directly on the host.",
    "Conditional probability (1.3) and Bayes (1.4) are later defined.",
    "AWS (2006) is the oldest; Azure (2008/2010) began PaaS-first.",
    "Deployment pipeline (Q19): register the model.",
    "Two workloads: (a) small jobs and (b) a legacy analytics application.",
    "GCP is strong for ML/AI and agile CI/CD pipelines.",
    "Convenience grows as you go IaaS -> PaaS -> serverless -> SaaS.",
    "It extends the VM->container progression and the bronze->silver->gold tiers.",
    "Create=POST, Read=GET, Update=PUT, Delete=DELETE are the REST operations.",
    "Check the provider constraint (EC2=AWS, HDInsight=Azure) first.",
    "Lambda has 1M free requests and Cloud Functions 2M invocations.",
    "GDPR fines go up to EUR 20m or 4% of turnover.",
    "Find the 95th percentile and the 2nd ranked runner.",
    "A 1D Gaussian and a 2D kernel.",
    "Nobody can log into EC2 servers; Log parameters manually.",
    "You have model_1.pkl and pin versions (requirements.txt).",
    "Search '<provider> reference architecture' and run <image>.",
    "POST /users?name=...&age=... appends a user.",
    "alpha and l1_ratio are hyperparameters of RF_classification.",
    "The sequence (red-then-blue) differs from (blue-then-red).",
    "For continuous variables treat <= and < identically.",
    "Draws w/o replacement; n/a for the first row.",
    "Let X=number of heads; A=first draw is red.",
    "The Review Book grades questions (E/M/D) for the class (0/1/2).",
    "Collapse (sum/integrate) the other variable: Joint -> marginal.",
    "'a single-purpose function' -> Lambda; 'a private network' -> VPC.",
]


@pytest.mark.parametrize("text", PROSE)
def test_prose_is_not_read_as_math(text):
    assert auto_spans(text) == [], auto_spans(text)


MATH = [
    ("Two events have P(A)=0.50 and P(B)=0.60.", "P(A)=0.50"),
    ("The condition a_n -> 0 is necessary.", "a_n -> 0"),
    ("As x -> 0 the ratio tends to 1.", "x -> 0"),
    ("For a proof, show the bound -> 0.", "-> 0"),
    ("the limit as n->infinity, p->0 with np=lambda.", "n->infinity, p->0"),
    ("At least one is 1-(1-p)^n here.", "1-(1-p)^n"),
    ("A random variable X: Omega -> R assigns numbers.", "Omega -> R"),
    ("Solve y = sin x on the interval.", "y = sin x"),
    ("Compute dy/dx and the mean n K/N.", "dy/dx"),
    ("For a partition {Ai} of Omega.", "{Ai}"),
    ("Here x <= 3 holds.", "x <= 3"),
    ("Writing sin(2x)=2sin x is wrong.", "sin(2x)=2sin x"),
    ("The binomial coefficient C(n,k) counts sets.", "C(n,k)"),
    ("skewness = (third central moment)/sigma^3 here", "/sigma^3"),
    ("Fair die, P(six on one roll)=1/6", "P(six on one roll)=1/6"),
    ("Law of total probability: for any event B, P(B)=Σ P(B|Ai)P(Ai). Then", "P(B)=Σ P(B|Ai)P(Ai)."),
    ("The three axioms are: (1) P(A)≥0 for any event A", "P(A)≥0"),
    ("Use the addition rule P(A)+P(B) only after confirming A∩B≠∅ here", "P(A)+P(B)"),
    ("Number of draws (k≤n)", "(k≤n)"),
]


def test_a_formula_is_cut_at_its_stray_bracket():
    assert auto_spans("not a simple sum at t=10) gamma; use it") == ["t=10"]
    assert auto_spans("(vs plain Markov 1/4=0.25).") == ["1/4=0.25"]
    assert auto_spans("(using Var(sample mean)=sigma^2/n). It sits") == ["Var(sample mean)=sigma^2/n"]


@pytest.mark.parametrize("course", ["statistics", "math_analysis"])
def test_no_procedure_cell_holds_raw_tex_outside_dollars(course):
    def prose_words(w):
        s = re.sub(r"\\(?:text|mathrm|operatorname|begin|end)\{(?:[^{}]|\{[^{}]*\})*\}", " ", w.replace("$", ""))
        return re.findall(r"[A-Za-z]{3,}", re.sub(r"\\[A-Za-z]+", " ", s))
    raw = []
    for u in contract(course)["units"]:
        for s in u.get("sections", []):
            for step in s.get("procedure", []):
                w = step.get("write") if isinstance(step, dict) else None
                if isinstance(w, str) and ((re.search(r"\\[A-Za-z]{2,}", lv.MATH_SPAN.sub(" ", w)) and not prose_words(w))
                                           or re.search(r"\$\\[A-Za-z]+\$[{^_(=|]", w)):
                    raw.append(w)
    assert raw == [], raw[:5]
    for u in contract(course)["units"]:
        for s in u.get("sections", []):
            for step in s.get("procedure", []):
                for m in lv.MATH_SPAN.finditer(step.get("write") or "" if isinstance(step, dict) else ""):
                    tex = next(g for g in m.groups() if g is not None)
                    assert "<merror" not in mathml.latex_to_mathml(tex), tex


@pytest.mark.parametrize("text,span", MATH)
def test_math_is_still_read_as_math(text, span):
    assert any(span in s for s in auto_spans(text)), (span, auto_spans(text))


def test_a_set_brace_opened_before_the_formula_joins_it():
    text = "The everyday two-event form uses the partition {A, A^c}: P(A|B)=P(B|A)P(A)/P(B)."
    spans = auto_spans(text)
    assert any(s.startswith("{A, A^c}: P(A|B)=") for s in spans), spans


def test_detected_set_braces_are_kept_as_braces():
    assert md.plain_tex("A={2,4,6}") == "A=\\{2,4,6\\}"
    assert md.plain_tex("S^{-1}(10)={(4,6),(5,5)}") == "S^{-1}(10)=\\{(4,6),(5,5)\\}"
    for tex in ("X^{-1}(y)", "f_{X,Y}(x,y)", "\\frac{a}{b}", "\\text{or}", "A=\\{1\\}"):
        assert md.plain_tex(tex) == tex
    shown = visible(mathml.latex_to_mathml(md.plain_tex("Omega={1,2,3}")))
    assert "{1,2,3}" in shown, shown


def test_plain_tex_preserves_a_trailing_literal_backslash():
    assert md.plain_tex("x = 2 \\") == "x = 2 \\"


@pytest.mark.parametrize("path", [r"C:\Users\sam\iac-lab", r".venv\Scripts\Activate.ps1",
                                  r"\\server\share\folder", r"..\inputs\data"])
def test_windows_paths_are_literal_prose_beside_mathematical_expressions(path):
    spans = auto_spans(f"Save to {path}; the expression is P(A)=0.5.")
    assert all(path not in span for span in spans)
    assert any("P(A)=0.5" in span for span in spans)


# ---------- where the HTML applies it ----------

@pytest.mark.parametrize("atom,on", [
    ("/units/0/sections/3/key_points/1", True),
    ("/units/0/sections/2/definitions/0/definition", True),
    ("/units/0/sections/0/procedure/1/write", True),
    ("/units/0/sections/2/worked_examples/1/question", True),
    ("/units/0/sections/2/worked_examples/1/knowns/0", True),
    ("/units/0/sections/2/worked_examples/1/title", True),
    ("/units/0/sections/2/comparisons/0/rows/1/1", True),
    ("/units/0/sections/2/formulas/0/meaning", True),
    ("/units/0/sections/2/formulas/0/symbols/1/meaning", True),
    ("/units/0/sections/2/practice_problems/0/answer", True),
    ("/units/0/sections/2/reading_views/explanation/0/text", True),
    ("/glossary/3/definition", True),
    ("/assessment/confused_pairs/0/difference", True),
    ("/units/0/sections/2/worked_examples/1/steps/0/reason", False),
    ("/units/0/sections/2/worked_examples/1/steps/0/work", False),
    ("/units/0/sections/2/worked_examples/1/verification", False),
    ("/units/0/sections/2/worked_examples/1/answer_explanation", False),
    ("/units/0/sections/2/worked_examples/1/common_mistake", False),
    ("/units/0/sections/2/formulas/0/verified_with", False),
    ("/units/0/sections/2/formulas/0/name", False),
    ("/units/0/sections/2/comparisons/0/title", False),
    ("/units/0/sections/2/execution_labs/0/explanation", False),
    ("/units/0/sections/2/learning_studios/0/practice/0/question", False),
    ("/reference_sections/0/lessons/0/explanation", False),
    ("/units/0/tutor_prompt", False),
    ("/glossary/3/unit", False),
])
def test_plain_math_only_in_the_fields_the_docx_reads(atom, on):
    assert render.plain_math_field(atom) is on


def _mini(course_type="procedural", lab=False):
    sec = {"number": "1.1", "title": "T", "key_points": ["Use P(A)=0.5 here."],
           "worked_examples": [{"title": "Example E[X^2]", "question": "Find x when x+1=3.",
                                "steps": [{"work": "x=2", "reason": "since x+1=3"}],
                                "verification": "SymPy: solve(x+1-3)=[2]", "answer": "x=2",
                                "answer_explanation": "because x=2 works"}],
           "reading_views": {}, "explanation": "Use P(A)=1/2 here and keep the rest."}
    if lab:
        sec["execution_labs"] = [{"title": "Lab", "code": "x=3\nprint(x)", "prediction": "What prints?",
                                  "expected_stdout": "3", "reason": "x=3"}]
    return {"meta": {"course_name": "Mini", "course_type": course_type},
            "units": [{"number": "1", "title": "U", "sections": [sec]}]}


def _frag(pkg):
    view = lv.learner_view(pkg)
    return view, render.render_section(view, view["units"][0]["sections"][0]["id"])


def test_the_lesson_fields_the_docx_reads_render_plain_math():
    _, frag = _frag(_mini())
    li = re.search(r'data-atom="key_points/0"[^>]*>(.*?)</li>', frag, re.S).group(1)
    assert AM.search(li) and AM.search(li).group(1) == "P(A)=0.5", li
    q = re.search(r'data-atom="worked_examples/0/question"[^>]*>(.*?)</p>', frag, re.S).group(1)
    assert AM.search(q), q


def test_the_fields_the_docx_keeps_plain_stay_plain():
    _, frag = _frag(_mini())
    reason = re.search(r'data-atom="worked_examples/0/steps/0/reason"[^>]*>(.*?)</', frag, re.S).group(1)
    assert "<math" not in reason, reason
    why = re.search(r'data-atom="worked_examples/0/answer_explanation"[^>]*>(.*?)</', frag, re.S).group(1)
    assert "<math" not in why, why
    assert AM.search(frag), "the positive control rendered no plain math"


@pytest.mark.parametrize("course_type,lab", [("language", False), ("hybrid", True)])
def test_language_and_programming_courses_keep_plain_text(course_type, lab):
    view, frag = _frag(_mini(course_type, lab))
    assert render.plain_math_course(view) is False
    assert 'class="am"' not in frag
    view, frag = _frag(_mini("procedural"))
    assert render.plain_math_course(view) is True and 'class="am"' in frag


def test_explicit_math_code_and_unreadable_spans_are_untouched():
    r = render.Renderer(lv.learner_view(_mini()))
    out = r.plain_with_math("Both $x^2$ and y=3 hold.", auto=True)
    assert out.count("<math") == 2 and out.count('class="am"') == 1
    assert '<math class="am"' not in out.split("and")[0]
    assert r.plain_with_math("Both $x^2$ and y=3 hold.") == _r15_plain_with_math(r, "Both $x^2$ and y=3 hold.")
    bad = r.plain_math_span("\\text{ordered")
    assert "<math" not in bad and 'class="tex"' not in bad and "ordered" in bad
    _, frag = _frag(_mini(lab=True))      # programming course: the lab code stays code
    assert "x=3" in visible(frag)


def _r15_plain_with_math(r, text):
    """R15's plain_with_math, as the oracle for auto=False (byte-identical output)."""
    parts, pos = [], 0
    for m in lv.MATH_SPAN.finditer(text):
        parts.append(render._plain(text[pos:m.start()]))
        tex = next(g for g in m.groups() if g is not None)
        out = r.math(tex, m.group(0).startswith(("$$", "\\[")))
        parts.append(out if out.startswith("<math") else f'<code class="tex">{render.esc(m.group(0))}</code>')
        pos = m.end()
    parts.append(render._plain(text[pos:]))
    return "".join(parts)


def test_a_reading_highlight_is_never_placed_inside_a_formula():
    pkg = _mini()
    sec = pkg["units"][0]["sections"][0]
    sec["reading_views"] = {"explanation": [{"title": "One", "text": sec["explanation"],
                                             "emphasis": [{"text": "P(A)=1/2", "role": "key"}]}]}
    _, frag = _frag(pkg)
    assert AM.search(frag)
    for m in re.finditer(r"<math\b.*?</math>", frag, re.S):
        assert "<mark" not in m.group(0)


# ---------- the real guides, and the gate ----------

@pytest.fixture(scope="module")
def guides():
    out = {}
    for course in ("statistics", "math_analysis"):
        view = lv.learner_view(contract(course))
        out[course] = (view, render.render_guide(copy.deepcopy(view)))
    return out


@pytest.mark.parametrize("course,minimum", [("statistics", 500), ("math_analysis", 150)])
def test_published_guides_render_plain_math_and_pass_the_gate(guides, course, minimum):
    view, page = guides[course]
    assert len(AM.findall(page)) >= minimum
    rep = gc.check(view, page, contract=contract(course))
    assert rep["ok"], {k: rep[k] for k in ("missing", "mismatched", "missing_ids", "mismatched_ids")}


def test_statistics_definition_and_bayes_text_render_as_math(guides):
    _, page = guides["statistics"]
    art = re.search(r'<article class="lesson[^"]*" id="s-1-3".*?</article>', page, re.S).group(0)
    dd = re.search(r'data-atom="definitions/0/definition"[^>]*>(.*?)</dd>', art, re.S).group(1)
    assert "P(A|B)=P(A∩B)/P(B)" in AM.findall(dd), dd[:300]
    _, page = guides["math_analysis"]
    art = re.search(r'<article class="lesson[^"]*" id="s-1-1".*?</article>', page, re.S).group(0)
    cell = re.search(r'data-atom="procedure/1/write"[^>]*>(.*?)</p>', art, re.S).group(1)
    assert AM.search(cell), cell


def _knowns_li(page):
    art = re.search(r'<article class="lesson[^"]*" id="s-1-3".*?</article>', page, re.S).group(0)
    return art, re.search(r'<li class="item" data-atom="worked_examples/1/knowns/0"[^>]*>.*?</li>', art, re.S).group(0)


def _mutate(page, change):
    art, li = _knowns_li(page)
    new = change(li)
    assert new != li
    return page.replace(art, art.replace(li, new), 1)


ATOM = "/units/0/sections/2/worked_examples/1/knowns/0"


def test_gate_reads_the_formula_itself(guides):
    view, page = guides["statistics"]
    _, li = _knowns_li(page)
    assert AM.search(li).group(1) == "P(A)=0.50"
    bad = _mutate(page, lambda li: li.replace(">P(A)=0.50</annotation>", ">P(A)=0.60</annotation>"))
    rep = gc.check(view, bad, contract=contract("statistics"))
    assert not rep["ok"] and ATOM in rep["mismatched_ids"]


def test_gate_fails_when_a_plain_math_atom_is_dropped(guides):
    view, page = guides["statistics"]
    rep = gc.check(view, _mutate(page, lambda li: ""), contract=contract("statistics"))
    assert not rep["ok"] and ATOM in rep["missing_ids"]


def test_gate_fails_when_a_formula_is_not_marked_as_read_from_text(guides):
    view, page = guides["statistics"]
    bad = _mutate(page, lambda li: li.replace('<math class="am"', "<math", 1))
    rep = gc.check(view, bad, contract=contract("statistics"))
    assert not rep["ok"] and ATOM in rep["mismatched_ids"]


def test_gate_fails_when_the_contract_text_changes(guides):
    view, page = guides["statistics"]
    changed = contract("statistics")
    changed["units"][0]["sections"][2]["worked_examples"][1]["knowns"][0] = "P(A)=0.55"
    rep = gc.check(view, page, contract=changed)
    assert not rep["ok"] and ATOM in rep["contract"]["changed"]


def test_gate_checks_the_same_atoms_with_and_without_plain_math(guides, monkeypatch):
    view, page = guides["statistics"]
    on = gc.check(view, page, contract=contract("statistics"))
    monkeypatch.setattr(render, "plain_math_course", lambda v: False)
    plain = render.render_guide(copy.deepcopy(view))
    off = gc.check(view, plain, contract=contract("statistics"))
    assert 'class="am"' not in plain and on["ok"] and off["ok"]
    assert (on["atoms"], on["rendered"], on["how"]) == (off["atoms"], off["rendered"], off["how"])
