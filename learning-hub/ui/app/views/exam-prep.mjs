/** Exam Prep view: Syntea-grounded unit & section importance, open-ended answer blueprints & rubrics,
 *  high-frequency MCQs (with interactive Test Run), hardest-question leaderboard, and Pop-up Card Deck.
 *  Routes: GET /courses/<id>/exam-prep/overview, /courses/<id>/exam-prep/questions,
 *          /courses/<id>/exam-prep/rubrics/<qid>. */
import {h, replace, button} from '../dom.mjs';
import {friendlyError} from '../api.mjs';
import {createCustomSelect} from '../select-menu.mjs';
import {renderBookingGate, renderExamReadinessCard} from './exam-readiness-card.mjs';
import {resolveSectionBySpec, setSynteaJump} from '../store.mjs';
import {askTutor} from '../quiz.mjs';
import {
  SYNTEA_SORT_OPTIONS,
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
      text: `python3 import_syntea_analysis.py --source "<SYNTEA_COURSES_DIR>/<Course>" --course ${courseId}`,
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
  let bookingGate = null;
  let bookingUnavailable = false;
  let state = {status: 'loading', overview: null, readiness: null, questions: [], materials: [], error: ''};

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
    bookingGate = null;
    bookingUnavailable = false;
    state = {status: 'loading', overview: null, readiness: null, questions: [], materials: [], error: ''};
    draw();
    try {
      const [ovRes, qRes, matRes, pzRes, gateRes] = await Promise.allSettled([
        api.get(api.paths.examPrepOverview(cid)),
        api.get(api.paths.examPrepQuestions(cid, {mode: 'all', limit: 300})),
        api.get(api.paths.examPrepMaterials(cid)),
        api.get(api.paths.examPrepReadiness(cid)),
        api.get(api.paths.bookingGate(cid)),
      ]);
      if (disposed || mine !== loadSeq) return;
      bookingGate = gateRes.status === 'fulfilled' ? gateRes.value : null;
      bookingUnavailable = !bookingGate?.criteria;
      if (ovRes.status === 'rejected') throw ovRes.reason;
      if (qRes.status === 'rejected') throw qRes.reason;
      state = {
        status: 'ready',
        overview: ovRes.value,
        readiness: pzRes.status === 'fulfilled' ? pzRes.value : null,
        questions: Array.isArray(qRes.value?.questions) ? qRes.value.questions : [],
        materials: matRes.status === 'fulfilled' && Array.isArray(matRes.value?.files) ? matRes.value.files : [],
        error: '',
      };
    } catch (err) {
      if (disposed || mine !== loadSeq) return;
      state = {status: 'error', overview: null, readiness: null, questions: [], materials: [], error: friendlyError(err)};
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

  function launchExamDeck({filter = 'all', sort = 'default', list = state.questions, titleLabel = 'Exam Prep Card Deck', startQuestionId = ''} = {}) {
    const cid = currentCourse();
    const runMap = courseRunMap(cid);
    openSynteaDeck(ctx, {
      title: titleLabel,
      questions: list,
      initialFilter: filter,
      initialSort: sort,
      startQuestionId,
      courseId: cid,
      runMap,
      showMathChips: /math|stat|calc|prob/i.test(String(cid || '')),
      onSaveRun: () => saveSynteaRun(storage, cid, runMap),
      onHighlightInLesson: (query, q) => jumpToStudySection(q, {highlightQuery: query}),
    });
  }

  function formatBytes(bytes) {
    const n = Math.max(0, Number(bytes) || 0);
    if (n < 1024) return `${n} B`;
    if (n < 1024 * 1024) return `${Math.round(n / 102.4) / 10} KB`;
    return `${Math.round((n / (1024 * 1024)) * 10) / 10} MB`;
  }

  function renderMaterialsSection(cid, files) {
    if (!files || !files.length) return null;
    const catMeta = [
      ['portfolio', 'Portfolio & Assessment Guidelines'],
      ['exam', 'Practice Exam, Solutions & Formulary'],
      ['course_book', 'Course Book & Empirical Analysis'],
      ['sessions', 'Live Session Slides'],
      ['datasets', 'Course Datasets'],
      ['other', 'Additional Course Files'],
    ];
    const groups = catMeta
      .map(([cat, label]) => ({cat, label, items: files.filter(f => f.category === cat)}))
      .filter(g => g.items.length > 0);

    return h('div', {class: 'lh-exam-materials', dataset: {part: 'exam-prep-materials'}},
      h('div', {class: 'lh-exam-materials-head'},
        h('h4', {style: {margin: '0'}, text: `Downloaded Course, Exam & Portfolio Files (${files.length})`}),
        h('span', {class: 'lh-small', text: 'Open official PDFs, tasks, portfolio guidelines, and datasets directly or save a copy.'})),
      h('div', {class: 'lh-stack', style: {gap: '14px'}},
        ...groups.map(g => h('div', {class: 'lh-exam-mat-group'},
          h('p', {class: 'lh-exam-mat-group-title', text: g.label}),
          h('div', {class: 'lh-exam-mat-grid'},
            ...g.items.map(f => {
              const fileUrl = api.paths.examPrepMaterialFile(cid, f.relpath);
              return h('div', {class: 'lh-exam-mat-item'},
                h('div', {class: 'lh-exam-mat-info'},
                  h('strong', {class: 'lh-exam-mat-title', text: f.title || f.filename}),
                  h('span', {class: 'lh-small lh-exam-mat-meta'},
                    h('span', {class: 'lh-badge lh-mono-num', text: `${f.ext || 'FILE'} · ${formatBytes(f.size_bytes)}`}),
                    h('span', {class: 'lh-exam-mat-fname', text: f.filename}))),
                h('div', {class: 'lh-row lh-exam-mat-actions'},
                  h('a', {
                    class: 'lh-btn lh-btn-sm primary',
                    attrs: {href: fileUrl, target: '_blank', rel: 'noopener'},
                    text: 'Open',
                  }),
                  h('a', {
                    class: 'lh-btn lh-btn-sm',
                    attrs: {href: fileUrl, download: f.filename || ''},
                    text: 'Download',
                  })));
            }))))));
  }

  function renderUnitsPanel(overview) {
    const cid = currentCourse();
    const pz = overview?.meta?.pz_rules_inferred?.summary || 'Best result per cycle counts toward exam admission (PZ).';
    const sat = overview?.meta?.saturation;
    const units = overview?.units || [];
    const sections = overview?.sections || [];
    const maxSecWeight = Math.max(1, ...sections.map(s => Number(s.exam_weight_pct || 0)));
    const maxUnitWeight = Math.max(1, ...units.map(u => Number(u.exam_weight_pct || 0)));
    const mockLabel = sat?.mock_exam_runs
      ? `Mock Exam Pool: ${overview?.counts?.mock_exam ?? sat.mock_exam_unique_questions ?? 0} (${sat.mock_exam_runs} runs)`
      : `Mock Exam Pool: ${overview?.counts?.mock_exam ?? 0}`;
    const cycleLabel = sat?.cycle_quiz_runs
      ? `Cycle Quiz Pool: ${overview?.counts?.cycle_quiz ?? sat.cycle_quiz_unique_questions ?? 0} (${sat.cycle_quiz_runs} runs)`
      : `Cycle Quiz Pool: ${overview?.counts?.cycle_quiz ?? 0}`;

    return h('div', {class: 'lh-stack'},
      renderExamReadinessCard(state.readiness),
      h('section', {class: 'lh-card'},
        h('div', {class: 'lh-row lh-between', style: {marginBottom: '10px'}},
          h('div', {class: 'lh-row', style: {gap: '8px'}},
            pill(`Total Unique Qs: ${overview?.counts?.total ?? 0}`),
            pill(mockLabel),
            pill(cycleLabel),
            pill(`MCQs: ${overview?.counts?.mcq ?? 0}`),
            pill(`Open-Ended: ${overview?.counts?.open_ended ?? 0}`),
            pill(`Hard: ${overview?.counts?.hard ?? 0}`)),
          h('div', {class: 'lh-row', style: {gap: '8px'}},
            button('Start Syntea-format mock exam', {
              icon: 'target',
              title: 'A timed paper in the Syntea mock-exam shape, drawn from these questions',
              onClick: () => {
                store.set({practiceIntent: {view: 'exam', source: 'syntea', courseId: currentCourse()}});
                navigate({view: 'practice'});
              },
            }),
            button('Launch Course Card Deck', {
              icon: 'sparkle', primary: true,
              onClick: () => launchExamDeck({titleLabel: 'Exam Prep · Full Course Deck'}),
            }))),
        h('p', {class: 'lh-small', style: {margin: '0'}, text: `Exam Admission (PZ): ${pz}`})),
      h('section', {class: 'lh-card'},
        h('h3', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0', marginBottom: '12px'}, text: 'Unit Importance & Exam Weight'}),
        units.length === 0
          ? h('p', {class: 'lh-small', text: 'No unit breakdown available.'})
          : h('div', {class: 'lh-table-wrap'},
              h('table', {class: 'lh-exam-table'},
                h('thead', null,
                  h('tr', null,
                    h('th', {text: 'Unit'}),
                    h('th', {class: 'lh-num', text: 'Unique Qs'}),
                    h('th', {class: 'lh-num', text: 'Mock Exam'}),
                    h('th', {class: 'lh-num', text: 'Cycle Quiz'}),
                    h('th', {class: 'lh-num', text: 'Weight %'}),
                    h('th', {class: 'lh-num', text: 'Avg Difficulty'}),
                    h('th', {class: 'lh-num', text: 'Open-Ended'}))),
                h('tbody', null,
                  ...units.map(u => {
                    const wt = Number(u.exam_weight_pct || 0);
                    return h('tr', null,
                      h('td', {class: 'lh-exam-cell-title', text: u.unit_id}),
                      h('td', {class: 'lh-num lh-mono-num', text: String(u.question_count)}),
                      h('td', {class: 'lh-num lh-mono-num', text: String(u.mock_exam_questions ?? '')}),
                      h('td', {class: 'lh-num lh-mono-num', text: String(u.cycle_quiz_questions ?? '')}),
                      h('td', {class: 'lh-num lh-mono-num'},
                        h('div', {class: 'lh-weight-cell'},
                          h('span', {class: 'lh-weight-bar'}, h('span', {style: {width: `${Math.min(100, Math.round((wt / maxUnitWeight) * 100))}%`}})),
                          h('span', {text: `${u.exam_weight_pct}%`}))),
                      h('td', {class: 'lh-num lh-mono-num', text: String(u.avg_difficulty)}),
                      h('td', {class: 'lh-num lh-mono-num', text: String(u.open_ended_count)}));
                  }))))),
      sections.length ? h('section', {class: 'lh-card'},
        h('div', {class: 'lh-row lh-between', style: {marginBottom: '12px', alignItems: 'baseline'}},
          h('h3', {style: {fontFamily: 'var(--lh-serif)', margin: '0'}, text: `All ${sections.length} Study Guide Sub-Sections · Weights, Coursebook & Syntea Question Map`}),
          h('span', {class: 'lh-small', text: 'Sorted by section order · click Open in Study to jump straight there'})),
        h('div', {class: 'lh-table-wrap'},
          h('table', {class: 'lh-exam-table'},
            h('thead', null,
              h('tr', null,
                h('th', {text: 'Guide Sub-Section'}),
                h('th', {text: 'Course Book Location'}),
                h('th', {class: 'lh-num', text: 'Questions'}),
                h('th', {class: 'lh-num', text: 'Weight %'}),
                h('th', {class: 'lh-num', text: 'Mock / Cycle'}),
                h('th', {class: 'lh-exam-col-act', text: 'Action'}))),
            h('tbody', null,
              ...sections.map(s => {
                const pg = (s.page_refs || []).length === 2 ? ` · pp. ${s.page_refs[0]}–${s.page_refs[1]}` : '';
                const wt = Number(s.exam_weight_pct || 0);
                return h('tr', null,
                  h('td', {class: 'lh-exam-cell-title'},
                    h('span', {class: 'lh-exam-sec-num', text: `Sec. ${s.guide_section_number}`}),
                    h('span', {text: s.guide_section_title})),
                  h('td', {class: 'lh-exam-cell-muted', text: `${formatSectionRefs(s.coursebook_section)}${pg}`}),
                  h('td', {class: 'lh-num lh-mono-num'},
                    h('div', {class: 'lh-exam-q-cell'},
                      h('strong', {text: `${s.question_count} Qs`}),
                      h('span', {class: 'lh-exam-q-sub', text: `${s.mcq_count} MCQ · ${s.open_ended_count} OE`}))),
                  h('td', {class: 'lh-num lh-mono-num'},
                    h('div', {class: 'lh-weight-cell'},
                      h('span', {class: 'lh-weight-bar'}, h('span', {style: {width: `${Math.min(100, Math.round((wt / maxSecWeight) * 100))}%`}})),
                      h('span', {text: `${s.exam_weight_pct ?? ''}%`}))),
                  h('td', {class: 'lh-num lh-mono-num'},
                    h('span', {class: 'lh-badge lh-mono-num', text: `${s.mock_exam_count} / ${s.cycle_quiz_count}`})),
                  h('td', {class: 'lh-exam-col-act'}, button('Open in Study →', {
                    cls: 'lh-btn-sm lh-exam-open-btn',
                    onClick: () => jumpToStudySection({
                      guide_section_number: s.guide_section_number,
                      guide_section_title: s.guide_section_title,
                    }),
                  })));
              }))))) : null,
      h('section', {class: 'lh-card'},
        h('h3', {style: {fontFamily: 'var(--lh-serif)', marginTop: '0', marginBottom: '12px'}, text: 'Evaluation Methods: Proctored Exam (PZ) & 3-Phase Portfolio Assessment (PebblePad / Atlas)'}),
        h('div', {class: 'lh-exam-eval-grid'},
          h('div', {class: 'lh-exam-eval-card'},
            h('strong', {text: '1. Written Exam & PZ Route'}),
            h('p', {class: 'lh-small', style: {margin: '6px 0 0 0'},
              text: 'Each unit passes once the average of its cycle quizzes’ best scores reaches 80% (unattempted cycles count as 0%). Final exam / Mock Exam = 20 questions (14 Single-Choice MCQs at 3 pts each + 6 Open-Ended questions).'})),
          h('div', {class: 'lh-exam-eval-card'},
            h('strong', {text: '2. 3-Phase Portfolio Route (PebblePad + Atlas + Affidavit)'}),
            h('p', {class: 'lh-small', style: {margin: '6px 0 8px 0'},
              text: 'Must be submitted in strict sequential order (skipping order = automatic fail; wait ~7 days for tutor feedback after Phase 1 & Phase 2; re-upload Phase 1 & 2 artifacts in Phase 3):'}),
            h('div', {class: 'lh-exam-phase-list'},
              h('div', {class: 'lh-exam-phase-item'},
                h('span', {class: 'lh-badge lh-tone-accent', text: 'Phase 1 · Conception'}),
                h('span', {class: 'lh-small', text: 'Problem definition, objective & conceptual architecture draft (≤ 1/2 to 1 DIN A4 page explanation + initial concept diagram).'})),
              h('div', {class: 'lh-exam-phase-item'},
                h('span', {class: 'lh-badge lh-tone-accent', text: 'Phase 2 · Development'}),
                h('span', {class: 'lh-small', text: 'Practical implementation (Docker/Flask/Serverless/Cloud ML/MLflow/Databricks or software artifact), risk & resource tracking + ≤ 1/2 DIN A4 page explanation + intermediate artifact.'})),
              h('div', {class: 'lh-exam-phase-item'},
                h('span', {class: 'lh-badge lh-tone-accent', text: 'Phase 3 · Finalization'}),
                h('span', {class: 'lh-small', text: 'Final product + 2-page PDF Abstract reflecting on objectives, methodology, tool stack/parameterization, results vs. goals, and lessons learned + resubmission of Phase 1 & Phase 2.'}))))),
        h('div', {class: 'lh-table-wrap', style: {marginTop: '14px'}},
          h('table', {class: 'lh-exam-table'},
            h('thead', null,
              h('tr', null,
                h('th', {text: 'Portfolio Grading Criterion'}),
                h('th', {class: 'lh-num', text: 'Weight %'}),
                h('th', {text: 'What Examiners Check'}))),
            h('tbody', null,
              ...[
                ['Problem definition / objective', '10%', 'Capturing the problem, clear objective, understandable concept'],
                ['Methodology / ideas / procedure', '20%', 'Appropriate transfer of theories/models, clear procedure'],
                ['Quality of implementation', '40%', 'Quality of practical implementation, tool parameterization & documentation'],
                ['Creativity / correctness', '20%', 'Creativity of solution approach & fulfillment of intended objective'],
                ['Formal requirements', '10%', 'Adherence to IU citation, formatting & strict 3-phase ordering guidelines'],
              ].map(([c, w, f]) => h('tr', null,
                h('td', {class: 'lh-exam-cell-title', text: c}),
                h('td', {class: 'lh-num lh-mono-num', text: w}),
                h('td', {class: 'lh-exam-cell-muted', text: f})))))),
        renderMaterialsSection(cid, state.materials)));
  }

  function renderInteractiveBankPanel(questions, mode) {
    const cid = currentCourse();
    const runMap = courseRunMap(cid);
    const isMath = /math|stat|calc|prob/i.test(String(cid || ''));
    let pageLimit = 20;
    let sortMode = mode === 'hardest' ? 'hardest' : 'default';

    const listHost = h('div', {class: 'lh-stack'});
    const moreHost = h('div', {class: 'lh-row', style: {justifyContent: 'center'}});
    const scoreBadge = pill('');
    const resetBtn = button('Reset', {
      cls: 'lh-btn-sm',
      onClick: () => {
        for (const q of getSubset()) runMap.delete(q.question_id);
        saveSynteaRun(storage, cid, runMap);
        renderList();
      },
    });
    const selfTestBtn = mode === 'rubrics'
      ? button(selfTestMode ? 'Self-Test Mode: ON' : 'Self-Test Mode: OFF', {
          cls: 'lh-btn-sm',
          onClick: () => {
            selfTestMode = !selfTestMode;
            selfTestBtn.querySelector('span').textContent = selfTestMode ? 'Self-Test Mode: ON' : 'Self-Test Mode: OFF';
            renderList();
          },
        })
      : null;

    function getSubset() {
      let list = filterSynteaQuestions(questions, {
        filterMode: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'all'),
        sortMode,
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
            filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'all'),
            sort: sortMode,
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
              filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'all'),
              sort: sortMode,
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
    const sortSelect = h('select', {
      class: 'lh-select lh-syntea-sort-select',
      attrs: {'aria-label': 'Sort questions'},
      onChange: e => {
        sortMode = e.target.value || 'default';
        pageLimit = 20;
        renderList();
      },
    }, ...SYNTEA_SORT_OPTIONS.map(([sid, slbl]) => h('option', {value: sid, text: slbl})));
    sortSelect.value = sortMode;
    const sortControl = createCustomSelect(sortSelect, {label: 'Sort questions', part: 'exam-prep-sort', compact: true});

    const units = mode === 'hardest' ? Array.from(new Set(questions.map(q => q.unit_id).filter(Boolean))) : [];
    const unitBar = units.length ? h('div', {class: 'lh-row', style: {gap: '6px', flexWrap: 'wrap', marginTop: '10px'}},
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
      h('div', {class: 'lh-row lh-between', style: {gap: '10px', flexWrap: 'wrap'}},
        h('div', {class: 'lh-row', style: {gap: '8px', flex: '1', minWidth: '220px', alignItems: 'center'}},
          searchInput,
          h('label', {class: 'lh-syntea-sort-wrap'},
            h('span', {class: 'lh-small', text: 'Sort'}),
            sortControl.el),
          selfTestBtn),
        h('div', {class: 'lh-row', style: {gap: '8px', alignItems: 'center'}},
          scoreBadge,
          resetBtn,
          button('Launch Card Deck', {
            icon: 'sparkle', primary: true,
            onClick: () => launchExamDeck({
              filter: mode === 'rubrics' ? 'open_ended' : (mode === 'mcqs' ? 'mcq' : 'all'),
              sort: sortMode,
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
      replace(el, h('div', {class: 'lh-stack'}, renderBookingGate(bookingGate, bookingUnavailable),
        h('div', {class: 'lh-banner error', text: state.error})));
      return;
    }
    if (!state.overview?.has_syntea_data) {
      replace(el, h('div', {class: 'lh-stack'}, renderBookingGate(bookingGate, bookingUnavailable),
        renderExamReadinessCard(state.readiness), emptyState(cid)));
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

    replace(el, h('div', {class: 'lh-stack'}, renderBookingGate(bookingGate, bookingUnavailable), tabBar, body));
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
