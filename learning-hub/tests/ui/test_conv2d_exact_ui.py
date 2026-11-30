"""Render the learner's Conv2D data over conflicting generated simulator data."""
import json
import re

import pytest
from playwright.sync_api import expect

from backend.tutor_worked_visual import select
from test_chat_tutor import assert_clean, boot


@pytest.mark.parametrize("question,kernel,first,second", [
    ("Build an interactive cross-correlation stepper. Input [[1,2,1,0],[0,3,4,2],[3,1,2,1],[4,5,0,2]]. "
     "Kernel [[1,0],[0,-1]], stride 2, no padding. Do not flip the kernel.", [[1,0],[0,-1]], -2, -1),
    ("Interactive cross-correlation with no flip. Input [[2,-1,0,3],[1,4,2,-2],[0,3,5,1]]. "
     "Kernel [[0,2],[-1,0.5]], stride 1, zero padding of 1.", [[0,2],[-1,0.5]], 1, -2.5),
])
def test_widget_preserves_learner_kernel_and_advances_the_actual_dot_product(harness, tmp_path, question, kernel, first, second):
    visual=select("computer-vision", question, "default", "default")
    assert visual is not None
    flipped={"sim_id": visual["sim_id"], "params": {**visual["params"], "kernel": [row[::-1] for row in kernel[::-1]]}}
    rows=[
        {"role":"user", "seq":1, "content":question, "meta":{"learningHubWorkedVisual": visual}},
        {"role":"assistant", "seq":2, "meta":{"turn_stats":{"stop_reason":"stop"}},
         "content":"Compare the first two windows.\n\n```lh-sim\n"+json.dumps(flipped)+"\n```"},
        {"role":"done", "seq":3},
    ]
    context,page=boot(harness,tmp_path,{"initialRows":rows},viewport=(390,844))
    reply=page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    expect(reply.locator('.lh-sim-host[data-sim-mounted="true"]')).to_have_count(1)
    card=reply.locator('[data-part="worked-visual"] .lh-sim-host')
    assert json.loads(card.get_attribute("data-sim-spec"))["params"] == visual["params"]
    expect(card.locator(".lh-sim-readout")).to_have_text(re.compile(rf'Out\[0,0\].*= {first}\s+\(step 1/'))
    card.get_by_role("button",name="Next step").press("Enter")
    expect(card.locator(".lh-sim-readout")).to_have_text(re.compile(rf'Out\[0,1\].*= {second}\s+\(step 2/'))
    assert_clean(context)


@pytest.mark.parametrize('complete_document', [True, False])
def test_source_disclosure_and_exact_placeholder_stay_scoped_to_authoritative_turn(harness, tmp_path, complete_document):
    question = ("An interactive cross-correlation stepper with no flip. Input [[2,-1,0,3],[1,4,2,-2],[0,3,5,1]]. "
                "Kernel [[0,2],[-1,0.5]], stride 1, zero padding of 1.")
    visual = select("computer-vision", question, "default", "default")
    if complete_document:
        html = '<!doctype html>\n<html lang="en"><body>\n<script>window.__executed=true</script>\n<p>Example</p>\n</body></html>'
    else:
        explanation = '<p>Read the active 2D window and compare it with the previous one.</p>\n'
        html = ('<section>\n<h3>Window explorer</h3>\n<button>Next</button>\n'
                + explanation * 9 + '<script>window.__executed=true</script>\n</section>')
    snippet = '<button>A small HTML example.</button><script>window.__snippetExecuted=true</script>'
    marker = '<lh-sim type="conv2d-stepper" image="[[2,-1,0],[1,4,2],[0,3,5]]"></lh-sim>'
    other = '<lh-sim type="some-other-widget"></lh-sim>'
    ambiguous = '<lh-sim type="conv2d-stepper" name="some-other-widget"></lh-sim>'
    answer = (f"Try the actual stepper.\n\n```html\n{html}\n```\n\nThe dot product follows.\n\n"
              f"{marker}\n\n{other}\n\n{ambiguous}\n\n```html\n{snippet}\n```")
    rows = [
        {"role": "user", "seq": 1, "content": question, "meta": {"learningHubWorkedVisual": visual}},
        {"role": "assistant", "seq": 2, "content": answer, "meta": {"turn_stats": {"stop_reason": "stop"}}},
        {"role": "done", "seq": 3},
        {"role": "user", "seq": 4, "content": "Give me the full page source and explain this widget tag."},
        {"role": "assistant", "seq": 5, "content": f"```html\n{html}\n```\n\n{marker}",
         "meta": {"turn_stats": {"stop_reason": "stop"}}},
        {"role": "done", "seq": 6},
    ]
    init = "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => {window.__copied=t}}});"
    context, page = boot(harness, tmp_path, {"initialRows": rows}, viewport=(390, 844), init=init)
    replies = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    exact = replies.nth(0)
    expect(exact.get_by_role("button", name="Next step", exact=True)).to_be_visible()
    expect(exact.get_by_text("The dot product follows.")).to_be_visible()
    expect(exact.get_by_text(marker, exact=True)).to_be_hidden()
    expect(exact.get_by_text(other, exact=True)).to_be_visible()
    expect(exact.get_by_text(ambiguous, exact=True)).to_be_visible()
    expect(exact.locator('pre[data-lang="html"]').filter(has_text=snippet)).to_be_visible()
    detail = exact.locator('[data-part="worked-visual-source"]')
    expect(detail).to_have_count(1)
    assert detail.evaluate("el => el.previousElementSibling?.dataset.part") == "worked-visual"
    copy = detail.get_by_role("button", name="Copy this code", include_hidden=True)
    expect(copy).to_be_hidden()
    detail.get_by_text("Generated HTML source", exact=True).press("Enter")
    expect(copy).to_be_visible()
    code = detail.locator("pre code").text_content()
    assert code.strip() == html
    copy.press("Enter")
    assert page.evaluate("window.__copied") == code
    assert page.evaluate("window.__executed ?? false") is False
    assert page.evaluate("window.__snippetExecuted ?? false") is False
    older = replies.nth(1)
    expect(older.locator('[data-part="worked-visual-source"]')).to_have_count(0)
    expect(older.get_by_role("button", name="Copy this code")).to_be_visible()
    expect(older.get_by_text(marker, exact=True)).to_be_visible()
    assert_clean(context)


def test_exact_nested_simulator_source_copies_literal_attributes_and_leaves_other_text(harness, tmp_path):
    question = ("Interactive cross-correlation with no flip. Input [[2,-1,0,3],[1,4,2,-2],[0,3,5,1]]. "
                "Kernel [[0,2],[-1,0.5]], stride 1, zero padding of 1.")
    visual = select("computer-vision", question, "default", "default")
    source = ('<lh-sim id="conv2d-stepper">\n<simulator name="conv2d-stepper">\n'
              '<control name="next" label="Next window →"/>\n<control name="prev" label="← Previous window"/>\n'
              '</simulator>\n</lh-sim>')
    mixed = '<lh-sim id="conv2d-stepper"><simulator name="other-widget"><control/></simulator></lh-sim>'
    broken = '<lh-sim id="conv2d-stepper"><simulator name="conv2d-stepper"></lh-sim>'
    about = 'Here is a tag in an ordinary instruction: <lh-sim id="conv2d-stepper"><config/></lh-sim>.'
    snippet = '<lh-sim id="conv2d-stepper"><config kind="illustration"/></lh-sim>'
    answer = (f"Compare the first two windows.\n\n{source}\n\nUse Next step.\n\n{mixed}\n\n{broken}\n\n"
              f"{about}\n\n```xml\n{snippet}\n```")
    rows = [
        {"role": "user", "seq": 1, "content": question, "meta": {"learningHubWorkedVisual": visual}},
        {"role": "assistant", "seq": 2, "content": answer, "meta": {"turn_stats": {"stop_reason": "stop"}}},
        {"role": "done", "seq": 3},
    ]
    init = "Object.defineProperty(navigator, 'clipboard', {value: {writeText: async t => {window.__copied=t}}});"
    context, page = boot(harness, tmp_path, {"initialRows": rows}, viewport=(390, 844), init=init)
    reply = page.locator('#lh-panel-tutor .lh-log li[data-role="assistant"]')
    detail = reply.locator('[data-part="worked-visual-source"]')
    expect(detail).to_have_count(1)
    assert detail.evaluate("el => el.previousElementSibling?.dataset.part") == "worked-visual"
    assert "<control name=\"next\"" not in reply.inner_text()
    for untouched in ('Use Next step.', mixed, broken, about, snippet):
        expect(reply.get_by_text(untouched, exact=True)).to_be_visible()
    summary = detail.get_by_text('Generated simulator source', exact=True)
    summary.press('Enter')
    assert detail.locator('pre code').text_content() == source
    detail.get_by_role('button', name='Copy this code').press('Enter')
    assert page.evaluate('window.__copied') == source
    expect(detail.locator('lh-sim, simulator, control')).to_have_count(0)
    reply.get_by_role('button', name='Next step', exact=True).press('Enter')
    expect(reply.locator('.lh-sim-readout')).to_contain_text('= -2.5 (step 2/')
    assert_clean(context)
