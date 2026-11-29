"""Study navigation and German voice placement through C1."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_general_german_opens_verified_specialist_lesson_without_losing_original_route(harness):
    h = harness()
    page = h.open({"fixtures": ["shell", "german-progression"]}, "#/german/u25/s-25-1/study")
    page.wait_for_selector('#lh-panel-study [data-part="reader"] .lesson#s-25-1')
    assert page.locator('[data-part="specialist-companion"]').count() == 0
    page.get_by_role('button', name='Precision in formal German').click()
    companion = page.locator('[data-part="specialist-companion"]')
    companion.wait_for()
    assert 'Präpositionale Wendungen' in companion.inner_text()
    companion.focus()
    page.keyboard.press('Enter')
    page.wait_for_selector('#lh-panel-study [data-part="reader"] .lesson#s-9-3')
    assert page.url.endswith('#/german-c1/u9/s-9-3/study')
    assert companion.count() == 0
    page.go_back()
    companion.wait_for()
    assert page.url.endswith('#/german/u26/s-26-1/study')
    assert not h.app_errors()


def test_voice_prompt_targets_c1_and_uses_the_verified_current_lesson_level(run_node):
    module = (ROOT / "ui/app/voice-prompt.mjs").as_uri()
    output = run_node(f'''
import {{buildGeminiLivePrompt}} from {json.dumps(module)};
const outline = {{units: [
  {{id:'u1', title:'Getting started', level:'A1', sections:[{{id:'s-1-1', title:'First lesson'}}]}},
  {{id:'u26', title:'Formal precision', level:'C1', sections:[{{id:'s-26-1', title:'Formal writing'}}]}}
]}};
const course = {{id:'german', title:'German A1 to C1'}};
const general = buildGeminiLivePrompt({{course, outline, route:{{course:'german',unit:'u26',section:'s-26-1'}}, includeHistory:false}});
const early = buildGeminiLivePrompt({{course, outline, route:{{course:'german',unit:'u1',section:'s-1-1'}}, includeHistory:false}});
const specialist = buildGeminiLivePrompt({{course:{{id:'german-c1',title:'German B2 to C1'}},includeHistory:false}});
console.log(JSON.stringify({{general, early, specialist}}));
''')
    assert 'target C1' in output['general'] and 'placement: C1' in output['general']
    assert 'target C1' in output['early'] and 'placement: A1' in output['early']
    assert '(German B2 to C1, target C1' in output['specialist']
