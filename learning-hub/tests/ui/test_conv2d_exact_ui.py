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
