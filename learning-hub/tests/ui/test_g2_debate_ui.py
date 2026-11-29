"""R17 K9 (gap G2): the tutor's debate mode, end to end without a model.

The learner picks Debate in the composer bar (beside the model picker) and sends a question.
The browser saves the mode on the conversation before sending the original message. The
host route reads that mode and frames the turn with the stance
contract from ``backend/tutor_modes.py``; a mode outside {default, debate} is a 400 and
nothing runs. A scripted tutor reply carrying one fenced ``lh-debate`` block is drawn by the
REAL server renderer (``render_bridge``, exposed to the page) as two position cards and a
"your turn" prompt, through the same escaping and allow-list as every other reply.

The page is H1's tutor page (test_h1_composer: the real app over file:// with the fake host
transport), imported read-only; only its POST /render is swapped for the real renderer. The
gateway runs with fakes for the host (``kiro_crew`` is not installed here): the fake chat
runner records the exact prompt the tutor model would receive.
"""
import asyncio
import concurrent.futures
import importlib
import json
import pathlib
import sys
import types
from unittest.mock import AsyncMock, patch

LH = pathlib.Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / 'backend'))
import render_bridge as rb  # noqa: E402
import test_h1_composer as h1  # noqa: E402  (H1's page, fake host transport and selectors, read-only)

package = types.ModuleType('learning_gateway_backend')
package.__path__ = [str(LH / 'backend')]
sys.modules.setdefault(package.__name__, package)

P, BOX, SEND, SLOT1 = h1.P, h1.BOX, h1.SEND, h1.SLOT1
MODE = f'{P} .lh-composer-bar button[data-part="mode"]'
MODE_OPTS = f'{P} [data-part=mode-list] [role=option]'
SEND_PATH = '/api/apps/learning-hub/tutor/math-analysis/send'
COURSE, AGENT, PIN = 'math-analysis', 'learning-hub--math-analysis', 'model-default'
QUESTION = 'Is every bounded sequence convergent?'
DEBATE = {
    'claim': 'No: being bounded is not enough to converge.',
    'position': 'Take $a_n = (-1)^n$. It stays inside $[-1, 1]$, so it is bounded, yet it keeps jumping between $-1$ and $1$ and has no limit.',
    'counter': 'Every bounded sequence has a convergent subsequence (Bolzano-Weierstrass), and a bounded *monotone* sequence does converge. <img src=x onerror=alert(1)>',
    'your_turn': 'Which extra condition turns "bounded" into "convergent"? Argue for it.',
}
DEBATE_REPLY = ('I will take a side, and you argue back.\n\n```lh-debate\n' + json.dumps(DEBATE) + '\n```')

CHAT_WRAPPER = r"""
import {makeChat as base} from './chat-base.mjs';
// H1's fake host, with POST /render answered by the REAL backend/render_bridge.py (exposed by the test).
export function makeChat(practice) {
  const chat = base(practice);
  chat.routes.unshift({method: 'POST', pattern: /^\/apps\/learning-hub\/api\/render$/, handle: (m, b) => window.__lhRealRender(b)});
  return chat;
}
"""


def boot(harness, tmp_path, color_scheme='light'):
    """H1's tutor page with the real renderer; every tutor reply is the debate reply."""
    (tmp_path / 'chat-base.mjs').write_text(h1.CHAT_FIXTURE, encoding='utf-8')
    (tmp_path / 'chat-fixture.mjs').write_text(CHAT_WRAPPER, encoding='utf-8')
    page_file = tmp_path / 'g2.html'
    page_file.write_text(h1.PAGE.format(importmap='', css=(h1.APP / 'lh.css').as_uri(), fix=h1.FIX.as_uri(),
                                        main=(h1.APP / 'main.mjs').as_uri()), encoding='utf-8')
    h = harness(color_scheme=color_scheme)
    page = h.page
    page.expose_function('__lhRealRender', lambda body: rb.render_request(body))
    page.add_init_script('window.__chatCfg = ' + json.dumps({'reply': DEBATE_REPLY}) + ';')
    page.goto(page_file.as_uri() + h1.HASH, timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    page.wait_for_selector(f'{P} .lh-msg.tutor .lh-bubble[data-render]', timeout=15000)
    return h, page


def sends(page):
    return [c['body'] for c in page.evaluate('window.__h1.calls') if c['method'] == 'POST' and c['path'] == SEND_PATH]


def ask(page, text, tutor_rows):
    page.locator(BOX).fill(text)
    page.locator(SEND).click()
    page.wait_for_function(f"document.querySelectorAll('{P} .lh-msg.tutor .lh-bubble[data-render]').length > {tutor_rows}"
                           f" && document.querySelector('{P} [data-part=composer]').dataset.mode === 'send'", timeout=20000)
    return page.locator(f'{P} .lh-msg.tutor .lh-bubble').last


async def gateway_send(body, tmp_path, mode=None):
    """POST /tutor/<course>/send through the real gateway route with a fake host: (status, prompts, rows)."""
    gw = importlib.import_module('learning_gateway_backend.gateway_routes')
    prompts, rows = [], []
    slot = types.SimpleNamespace(key=SLOT1, running=False, model=PIN, task=None, append=lambda role, text: rows.append((role, text)))
    state = types.SimpleNamespace(_background_tasks=set(), push_slots_update=lambda: None)
    hub = types.SimpleNamespace(resume=lambda course: {'progress': {'sessions': [{'id': 'session-1', 'slot_key': SLOT1, 'agent': AGENT}]}})
    verified = {'agent': AGENT, 'memory_store': 'math-private', 'model': PIN}

    def run_chat(st, sl, prompt):
        assert "The course-tutor guidance is already loaded" in prompt
        prompts.append(prompt)

        async def turn():
            return None
        return turn()

    async def bounded(coro, *, state, slot):
        assert slot.key == SLOT1
        return await coro

    def module(name, **attrs):
        mod = types.ModuleType(name)
        mod.__path__ = []
        mod.__dict__.update(attrs)
        return mod
    fakes = {'kiro_crew': module('kiro_crew'), 'kiro_crew.dashboard': module('kiro_crew.dashboard'),
             'kiro_crew.dashboard.chat_runner': module('kiro_crew.dashboard.chat_runner', _run_chat=run_chat),
             'kiro_crew.dashboard.turn_dispatch': module('kiro_crew.dashboard.turn_dispatch', bounded_chat_turn=bounded)}
    request = types.SimpleNamespace(json=AsyncMock(return_value=body), headers={}, cookies={}, can_read_body=True)
    with patch.dict(sys.modules, fakes), \
         patch.object(gw, '_admit', AsyncMock(return_value=(COURSE, verified))), \
         patch.object(gw, 'load_hub', return_value=(hub, {'state_root': str(tmp_path)})), \
         patch.object(gw, '_slot', AsyncMock(return_value=(state, slot))), \
         patch.object(gw, 'inspect_host', return_value=verified), \
         patch.object(gw, 'check_slot', lambda *a: None), \
         patch.object(gw, '_choice_path', return_value=tmp_path / 'model-choice.json'), \
         patch.object(gw._tutor_context, 'remember', lambda *a: None), \
         patch.object(gw._tutor_decisions.study_timer, '_app_data', return_value=tmp_path):
        if mode:
            gw._tutor_decisions.set_mode(SLOT1, mode)
        response = await gw.send(request)
        if slot.task is not None:
            await slot.task
    return response.status, prompts, rows


def gateway(body, tmp_path, mode=None):
    """gateway_send on its own thread and event loop, away from the sync Playwright one."""
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        return pool.submit(asyncio.run, gateway_send(body, tmp_path, mode)).result(timeout=60)


def test_g2_debate_mode_frames_the_turn_and_renders_positions(harness, tmp_path):
    h, page = boot(harness, tmp_path)
    # 1. The mode picker sits in the composer bar beside the model picker; Auto is the default.
    trigger = page.locator(MODE)
    assert trigger.count() == 1, 'a Debate mode picker in the composer bar'
    assert page.locator(f'{P} .lh-composer-bar button[data-part="model"]').count() == 1
    assert trigger.get_attribute('data-value') == 'auto'
    trigger.click()
    page.wait_for_function(f"document.querySelectorAll('{MODE_OPTS}').length === 11")
    opts = page.evaluate(f"Array.from(document.querySelectorAll('{MODE_OPTS}')).map(o => [o.dataset.value, o.textContent, o.getAttribute('aria-selected')])")
    assert opts[:6] == [['auto', 'Auto', 'true'], ['default', 'Normal', 'false'], ['debate', 'Debate', 'false'],
                        ['coach', 'Coach', 'false'], ['apply', 'Apply', 'false'], ['guided', 'Guided', 'false']]
    assert len(opts) == 11
    page.locator(f'{MODE_OPTS}[data-value="debate"]').click()
    assert trigger.get_attribute('data-value') == 'debate' and 'Debate' in trigger.inner_text()
    assert trigger.get_attribute('aria-expanded') == 'false'

    # 2. The separate mode request saves Debate. Send contains the learner's words.
    before = page.locator(f'{P} .lh-msg.tutor .lh-bubble').count()
    bubble = ask(page, QUESTION, before)
    assert h1.calls(page, 'POST', r'/tutor/math-analysis/mode$')[-1]['body'] == {'slot_key': SLOT1, 'mode': 'debate'}
    assert sends(page)[-1] == {'message': QUESTION, 'slot_key': SLOT1}
    assert page.locator(f'{P} .lh-msg.me .lh-bubble').last.inner_text() == QUESTION, 'the transcript shows only what the learner wrote'

    # 3. The lh-debate block is drawn as 2 position cards plus a rebuttal prompt, by the real renderer.
    page.wait_for_function(f"!!document.querySelectorAll('{P} .lh-msg.tutor .lh-bubble')[{before}].querySelector('.lh-debate')", timeout=20000)
    assert bubble.get_attribute('data-render') == 'engine'
    debate = bubble.locator('.lh-debate[data-part="debate"]')
    assert debate.count() == 1
    sides = page.evaluate(f"Array.from(document.querySelectorAll('{P} .lh-msg.tutor .lh-bubble')[{before}].querySelectorAll('.lh-debate-card')).map(c => c.dataset.side)")
    assert sides == ['position', 'counter']
    position = debate.locator('[data-side="position"]')
    assert 'being bounded is not enough' in position.inner_text()
    assert position.locator('math').count() >= 2, 'math in a card renders as MathML'
    counter = debate.locator('[data-side="counter"]')
    assert 'Bolzano-Weierstrass' in counter.inner_text() and counter.locator('em').count() == 1
    turn = debate.locator('[data-part="debate-turn"]')
    assert turn.count() == 1 and 'Which extra condition' in turn.inner_text()
    assert debate.locator('[data-part="debate-verdict"]').count() == 0
    # Safe: the model's raw HTML stays text, and no JSON or fence reaches the page.
    assert bubble.locator('img').count() == 0 and '<img src=x' in counter.inner_text()
    text = bubble.inner_text()
    assert 'lh-debate' not in text and '"position"' not in text and '```' not in text
    assert page.evaluate(f"document.querySelectorAll('{P} .lh-msg.tutor .lh-bubble')[{before}].querySelectorAll('[onerror],[onclick],script').length") == 0

    # 4. Back to Normal: the next send carries no mode at all (the wire is unchanged).
    trigger.click()
    page.locator(f'{MODE_OPTS}[data-value="default"]').click()
    assert trigger.get_attribute('data-value') == 'default'
    ask(page, 'Thanks, that helps.', before + 1)
    assert sends(page)[-1] == {'message': 'Thanks, that helps.', 'slot_key': SLOT1}
    assert h.app_errors() == [] and h.non_file_requests() == []

    # 5. The gateway frames exactly that debate turn with the stance contract.
    modes = importlib.import_module('learning_gateway_backend.tutor_modes')
    contract = modes.DEBATE_CONTRACT
    for needle in ('lh-debate', 'position', 'counter', 'your_turn', 'verdict', 'reasoning'):
        assert needle in contract, needle
    status, prompts, rows = gateway(sends(page)[0], tmp_path, 'debate')
    assert status == 200 and len(prompts) == 1
    prompt = prompts[0]
    assert contract in prompt
    assert prompt.index('</course_record>') < prompt.index(contract) < prompt.index('Learner message:')
    assert prompt.endswith('Learner message:\n' + QUESTION)
    assert rows == [('user', QUESTION)], 'the stored transcript row is the learner message alone'
    # Normal keeps the shared widget guidance without the selected Debate contract.
    status, prompts, _ = gateway(sends(page)[-1], tmp_path, 'default')
    assert status == 200 and contract not in prompts[0]
    assert prompts[0].endswith('Learner message:\nThanks, that helps.')
    # Any other mode is refused with 400 before anything runs.
    for bad in ('bogus', 'DEBATE', '', None, 1, ['debate']):
        status, prompts, rows = gateway({'message': QUESTION, 'slot_key': SLOT1, 'mode': bad}, tmp_path)
        assert (status, prompts, rows) == (400, [], []), bad
