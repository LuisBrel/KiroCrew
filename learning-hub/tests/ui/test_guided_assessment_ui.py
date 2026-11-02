"""The six-format assessment renderer and Study Loop presentation contracts."""
import json
import pathlib
import sys

import pytest

from test_h4_pack_ui import COURSE, backend, data, open_pack  # noqa: F401

LH = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LH / "backend"))
import practice  # noqa: E402

PKG = {"units": [{"number": "1", "title": "One", "sections": [{
    "number": "1.1", "title": "Core", "recall_questions": [
        {"question": "What is recall?", "answer": "Retrieving without clues."},
        {"question": "What is transfer?", "answer": "Using an idea in a new context."},
    ],
}]}]}


DOM_SHIM = "globalThis.document = globalThis.document || {createElement: () => ({}), createTextNode: () => ({})};\n"


def imports(*pairs):
    return "\n".join(
        f"import * as {name} from {json.dumps((LH / rel).resolve().as_uri())};"
        for name, rel in pairs
    )


def test_pure_contracts_for_all_formats_loop_phases_and_radio_cues(run_node):
    out = run_node(DOM_SHIM + imports(
        ("q", "ui/app/quiz.mjs"),
        ("x", "ui/app/exam.mjs"),
        ("chat", "ui/app/chat.mjs"),
        ("j", "ui/app/views/journey.mjs"),
        ("lib", "ui/app/views/library.mjs"),
    ) + r"""
const choices = ['A', 'B', 'C'];
const kinds = [
  {assessment:{type:'single_choice',options:[{id:'a',text:'A'},{id:'b',text:'B'}],correct:0}},
  {assessment:{type:'multiple_select',options:[{id:'a',text:'A'},{id:'b',text:'B'}],correct:[0]}},
  {assessment:{type:'matching',left:[{id:'l1',text:'L'},{id:'l2',text:'L2'}],right:[{id:'r1',text:'R'},{id:'r2',text:'R2'}]}},
  {assessment:{type:'ordering',steps:[{id:'s1',text:'S1'},{id:'s2',text:'S2'}]}},
  {assessment:{type:'numeric',target:2,tolerance:.1}},
  {assessment:{type:'open_response',rubric:[{id:'c1',label:'Reason',weight:1}]}},
].map(raw => q.normalizeAssessment(raw, [], 'answer').type);
const loop = j.normalizeLoop({loop:{loop_id:'loop-0123456789abcdef',phase:'deep_dive',title:'Core',deep_dive:{turns:[]}}});
console.log(JSON.stringify({
  kinds,
  phase: j.phaseState(loop, 'reading'),
  next: j.phaseState(loop, 'deep_dive'),
  question: j.deepDivePrompt(loop),
  order: q.shuffledSteps([{id:'a'},{id:'b'},{id:'c'}], 'c-123').map(x=>x.id),
  single: q.normalizeItem({card_id:'c-0123456789abcdef0123',prompt:'Single',answer:'A',
    assessment:{type:'single_choice',options:[{id:'a',text:'A'},{id:'b',text:'B'}],correct:0}}),
  completion: q.quizCompletion([{saved:true,eventId:'cr-0123456789abcdef'}], 1),
  patterns: q.quizPatternAnalysis([
    {cardId:'c-0123456789abcdef0123',assessment:{type:'matching'}},
    {cardId:'c-0123456789abcdef0456',assessment:{type:'matching'}}],
    [{cardId:'c-0123456789abcdef0123',ok:false}]),
  examDraft: x.normalizeExam({exam_id:'ex-0123456789abcdef0123',course_id:'statistics',status:'running',
    remaining_seconds:60,time_limit_minutes:1,count:1,items:[],
    saved_answers:{'c-0123456789abcdef0123':{text:'draft'}},'saved_flagged':['c-0123456789abcdef0123']}),
  ownedTools: [
    chat.isOwnCourseTool('resume_learning'),
    chat.isOwnCourseTool('mcp__learning-hub_math-analysis__resume_learning'),
    chat.isOwnCourseTool('mcp__learning-hub--math-analysis__save_checkpoint'),
    chat.isOwnCourseTool('mcp__other__resume_learning'),
    chat.isOwnCourseTool('bash')
  ],
  cues: lib.normalizeCues({cues:[{start:65.4,end:70,text:'Hello',speaker:'A'}]}),
  clock: lib.formatAudioTime(65.4),
}));
""")
    assert out["kinds"] == ["single_choice", "multiple_select", "matching", "ordering", "numeric", "open_response"]
    assert out["phase"] == "done" and out["next"] == "current"
    assert "exactly one diagnostic question" in out["question"]
    assert sorted(out["order"]) == ["a", "b", "c"]
    assert len(out["single"]["displayOriginal"]) == 2
    assert sorted(out["single"]["displayOriginal"]) == [0, 1]
    assert out["completion"]["complete"] is True
    assert out["patterns"] == ["matching missed 1 of 2"]
    assert out["examDraft"]["savedAnswers"] == {"c-0123456789abcdef0123": {"text": "draft"}}
    assert out["examDraft"]["savedFlagged"] == ["c-0123456789abcdef0123"]
    assert out["ownedTools"] == [True, True, True, False, False]
    assert out["cues"] == [{"index": 0, "start": 65.4, "end": 70.0, "text": "Hello", "speaker": "A"}]
    assert out["clock"] == "1:05"


def test_practice_renders_extended_formats_and_receives_server_feedback(open_pack, data):
    items = [
        {"item_id": "ui-multi", "prompt": "Select both correct ideas.", "answer": "A and C",
         "assessment": {"type": "multiple_select",
                        "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}],
                        "correct": [0, 2]}},
        {"item_id": "ui-match", "prompt": "Match each term.", "answer": "Recall -> retrieval; Transfer -> new context",
         "assessment": {"type": "matching",
                        "left": [{"id": "l1", "text": "Recall"}, {"id": "l2", "text": "Transfer"}],
                        "right": [{"id": "r1", "text": "Retrieval"}, {"id": "r2", "text": "New context"}],
                        "correct": {"l1": "r1", "l2": "r2"}}},
        {"item_id": "ui-order", "prompt": "Put the steps in order.", "answer": "First, second",
         "assessment": {"type": "ordering",
                        "steps": [{"id": "s1", "text": "First"}, {"id": "s2", "text": "Second"}],
                        "correct_order": ["s1", "s2"]}},
    ]
    practice.save_set(COURSE, "section:s-1-1", "quiz", items, source="tutor", package=PKG)
    h = open_pack()
    page = h.page
    page.evaluate("window.__h4.mountPractice()")
    item = page.locator('#practice-root [data-part="sets"] > li', has_text="Quiz")
    item.get_by_role("button", name="Start quiz").click()
    dlg = page.locator('dialog.lh-quiz-dialog[open]')
    dlg.wait_for()

    assert dlg.locator('[data-part="question-kind"]').inner_text() == "Select all that apply"
    dlg.locator('input[type="checkbox"]').nth(0).check()
    dlg.locator('input[type="checkbox"]').nth(2).check()
    dlg.get_by_role("button", name="Check choices").click()
    dlg.locator('[data-part="assessment-result"]').wait_for()
    assert "100%" in dlg.locator('[data-part="assessment-result"]').inner_text()
    dlg.get_by_role("button", name="Next question").click()

    assert dlg.locator('[data-part="question-kind"]').inner_text() == "Matching"
    selects = dlg.locator('select[data-left]')
    selects.nth(0).select_option("r1")
    selects.nth(1).select_option("r2")
    dlg.get_by_role("button", name="Check matches").click()
    dlg.locator('[data-part="assessment-result"]').wait_for()
    dlg.get_by_role("button", name="Next question").click()

    assert dlg.locator('[data-part="question-kind"]').inner_text() == "Put in order"
    # The authored order is deliberately not trusted as the display order. Move until the
    # two text rows read First then Second, then submit.
    labels = lambda: dlg.locator('[data-part="ordering"] > li > span').all_inner_texts()  # noqa: E731
    if labels() != ["First", "Second"]:
        target = dlg.locator('[data-part="ordering"] > li', has_text="First")
        target.get_by_role("button", name="Move item 2 up").click()
    dlg.get_by_role("button", name="Check order").click()
    dlg.locator('[data-part="assessment-result"]').wait_for()
    assert not h.app_errors(), h.errors
    assert not h.non_file_requests()


def test_single_choice_uses_the_server_grading_path(open_pack, data):
    practice.save_set(COURSE, "section:s-1-1", "quiz", [{
        "item_id": "ui-single", "prompt": "Which idea is correct?", "answer": "A",
        "assessment": {"type": "single_choice",
                       "options": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}],
                       "correct": 0},
    }], source="tutor", package=PKG)
    h = open_pack()
    h.page.evaluate("window.__h4.mountPractice()")
    item = h.page.locator('#practice-root [data-part="sets"] > li', has_text="Quiz")
    item.get_by_role("button", name="Start quiz").click()
    dlg = h.page.locator('dialog.lh-quiz-dialog[open]')
    dlg.wait_for()
    dlg.get_by_text("A", exact=True).click()
    dlg.get_by_role("button", name="Check answer").click()
    dlg.locator('[data-part="assessment-result"]').wait_for()
    assert "Correct" in dlg.locator('[data-part="assessment-result"]').inner_text()
    assert not h.app_errors(), h.errors
