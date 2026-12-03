"""The tutorial text has one source (TUTORIAL in ui/presentation.mjs) shared by the tour,
How it works, field help, tooltips and docs/TUTORIAL.md. These tests keep them in step
and exercise the tour state machine itself."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UI = (ROOT / 'ui/app.mjs').read_text(encoding='utf-8') + (ROOT / 'ui/extensions.mjs').read_text(encoding='utf-8')
PRESENTATION = (ROOT / 'ui/presentation.mjs').read_text(encoding='utf-8')


def tutorial():
    from tools.tutorial_doc import load
    return load(ROOT)


def test_tutorial_document_is_generated_from_the_ui_text_source():
    from tools.tutorial_doc import check
    assert check(ROOT), 'Run: python tools/tutorial_doc.py --write'


def test_tutorial_document_covers_the_journey_and_every_tip():
    doc = (ROOT / 'docs/TUTORIAL.md').read_text(encoding='utf-8')
    t = tutorial()
    for label in ('Save my attempt', 'Run structural check', 'Accept review and advance', 'Save protocol revision',
                  'Review experiment plan', 'Approve and start', 'Link a claim to evidence', 'Save section revision',
                  'Check provenance links', 'Export research bundle', 'Take the guided tour', 'Resume the tour'):
        assert label in doc, label
        assert label in UI or label in json.dumps(t, ensure_ascii=False), ('label not in the UI', label)
    for tip in t['tips'].values():
        assert tip['text'] in doc


def test_tour_has_six_steps_that_open_real_views():
    t = tutorial()
    views = set(re.findall(r"^\s{2}(\w+): \[", PRESENTATION[PRESENTATION.index('export const VIEW_META'):], re.M))
    assert len(t['tour']) == 6  # the walkthrough's browser tests and docs say "Step N of 6"
    for step in t['tour']:
        assert step['view'] in views, step['view']
        assert all(step[k].strip() for k in ('id', 'title', 'body', 'note', 'where', 'cta'))
    assert len({s['id'] for s in t['tour']}) == 6
    assert len(t['howItWorks']) == 6


def test_every_tooltip_names_a_control_the_ui_renders():
    data_keys = {'source-status': 'data-source-status', 'triage': 'data-triage', 'resolve': 'data-resolve',
                 'adopt': 'data-adopt', 'evaluate': 'data-evaluate', 'promote': 'data-promote'}
    for key, tip in tutorial()['tips'].items():
        assert tip['control'].strip() and 20 <= len(tip['text']) <= 240, key
        if key.startswith('control:'):
            assert f'data-control="{key.split(":", 1)[1]}"' in UI, key
        elif key in ('mode-select', 'project-select'):
            assert f'id="{key}"' in UI, key
        elif key in data_keys:
            assert data_keys[key] + '="' in UI, key
        else:
            assert re.search(r"btn\((?:[^()]*\?)?'" + re.escape(key) + "'", UI) or f'data-action="{key}"' in UI, key


def test_tooltips_are_wired_for_keyboard_and_assistive_technology():
    app = (ROOT / 'ui/app.mjs').read_text(encoding='utf-8')
    assert "setAttribute('aria-describedby'" in app and 'function ensureTipDefs' in app
    assert "matches(':focus-visible')" in app and "e.key==='Escape'&&tipEl" in app
    assert "el.dataset.action==='native'" in app  # the native warning keeps its own description
    assert 'const FIELD_HELP=TUTORIAL.fieldHelp' in app and 'const WALKTHROUGH=TUTORIAL.tour' in app


NODE = shutil.which('node')


@pytest.mark.skipif(not NODE, reason='Node is not available to run the shared ESM tour logic.')
def test_tour_state_machine_and_storage():
    script = r"""
import {tourReducer, readTourState, writeTourState, tourText, TOUR_KEY, TUTORIAL} from '%s';
const out = {};
const total = TUTORIAL.tour.length;
let s = readTourState(null); out.fresh = s;
s = tourReducer(s, 'start'); out.start = s;
s = tourReducer(s, 'next'); s = tourReducer(s, 'next'); out.twoNext = s;
s = tourReducer(s, 'goto'); out.goto = s;
out.back = tourReducer(s, 'back');
out.backAtStart = tourReducer({status: 'active', step: 0}, 'back');
out.finish = tourReducer({status: 'active', step: total - 1}, 'next');
out.skip = tourReducer(s, 'skip');
out.resume = tourReducer(out.skip, 'resume');
out.restart = tourReducer({status: 'done', step: 4}, 'start');
const store = new Map(); const storage = {getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, v)};
out.wrote = writeTourState(storage, {status: 'active', step: 2, research: 'never stored'});
out.raw = store.get(TOUR_KEY);
out.read = readTourState(storage);
store.set(TOUR_KEY, '{"status":"active","step":99}'); out.clamped = readTourState(storage);
store.set(TOUR_KEY, '{"status":"weird","step":1}'); out.badStatus = readTourState(storage);
store.set(TOUR_KEY, 'not json'); out.badJson = readTourState(storage);
out.denied = writeTourState({setItem() {throw new Error('denied');}}, {status: 'done', step: 1});
out.text = tourText('paused_title', {step: 3, total});
console.log(JSON.stringify(out));
""" % (ROOT / 'ui/presentation.mjs').as_uri()
    run = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    o = json.loads(run.stdout)
    assert o['fresh'] == {'status': 'new', 'step': 0}
    assert o['start'] == {'status': 'active', 'step': 0}
    assert o['twoNext'] == {'status': 'active', 'step': 2} and o['goto'] == {'status': 'active', 'step': 2}
    assert o['back'] == {'status': 'active', 'step': 1} and o['backAtStart'] == {'status': 'active', 'step': 0}
    assert o['finish'] == {'status': 'done', 'step': 5}
    assert o['skip'] == {'status': 'skipped', 'step': 2} and o['resume'] == {'status': 'active', 'step': 2}
    assert o['restart'] == {'status': 'active', 'step': 0}
    assert o['wrote'] is True and json.loads(o['raw']) == {'status': 'active', 'step': 2}
    assert o['read'] == {'status': 'active', 'step': 2}
    assert o['clamped'] == {'status': 'active', 'step': 5}
    assert o['badStatus'] == {'status': 'new', 'step': 0} and o['badJson'] == {'status': 'new', 'step': 0}
    assert o['denied'] is False
    assert o['text'] == 'Guided tour paused at step 3 of 6.'


@pytest.mark.skipif(not NODE, reason='Node is unavailable to exercise browser storage fallback.')
def test_tour_survives_remount_with_session_storage():
    script = r"""
import assert from 'node:assert/strict';
import {tourStorage} from '%s';
import {readTourState, writeTourState, TOUR_KEY} from '%s';
const makeStorage = () => {
  const values = new Map();
  return {getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value)};
};
const denied = () => { throw new Error('Storage denied'); };
const active = {status: 'active', step: 2};
const skipped = {status: 'skipped', step: 2};
const normal = {localStorage: makeStorage(), sessionStorage: makeStorage()};
assert(writeTourState(tourStorage(normal), active));
assert.deepEqual(readTourState(normal.localStorage), active);
assert.equal(normal.sessionStorage.getItem(TOUR_KEY), null);
for (const local of [
  {},
  {get localStorage() { return denied(); }},
  {localStorage: {getItem: denied, setItem: denied}},
  {localStorage: {getItem: () => '{"status":"active","step":0}', setItem: denied}},
]) {
  const browser = Object.defineProperties({sessionStorage: makeStorage()}, Object.getOwnPropertyDescriptors(local));
  const store = tourStorage(browser);
  readTourState(store);
  assert(writeTourState(store, active));
  const reloaded = tourStorage(browser);
  assert.deepEqual(readTourState(reloaded), active);
  assert(writeTourState(reloaded, skipped));
  assert.deepEqual(readTourState(tourStorage(browser)), skipped);
}
const blocked = tourStorage({get localStorage() { return denied(); }, get sessionStorage() { return denied(); }});
assert.deepEqual(readTourState(blocked), {status: 'new', step: 0});
assert.equal(writeTourState(blocked, active), false);
""" % ((ROOT / 'ui/app.mjs').as_uri(), (ROOT / 'ui/presentation.mjs').as_uri())
    run = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
