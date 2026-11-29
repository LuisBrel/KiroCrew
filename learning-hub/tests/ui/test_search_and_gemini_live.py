"""Playwright Chromium end-to-end tests for full-text body search & personalized Gemini Live workflow.

Runs completely offline (file://) against the real ui/app/main.mjs, shell.mjs, views/study.mjs,
voice-prompt.mjs, and lh.css, backed by real backend/render_bridge.py & service.py functions via
Playwright expose_function.
"""
import pathlib
import sys

LH = pathlib.Path(__file__).resolve().parents[2]
FIX = LH / 'tests' / 'ui' / 'harness' / 'fixtures'
sys.dont_write_bytecode = True
sys.path.insert(0, str(LH / 'backend'))

import render_bridge as rb  # noqa: E402
import service as svc  # noqa: E402


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">
<title>Learning Hub Search & Gemini Live E2E</title><link rel="stylesheet" href="__CSS__"></head>
<body style="margin:0"><div id="app"></div>
<script type="module">
import * as shell from '__FIX__/shell.mjs';
import * as reader from '__FIX__/reader.mjs';
import * as practice from '__FIX__/practice.mjs';

const calls = [];
const table = [
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/outline$/,
    handle: m => window.lhOutline(decodeURIComponent(m[1])),
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/study\/([^/?]+)$/,
    handle: m => window.lhStudy(decodeURIComponent(m[1]), decodeURIComponent(m[2])),
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/search-guide(?:\?(.*))?$/,
    handle: m => {
      const p = new URLSearchParams(m[2] || '');
      return window.lhSearchGuide(decodeURIComponent(m[1]), p.get('q') || '', Number(p.get('limit') || 24));
    },
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/live-recommendations(?:\?.*)?$/,
    handle: m => window.lhLiveRecs(decodeURIComponent(m[1])),
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/voice-sessions(?:\?.*)?$/,
    handle: m => window.lhVoiceList(decodeURIComponent(m[1])),
  },
  {
    method: 'POST',
    pattern: /^\/apps\/learning-hub\/api\/courses\/([^/?]+)\/voice-sessions\/ingest$/,
    handle: (m, b) => window.lhVoiceIngest(decodeURIComponent(m[1]), b),
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses$/,
    handle: async () => {
      const base = await shell.routes.find(r => r.method === 'GET' && r.pattern.test('/apps/learning-hub/api/courses')).handle();
      const have = new Set((base.courses || []).map(c => c.id));
      const extra = [];
      if (!have.has('statistics')) extra.push({id: 'statistics', title: 'Statistics', status: 'active', active_topic_id: 's-1-1'});
      if (!have.has('computer-vision')) extra.push({id: 'computer-vision', title: 'Computer Vision', status: 'active', active_topic_id: 's-1-2'});
      return {...base, courses: [...(base.courses || []), ...extra]};
    },
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/(statistics|computer-vision)$/,
    handle: async m => {
      const base = await practice.routes.find(r => r.method === 'GET' && r.pattern.test('/apps/learning-hub/api/courses/math-analysis')).handle();
      const cid = decodeURIComponent(m[1]);
      const outline = await window.lhOutline(cid);
      const titles = {'statistics': 'Statistics', 'computer-vision': 'Computer Vision'};
      return {
        ...base,
        course: {...(base.course || {}), id: cid, title: titles[cid] || cid},
        outline,
        progress: {...(base.progress || {}), completed_sections: []},
        weak_areas: [],
      };
    },
  },
  {
    method: 'POST',
    pattern: /^\/apps\/learning-hub\/api\/courses\/(statistics|computer-vision)\/resume$/,
    handle: () => ({session_id: 'session-1', checkpoint: {}}),
  },
  {
    method: 'GET',
    pattern: /^\/apps\/learning-hub\/api\/courses\/(statistics|computer-vision)\/weak-areas$/,
    handle: () => ({weak_areas: []}),
  },
  ...practice.routes,
  ...reader.routes,
  ...shell.routes,
];

async function answer(method, path, body) {
  calls.push({method, path, body: body === undefined ? null : body});
  for (const r of table) {
    if (r.method !== method) continue;
    const m = path.match(r.pattern);
    if (m) {
      const out = await r.handle(m, body);
      return out === undefined ? null : out;
    }
  }
  const e = new Error('HTTP 404: ' + path); e.status = 404; throw e;
}

const transport = {
  get: path => answer('GET', path, undefined),
  post: (path, body) => answer('POST', path, body),
};

window.__e2eCalls = calls;
const {mountLearningHub} = await import('__MAIN__');
mountLearningHub(document.getElementById('app'), {api: transport, host: false});
window.__lhReady = true;
</script></body></html>
"""


def _setup_page(harness, tmp_path, *, color_scheme='light', hash_='#/math-analysis/u1/s-1-1/study'):
    page_file = tmp_path / 'e2e.html'
    html = (
        PAGE.replace('__CSS__', (LH / 'ui' / 'app' / 'lh.css').as_uri())
        .replace('__FIX__', FIX.as_uri())
        .replace('__MAIN__', (LH / 'ui' / 'app' / 'main.mjs').as_uri())
    )
    page_file.write_text(html, encoding='utf-8')
    h = harness(viewport=(1440, 960), color_scheme=color_scheme)
    page = h.page
    saved_sessions = []

    def _voice_ingest(course_id, body):
        sess = {
            'id': f'vs-test-{len(saved_sessions)+1}',
            'course_id': course_id,
            'timestamp': '2026-11-18T22:00:00Z',
            'source_type': 'report_paste',
            'mode': 'teach',
            'topics_practiced': ['Sequences: Convergence and Monotony'],
            'mastered': [{'topic': 'Sequences', 'subtopic': 'Limit candidate', 'evidence': 'Found L'}],
            'doubts': [{'topic': 's-1-1', 'question': 'Epsilon N threshold solving', 'resolved_in_session': False}],
            'misconceptions': [{'topic': 's-1-1', 'misconception': 'Assumed bounded implies convergent', 'correction': 'Need monotone + bounded', 'severity': 'high'}],
            'summary': 'Reviewed bounded vs convergent sequences.',
        }
        saved_sessions.insert(0, sess)
        return {
            'ok': True,
            'ingested': {
                'topics_practiced': sess['topics_practiced'],
                'mastered_count': 1,
                'unresolved_doubts_count': 1,
                'misconceptions_count': 1,
                'added_flashcards': 2,
            },
            'recent_sessions': saved_sessions,
            'unresolved_doubts': [{'topic': 's-1-1', 'question': 'Epsilon N threshold solving', 'resolved_in_session': False}],
        }

    page.expose_function('lhOutline', lambda cid: svc.course_outline(cid))
    page.expose_function('lhStudy', lambda cid, sid: rb.study_section(cid, sid))
    page.expose_function('lhSearchGuide', lambda cid, q, lim: svc.search_course_guide(cid, q, limit=lim))
    page.expose_function('lhLiveRecs', lambda cid: {
        'course_id': cid,
        'recommended': [
            {
                'topic_id': 's-1-1',
                'title': 'Sequences: Convergence and Monotony',
                'priority_score': 0.88,
                'priority_pct': 88,
                'reasons': ['Tutor diagnostic: limit vs convergence confusion', '0 recall sessions recorded'],
            },
            {
                'topic_id': 'P0.10',
                'title': 'Variables, Quantifiers & Course-Book Symbols',
                'priority_score': 0.64,
                'priority_pct': 64,
                'reasons': ['Foundation symbol bridge', 'High-frequency exam notation'],
            },
        ],
        'syllabus_units': [
            {'unit_id': 'unit-0-foundations', 'unit_title': 'Unit 0 · Math Foundations', 'sections': [{'id': 'P0.10', 'title': 'P0.10 · Variables and Algebra Notation'}]},
            {'unit_id': 'u1', 'unit_title': 'Unit 1 · Sequences and Series', 'sections': [{'id': 's-1-1', 'title': '1.1 · Sequences: Convergence and Monotony'}]},
        ],
        'weak_spot_summary': 'Focus on s-1-1 and P0.10.',
        'recent_sessions': saved_sessions,
    })
    page.expose_function('lhVoiceList', lambda cid: {'course_id': cid, 'sessions': saved_sessions})
    page.expose_function('lhVoiceIngest', _voice_ingest)

    page.goto(page_file.as_uri() + hash_, timeout=20000)
    page.wait_for_function('window.__lhReady === true', timeout=15000)
    page.wait_for_selector('.lh-reader section', timeout=15000)
    return h, page


def test_full_text_body_search_highlights_and_jumps_and_gemini_live_workflow(harness, tmp_path, shots_dir):
    h, page = _setup_page(harness, tmp_path, color_scheme='light')

    # 1. Verify section 1.1 real math + SVG + symref + how-to recipes + formula extras render cleanly
    assert page.locator('.lh-reader .symref-table').count() >= 1
    assert page.locator('.lh-reader .fcard').count() > 0
    assert page.locator('.lh-reader .fextras').count() > 0
    assert page.locator('.lh-reader .howto-card').count() > 0
    assert page.locator('.lh-reader merror').count() == 0
    assert page.locator('.lh-reader code.tex').count() == 0
    page.locator('.lh-reader .symref-table').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-math-1-1-symref.png'))
    if page.locator('.lh-reader figure.visual svg').count() > 0:
        page.locator('.lh-reader figure.visual svg').first.scroll_into_view_if_needed()
        page.screenshot(path=str(shots_dir / 'e2e-math-1-1-svg.png'))
    page.locator('.lh-reader .fcard .fextras').nth(2).scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-math-1-1-formula-extras.png'))
    page.locator('.lh-reader .howto-card').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-math-1-1-howto.png'))

    # 2. Switch to Worked examples tab -> verify BOTH Tricky (Hidden Element) cards render cleanly
    page.locator('#lh-panel-study button.lh-study-tab', has_text='Worked examples').click()
    page.wait_for_selector('#lh-panel-study .worked.is-tricky', timeout=10000)
    assert page.locator('#lh-panel-study .worked.is-tricky').count() >= 2
    page.locator('#lh-panel-study .worked.is-tricky').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-math-1-1-tricky.png'))

    # 3. Search inside body content for a Unit 0 symbol term not in Unit 1 title
    search = page.locator('input[type="search"]')
    search.fill('quantifier')
    page.wait_for_selector('.lh-search-panel:not([hidden]) .lh-search-hit-row', timeout=10000)
    page.wait_for_function("() => !document.querySelector('.lh-tree')?.closest('aside')?.querySelector('p')?.textContent?.includes('No section')", timeout=5000)
    panel_text = page.locator('.lh-search-panel').inner_text()
    assert 'P0.10' in panel_text or 'Quantifier' in panel_text or 'Symbol' in panel_text, panel_text
    page.screenshot(path=str(shots_dir / 'e2e-search-dropdown.png'))

    # Click the search hit for P0.10 -> jumps cleanly to P0.10 and highlights hit
    page.locator('.lh-search-panel .lh-search-hit-row', has_text='P0.10').first.click()
    page.wait_for_selector('.lh-reader .symref-table', timeout=10000)
    page.wait_for_selector('.lh-reader mark.lh-search-hit', timeout=10000)
    page.screenshot(path=str(shots_dir / 'e2e-search-p010-jumped.png'))

    # 4. Open Gemini Live modal -> verify deterministic weak spots + "end session" protocol + report ingest
    page.locator('button', has_text='Practise aloud in Gemini Live').first.click()
    page.wait_for_selector('dialog.lh-dialog textarea', timeout=10000)
    modal = page.locator('dialog.lh-dialog')
    modal_text = modal.inner_text()
    assert 'Sequences: Convergence and Monotony' in modal_text
    assert 'Revisit' in modal_text or 'revisit' in modal_text.lower()
    prompt_val = modal.locator('textarea').first.input_value()
    assert 'end session' in prompt_val.lower()
    assert 'LEARNING_HUB_SESSION_REPORT_START' in prompt_val
    page.screenshot(path=str(shots_dir / 'e2e-gemini-live-prompt.png'))

    # Switch to Save Report / Scan Link tab and ingest a report
    modal.locator('[role="tablist"][aria-label="Gemini Live workflow"] .lh-study-tab').nth(1).click()
    page.wait_for_selector('dialog.lh-dialog button:has-text("Scan with Ego Lite")', timeout=10000)
    sample_report = (
        'Great work today!\n'
        '<<<LEARNING_HUB_SESSION_REPORT_START>>>\n'
        '{"course_id":"math-analysis","topics_covered":["s-1-1"],"summary":"Reviewed bounded vs convergent sequences.",'
        '"unresolved_doubts":["Epsilon N threshold solving"],"misconceptions":["Assumed bounded implies convergent"]}\n'
        '<<<LEARNING_HUB_SESSION_REPORT_END>>>'
    )
    modal.locator('textarea').last.fill(sample_report)
    modal.locator('button', has_text='Save Report to Learning Hub').click()
    page.wait_for_function(
        "() => document.querySelector('dialog.lh-dialog')?.innerText.includes('Saved') || document.querySelector('dialog.lh-dialog')?.innerText.includes('Synced')",
        timeout=10000,
    )
    assert '2 follow-up' in modal.inner_text() or 'Synced' in modal.inner_text() or 'follow-up' in modal.inner_text().lower()
    page.screenshot(path=str(shots_dir / 'e2e-gemini-live-ingest.png'))

    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_gemini_live_and_reader_dark_mode(harness, tmp_path, shots_dir):
    h, page = _setup_page(harness, tmp_path, color_scheme='dark', hash_='#/math-analysis/unit-0-foundations/P0.10/study')
    page.wait_for_selector('.lh-reader details.u0-fold', timeout=10000)
    fold = page.locator('.lh-reader details.u0-fold').first
    if fold.get_attribute('open') is None:
        fold.locator('summary').click()
    page.wait_for_selector('.lh-reader .symref-table', timeout=10000)
    assert page.locator('.lh-reader merror').count() == 0
    # Scroll directly to Course-Book Symbols table to inspect Dark Night contrast
    sym_group = page.locator('.lh-reader .grp.role-symbols, .lh-reader .symref-table').first
    sym_group.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-dark-p010-symbols.png'))
    page.locator('button', has_text='Practise aloud in Gemini Live').first.click()
    page.wait_for_selector('dialog.lh-dialog textarea', timeout=10000)
    # Verify unchecking all weak spots omits them from the prompt (no fallback to top 4)
    cbs = page.locator('dialog.lh-dialog .lh-live-weak-list input[type="checkbox"]')
    for i in range(cbs.count()):
        if cbs.nth(i).is_checked():
            cbs.nth(i).uncheck()
    ta_after = page.locator('dialog.lh-dialog textarea').first.input_value()
    assert 'PRIORITY WEAK SPOTS' not in ta_after
    # Re-check first weak spot before taking Dark Night screenshot
    if cbs.count() > 0:
        cbs.first.check()
    page.screenshot(path=str(shots_dir / 'e2e-dark-gemini-live.png'))
    assert h.non_file_requests() == []
    assert h.app_errors() == []


def test_statistics_and_cv_symbols_formulas_and_tricky_render(harness, tmp_path, shots_dir):
    h, page = _setup_page(harness, tmp_path, color_scheme='light', hash_='#/statistics/u1/s-1-1/study')
    assert page.locator('.lh-reader .symref-table').count() >= 1
    assert page.locator('.lh-reader .fextras').count() > 0
    assert page.locator('.lh-reader merror').count() == 0
    assert page.locator('.lh-reader code.tex').count() == 0
    page.locator('.lh-reader .symref-table').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-stats-1-1-symref.png'))
    if page.locator('.lh-reader figure.visual svg').count() > 0:
        svg_loc = page.locator('.lh-reader figure.visual svg').first
        svg_loc.scroll_into_view_if_needed()
        svg_txt = svg_loc.text_content() or ''
        assert '∩' in svg_txt and 'Ω' in svg_txt, svg_txt
        page.screenshot(path=str(shots_dir / 'e2e-stats-1-1-svg.png'))
    page.locator('#lh-panel-study button.lh-study-tab', has_text='Worked examples').click()
    page.wait_for_selector('#lh-panel-study .worked.is-tricky', timeout=10000)
    we_text = page.locator('#lh-panel-study').inner_text().lower()
    assert 'easy' in we_text and 'medium' in we_text and 'hard' in we_text
    assert 'Hidden element' in page.locator('#lh-panel-study .worked.is-tricky .tags').first.inner_text()
    page.locator('#lh-panel-study .worked.is-tricky').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-stats-1-1-tricky.png'))

    # Also verify Computer Vision 1.2 renders Course-Book Symbols + Tricky worked example cleanly
    page.goto((tmp_path / 'e2e.html').as_uri() + '#/computer-vision/u1/s-1-2/study', timeout=20000)
    page.wait_for_selector('.lh-reader .symref-table', timeout=10000)
    assert page.locator('.lh-reader merror').count() == 0
    assert page.locator('.lh-reader code.tex').count() == 0
    page.locator('.lh-reader .symref-table').first.scroll_into_view_if_needed()
    page.screenshot(path=str(shots_dir / 'e2e-cv-1-2-symref.png'))
    assert h.non_file_requests() == []
    assert h.app_errors() == []
