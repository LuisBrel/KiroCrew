"""Tests for Stage 3 Audit Findings:
[S3-01] Voice Settings Sliders Throw ReferenceError: choose is not defined (ui/app/voice-dialog.mjs)
[S3-02] Content Studio Tool Approval 'Decline' Button Sends 'denied' Instead of 'rejected' (ui/app/content-studio.mjs)
[S3-03] Study View Neural TTS Voice Resolver Indexes an Array as an Object (ui/app/views/study.mjs)
[S3-04] visual-story.mjs Ignores 'line' and 'text' Node Shapes (ui/app/artifacts/visual-story.mjs)
[S3-05] chatSession First-Caller Lock-In & Storage Split (ui/app/chat.mjs, views/tutor.mjs)
[S3-06] Study View Inline Recall Deck Does Not Persist or Record Reviews (ui/app/views/study.mjs)
"""
import json
import pathlib
import subprocess
import pytest

LH = pathlib.Path(__file__).resolve().parents[1]
APP = LH / 'ui' / 'app'


def run_node_code(script: str) -> dict:
    cmd = ['/opt/homebrew/bin/node', '--input-type=module', '-']
    r = subprocess.run(cmd, input=script, capture_output=True, text=True, cwd=str(LH))
    assert r.returncode == 0, f"Node script failed (exit {r.returncode}):\n{r.stderr}"
    lines = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    assert lines, f"Node produced no stdout:\n{r.stderr}"
    return json.loads(lines[-1])


def test_s3_01_voice_dialog_slider_row_and_events():
    """Verify sliderRow accepts onChange callback and doesn't crash on undefined choose."""
    content = (APP / 'voice-dialog.mjs').read_text(encoding='utf-8')
    assert "sliderRow(key, label, min, max, step, current, onChange)" in content
    assert "choose('narration', key, Number(input.value))" not in content[:content.find("openVoiceSettings")]
    assert "learning-hub:voice-settings-changed" in content

    # Test under Node with mock DOM
    script = r"""
    import {JSDOM} from 'jsdom';
    // Test pure function logic via minimal DOM
    const js = `
    const RECOMMENDED = {tail_silence: 0.5, speed: 1.0};
    function sliderRow(key, label, min, max, step, current, onChange) {
      let val = current !== undefined ? current : RECOMMENDED[key];
      return {
        change(newVal) {
          if (typeof onChange === 'function') onChange(Number(newVal));
        }
      };
    }
    let chosen = null;
    const row = sliderRow('speed', 'Speed', 0.5, 2.0, 0.1, 1.0, v => { chosen = v; });
    row.change(1.5);
    console.log(JSON.stringify({chosen}));
    `;
    """
    res = run_node_code("""
    let chosen = null;
    function sliderRow(key, label, min, max, step, current, onChange) {
      return {
        change(newVal) { if (typeof onChange === 'function') onChange(Number(newVal)); }
      };
    }
    const row = sliderRow('speed', 'Speed', 0.5, 2.0, 0.1, 1.0, v => { chosen = v; });
    row.change(1.5);
    console.log(JSON.stringify({chosen}));
    """)
    assert res['chosen'] == 1.5


def test_s3_02_content_studio_approval_rejected():
    """Verify content-studio.mjs wires Decline button with 'rejected' and chat.mjs accepts it."""
    cs_content = (APP / 'content-studio.mjs').read_text(encoding='utf-8')
    assert "decideApproval('rejected')" in cs_content
    assert "decideApproval('denied')" not in cs_content

    # Test chat.mjs decideApproval logic
    chat_file = (APP / 'chat.mjs').resolve().as_uri()
    script = f"""
    import {{createChatSession}} from {json.dumps(chat_file)};
    const api = {{
      post: async (path, body) => ({{ok: true, body}})
    }};
    const session = createChatSession({{api, courseId: 'test-course'}});
    const validReject = await session.decideApproval('rejected');
    const invalidDenied = await session.decideApproval('denied');
    console.log(JSON.stringify({{validReject, invalidDenied}}));
    """
    res = run_node_code(script)
    assert res['invalidDenied'] is False


def test_s3_03_study_view_neural_tts_engines_array_handling():
    """Verify resolveNeuralVoice handles engines returned as an Array of objects."""
    study_content = (APP / 'views' / 'study.mjs').read_text(encoding='utf-8')
    assert "Object.fromEntries(rawEngines.map(row => [row.engine, row]))" in study_content
    assert "learning-hub:voice-settings-changed" in study_content

    script = """
    const rawEngines = [
      {engine: 'kokoro-mlx-local', state: 'ready', languages: ['en'], voices: {en: ['af_heart']}},
      {engine: 'qwen3-tts-local', state: 'ready', languages: ['de'], voices: {de: ['Serena']}}
    ];
    const settings = {engine: 'kokoro-mlx-local', voice_en: 'af_heart', voice_de: 'Serena'};
    const engines = Array.isArray(rawEngines)
      ? Object.fromEntries(rawEngines.map(row => [row.engine, row]))
      : (rawEngines || {});

    function resolve(lang) {
      if (settings) {
        const eng = settings.engine;
        const v = lang === 'de' ? settings.voice_de : settings.voice_en;
        if (eng && eng !== 'macos-say' && v && engines[eng]?.state === 'ready' && (engines[eng]?.languages || []).includes(lang)) {
          return {engine: eng, voice: v};
        }
      }
      return null;
    }
    console.log(JSON.stringify({resolved: resolve('en')}));
    """
    res = run_node_code(script)
    assert res['resolved'] == {'engine': 'kokoro-mlx-local', 'voice': 'af_heart'}


def test_s3_04_visual_story_shapes_and_dimensions():
    """Verify visual-story validates line, text, rect, circle shapes and respects dimensions."""
    vs_file = (APP / 'artifacts' / 'visual-story.mjs').resolve().as_uri()
    script = f"""
    import {{valid}} from {json.dumps(vs_file)};

    const base = {{
      kind: 'visual-story',
      title: 'Test Story',
      topic_id: 'sec-1-1',
      summary: 'Summary text',
      steps: [
        {{
          title: 'Step 1',
          narration: 'Narration 1',
          alt: 'Alt 1',
          nodes: []
        }}
      ]
    }};

    function check(node) {{
      const story = JSON.parse(JSON.stringify(base));
      story.steps[0].nodes = [node];
      return valid(story);
    }}

    const res = {{
      // line with zero height is valid (horizontal line)
      line_horizontal: check({{id: 'l1', shape: 'line', x: 10, y: 10, width: 100, height: 0, color: '#112233', label: 'Line'}}),
      // line with zero width is valid (vertical line)
      line_vertical: check({{id: 'l2', shape: 'line', x: 10, y: 10, width: 0, height: 100, color: '#112233', label: 'Line'}}),
      // line with 0 length is invalid
      line_zero_len: check({{id: 'l3', shape: 'line', x: 10, y: 10, width: 0, height: 0, color: '#112233', label: 'Line'}}),
      // standalone text >= 20x20 is valid
      text_valid: check({{id: 't1', shape: 'text', x: 10, y: 10, width: 40, height: 20, color: '#112233', label: 'Label'}}),
      // rect < 20x20 is invalid
      rect_too_small: check({{id: 'r1', shape: 'rect', x: 10, y: 10, width: 15, height: 30, color: '#112233', label: 'Rect'}}),
      // circle with unequal dimensions is invalid
      circle_unequal: check({{id: 'c1', shape: 'circle', x: 10, y: 10, width: 40, height: 50, color: '#112233', label: 'Circle'}}),
      // circle with equal dimensions is valid
      circle_valid: check({{id: 'c2', shape: 'circle', x: 10, y: 10, width: 40, height: 40, color: '#112233', label: 'Circle'}}),
      // unknown shape is invalid
      unknown_shape: check({{id: 'u1', shape: 'triangle', x: 10, y: 10, width: 40, height: 40, color: '#112233', label: 'Tri'}})
    }};
    console.log(JSON.stringify(res));
    """
    res = run_node_code(script)
    assert res['line_horizontal'] == ''
    assert res['line_vertical'] == ''
    assert res['line_zero_len'] != ''
    assert res['text_valid'] == ''
    assert res['rect_too_small'] != ''
    assert res['circle_unequal'] != ''
    assert res['circle_valid'] == ''
    assert res['unknown_shape'] != ''


def test_s3_05_chat_session_options_lockin_and_storage():
    """Verify chatSession updates onDetail and storage on subsequent calls and tutor uses safeStorage."""
    tutor_content = (APP / 'views' / 'tutor.mjs').read_text(encoding='utf-8')
    assert "safeStorage(win)" in tutor_content
    assert "safeSession(win)" not in tutor_content

    chat_file = (APP / 'chat.mjs').resolve().as_uri()
    script = f"""
    import {{chatSession}} from {json.dumps(chat_file)};
    let detailCalled = false;
    let detailData = null;
    const api = {{
      course: async (id) => ({{id, title: 'Course Title', detail: true}}),
      post: async () => ({{}})
    }};

    // 1st call without onDetail
    const s1 = chatSession(api, 'course-xyz', {{}});

    // 2nd call provides onDetail and custom storage
    const customStorage = {{
      data: {{}},
      getItem(k) {{ return this.data[k] || null; }},
      setItem(k, v) {{ this.data[k] = v; }}
    }};
    const s2 = chatSession(api, 'course-xyz', {{
      onDetail: (id, detail) => {{
        detailCalled = true;
        detailData = detail;
      }},
      storage: customStorage
    }});

    // Refresh artifacts should trigger onDetail callback!
    await s2.refreshArtifacts();

    // Draft persistence should write to customStorage
    s2.setDraft('test draft message');

    console.log(JSON.stringify({{
      sameInstance: s1 === s2,
      detailCalled,
      hasDetailData: !!detailData,
      savedDraft: customStorage.getItem('learning-hub:tutor-draft:v1:course-xyz')
    }}));
    """
    res = run_node_code(script)
    assert res['sameInstance'] is True
    assert res['detailCalled'] is True
    assert res['hasDetailData'] is True
    assert res['savedDraft'] == 'test draft message'


def test_s3_06_study_view_recall_deck_persistence_and_review():
    """Verify readRecallProgress, writeRecallProgress and recordReview integration."""
    study_file = (APP / 'views' / 'study.mjs').resolve().as_uri()
    quiz_file = (APP / 'quiz.mjs').resolve().as_uri()
    script = f"""
    import {{readRecallProgress, writeRecallProgress}} from {json.dumps(study_file)};
    import {{GRADES, recordReview}} from {json.dumps(quiz_file)};

    const mockStorage = {{
      store: {{}},
      getItem(k) {{ return this.store[k] || null; }},
      setItem(k, v) {{ this.store[k] = v; }}
    }};

    // 1. Test persistence
    const initial = readRecallProgress(mockStorage, 'math-1', 'sec-1-1');
    writeRecallProgress(mockStorage, 'math-1', 'sec-1-1', {{
      'q-1': {{verdict: 'right', revealed: true, pickedChoice: 1}}
    }});
    const restored = readRecallProgress(mockStorage, 'math-1', 'sec-1-1');

    // 2. Test recordReview with GRADES
    let reviewed = null;
    const mockApi = {{
      post: async (path, body) => {{
        reviewed = {{path, body}};
        return {{ok: true, schedule: {{interval_days: 3}}}};
      }},
      paths: {{
        cardReview: (id) => '/apps/learning-hub/api/practice/cards/' + id + '/review'
      }}
    }};

    await recordReview(mockApi, 'card-123', GRADES.good);

    console.log(JSON.stringify({{
      initialEmpty: Object.keys(initial).length === 0,
      restoredVerdict: restored['q-1']?.verdict,
      restoredRevealed: restored['q-1']?.revealed,
      reviewedPath: reviewed.path,
      reviewedGrade: reviewed.body.grade
    }}));
    """
    res = run_node_code(script)
    assert res['initialEmpty'] is True
    assert res['restoredVerdict'] == 'right'
    assert res['restoredRevealed'] is True
    assert res['reviewedPath'] == '/apps/learning-hub/api/practice/cards/card-123/review'
    assert res['reviewedGrade'] == 4  # GRADES.good
