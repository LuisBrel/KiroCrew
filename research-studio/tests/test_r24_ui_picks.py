"""R24 A6: the three written UI picks from the agents-estate review (integration-r10 RS2, RS5, N1),
checked on the shipped UI source without a browser. The same picks are exercised in Chromium by
tests/test_browser_r24.py.

RS2: improve, write and triage carry the shared model picker, preselected to the agents' configured
     model ('auto' since round 2; the 0.5.1 deepseek::deepseek-flash pin was removed).
RS5: the model help text says what the note under the picker says: Auto is not the host default.
N1:  every gated button group renders one visible reason line, not only a hover title.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'ui/app.mjs').read_text(encoding='utf-8')
PRESENTATION = (ROOT / 'ui/presentation.mjs').read_text(encoding='utf-8')
TUTORIAL = json.loads(PRESENTATION.split('/* TUTORIAL-JSON-BEGIN */')[1].split('/* TUTORIAL-JSON-END */')[0])
NODE = shutil.which('node')
AUTO = 'Auto lets Kiro choose per task; it is not the host default.'


def dialog_line(kind):
    found = [line for line in APP.splitlines() if line.lstrip().startswith(f"if(d.type==='{kind}')html=")]
    assert len(found) == 1, (kind, len(found))
    return found[0]


def call_args(text, start):
    """Top-level arguments of the call whose '(' is at text[start]."""
    depth, quote, args, current = 0, None, [], ''
    for ch in text[start:]:
        if quote:
            current += ch
            if ch == quote:
                quote = None
            continue
        if ch in '\'"`':
            quote = ch
        elif ch in '([{':
            depth += 1
            if depth == 1:
                continue
        elif ch in ')]}':
            depth -= 1
            if depth == 0:
                args.append(current)
                return [a.strip() for a in args]
        elif ch == ',' and depth == 1:
            args.append(current)
            current = ''
            continue
        current += ch
    raise AssertionError('unbalanced call')


# ------------------------------------------------------------------ RS2 --
def test_improve_write_and_triage_are_model_dialogs():
    found = re.findall(r"const modelDialogTypes=new Set\(\[([^\]]*)\]\);", APP)
    assert len(found) == 1
    assert set(re.findall(r"'([^']+)'", found[0])) == {
        'feedback-model', 'research', 'campaign', 'evaluate-v3', 'improve', 'write', 'triage'}


@pytest.mark.parametrize('kind,title', [('improve', 'Model for this proposal'), ('write', 'Model for this draft'),
                                        ('triage', 'Model for this triage')])
def test_each_new_model_dialog_renders_the_shared_picker(kind, title):
    assert f"modelField('{title}')" in dialog_line(kind)


def test_each_new_model_dialog_sends_the_chosen_model():
    for line in (
        "if(type==='improve'){await plan('improve',{...jobDefaults(),max_calls:1,evidence_ids:ids(d.evidence_ids),model:d.model});return;}",
        "if(type==='write'){await plan('write',{...jobDefaults(),max_calls:1,section:d.section,model:d.model});return;}",
        "if(type==='triage'){await plan('triage',{...jobDefaults(),max_calls:1,claim_id:state.dialog.claim_id,model:d.model});return;}",
    ):
        assert APP.count(line) == 1, line


def test_the_new_model_dialogs_open_through_the_roster_loader():
    assert APP.count("if(dialogs[a]){saveDrafts();if(modelDialogTypes.has(dialogs[a]))openModelDialog(dialogs[a]);"
                     "else{state.dialog={type:dialogs[a]};renderDialog();}return;}") == 1
    assert APP.count("if(b.dataset.triage){saveDrafts();openModelDialog('triage',{claim_id:b.dataset.triage});return;}") == 1
    # Triage is planned only from its dialog's submit, never straight from the button.
    assert APP.count("plan('triage'") == 1
    # A triage draft is kept per claim, like evaluate-v3's per candidate.
    assert "state.dialog?.candidate_id||state.dialog?.claim_id||''" in APP


def test_the_preselected_model_is_the_agents_configured_model():
    """G2 (round 2): no hardcoded provider id; the picker preselects what the agents are configured with."""
    configured = {json.loads(p.read_text(encoding='utf-8'))['model'] for p in sorted((ROOT / 'agents').glob('*.json'))}
    assert configured == {'auto'}
    assert re.findall(r"const DEFAULT_MODEL='([^']*)';", APP) == ['auto']
    assert 'deepseek' not in APP.lower()
    host_select = [l for l in APP.splitlines() if l.lstrip().startswith("return select('model',title,[['auto','Auto — Kiro chooses per task'],")]
    assert len(host_select) == 1 and "],DEFAULT_MODEL)+" in host_select[0]
    assert APP.count("const jobDefaults=()=>({max_calls:3,seconds:600,tokens:4000,model:DEFAULT_MODEL});") == 1


# ------------------------------------------------------------------ RS5 --
def test_model_help_says_what_the_note_under_the_picker_says():
    help_ = TUTORIAL['fieldHelp']
    assert help_['model'] == ('Choose an exact model currently advertised by KiroCrew. ' + AUTO +
                              ' This selection does not test access or start a model call.')
    assert help_['model_standalone'] == ('The standalone controller offers Auto only and cannot list KiroCrew models. ' + AUTO +
                                         ' Open the app in KiroCrew to choose an advertised model. This selection does not start a call.')
    host_note = re.findall(r"<p class=\"rs-field-note\">Choose the exact model advertised by this gateway\.[^<]*</p>", APP)
    assert host_note == ['<p class="rs-field-note">Choose the exact model advertised by this gateway. ' + AUTO +
                         ' This choice does not grant provider access.</p>']
    # The standalone Auto option has the same label as the host one.
    assert APP.count("[['auto','Auto — Kiro chooses per task']]") == 1
    tutorial_doc = (ROOT / 'docs/TUTORIAL.md').read_text(encoding='utf-8')
    for name, text in (('ui/app.mjs', APP), ('ui/presentation.mjs', PRESENTATION), ('docs/TUTORIAL.md', tutorial_doc)):
        for stale in ('configured host default', 'Auto uses the configured default', 'Auto means Kiro picks per task'):
            assert stale not in text, (name, stale)


# ------------------------------------------------------------------- N1 --
def gated_btn_lines():
    """Every UI line that renders a focusable gated button."""
    out = []
    for n, line in enumerate(APP.splitlines(), 1):
        if line.lstrip().startswith('const btn='):
            continue
        gated = '?gated(' in line
        for m in re.finditer(r"\bbtn\(", line):
            args = call_args(line, m.end() - 1)
            if len(args) == 4 and 'rs-gate-' in args[3]:
                gated = True
        if gated:
            out.append((n, line))
    return out


def test_every_gated_group_renders_a_visible_reason_line():
    lines = gated_btn_lines()
    # guide (review group + checkpoint list), runs (planners + run controls), improve (rollback + promotion), tour.
    assert len(lines) == 4, [n for n, _ in lines]
    for n, line in lines:
        assert 'gateReason(' in line, n


@pytest.mark.parametrize('call', [
    "gateReason('rs-gate-attempt',!a&&SAVE_ATTEMPT_FIRST)",
    "gateReason('rs-gate-checkpoints',p.phase<11&&LOCKED_STEPS)",
    "gateReason('rs-gate-mode',project().mode!=='autonomous'&&AUTONOMOUS_ONLY)",
    'gateReason(reasonId,runControlReason(j.status))',
    "gateReason('rs-gate-rollback',!project().active_policy&&NO_ACTIVE_CANDIDATE)",
    'gateReason(reasonId,!ev.eligible&&NOT_ELIGIBLE)',
    "gateReason('rs-gate-tour-back',d.step===0&&FIRST_STEP)",
])
def test_each_gated_group_names_its_own_reason(call):
    assert APP.count(call) == 1, call


def test_aria_disabled_controls_reference_the_reason_and_block_activation():
    assert 'aria-disabled="true" aria-describedby="${esc(id)}"' in APP
    assert "el?.getAttribute('aria-disabled')==='true'" in APP
    click = APP.split('async function click(e)', 1)[1]
    submit = APP.split('async function submit(e)', 1)[1]
    assert 0 < click.index('if(isAriaDisabled(b)){e.preventDefault();return;}') < click.index('b.dataset.jump')
    assert 0 < submit.index('if(isAriaDisabled(e.submitter??') < submit.index('ext.submit(')


@pytest.mark.skipif(not NODE, reason='Node is not available to import the UI module.')
def test_reason_line_helpers():
    script = r"""
import {gateReason, runControlReason} from '%s';
const out = {
  none: gateReason('rs-gate-attempt', false),
  one: gateReason('rs-gate-attempt', 'Save your attempt first.'),
  escaped: gateReason('"test"', '<b>x</b>'),
  statuses: Object.fromEntries(['queued','running','pausing','paused','completed','failed','blocked','cancelled','interrupted'].map(s => [s, runControlReason(s)])),
};
console.log(JSON.stringify(out));
""" % (ROOT / 'ui/app.mjs').as_uri()
    run = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    o = json.loads(run.stdout)
    assert o['none'] == ''
    assert o['one'] == '<p id="rs-gate-attempt" class="rs-small rs-muted rs-gate-reason">Save your attempt first.</p>'
    assert o['escaped'] == '<p id="&quot;test&quot;" class="rs-small rs-muted rs-gate-reason">&lt;b&gt;x&lt;/b&gt;</p>'
    assert o['statuses'] == {
        'queued': 'Unavailable while this run is queued: Resume.',
        'running': 'Unavailable while this run is running: Resume.',
        'pausing': 'Unavailable while this run is pausing: Pause, Resume.',
        'paused': 'Unavailable while this run is paused: Pause.',
        'completed': 'Unavailable while this run is completed: Pause, Resume, Cancel.',
        'failed': 'Unavailable while this run is failed: Pause, Resume, Cancel.',
        'blocked': 'Unavailable while this run is blocked: Pause, Resume, Cancel.',
        'cancelled': 'Unavailable while this run is cancelled: Pause, Resume, Cancel.',
        'interrupted': 'Unavailable while this run is interrupted: Pause, Resume, Cancel.',
    }


def test_run_control_reason_matches_the_buttons_it_explains():
    """The status sets in runControlReason are the ones the Pause/Resume/Cancel buttons use."""
    runs = [l for l in APP.splitlines() if l.lstrip().startswith('function runs(){')]
    assert len(runs) == 1
    assert "data-control=\"pause\" data-job=\"${j.id}\" ${!RUN_CONTROLS.pause.includes(j.status)?" in runs[0]
    assert "data-control=\"resume\" data-job=\"${j.id}\" ${!RUN_CONTROLS.resume.includes(j.status)?" in runs[0]
    assert "data-control=\"cancel\" data-job=\"${j.id}\" ${!RUN_CONTROLS.cancel.includes(j.status)?" in runs[0]
    assert APP.count("const RUN_CONTROLS={pause:['queued','running'],resume:['paused'],cancel:['queued','running','paused','pausing']};") == 1
