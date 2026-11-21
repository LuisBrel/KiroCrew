/** Exam Prep view: Syntea-grounded unit & section importance, open-ended answer blueprints & rubrics,
 *  high-frequency MCQs (with interactive Test Run), hardest-question leaderboard, and Pop-up Card Deck.
 *  Routes: GET /courses/<id>/exam-prep/overview, /courses/<id>/exam-prep/questions,
 *          /courses/<id>/exam-prep/rubrics/<qid>. */
import {h, replace, button} from '../dom.mjs';
import {friendlyError} from '../api.mjs';
import {resolveSectionBySpec, setSynteaJump} from '../store.mjs';
import {askTutor} from '../quiz.mjs';
import {
  filterSynteaQuestions,
  loadSynteaRun,
  saveSynteaRun,
  computeDeckStats,
  createSynteaQuestionCard,
  openSynteaDeck,
  formatSectionRefs,
} from '../syntea-deck.mjs';

const TABS = Object.freeze([
  {id: 'units', label: 'Unit & Section Importance'},
  {id: 'rubrics', label: 'Open-Ended Blueprints & Rubrics'},
  {id: 'mcqs', label: 'High-Frequency MCQs (Test Run)'},
  {id: 'hardest', label: 'Hardest Questions'},
]);

function pill(text) {
  return h('span', {
    class: 'lh-badge lh-mono-num',
    style: {borderRadius: '999px'},
    text,
  });
}

function emptyState(courseId) {
  return h('section', {class: 'lh-card', dataset: {state: 'empty-exam-prep'}},
    h('h2', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0'}, text: 'No Syntea Exam-Prep Data Imported Yet'}),
    h('p', {class: 'lh-small', text: 'Run the offline Syntea Courses Analysis importer to populate unit weights, high-frequency MCQs, and open-ended grading rubrics for this course:'}),
    h('pre', {
      style: {background: 'var(--lh-code-bg)', padding: '10px 12px', borderRadius: '8px', fontFamily: 'var(--lh-mono)', fontSize: '12px', overflow: 'auto'},
      text: `python3 import_syntea_analysis.py --source "~/Desktop/Research AI/Syntea-Learning-Research/Courses Analysis/<Course>" --course ${courseId}`,
    }));
}

export function mount(el, ctx) {
  const {api, store, navigate} = ctx;
  const storage = (() => { try { return window.localStorage || null; } catch { return null; } })();
  let disposed = false;
  let activeTab = 'units';
  let unitFilter = '';
  let searchQuery = '';
  let selfTestMode = false;
  let loadedCourseId = null;
  let loadSeq = 0;
  let state = {status: 'loading', overview: null, questions: [], error: ''};

  function currentCourse() {
    return store.get()?.course?.id || null;
  }

  function courseRunMap(cid = currentCourse()) {
    return loadSynteaRun(storage, cid);
  }

  async function load(cid = currentCourse()) {
    if (!cid) return;
    const mine = ++loadSeq;
    loadedCourseId = cid;
    state = {status: 'loading', overview: null, questions: [], error: ''};
    draw();
    try {
      const [overview, qResp] = await Promise.all([
        api.get(api.paths.examPrepOverview(cid)),
        api.get(api.paths.examPrepQuestions(cid, {mode: 'all', limit: 300})),
      ]);
      if (disposed || mine !== loadSeq) return;
      state = {
        status: 'ready',
        overview,
        questions: Array.isArray(qResp?.questions) ? qResp.questions : [],
        error: '',
      };
    } catch (err) {
      if (disposed || mine !== loadSeq) return;
      state = {status: 'error', overview: null, questions: [], error: friendlyError(err)};
    }
    draw();
  }

  function jumpToStudySection(q, {highlightQuery = '', openDeck = false} = {}) {
    const s = store.get();
    const outline = s?.course?.outline;
    const secNum = String(q?.guide_section_number || '').trim();
    const uNum = secNum.includes('.') ? secNum.split('.')[0] : '1';
    const match = resolveSectionBySpec(outline, {
      id: q?.guide_section_id || '',
      number: secNum,
      title: q?.guide_section_title || '',
      unitId: q?.unit_id || '',
    });
    const query = highlightQuery || q?.highlight_query || q?.guide_formula_name || q?.guide_section_title || '';
    if (query || openDeck) {
      setSynteaJump(store, {
        query,
        conceptQuery: openDeck ? query : '',
        questionId: q?.question_id || '',
        openDeck,
      });
    }
    if (match) {
      navigate({unit: match.unit.id, section: match.section.id, view: 'study'});
    } else {
      navigate({unit: `unit-${uNum}`, section: secNum ? `s-${secNum.replace(/\./g, '-')}` : null, view: 'study'});
    }
  }

  function launchExamDeck({filter = 'all', list = state.questions, titleLabel = 'Exam Prep Card Deck', startQuestionId = ''} = {}) {
    const cid = currentCourse();
    const runMap = courseRunMap(cid);
    openSynteaDeck(ctx, {
      title: titleLabel,
      questions: list,
      initialFilter: filter,
      startQuestionId,
      courseId: cid,
      runMap,
      showMathChips: /math|stat|calc|prob/i.test(String(cid || '')),
      onSaveRun: () => saveSynteaRun(storage, cid, runMap),
      onHighlightInLesson: (query, q) => jumpToStudySection(q, {highlightQuery: query}),
    });
  }

  function renderUnitsPanel(overview) {
    const pz = overview?.meta?.pz_rules_inferred?.summary || 'Best result per cycle counts toward exam admission (PZ).';
    const sat = overview?.meta?.saturation;
    const units = overview?.units || [];
    const sections = overview?.sections || [];
    const mockLabel = sat?.mock_exam_runs
      ? `Mock Exam Pool: ${overview?.counts?.mock_exam ?? sat.mock_exam_unique_questions ?? 0} (${sat.mock_exam_runs} runs)`
      : `Mock Exam Pool: ${overview?.counts?.mock_exam ?? 0}`;
    const cycleLabel = sat?.cycle_quiz_runs
      ? `Cycle Quiz Pool: ${overview?.counts?.cycle_quiz ?? sat.cycle_quiz_unique_questions ?? 0} (${sat.cycle_quiz_runs} runs)`
      : `Cycle Quiz Pool: ${overview?.counts?.cycle_quiz ?? 0}`;

    return h('div', {class: 'lh-stack'},
      h('section', {class: 'lh-card'},
        h('div', {class: 'lh-row lh-between', style: {marginBottom: '10px'}},
          h('div', {class: 'lh-row', style: {gap: '8px'}},
            pill(`Total Unique Qs: ${overview?.counts?.total ?? 0}`),
            pill(mockLabel),
            pill(cycleLabel),
            pill(`MCQs: ${overview?.counts?.mcq ?? 0}`),
            pill(`Open-Ended: ${overview?.counts?.open_ended ?? 0}`),
            pill(`Hard: ${overview?.counts?.hard ?? 0}`)),
          button('Launch Course Card Deck', {
            icon: 'sparkle', primary: true,
            onClick: () => launchExamDeck({titleLabel: 'Exam Prep · Full Course Deck'}),
          })),
        h('p', {class: 'lh-small', style: {margin: '0'}, text: `Exam Admission (PZ): ${pz}`})),
      h('section', {class: 'lh-card'},
        h('h3', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0'}, text: 'Unit Importance & Exam Weight'}),
        units.length === 0
          ? h('p', {class: 'lh-small', text: 'No unit breakdown available.'})
          : h('div', {class: 'lh-table-wrap'},
              h('table', {style: {width: '100%', borderCollapse: 'collapse', fontSize: '14px'}},
                h('thead', null,
                  h('tr', {style: {borderBottom: '1px solid var(--lh-border)', textAlign: 'left'}},
                    h('th', {text: 'Unit'}),
                    h('th', {text: 'Unique Qs'}),
                    h('th', {text: 'Mock Exam Qs'}),
                    h('th', {text: 'Cycle Quiz Qs'}),
                    h('th', {text: 'Weight %'}),
                    h('th', {text: 'Avg Difficulty'}),
                    h('th', {text: 'Open-Ended'}))),
                h('tbody', null,
                  ...units.map(u => h('tr', {style: {borderBottom: '1px solid var(--lh-border)'}},
                    h('td', {text: u.unit_id}),
                    h('td', {class: 'lh-mono-num', text: String(u.question_count)}),
                    h('td', {class: 'lh-mono-num', text: String(u.mock_exam_questions ?? '')}),
                    h('td', {class: 'lh-mono-num', text: String(u.cycle_quiz_questions ?? '')}),
                    h('td', {class: 'lh-mono-num', text: `${u.exam_weight_pct}%`}),
                    h('td', {class: 'lh-mono-num', text: String(u.avg_difficulty)}),
                    h('td', {class: 'lh-mono-num', text: String(u.open_ended_count)}))))))),
      sections.length ? h('section', {class: 'lh-card'},
        h('h3', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0'}, text: `All ${sections.length} Study Guide Sub-Sections · Weights, Coursebook & Syntea Question Map`}),
        h('div', {class: 'lh-table-wrap'},
          h('table', {style: {width: '100%', borderCollapse: 'collapse', fontSize: '13px'}},
            h('thead', null,
              h('tr', {style: {borderBottom: '1px solid var(--lh-border)', textAlign: 'left'}},
                h('th', {text: 'Guide Sub-Section'}),
                h('th', {text: 'Course Book Location'}),
                h('th', {text: 'Total Qs'}),
                h('th', {text: 'Weight %'}),
                h('th', {text: 'Mock / Cycle'}),
                h('th', {text: 'Action'}))),
            h('tbody', null,
              ...sections.map(s => {
                const pg = (s.page_refs || []).length === 2 ? ` (pp. ${s.page_refs[0]}–${s.page_refs[1]})` : '';
                return h('tr', {style: {borderBottom: '1px solid var(--lh-border)'}},
                  h('td', {text: `Section ${s.guide_section_number} ${s.guide_section_title}`}),
                  h('td', {text: `${formatSectionRefs(s.coursebook_section)}${pg}`}),
                  h('td', {class: 'lh-mono-num', text: `${s.question_count} (${s.mcq_count} MCQ · ${s.open_ended_count} OE)`}),
                  h('td', {class: 'lh-mono-num', text: `${s.exam_weight_pct ?? ''}%`}),
                  h('td', {class: 'lh-mono-num', text: `${s.mock_exam_count} / ${s.cycle_quiz_count}`}),
                  h('td', null, button('Open in Study →', {
                    cls: 'lh-btn-sm',
                    onClick: () => jumpToStudySection({
                      guide_section_number: s.guide_section_number,
                      guide_section_title: s.guide_section_title,
                    }),
                  })));
              }))))) : null,
      h('section', {class: 'lh-card'},
        h('h3', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0'}, text: 'Evaluation Methods: Proctored Exam (PZ) & 3-Phase Portfolio Assessment (PebblePad / Atlas)'}),
        h('p', {class: 'lh-small', style: {margin: '0 0 8px 0'},
          text: '1. Written Exam & PZ Route: Each unit passes once the average of its cycle quizzes’ best scores reaches 80% (unattempted cycles count as 0%). Final exam / Mock Exam = 20 questions (14 Single-Choice MCQs at 3 pts each + 6 Open-Ended questions).'}),
        h('p', {class: 'lh-small', style: {margin: '0 0 8px 0'},
          text: '2. 3-Phase Portfolio Route (PebblePad + Atlas + myCampus Affidavit): Must be submitted in strict sequential order (skipping order = automatic fail; wait ~7 days for tutor feedback after Phase 1 and Phase 2; re-upload Phase 1 & 2 artifacts in Phase 3):'}),
        h('ul', {class: 'lh-small', style: {margin: '0 0 10px 18px'}},
          h('li', {text: 'Phase 1 — Conception Phase: Problem definition, objective & conceptual architecture draft (≤ 1/2 to 1 DIN A4 page explanation + initial concept diagram).'}),
          h('li', {text: 'Phase 2 — Development / Reflection Phase: Practical implementation (Docker/Flask/Serverless/Cloud ML/MLflow/Databricks or software artifact), risk & resource tracking + ≤ 1/2 DIN A4 page explanation + intermediate artifact.'}),
          h('li', {text: 'Phase 3 — Finalization Phase: Final product + 2-page PDF Abstract reflecting on objectives, methodology, tool stack/parameterization, results vs. goals, and lessons learned + resubmission of Phase 1 & Phase 2.'})),
        h('div', {class: 'lh-table-wrap'},
          h('table', {style: {width: '100%', borderCollapse: 'collapse', fontSize: '13px'}},
            h('thead', null,
              h('tr', {style: {borderBottom: '1px solid var(--lh-border)', textAlign: 'left'}},
                h('th', {text: 'Portfolio Grading Criterion'}),
                h('th', {text: 'Weight %'}),
                h('th', {text: 'What Examiners Check'}))),
            h('tbody', null,
              ...[
                ['Problem definition / objective', '10%', 'Capturing the problem, clear objective, understandable concept'],
                ['Methodology / ideas / procedure', '20%', 'Appropriate transfer of theories/models, clear procedure'],
                ['Quality of implementation', '40%', 'Quality of practical implementation, tool parameterization & documentation'],
                ['Creativity / correctness', '20%', 'Creativity of solution approach & fulfillment of intended objective'],
                ['Formal requirements', '10%', 'Adherence to IU citation, formatting & strict 3-phase ordering guidelines'],
              ].map(([c, w, f]) => h('tr', {style: {borderBottom: '1px solid var(--lh-border)'}},
                h('td', {text: c}),
                h('td', {class: 'lh-mono-num', text: w}),
                h('td', {text: f}))))))));
  }

  function renderInteractiveBankPanel(questions, mode) {
    const cid = currentCourse();
    const runMap = courseRunMap(cid);
    const isMath = /math|stat|calc|prob/i.test(String(cid || ''));
    let pageLimit = 20;

    const listHost = h('div', {class: 'lh-stack'});
    const moreHost = h('div', {class: 'lh-row', style: {justifyContent: 'center'}});
    const scoreBadge = pill('');
    const resetBtn = button('Reset', {
      onClick: () => {
        for (const q of getSubset()) runMap.delete(q.question_id);
        saveSynteaRun(storage, cid, runMap);
        renderList();
      },
    });
    const selfTestBtn = mode === 'rubrics'
      ? button(selfTestMode ? 'Self-Test Mode: ON' : 'Self-Test Mode: OFF', {
          onClick: () => {
            selfTestMode = !selfTestMode;
            selfTestBtn.querySelector('span').textContent = selfTestMode ? 'Self-Test Mode: ON' : 'Self-Test Mode: OFF';
            renderList();
          },
        })
      : null;

    function getSubset() {
      let list = filterSynteaQuestions(questions, {
        filterMode: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'hardest'),
        searchText: searchQuery,
        runMap,
      });
      if (mode === 'hardest' && unitFilter) {
        list = list.filter(q => q.unit_id === unitFilter);
      }
      return list;
    }

    function syncStats() {
      const subset = getSubset();
      const stats = computeDeckStats(subset, runMap);
      scoreBadge.textContent = mode === 'mcqs'
        ? `Test Run: ${stats.correct} / ${stats.answered} right`
        : `${subset.length} questions`;
      resetBtn.hidden = mode !== 'mcqs' || stats.answered === 0;
    }

    function renderList() {
      const subset = getSubset();
      const visible = subset.slice(0, pageLimit);
      const cards = visible.map((q, idx) => {
        if (mode === 'rubrics' && !selfTestMode && !runMap.has(q.question_id)) {
          runMap.set(q.question_id, {pickedOption: null, scratch: '', revealed: true, checkedItems: [], selfGrade: ''});
        }
        return createSynteaQuestionCard(q, {
          idx,
          ctx,
          courseId: cid,
          runMap,
          showMathChips: isMath,
          mode: 'list',
          onStateChange: () => {
            saveSynteaRun(storage, cid, runMap);
            syncStats();
          },
          onHighlightInLesson: (query, item) => jumpToStudySection(item, {highlightQuery: query}),
          onOpenInDeck: item => launchExamDeck({
            filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'hardest'),
            list: subset,
            titleLabel: mode === 'rubrics' ? 'Open-Ended Blueprints Deck' : (mode === 'mcqs' ? 'High-Frequency MCQs Deck' : 'Hardest Questions Deck'),
            startQuestionId: item.question_id,
          }),
        });
      });
      replace(listHost, ...(cards.length ? cards : [h('p', {class: 'lh-small', text: 'No matching questions found.'})]));
      const rem = subset.length - visible.length;
      if (rem > 0) {
        replace(moreHost,
          button(`Show ${Math.min(20, rem)} more (${rem} remaining)`, {
            onClick: () => { pageLimit += 20; renderList(); },
          }),
          button(`Open All ${subset.length} in Card Deck`, {
            icon: 'sparkle', primary: true,
            onClick: () => launchExamDeck({
              filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'hardest'),
              list: subset,
              titleLabel: 'Syntea Card Deck',
            }),
          }));
      } else {
        moreHost.replaceChildren();
      }
      syncStats();
    }

    const searchInput = h('input', {
      type: 'search',
      class: 'lh-syntea-search',
      placeholder: 'Filter questions, formulas, or Course Book sections…',
      value: searchQuery,
      onInput: e => {
        searchQuery = e.target.value;
        pageLimit = 20;
        renderList();
      },
    });

    const units = mode === 'hardest' ? Array.from(new Set(questions.map(q => q.unit_id).filter(Boolean))) : [];
    const unitBar = units.length ? h('div', {class: 'lh-row', style: {gap: '6px', flexWrap: 'wrap'}},
      ...['', ...units].map(uid => button(uid || 'All Units', {
        cls: `lh-syntea-filter-pill${unitFilter === uid ? ' lh-syntea-pill-on' : ''}`,
        onClick: e => {
          unitFilter = uid;
          pageLimit = 20;
          for (const btn of unitBar.querySelectorAll('button')) btn.classList.remove('lh-syntea-pill-on');
          e.currentTarget.classList.add('lh-syntea-pill-on');
          renderList();
        },
      }))) : null;

    const controlsCard = h('section', {class: 'lh-card'},
      h('div', {class: 'lh-row lh-between', style: {gap: '8px', flexWrap: 'wrap'}},
        h('div', {class: 'lh-row', style: {gap: '8px', flex: '1', minWidth: '220px'}},
          searchInput,
          selfTestBtn),
        h('div', {class: 'lh-row', style: {gap: '8px'}},
          scoreBadge,
          resetBtn,
          button('Launch Card Deck', {
            icon: 'sparkle', primary: true,
            onClick: () => launchExamDeck({
              filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'hardest'),
              list: getSubset(),
              titleLabel: mode === 'rubrics' ? 'Open-Ended Blueprints Deck' : (mode === 'mcqs' ? 'High-Frequency MCQs Deck' : 'Hardest Questions Deck'),
            }),
          }))),
      unitBar);

    renderList();
    return h('div', {class: 'lh-stack'}, controlsCard, listHost, moreHost);
  }

  function draw() {
    if (disposed) return;
    const cid = currentCourse();
    if (!cid) {
      replace(el, h('p', {class: 'lh-small', text: 'Select a course to view Exam Prep.'}));
      return;
    }
    if (state.status === 'loading') {
      replace(el, h('p', {class: 'lh-small', text: 'Loading Syntea exam-prep data...'}));
      return;
    }
    if (state.status === 'error') {
      replace(el, h('div', {class: 'lh-banner error', text: state.error}));
      return;
    }
    if (!state.overview?.has_syntea_data) {
      replace(el, emptyState(cid));
      return;
    }
    const tabBar = h('div', {class: 'lh-row', style: {gap: '8px', marginBottom: '14px'}},
      ...TABS.map(t => button(t.label, {
        primary: activeTab === t.id,
        style: {borderRadius: '999px'},
        onClick: () => { activeTab = t.id; draw(); },
      })));
    let body = null;
    if (activeTab === 'units') body = renderUnitsPanel(state.overview);
    else if (activeTab === 'rubrics') body = renderInteractiveBankPanel(state.questions, 'rubrics');
    else if (activeTab === 'mcqs') body = renderInteractiveBankPanel(state.questions, 'mcqs');
    else body = renderInteractiveBankPanel(state.questions, 'hardest');

    replace(el, h('div', {class: 'lh-stack'}, tabBar, body));
  }

  function maybeLoad(s = store.get()) {
    const cid = s?.course?.id || null;
    if (!cid || s?.route?.view !== 'exam-prep') return;
    if (cid === loadedCourseId && (state.status === 'ready' || state.status === 'loading')) return;
    load(cid);
  }

  if (currentCourse()) load(currentCourse());
  const unsub = store.subscribe ? store.subscribe((s, prev) => {
    const cid = s?.course?.id || null;
    if (s?.route?.view === 'exam-prep' && (cid !== loadedCourseId || prev?.route?.view !== 'exam-prep')) {
      maybeLoad(s);
    }
  }) : () => {};
  return () => { disposed = true; unsub(); };
}
