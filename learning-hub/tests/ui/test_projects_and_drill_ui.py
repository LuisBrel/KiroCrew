"""Chromium E2E smoke tests for the top-level Projects tab, Tutor skeleton cards, wrong-MCQ drill handoff, and mock-exam focus."""
from __future__ import annotations

import pathlib

LH = pathlib.Path(__file__).resolve().parents[2]


def test_projects_tab_stage_draft_delete_and_review_smoke(harness):
    h = harness()
    page = h.open({})
    res = page.evaluate("""async ([projectUrl, apiUrl, domUrl]) => {
      const {createProjectStudioPane} = await import(projectUrl);
      const {paths} = await import(apiUrl);
      const {createDialogs} = await import(domUrl);
      const files = [
        {path: 'spec.md', content: '# Spec\\n\\n## 1. Objective\\nNormalize batch metrics cleanly.', is_stub: true, locked: false, version: 1},
        {path: 'src/pipeline.py', content: 'def score_batch(rows):\\n    raise NotImplementedError()\\n', is_stub: true, locked: false, version: 1},
      ];
      let project = {project_id: 'py-eval-pipeline', title: 'CLI Text Scorer', runner: 'python-tests', stage: 'align', attempt_num: 0, files};
      let reviewedPrompt = '';
      let probedPrompt = '';
      let nativeDialogs = 0;
      window.prompt = () => { nativeDialogs += 1; return 'BAD'; };
      window.confirm = () => { nativeDialogs += 1; return false; };
      const actionsSeen = [];
      const api = {
        paths,
        async get() { return {course_id: 'python', project, projects: [project], templates: [{id: 'py-numpy-nn', title: 'NumPy Perceptron'}]}; },
        async post(_url, body) {
          actionsSeen.push(body.action);
          if (body.action === 'save-file') {
            const hit = files.find(f => f.path === body.path);
            if (hit) { hit.content = body.content; hit.is_stub = false; hit.version += 1; }
            else files.push({path: body.path, content: body.content, is_stub: false, locked: false, version: 1});
            if (body.path !== 'spec.md') project.stage = 'implement';
          } else if (body.action === 'delete-file') {
            const idx = files.findIndex(f => f.path === body.path);
            if (idx >= 0) files.splice(idx, 1);
          } else if (body.action === 'select' && !body.project_id) {
            const p2 = {project_id: 'budget-cli', title: body.title, runner: 'python-tests', stage: 'align', attempt_num: 0, files: [{path: 'spec.md', content: '# New Spec', is_stub: true, locked: false, version: 1}]};
            project = p2;
            return {course_id: 'python', project: p2, projects: [project, p2], templates: []};
          } else if (body.action === 'stage') {
            project.stage = body.stage;
          } else if (body.action === 'prepare-review') {
            project.stage = 'review';
            project.attempt_num += 1;
            return {course_id: 'python', project, projects: [project], templates: [], tutor_prompt: '[Project Studio Review — Attempt #1] Check edge cases'};
          }
          return {course_id: 'python', project, projects: [project], templates: [{id: 'py-numpy-nn', title: 'NumPy Perceptron'}]};
        },
      };
      const host = document.createElement('div');
      document.body.appendChild(host);
      const dialog = createDialogs(host);
      const studio = createProjectStudioPane({
        win: window,
        api,
        dialog,
        render: async text => {
          const d = document.createElement('div');
          const h1 = document.createElement('h1');
          h1.textContent = String(text).split('\\n')[0].replace(/^#\\s*/, '');
          d.appendChild(h1);
          return d;
        },
        root: host,
        getCourseId: () => 'python',
        onReturnToTutor: () => {},
        onProbeInTutor: p => { probedPrompt = p; },
        onReviewInTutor: p => { reviewedPrompt = p; },
      });
      host.appendChild(studio.el);
      await studio.load();

      const customTrigger = host.querySelector('[data-part="project-switcher"]');
      customTrigger.click();
      const customGroups = Array.from(host.querySelectorAll('.lh-select-group-title')).map(g => g.textContent);
      customTrigger.click(); // close

      const coachVisible = !host.querySelector('[data-part="spec-coach"]')?.hidden;
      const teachBtn = Array.from(host.querySelectorAll('[data-part="spec-coach"] button')).find(b => b.textContent.includes('Teach me specs'));
      teachBtn.click();
      await new Promise(r => setTimeout(r, 15));

      const expandBtn = host.querySelector('[data-part="project-expand"]');
      expandBtn.click();
      const expandedOn = studio.el.dataset.expanded === 'true';
      expandBtn.click();
      const expandedOff = studio.el.dataset.expanded === 'false';

      // Verify custom dialog replaces native window.prompt for + File
      const addFileBtn = Array.from(host.querySelectorAll('.lh-project-tree-head button')).find(b => b.textContent.includes('+ File'));
      addFileBtn.click();
      const customModalOpen = Boolean(host.querySelector('dialog[open] input[type="text"]'));
      host.querySelector('dialog[open] [data-close], dialog[open] button')?.click();

      const stopBtn = Array.from(host.querySelectorAll('.lh-project-actions button')).find(b => b.textContent.includes('Stop'));
      const stopHiddenWhileIdle = stopBtn.hidden && getComputedStyle(stopBtn).display === 'none';
      const runBtn = Array.from(host.querySelectorAll('.lh-project-actions button')).find(b => b.textContent.includes('Run Tests'));
      const runHasIcon = Boolean(runBtn.querySelector('svg'));

      const mdPreviewText = host.querySelector('[data-part="md-preview"]')?.textContent || '';
      const mdToggleCount = host.querySelectorAll('.lh-project-view-tabs button').length;
      const folderCount = host.querySelectorAll('.lh-project-folder').length;
      const specHasDelete = Array.from(host.querySelectorAll('.lh-project-file-bar button')).some(b => b.textContent.includes('Delete file'));
      const editor = host.querySelector('.lh-project-editor');
      editor.value = '# Updated Spec\\n\\nConcrete requirements written here.';
      editor.dispatchEvent(new Event('input', {bubbles: true}));
      const draftNote = host.querySelector('.lh-project-file-bar span[data-part="dirty-state"]')?.textContent || '';

      const pyBtn = Array.from(host.querySelectorAll('.lh-project-file-btn')).find(b => b.dataset.path === 'src/pipeline.py');
      pyBtn.click();
      const codeHasDelete = Array.from(host.querySelectorAll('.lh-project-file-bar button')).some(b => b.textContent.includes('Delete file'));
      const pyExt = pyBtn.querySelector('.lh-project-ext')?.textContent;
      const hasTokKw = host.querySelectorAll('.lh-ide-highlight .tok-kw').length > 0;
      const gutterText = host.querySelector('.lh-ide-gutter-inner')?.textContent || '';
      const statusText = host.querySelector('[data-part="ide-statusbar"]')?.textContent || '';

      editor.value = 'def score_batch(rows):\\nreturn {"count": len(rows)}\\n';
      editor.selectionStart = editor.selectionEnd = 'def score_batch(rows):\\n'.length;
      editor.dispatchEvent(new KeyboardEvent('keydown', {key: 'Tab', bubbles: true, cancelable: true}));
      const indentedLine = editor.value.split('\\n')[1] || '';

      const submitBtn = Array.from(host.querySelectorAll('.lh-project-actions button')).find(b => b.textContent.includes('Submit to Tutor for review'));
      const submitEnabled = !submitBtn.disabled;
      submitBtn.click();
      await new Promise(r => setTimeout(r, 30));

      studio.dispose();
      return {
        customGroups, coachVisible, probedPrompt, expandedOn, expandedOff, customModalOpen, nativeDialogs,
        stopHiddenWhileIdle, runHasIcon, mdPreviewText, mdToggleCount, folderCount,
        specHasDelete, draftNote, codeHasDelete, pyExt, hasTokKw, gutterText, statusText,
        indentedLine, submitEnabled, actionsSeen, reviewedPrompt,
      };
    }""", [
        (LH / 'ui' / 'app' / 'views' / 'tutor-project.mjs').as_uri(),
        (LH / 'ui' / 'app' / 'api.mjs').as_uri(),
        (LH / 'ui' / 'app' / 'dom.mjs').as_uri(),
    ])
    assert res['nativeDialogs'] == 0
    assert res['customModalOpen'] is True
    assert res['customGroups'] == ['Saved Workspaces', 'Starter Templates']
    assert res['coachVisible'] is True and 'Learn Spec Writing Step-by-Step' in res['probedPrompt']
    assert res['expandedOn'] is True and res['expandedOff'] is True
    assert res['stopHiddenWhileIdle'] is True
    assert res['runHasIcon'] is True
    assert 'Spec' in res['mdPreviewText'] and res['mdToggleCount'] == 3
    assert res['folderCount'] >= 1
    assert res['specHasDelete'] is False
    assert 'Unsaved draft' in res['draftNote']
    assert res['codeHasDelete'] is True
    assert res['pyExt'] == 'PY'
    assert res['hasTokKw'] is True
    assert '1' in res['gutterText'] and '2' in res['gutterText']
    assert 'Python' in res['statusText'] and 'Ln' in res['statusText']
    assert res['indentedLine'].startswith('    ')
    assert res['submitEnabled'] is True
    assert 'save-file' in res['actionsSeen'] and 'prepare-review' in res['actionsSeen']
    assert 'Project Studio Review' in res['reviewedPrompt']
    assert h.app_errors() == []


def test_hydrate_project_cards_supports_pre_and_div_code_fences(harness):
    h = harness()
    page = h.open({})
    res = page.evaluate("""async ([projectUrl]) => {
      const {hydrateProjectCards} = await import(projectUrl);
      const root = document.createElement('div');
      const spec = JSON.stringify({title: 'Stats Lab', runner: 'python-tests', files: [{path: 'src/stats.py', content: 'x = 1'}]});
      const pre = document.createElement('pre');
      const c1 = document.createElement('code');
      c1.className = 'language-lh-project';
      c1.textContent = spec;
      pre.appendChild(c1);
      const div = document.createElement('div');
      div.className = 'code';
      const c2 = document.createElement('code');
      c2.className = 'lang-lh-project';
      c2.textContent = spec;
      div.appendChild(c2);
      root.append(pre, div);
      document.body.appendChild(root);

      const applied = [];
      hydrateProjectCards(root, s => applied.push(s.title));
      const buttons = Array.from(root.querySelectorAll('[data-part="project-skeleton-offer"] button'));
      buttons.forEach(b => b.click());
      return {cardCount: root.querySelectorAll('[data-part="project-skeleton-offer"]').length, applied};
    }""", [(LH / 'ui' / 'app' / 'views' / 'tutor-project.mjs').as_uri()])
    assert res['cardCount'] == 2
    assert res['applied'] == ['Stats Lab', 'Stats Lab']
    assert h.app_errors() == []


def test_quiz_wrong_mcq_passes_chosen_answer_to_drill_tutor(harness):
    h = harness()
    page = h.open({})
    res = page.evaluate("""async ([quizUrl, domUrl]) => {
      const {openQuiz, normalizeItem} = await import(quizUrl);
      const {h} = await import(domUrl);
      const host = document.createElement('div');
      document.body.appendChild(host);
      let drafted = '';
      let navigated = null;
      const ctx = {
        store: {get: () => ({course: {id: 'python'}})},
        api: {paths: {}, async post() { return {ok: true}; }},
        render: () => {},
        toast: () => {},
        navigate: r => { navigated = r; },
        chatSession: () => ({setDraft: txt => { drafted = txt; }}),
        dialog({body}) {
          const el = h('div');
          host.replaceChildren(el);
          el.appendChild(body());
          return {done: new Promise(() => {}), close: () => {}};
        },
      };
      const item = normalizeItem({
        card_id: 'c-00000000000000000001',
        topic_title: 'Complexity',
        prompt: 'Average-case complexity of merge sort?',
        choices: ['O(1)', 'O(n log n)', 'O(n^2)'],
        correct: 1,
        answer: 'Merge sort divides the list in half cleanly -> O(n log n).',
      });
      openQuiz(ctx, {id: 'set-1', count: 1, items: [item]}, {items: [item]});
      // Wait for first question render
      await new Promise(r => setTimeout(r, 10));
      // Pick the wrong radio corresponding to O(1)
      const radios = Array.from(host.querySelectorAll('input[type="radio"]'));
      const optLabels = radios.map(r => r.closest('.lh-opt')?.textContent?.trim() || '');
      const wrongIdx = optLabels.findIndex(t => t.includes('O(1)'));
      radios[wrongIdx].click();
      host.querySelector('.lh-quiz-primary').click();
      await new Promise(r => setTimeout(r, 10));
      const drillBtn = host.querySelector('[data-part="quiz-drill-tutor"]');
      const hasDrill = Boolean(drillBtn);
      drillBtn?.click();
      await new Promise(r => setTimeout(r, 20));
      return {hasDrill, drafted, navigated};
    }""", [
        (LH / 'ui' / 'app' / 'quiz.mjs').as_uri(),
        (LH / 'ui' / 'app' / 'dom.mjs').as_uri(),
    ])
    assert res['hasDrill'] is True
    assert 'My chosen answer: O(1)' in res['drafted']
    assert 'Average-case complexity of merge sort?' in res['drafted']
    assert res['navigated'] == {'view': 'tutor'}
    assert h.app_errors() == []


def test_exam_card_consumes_practice_intent_and_focuses(harness):
    h = harness()
    page = h.open({})
    res = page.evaluate("""async ([examUrl]) => {
      const {mountExamCard} = await import(examUrl);
      let state = {course: {id: 'statistics'}, route: {view: 'practice'}, practiceIntent: 'exam'};
      const store = {
        get: () => state,
        set: patch => { state = {...state, ...patch}; },
        subscribe: () => () => {},
      };
      const host = document.createElement('div');
      document.body.appendChild(host);
      const mounted = mountExamCard({
        store,
        api: {paths: {}, get: async () => ({exam: null})},
        render: () => {},
        toast: () => {},
      }, {courseId: () => 'statistics', onFinished: () => {}});
      host.appendChild(mounted.el);
      await new Promise(r => setTimeout(r, 30));
      const focusedInside = mounted.el.contains(document.activeElement);
      return {intentAfter: state.practiceIntent, focusedInside};
    }""", [(LH / 'ui' / 'app' / 'exam.mjs').as_uri()])
    assert res['intentAfter'] is None
    assert res['focusedInside'] is True
    assert h.app_errors() == []
