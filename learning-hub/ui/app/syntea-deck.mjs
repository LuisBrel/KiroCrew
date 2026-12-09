/** Shared Syntea question helpers, in-place zero-scroll-jump card renderer,
 *  and responsive 4-zone Interactive Card Deck <dialog> (Desktop + iPhone 17e). */
import {h, button, replace, bar, focusables} from './dom.mjs';
import {askTutor} from './quiz.mjs';

const SYNTEA_RUN_PREFIX = 'learning-hub:syntea-run:v1:';
const MATH_CHIPS = ['lim', '∞', '→', '≤', '≥', '∀', '∃', '∑', '∈', 'ℝ', '≠', '√'];
const cleanPeriods = text => String(text ?? '').replace(/\.{2,}/g, '.').trim();
const flat = v => String(v ?? '').replace(/\s+/g, ' ').trim();

export function formatSectionRefs(text, {compact = false} = {}) {
  let s = String(text ?? '');
  const word = compact ? 'Sec.' : 'Section';
  // Drop raw `§` cleanly: if `§` precedes "Unit"/"Section"/"Chapter", remove it; otherwise turn into `Section ` / `Sec. `
  s = s.replace(/§\s*(?=(?:Unit|Section|Sec\.|Chapter)\b)/gi, '');
  s = s.replace(/§\s*/g, `${word} `);
  return s.replace(/\s{2,}/g, ' ').trim();
}

const TEX_HINT_RX = /\\(?:frac|dfrac|tfrac|binom|sum|prod|lim|int|left|right|lambda|sigma|mu|rho|alpha|beta|gamma|delta|theta|phi|psi|omega|infty|cdot|cdots|ldots|dots|times|le|ge|leq|geq|ne|neq|approx|equiv|mid|quad|qquad|mathrm|text|sqrt|bar|hat|vec|mathbb|partial|forall|exists|in|notin|subset|cup|cap)\b|[_^]\{[^}]+\}/;

/** Wrap unwrapped TeX expressions / subscripts / powers in `$...$` for A4's MathML markdown engine
 *  while leaving existing `$...$`, code spans, currency amounts (`$50,000`), and snake_case untouched. */
export function prepareSynteaMath(raw) {
  let s = formatSectionRefs(raw);
  if (!s) return '';

  // Mask code blocks, inline code, existing LaTeX delimiters, and currency `$50,000`
  const saved = [];
  const stash = val => {
    const idx = saved.length;
    saved.push(val);
    return `\uE000STASH${idx}\uE001`;
  };
  s = s.replace(/```[\s\S]*?```|`[^`\n]+`/g, stash);
  s = s.replace(/\\\[[\s\S]*?\\\]|\\\([\s\S]*?\\\)|\$\$[\s\S]*?\$\$/g, stash);
  // Protect existing inline $...$ math (starts with letter/backslash/paren/minus/pipe or ends non-digit; never spans newlines or looks like currency)
  s = s.replace(/\$(?!\d[\d,]*(?:\.\d+)?(?:\s|$|[.,;:!?)]))([^$\n]{1,300}?)\$/g, stash);
  // Protect leading unicode summation/limit clusters before inline TeX normalization
  s = s.replace(/∑\s*([A-Za-z0-9\\|({][A-Za-z0-9_{}^/|+*\-\s\\()]*?(?:_[A-Za-z0-9{}]+|\^[A-Za-z0-9{}]+))/g, (_, expr) => {
    const clean = expr.replace(/\s+$/, '');
    return stash(`$\\sum ${clean}$`);
  });
  // Protect `lim |a_{n+1}/a_n| = L` as a single math formula before token-level wrapping
  s = s.replace(/(?<![A-Za-z0-9_])lim\s+\|([^|\n]{1,80})\|\s*=\s*([A-Za-z0-9]+)(?![A-Za-z0-9_])/g, (_, absInner, rhs) => {
    return stash(`$\\lim \\left|${absInner.trim()}\\right| = ${rhs}$`);
  });

  // 1) Balanced parenthesized formulas containing TeX macros or braced sub/superscripts: `(N=n^{k})`, `(\binom{n}{k} = ...)`
  let out = '';
  let i = 0;
  while (i < s.length) {
    if (s[i] === '(') {
      let depth = 1, j = i + 1;
      while (j < s.length && depth > 0) {
        if (s[j] === '(') depth += 1;
        else if (s[j] === ')') depth -= 1;
        j += 1;
      }
      if (depth === 0) {
        const inner = s.slice(i + 1, j - 1);
        if (inner.length <= 420 && TEX_HINT_RX.test(inner) && !inner.includes('\uE000')) {
          out += `(${stash(`$${inner.trim()}$`)})`;
          i = j;
          continue;
        }
      }
    }
    out += s[i];
    i += 1;
  }
  s = out;

  // 2) Bare inline TeX macros or braced sub/superscript expressions outside parens/delimiters
  s = s.replace(/(?<![A-Za-z0-9_$\\])((?:\\(?:frac|dfrac|tfrac|binom|sum|lim|sqrt)\{[^{}]*\}(?:\{[^{}]*\})?|[A-Za-z](?:_\{[^{}]+\}|\^\{[^{}]+\}|_[A-Za-z0-9](?![A-Za-z0-9_])))(?:\([^)\n]{1,40}\))?(?:\s*(?:\/|=|<|>|≤|≥)\s*(?:[A-Za-z0-9_{}^()+\-|\\]+))?)(?![A-Za-z0-9_$])/g, match => {
    if (match.includes('\uE000') || match.includes('\uE001')) return match;
    return stash(`$${match.trim()}$`);
  });

  // 3) Simple polynomial/exponential powers like `2^n`, `(x - 3)^2`, `n^2`
  s = s.replace(/(?<![A-Za-z0-9_$\\])((?:\([^)\n]{1,24}\)|[A-Za-z0-9])\^(?:\{[^{}]+\}|[A-Za-z0-9+\-]+)|(?<![A-Za-z0-9_])[A-Za-z]_[A-Za-z0-9](?![A-Za-z0-9_]))(?![A-Za-z0-9_$])/g, match => {
    if (match.includes('\uE000') || match.includes('\uE001')) return match;
    return stash(`$${match}$`);
  });

  // Unstash everything once
  return s.replace(/\uE000STASH(\d+)\uE001/g, (_, idx) => saved[Number(idx)] || '');
}

let richSeq = 0;

export function renderRichInto(ctx, el, text, {fallback = text, multiline = false} = {}) {
  const displayFallback = formatSectionRefs(cleanPeriods(fallback));
  el.textContent = displayFallback;
  const hasFnRenderer = typeof ctx?.render === 'function';
  const hasIntoRenderer = typeof ctx?.render?.into === 'function';
  if (!hasFnRenderer && !hasIntoRenderer) return;
  let md = prepareSynteaMath(formatSectionRefs(cleanPeriods(text)));
  if (!md) return;
  if (multiline) {
    // Convert single newlines in numbered blueprints into clean Markdown line breaks so steps format properly
    md = md.replace(/\r\n/g, '\n').replace(/\n+/g, '\n\n');
  }
  if (!/[`$\\*^_\n]|\*\*/.test(md)) return;
  if (hasIntoRenderer) {
    ctx.render.into(el, md).catch(() => {});
    return;
  }
  const token = String(++richSeq);
  el.dataset.richToken = token;
  Promise.resolve(ctx.render(md)).then(frag => {
    if (!frag || !el.isConnected || el.dataset.richToken !== token) return;
    el.replaceChildren(frag);
    el.dataset.render = 'engine';
  }).catch(() => {});
}
export function conceptKeyFor(q) {
  return flat(q?.guide_formula_name || q?.highlight_query || q?.guide_section_title || '').toLowerCase();
}

export function formatSynteaLocatorText(q, fallbackSectionNum = '') {
  const secNum = flat(q?.guide_section_number || fallbackSectionNum);
  const rawWhere = formatSectionRefs(flat(q?.where_to_find || ''));
  const cbSec = formatSectionRefs(flat(q?.coursebook_section || ''));
  const guideTitle = flat(q?.guide_section_title || '');
  const concept = flat(q?.guide_formula_name || '');

  let base = rawWhere;
  if (!base) {
    const pages = Array.isArray(q?.page_refs) ? q.page_refs : [];
    const pageStr = pages.length === 2 ? ` (pp. ${pages[0]}–${pages[1]})`
      : (pages.length === 1 ? ` (p. ${pages[0]})` : '');
    const parts = [];
    if (cbSec) parts.push(`Course Book ${cbSec}${pageStr}`);
    if (secNum || guideTitle) parts.push(`Study Guide ${secNum ? `Section ${secNum} ` : ''}${guideTitle}`.trim());
    base = parts.join(' · ');
  }
  // Strip trailing redundant "-> Concept" when the base already includes the exact concept
  const arrowIdx = base.lastIndexOf('→');
  if (arrowIdx > 0) {
    const before = flat(base.slice(0, arrowIdx));
    const after = flat(base.slice(arrowIdx + 1));
    if (after && before.toLowerCase().includes(after.toLowerCase())) {
      base = before;
    }
  } else if (concept && base && !base.toLowerCase().includes(concept.toLowerCase())) {
    base = `${base} · ${concept}`;
  }
  return base || `Study Guide Section ${secNum || '1'}`;
}

export function loadSynteaRun(storage, courseId) {
  const map = new Map();
  if (!storage || !courseId) return map;
  try {
    const raw = JSON.parse(storage.getItem(SYNTEA_RUN_PREFIX + courseId) || '{}');
    if (raw && typeof raw === 'object') {
      for (const [qid, st] of Object.entries(raw)) {
        if (qid && st && typeof st === 'object') {
          map.set(qid, {
            pickedOption: typeof st.pickedOption === 'string' ? st.pickedOption : null,
            scratch: typeof st.scratch === 'string' ? st.scratch : '',
            revealed: Boolean(st.revealed),
            checkedItems: Array.isArray(st.checkedItems) ? st.checkedItems.filter(x => typeof x === 'string') : [],
            selfGrade: typeof st.selfGrade === 'string' ? st.selfGrade : '',
          });
        }
      }
    }
  } catch { /* ignore corrupt localStorage */ }
  return map;
}

export function saveSynteaRun(storage, courseId, runMap) {
  if (!storage || !courseId || !runMap) return false;
  try {
    const obj = {};
    let count = 0;
    for (const [qid, st] of runMap.entries()) {
      if (!st) continue;
      if (st.pickedOption || st.revealed || (st.scratch && st.scratch.trim()) || (st.checkedItems?.length) || st.selfGrade) {
        obj[qid] = {
          pickedOption: st.pickedOption || null,
          scratch: st.scratch || '',
          revealed: Boolean(st.revealed),
          checkedItems: Array.isArray(st.checkedItems) ? st.checkedItems : [],
          selfGrade: st.selfGrade || '',
        };
        count += 1;
        if (count >= 800) break;
      }
    }
    storage.setItem(SYNTEA_RUN_PREFIX + courseId, JSON.stringify(obj));
    return true;
  } catch { return false; }
}

export function computeDeckStats(questions, runMap) {
  let answered = 0, correct = 0;
  for (const q of questions || []) {
    const st = runMap?.get(q.question_id);
    if (!st) continue;
    if (q.question_type === 'mcq') {
      if (st.pickedOption) {
        answered += 1;
        if (st.pickedOption === q.correct_answer) correct += 1;
      }
    } else if (st.selfGrade) {
      answered += 1;
      if (st.selfGrade === 'full') correct += 1;
    }
  }
  return {answered, correct, pct: answered ? Math.round((correct / answered) * 100) : 0};
}

export function questionMatchesConcept(q, conceptQuery) {
  const needle = flat(conceptQuery).toLowerCase();
  if (!needle) return true;
  const hay = [
    q?.guide_formula_name,
    q?.highlight_query,
    q?.guide_section_title,
    q?.coursebook_section,
    q?.where_to_find,
    q?.stem,
    q?.explanation,
    q?.open_ended_rubric?.desired_output_hint,
  ].map(x => flat(x).toLowerCase()).join(' | ');
  if (hay.includes(needle)) return true;
  const tokens = needle.split(/\s+/).filter(t => t.length >= 4);
  return tokens.length > 0 && tokens.every(t => hay.includes(t));
}

export const SYNTEA_SORT_OPTIONS = Object.freeze([
  ['default', 'Exam priority (default)'],
  ['most_appeared', 'Most appeared (high → low)'],
  ['least_appeared', 'Least appeared (low → high)'],
  ['hardest', 'Hardest first'],
  ['easiest', 'Easiest first'],
]);

export function filterSynteaQuestions(questions, {
  filterMode = 'all',
  sortMode = 'default',
  searchText = '',
  conceptQuery = '',
  runMap = null,
} = {}) {
  let list = Array.isArray(questions) ? [...questions] : [];
  if (conceptQuery) list = list.filter(q => questionMatchesConcept(q, conceptQuery));
  if (filterMode === 'mock') list = list.filter(q => (q.source_modes || []).includes('mock_exam'));
  else if (filterMode === 'cycle') list = list.filter(q => (q.source_modes || []).includes('cycle_quiz'));
  else if (filterMode === 'mcq') list = list.filter(q => q.question_type === 'mcq');
  else if (filterMode === 'open_ended') list = list.filter(q => q.question_type === 'open_ended');
  else if (filterMode === 'unanswered' && runMap) {
    list = list.filter(q => {
      const st = runMap.get(q.question_id);
      if (!st) return true;
      return q.question_type === 'mcq' ? !st.pickedOption : (!st.selfGrade && !(st.scratch || '').trim());
    });
  } else if (filterMode === 'missed' && runMap) {
    list = list.filter(q => {
      const st = runMap.get(q.question_id);
      if (!st) return false;
      return q.question_type === 'mcq'
        ? Boolean(st.pickedOption && st.pickedOption !== q.correct_answer)
        : (st.selfGrade === 'missed' || st.selfGrade === 'partial');
    });
  }

  const needle = flat(searchText).toLowerCase();
  if (needle) {
    list = list.filter(q =>
      (q.stem || '').toLowerCase().includes(needle)
      || (q.guide_formula_name || '').toLowerCase().includes(needle)
      || (q.where_to_find || '').toLowerCase().includes(needle)
      || (q.coursebook_section || '').toLowerCase().includes(needle));
  }

  const effectiveSort = sortMode !== 'default' ? sortMode : (filterMode === 'hardest' ? 'hardest' : 'default');
  if (effectiveSort === 'most_appeared') {
    list.sort((a, b) => (Number(b.appearance_count || 1) - Number(a.appearance_count || 1))
      || (Number(b.frequency_rate || 0) - Number(a.frequency_rate || 0))
      || (Number(b.difficulty_score || 0) - Number(a.difficulty_score || 0)));
  } else if (effectiveSort === 'least_appeared') {
    list.sort((a, b) => (Number(a.appearance_count || 1) - Number(b.appearance_count || 1))
      || (Number(a.frequency_rate || 0) - Number(b.frequency_rate || 0))
      || (Number(a.difficulty_score || 0) - Number(b.difficulty_score || 0)));
  } else if (effectiveSort === 'hardest') {
    list.sort((a, b) => (Number(b.difficulty_score || 0) - Number(a.difficulty_score || 0))
      || (Number(b.appearance_count || 1) - Number(a.appearance_count || 1)));
  } else if (effectiveSort === 'easiest') {
    list.sort((a, b) => (Number(a.difficulty_score || 0) - Number(b.difficulty_score || 0))
      || (Number(b.appearance_count || 1) - Number(a.appearance_count || 1)));
  }
  return list;
}

/** Build a single Syntea card whose interactive controls update IN PLACE (zero scroll jump). */
export function createSynteaQuestionCard(q, {
  idx = 0,
  ctx = null,
  courseId = '',
  sectionNum = '',
  runMap,
  onStateChange = null,
  onHighlightInLesson = null,
  onOpenInDeck = null,
  showMathChips = false,
  mode = 'list', // 'list' | 'deck'
} = {}) {
  const getSt = () => runMap.get(q.question_id) || {pickedOption: null, scratch: '', revealed: false, checkedItems: [], selfGrade: ''};
  const patchSt = patch => {
    const next = {...getSt(), ...patch};
    runMap.set(q.question_id, next);
    onStateChange?.(q, next);
    return next;
  };

  const isMock = (q.source_modes || []).includes('mock_exam');
  const rub = q.open_ended_rubric || {};
  const diffTone = q.difficulty_tier === 'hard' ? 'lh-tone-warning' : q.difficulty_tier === 'easy' ? 'lh-tone-success' : '';
  const highlightTarget = q.highlight_query || q.guide_formula_name || q.guide_section_title || '';
  const locatorLabel = formatSynteaLocatorText(q, sectionNum);

  const locatorActions = h('div', {class: 'lh-syntea-locator-actions'},
    onHighlightInLesson && highlightTarget
      ? button('Highlight in Lesson', {
          icon: 'search',
          cls: 'lh-btn-sm',
          attrs: {title: `Find and highlight "${highlightTarget}" in the Lesson`},
          onClick: () => onHighlightInLesson(highlightTarget, q),
        })
      : null,
    onOpenInDeck && mode !== 'deck'
      ? button('Card Deck', {
          icon: 'sparkle',
          cls: 'lh-btn-sm',
          attrs: {title: 'Open this question inside the focused Card Deck popup'},
          onClick: () => onOpenInDeck(q),
        })
      : null);

  const locatorBar = h('div', {class: 'lh-syntea-locator'},
    h('span', {class: 'lh-syntea-locator-text', text: locatorLabel}),
    locatorActions.childNodes.length ? locatorActions : null);

  const hintBodyEl = h('div', {class: 'lh-small lh-syntea-hint-body'});
  const rawHint = rub.desired_output_hint || q.hint || `Use ${q.guide_formula_name || 'the section definition'} from Study Guide Section ${q.guide_section_number || sectionNum}.`;
  renderRichInto(ctx, hintBodyEl, rawHint);
  const hintDetails = h('details', {class: 'lh-hint lh-syntea-hint'},
    h('summary', {class: 'lh-syntea-hint-summary',
      text: q.question_type === 'open_ended' ? 'Hint: Desired Output Focus & Key Formula' : 'Hint: What Formula / Rule to Use'}),
    hintBodyEl);

  let interactiveBody = null;
  let mcqOptionButtons = [];
  let triggerRevealFn = null;

  if (q.question_type === 'mcq') {
    const opts = Array.isArray(q.options) ? q.options : [];
    const feedbackEl = h('div', {class: 'lh-syntea-feedback', hidden: true, attrs: {tabindex: '-1'}});
    const feedbackHead = h('strong', {class: 'lh-syntea-feedback-head'});
    const feedbackDesc = h('div', {class: 'lh-small lh-syntea-feedback-desc'});
    feedbackEl.append(feedbackHead, feedbackDesc);

    const revealBtn = button('Reveal Correct Answer', {
      onClick: () => {
        patchSt({revealed: true});
        syncMcqDom();
        feedbackEl.focus?.({preventScroll: true});
      },
    });
    const walkBtn = ctx ? button('Ask Tutor to Walk Through', {
      icon: 'chat',
      onClick: () => askTutor(ctx, courseId,
        `Walk me through this Syntea ${isMock ? 'Mock Exam' : 'Cycle Quiz'} question from Section ${q.guide_section_number || sectionNum}:\n\n"${q.stem}"\nOptions: ${opts.join(' | ')}\n\nWait for my reasoning step before showing the final calculation.`),
    }) : null;
    const preRevealRow = h('div', {class: 'lh-row lh-syntea-actions'}, revealBtn, walkBtn);

    mcqOptionButtons = opts.map((opt, oIdx) => {
      const letter = String.fromCharCode(65 + oIdx);
      const optTextEl = h('span', {class: 'lh-syntea-opt-text'});
      renderRichInto(ctx, optTextEl, opt);
      return h('button', {
        type: 'button',
        class: 'lh-btn lh-syntea-opt',
        dataset: {optIdx: String(oIdx)},
        attrs: {'aria-pressed': 'false'},
        onClick: () => {
          patchSt({pickedOption: opt, revealed: true});
          syncMcqDom();
        },
      },
        h('span', {class: 'lh-syntea-opt-letter', text: letter}),
        optTextEl);
    });

    function syncMcqDom() {
      const st = getSt();
      const showResult = Boolean(st.pickedOption || st.revealed);
      mcqOptionButtons.forEach((btn, i) => {
        const opt = opts[i];
        const picked = st.pickedOption === opt;
        const isCorrectOpt = Boolean(q.correct_answer && opt === q.correct_answer);
        btn.setAttribute('aria-pressed', String(picked));
        btn.classList.toggle('is-picked', picked);
        btn.classList.toggle('is-correct', showResult && isCorrectOpt);
        btn.classList.toggle('is-wrong', showResult && picked && !isCorrectOpt);
      });

      if (showResult) {
        let tone = 'info';
        let heading = `Answer: ${q.correct_answer || 'See explanation'}`;
        if (st.pickedOption) {
          const isRight = st.pickedOption === q.correct_answer;
          tone = isRight ? 'success' : 'danger';
          heading = isRight
            ? `Correct (${q.correct_answer})`
            : `Not quite — Correct answer: ${q.correct_answer || 'See explanation'}`;
        }
        feedbackEl.dataset.tone = tone;
        renderRichInto(ctx, feedbackHead, heading);
        const exp = cleanPeriods(q.explanation || q.hint || '');
        renderRichInto(ctx, feedbackDesc, exp);
        feedbackDesc.hidden = !exp;
        feedbackEl.hidden = false;
        revealBtn.hidden = true;
      } else {
        feedbackEl.hidden = true;
        revealBtn.hidden = false;
      }
    }

    syncMcqDom();
    triggerRevealFn = () => {
      const next = !getSt().revealed;
      patchSt({revealed: next});
      syncMcqDom();
    };
    interactiveBody = h('div', {class: 'lh-stack lh-syntea-body'},
      h('div', {class: 'lh-stack lh-syntea-opts'}, ...mcqOptionButtons),
      preRevealRow,
      feedbackEl);
  } else {
    const initialSt = getSt();
    const ta = h('textarea', {
      class: 'lh-input lh-exam-attempt',
      rows: mode === 'deck' ? 4 : 3,
      placeholder: 'Draft your open-ended response following the 4-step blueprint (Formula → Given → Substitution → Interpretation)…',
      value: initialSt.scratch || '',
      onInput: e => {
        patchSt({scratch: e.target.value});
      },
    });

    const mathBar = showMathChips ? h('div', {class: 'lh-math-chips'},
      ...MATH_CHIPS.map(sym => h('button', {
        type: 'button',
        class: 'lh-math-chip',
        attrs: {title: `Insert ${sym}`},
        onClick: () => {
          const start = ta.selectionStart ?? ta.value.length;
          const end = ta.selectionEnd ?? ta.value.length;
          ta.value = ta.value.slice(0, start) + sym + ta.value.slice(end);
          ta.focus();
          try { ta.setSelectionRange(start + sym.length, start + sym.length); } catch { /* ignore */ }
          patchSt({scratch: ta.value});
        },
        text: sym,
      }))) : null;

    const rubricBox = h('div', {class: 'lh-syntea-rubric', hidden: !initialSt.revealed});
    const toggleBtn = button(
      initialSt.revealed ? 'Hide Answer Blueprint & Rubric' : 'Show Answer Blueprint & Rubric',
      {
        primary: !initialSt.revealed,
        attrs: {'aria-expanded': String(Boolean(initialSt.revealed))},
        onClick: () => {
          const next = !getSt().revealed;
          patchSt({revealed: next});
          syncRubricDom();
        },
      },
    );

    const includeItems = Array.isArray(rub.what_to_include) ? rub.what_to_include : [];
    const trapItems = Array.from(new Set([...(rub.what_to_avoid || []), ...(rub.common_fail_traps || [])]));
    const includeTally = h('span', {class: 'lh-badge lh-syntea-tally', text: ''});

    function syncIncludeTally() {
      const checked = new Set(getSt().checkedItems || []);
      const hitCount = includeItems.filter(it => checked.has(it)).length;
      includeTally.textContent = includeItems.length ? `${hitCount} / ${includeItems.length} included` : '';
      includeTally.hidden = includeItems.length === 0;
    }

    const gradeBtns = ['full', 'partial', 'missed'].map(tier => {
      const lbl = tier === 'full' ? 'Got it' : (tier === 'partial' ? 'Partial' : 'Missed');
      return button(lbl, {
        cls: 'lh-btn-sm',
        attrs: {'aria-pressed': 'false'},
        onClick: () => {
          const cur = getSt().selfGrade;
          patchSt({selfGrade: cur === tier ? '' : tier});
          syncGradeButtons();
        },
      });
    });

    function syncGradeButtons() {
      const g = getSt().selfGrade || '';
      ['full', 'partial', 'missed'].forEach((tier, i) => {
        const on = g === tier;
        gradeBtns[i].setAttribute('aria-pressed', String(on));
        gradeBtns[i].classList.toggle('primary', on && tier === 'full');
        gradeBtns[i].classList.toggle('is-active', on);
      });
    }

    if (rub.answer_format_blueprint) {
      const bpEl = h('div', {class: 'lh-syntea-blueprint'});
      renderRichInto(ctx, bpEl, rub.answer_format_blueprint, {multiline: true});
      rubricBox.appendChild(h('div', {class: 'lh-syntea-rubric-sec'},
        h('strong', {text: '4-Step Answer Format Blueprint:'}),
        bpEl));
    }
    if (includeItems.length) {
      const checkedSet = new Set(initialSt.checkedItems || []);
      rubricBox.appendChild(h('div', {class: 'lh-syntea-rubric-sec'},
        h('div', {class: 'lh-row lh-between'},
          h('strong', {class: 'lh-syntea-good-label', text: 'What to Include (Self-Check):'}),
          includeTally),
        h('ul', {class: 'lh-syntea-check-list'},
          ...includeItems.map(item => {
            const cb = h('input', {
              type: 'checkbox',
              attrs: checkedSet.has(item) ? {checked: 'true'} : {},
              onChange: () => {
                const nextSet = new Set(getSt().checkedItems || []);
                if (cb.checked) nextSet.add(item); else nextSet.delete(item);
                patchSt({checkedItems: Array.from(nextSet)});
                syncIncludeTally();
              },
            });
            cb.checked = checkedSet.has(item);
            const itemSpan = h('span');
            renderRichInto(ctx, itemSpan, item);
            return h('li', null, h('label', {class: 'lh-syntea-check-row'}, cb, itemSpan));
          }))));
    }
    if (trapItems.length) {
      rubricBox.appendChild(h('div', {class: 'lh-syntea-rubric-sec lh-syntea-traps'},
        h('strong', {class: 'lh-syntea-bad-label', text: 'What to Avoid & Common Fail Traps:'}),
        h('ul', {class: 'lh-syntea-list'}, ...trapItems.map(item => {
          const li = h('li');
          renderRichInto(ctx, li, item);
          return li;
        }))));
    }
    if (rub.model_answer) {
      const modelEl = h('div', {class: 'lh-syntea-model-ans'});
      renderRichInto(ctx, modelEl, rub.model_answer);
      rubricBox.appendChild(h('div', {class: 'lh-syntea-rubric-sec'},
        h('strong', {text: 'Official Model Answer:'}),
        modelEl));
    }
    const probes = Array.isArray(rub.probe_evidence) ? rub.probe_evidence : [];
    if (probes.length) {
      const tierLabel = {tier_0_fail: 'No real answer', tier_1_partial: 'Half the model answer', tier_2_full: 'Full model answer'};
      const fmt = n => (Number.isFinite(n) ? (Math.round(n * 10) / 10).toString() : '');
      rubricBox.appendChild(h('div', {class: 'lh-syntea-rubric-sec'},
        h('strong', {text: 'How Syntea Graded Sample Answers:'}),
        ...probes.map(p => {
          const pts = Number.isFinite(p.points_earned) && Number.isFinite(p.max_points)
            ? `${fmt(p.points_earned)} / ${fmt(p.max_points)} pts`
            : (Number.isFinite(p.score_pct) ? `${fmt(p.score_pct)}%` : '');
          const fb = h('div');
          if (p.syntea_feedback) renderRichInto(ctx, fb, p.syntea_feedback);
          else fb.appendChild(h('p', {class: 'lh-small', text: 'Full marks; Syntea gave no further feedback.'}));
          return h('div', {class: 'lh-syntea-model-ans'},
            h('div', {class: 'lh-row lh-between'},
              h('span', {class: 'lh-small', text: tierLabel[p.tier] || p.tier || ''}),
              pts ? h('span', {class: 'lh-badge', text: pts}) : null),
            fb);
        })));
    }
    rubricBox.appendChild(h('div', {class: 'lh-row lh-syntea-selfgrade'},
      h('span', {class: 'lh-small', text: 'Self-grade for Deck stats:'}),
      ...gradeBtns));

    function syncRubricDom() {
      const revealed = Boolean(getSt().revealed);
      rubricBox.hidden = !revealed;
      toggleBtn.setAttribute('aria-expanded', String(revealed));
      toggleBtn.classList.toggle('primary', !revealed);
      const span = toggleBtn.querySelector('span');
      if (span) span.textContent = revealed ? 'Hide Answer Blueprint & Rubric' : 'Show Answer Blueprint & Rubric';
    }

    syncIncludeTally();
    syncGradeButtons();
    syncRubricDom();
    triggerRevealFn = () => {
      patchSt({revealed: !getSt().revealed});
      syncRubricDom();
    };

    const tutorBtn = ctx ? button('Grade My Answer with Tutor', {
      icon: 'chat',
      primary: false,
      onClick: () => {
        const attempt = (ta.value || '').trim();
        const msg = attempt
          ? `Please grade my written response to this Syntea open-ended question (${q.max_points || 6} points, Section ${q.guide_section_number || sectionNum}):\n\nQuestion: "${q.stem}"\n\nMy Answer:\n${attempt}\n\nCheck every required rubric item (${includeItems.join('; ')}) and flag any fail traps.`
          : `Help me structure a full-credit answer for this Syntea open-ended question (${q.max_points || 6} points, Section ${q.guide_section_number || sectionNum}):\n\n"${q.stem}"\n\nGuide me through Step 1 of the blueprint first.`;
        askTutor(ctx, courseId, msg);
      },
    }) : null;

    interactiveBody = h('div', {class: 'lh-stack lh-syntea-body'},
      mathBar,
      ta,
      h('div', {class: 'lh-row lh-syntea-actions'}, toggleBtn, tutorBtn),
      rubricBox);
  }

  const stemEl = h('div', {class: 'lh-syntea-stem'});
  renderRichInto(ctx, stemEl, q.stem);

  const appCount = Number(q.appearance_count || 1);
  const cardEl = h('article', {
    class: `lh-card lh-syntea-card${mode === 'deck' ? ' is-deck-card' : ''}`,
    dataset: {qid: q.question_id || ''},
  },
    h('div', {class: 'lh-row lh-syntea-badges'},
      h('span', {class: 'lh-badge lh-tone-accent', text: `#${idx + 1} · ${isMock ? 'Mock Exam' : 'Cycle Quiz'}`}),
      h('span', {class: `lh-badge lh-mono-num${appCount >= 5 ? ' lh-tone-accent' : ''}`,
        text: `Appeared ${appCount}× (${Math.round((q.frequency_rate || 0) * 100)}%)`}),
      h('span', {class: `lh-badge lh-mono-num ${diffTone}`.trim(),
        text: `${String(q.difficulty_tier || 'medium').toUpperCase()} · ${q.max_points || (q.question_type === 'open_ended' ? 6 : 3)} pts`}),
      h('span', {class: 'lh-badge', text: q.question_type === 'open_ended' ? 'Open-Ended' : 'Multiple Choice'})),
    locatorBar,
    stemEl,
    hintDetails,
    interactiveBody);

  cardEl._synteaPickMcq = index => {
    const btn = mcqOptionButtons[index];
    if (btn) btn.click();
  };
  cardEl._synteaToggleReveal = () => triggerRevealFn?.();
  cardEl._synteaToggleHint = () => { hintDetails.open = !hintDetails.open; };
  return cardEl;
}

/** Open a responsive 4-zone <dialog> Interactive Card Deck inside .lh-app (Desktop + iPhone 17e). */
export function openSynteaDeck(ctx, {
  title = 'Syntea Interactive Card Deck',
  questions = [],
  scopePools = null, // optional {concept?, section?, unit?, course?}
  initialScope = 'section',
  initialFilter = 'all',
  initialSort = 'default',
  conceptQuery = '',
  startQuestionId = '',
  startIndex = null,
  courseId = '',
  sectionNum = '',
  runMap = null,
  showMathChips = false,
  onSaveRun = null,
  onHighlightInLesson = null,
  onClose = null,
} = {}) {
  const doc = ctx?.store ? document : document;
  const hostRoot = doc.querySelector('.lh-app') || doc.body;
  const existing = hostRoot.querySelector('dialog.lh-deck-dialog');
  if (existing) existing.remove();

  const opener = doc.activeElement;
  const activeRunMap = runMap || loadSynteaRun(window.localStorage, courseId);
  let activeScope = initialScope;
  let activeFilter = initialFilter || 'all';
  let activeSort = initialSort || 'default';
  let activeConcept = flat(conceptQuery);
  let shuffledOrder = null;
  let currentIdx = 0;

  function resolvePool() {
    if (scopePools && scopePools[activeScope]) return scopePools[activeScope];
    return Array.isArray(questions) ? questions : [];
  }

  function filteredList() {
    let base = filterSynteaQuestions(resolvePool(), {
      filterMode: activeFilter,
      sortMode: activeSort,
      conceptQuery: activeConcept,
      runMap: activeRunMap,
    });
    if (shuffledOrder && shuffledOrder.length) {
      const rank = new Map(shuffledOrder.map((id, i) => [id, i]));
      base = [...base].sort((a, b) => (rank.get(a.question_id) ?? 999999) - (rank.get(b.question_id) ?? 999999));
    }
    return base;
  }

  const initialList = filteredList();
  if (typeof startIndex === 'number' && startIndex >= 0 && startIndex < initialList.length) {
    currentIdx = startIndex;
  } else if (startQuestionId) {
    const pos = initialList.findIndex(x => x.question_id === startQuestionId);
    if (pos >= 0) currentIdx = pos;
  }

  const titleEl = h('h2', {
    class: 'lh-deck-title',
    dataset: {part: 'deck-heading'},
    attrs: {tabindex: '-1'},
    text: title,
  });
  const countPill = h('span', {class: 'lh-badge lh-mono-num', dataset: {part: 'deck-pos'}, text: ''});
  const scorePill = h('span', {class: 'lh-badge lh-tone-accent lh-mono-num', dataset: {part: 'deck-score'}, text: ''});
  const closeBtn = h('button', {
    type: 'button',
    class: 'lh-icon-btn',
    attrs: {'aria-label': 'Close Card Deck', title: 'Close (Esc)'},
    onClick: () => closeDeck(),
    text: '×',
  });
  const progressHost = h('div', {class: 'lh-deck-progress'});
  const headerZone = h('header', {class: 'lh-deck-header'},
    h('div', {class: 'lh-deck-header-row'},
      titleEl,
      h('div', {class: 'lh-row lh-deck-header-meta'}, countPill, scorePill, closeBtn)),
    progressHost);

  const filterZone = h('div', {class: 'lh-deck-filters', attrs: {role: 'toolbar', 'aria-label': 'Filter deck questions'}});
  const stageZone = h('div', {class: 'lh-deck-stage', dataset: {part: 'deck-stage'}});

  const prevBtn = button('Prev', {
    icon: 'chevron',
    cls: 'lh-deck-nav-btn',
    onClick: () => goTo(currentIdx - 1),
  });
  const jumpSelect = h('select', {
    class: 'lh-select lh-deck-jump',
    attrs: {'aria-label': 'Jump to card number'},
    onChange: e => goTo(Number(e.target.value) || 0),
  });
  const shuffleBtn = button('Shuffle', {
    cls: 'lh-btn-sm lh-deck-shuffle',
    attrs: {'aria-pressed': 'false', title: 'Shuffle card order'},
    onClick: () => {
      if (shuffledOrder) {
        shuffledOrder = null;
        shuffleBtn.setAttribute('aria-pressed', 'false');
      } else {
        const list = filteredList();
        const ids = list.map(q => q.question_id);
        for (let i = ids.length - 1; i > 0; i -= 1) {
          const j = Math.floor(Math.random() * (i + 1));
          [ids[i], ids[j]] = [ids[j], ids[i]];
        }
        shuffledOrder = ids;
        shuffleBtn.setAttribute('aria-pressed', 'true');
      }
      currentIdx = 0;
      renderDeckBody();
    },
  });
  const nextBtn = button('Next', {
    icon: 'arrow',
    primary: true,
    cls: 'lh-deck-nav-btn',
    onClick: () => goTo(currentIdx + 1),
  });
  const footerZone = h('footer', {class: 'lh-deck-footer'},
    prevBtn,
    h('div', {class: 'lh-deck-footer-mid'}, jumpSelect, shuffleBtn),
    nextBtn);

  const dialog = h('dialog', {
    class: 'lh-dialog lh-deck-dialog',
    attrs: {'aria-labelledby': 'lh-deck-dlg-title', 'aria-modal': 'true'},
  }, headerZone, filterZone, stageZone, footerZone);
  titleEl.id = 'lh-deck-dlg-title';

  let activeCard = null;

  function syncStatsOnly() {
    const list = filteredList();
    const total = list.length;
    const stats = computeDeckStats(list, activeRunMap);
    countPill.textContent = total ? `${Math.min(currentIdx + 1, total)} / ${total}` : '0 / 0';
    scorePill.textContent = `${stats.correct} / ${stats.answered} right${stats.answered ? ` (${stats.pct}%)` : ''}`;
    const pct = total ? Math.round(((Math.min(currentIdx + 1, total)) / total) * 100) : 0;
    replace(progressHost, bar(pct, {label: 'Card deck progress'}));
  }

  function renderFilterStrip() {
    const pool = resolvePool();
    const mcqs = pool.filter(q => q.question_type === 'mcq').length;
    const oes = pool.filter(q => q.question_type === 'open_ended').length;
    const mocks = pool.filter(q => (q.source_modes || []).includes('mock_exam')).length;

    const filterButtons = [
      ['all', `All (${pool.length})`],
      ['open_ended', `Open-Ended (${oes})`],
      ['mcq', `MCQ (${mcqs})`],
      ['mock', `Mock (${mocks})`],
      ['unanswered', 'Unanswered'],
      ['missed', 'Retry Missed'],
    ].map(([id, lbl]) => button(lbl, {
      primary: activeFilter === id,
      cls: 'lh-deck-filter-chip',
      attrs: {'aria-pressed': String(activeFilter === id)},
      onClick: () => {
        activeFilter = id;
        currentIdx = 0;
        renderFilterStrip();
        renderDeckBody();
      },
    }));

    const sortSelect = h('select', {
      class: 'lh-select lh-syntea-sort-select lh-deck-sort-select',
      attrs: {'aria-label': 'Sort questions'},
      onChange: e => {
        activeSort = e.target.value || 'default';
        shuffledOrder = null;
        shuffleBtn.setAttribute('aria-pressed', 'false');
        currentIdx = 0;
        renderDeckBody();
      },
    }, ...SYNTEA_SORT_OPTIONS.map(([sid, slabel]) =>
      h('option', {value: sid, text: slabel, ...(activeSort === sid ? {selected: ''} : {})})));
    sortSelect.value = activeSort;

    const scopeButtons = [];
    if (scopePools) {
      const scopes = [
        ['section', scopePools.section?.length ? `This Section (${scopePools.section.length})` : null],
        ['unit', scopePools.unit?.length ? `Unit (${scopePools.unit.length})` : null],
        ['course', scopePools.course?.length ? `Whole Course (${scopePools.course.length})` : null],
      ];
      for (const [sid, slabel] of scopes) {
        if (!slabel) continue;
        scopeButtons.push(button(slabel, {
          cls: `lh-deck-filter-chip${activeScope === sid ? ' is-scope-active' : ''}`,
          attrs: {'aria-pressed': String(activeScope === sid)},
          onClick: () => {
            activeScope = sid;
            shuffledOrder = null;
            shuffleBtn.setAttribute('aria-pressed', 'false');
            currentIdx = 0;
            renderFilterStrip();
            renderDeckBody();
          },
        }));
      }
    }

    const conceptChip = activeConcept
      ? button(`Concept: ${activeConcept} ×`, {
          cls: 'lh-deck-filter-chip is-concept-active',
          attrs: {title: 'Clear concept filter'},
          onClick: () => {
            activeConcept = '';
            currentIdx = 0;
            renderFilterStrip();
            renderDeckBody();
          },
        })
      : null;

    replace(filterZone, conceptChip, ...filterButtons, h('span', {class: 'lh-deck-filter-sep'}), sortSelect, ...(scopeButtons.length ? [h('span', {class: 'lh-deck-filter-sep'}), ...scopeButtons] : []));
  }

  function renderDeckBody() {
    const list = filteredList();
    if (currentIdx >= list.length) currentIdx = Math.max(0, list.length - 1);
    syncStatsOnly();

    jumpSelect.replaceChildren();
    list.forEach((item, i) => {
      const opt = doc.createElement('option');
      opt.value = String(i);
      const tag = item.question_type === 'open_ended' ? 'OE' : 'MCQ';
      opt.textContent = `${i + 1}/${list.length} · ${tag}${item.guide_section_number ? ` · Sec. ${item.guide_section_number}` : ''}`;
      if (i === currentIdx) opt.selected = true;
      jumpSelect.appendChild(opt);
    });
    jumpSelect.disabled = list.length <= 1;
    prevBtn.disabled = currentIdx <= 0;
    nextBtn.disabled = list.length === 0 || currentIdx >= list.length - 1;

    if (!list.length) {
      activeCard = null;
      replace(stageZone, h('div', {class: 'lh-card lh-deck-empty'},
        h('h3', {text: 'No questions match this filter'}),
        h('p', {class: 'lh-small', text: activeConcept
          ? `No cards matched both "${activeConcept}" and the "${activeFilter}" filter.`
          : 'Try switching back to All questions or widening the scope.'}),
        h('div', {class: 'lh-row'},
          activeFilter !== 'all' ? button('Show All Types', {primary: true, onClick: () => { activeFilter = 'all'; renderFilterStrip(); renderDeckBody(); }}) : null,
          activeConcept ? button('Clear Concept Filter', {onClick: () => { activeConcept = ''; renderFilterStrip(); renderDeckBody(); }}) : null)));
      return;
    }

    const q = list[currentIdx];
    activeCard = createSynteaQuestionCard(q, {
      idx: currentIdx,
      ctx,
      courseId,
      sectionNum,
      runMap: activeRunMap,
      showMathChips,
      mode: 'deck',
      onStateChange: () => {
        syncStatsOnly();
        onSaveRun?.(activeRunMap);
      },
      onHighlightInLesson: onHighlightInLesson
        ? (query, question) => {
            const resumeInfo = {
              title,
              questions,
              scopePools,
              initialScope: activeScope,
              initialFilter: activeFilter,
              initialSort: activeSort,
              conceptQuery: activeConcept,
              startQuestionId: question.question_id,
              startIndex: currentIdx,
              courseId,
              sectionNum,
            };
            closeDeck({restoreFocus: false});
            onHighlightInLesson(query, question, resumeInfo);
          }
        : null,
    });
    replace(stageZone, activeCard);
    stageZone.scrollTop = 0;
  }

  function goTo(idx) {
    const list = filteredList();
    if (!list.length) return;
    currentIdx = Math.max(0, Math.min(list.length - 1, idx));
    renderDeckBody();
  }

  // Mobile horizontal swipe on Zone 3 (strictly ignored in inputs/textareas/code/tables)
  let touchX = 0, touchY = 0;
  stageZone.addEventListener('touchstart', e => {
    if (e.touches.length !== 1 || e.target.closest('textarea, input, select, pre, table, .lh-syntea-check-list')) {
      touchX = 0;
      return;
    }
    touchX = e.touches[0].clientX;
    touchY = e.touches[0].clientY;
  }, {passive: true});
  stageZone.addEventListener('touchend', e => {
    if (!touchX || !e.changedTouches.length) return;
    const dx = e.changedTouches[0].clientX - touchX;
    const dy = e.changedTouches[0].clientY - touchY;
    touchX = 0;
    if (Math.abs(dx) > 56 && Math.abs(dx) > Math.abs(dy) * 1.5) {
      if (dx < 0) goTo(currentIdx + 1);
      else goTo(currentIdx - 1);
    }
  }, {passive: true});

  function onDialogKeydown(e) {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      closeDeck();
      return;
    }
    if (e.key === 'Tab') {
      const items = focusables(dialog);
      if (!items.length) { e.preventDefault(); return; }
      const first = items[0], last = items[items.length - 1];
      if (e.shiftKey && (doc.activeElement === first || !dialog.contains(doc.activeElement))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && doc.activeElement === last) { e.preventDefault(); first.focus(); }
      return;
    }
    const tag = doc.activeElement?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); goTo(currentIdx - 1); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); goTo(currentIdx + 1); }
    else if (e.key === 'h' || e.key === 'H') { e.preventDefault(); activeCard?._synteaToggleHint?.(); }
    else if (e.key === 'r' || e.key === 'R') { e.preventDefault(); activeCard?._synteaToggleReveal?.(); }
    else if (/^[1-4]$/.test(e.key)) { e.preventDefault(); activeCard?._synteaPickMcq?.(Number(e.key) - 1); }
    else if (/^[a-dA-D]$/.test(e.key)) { e.preventDefault(); activeCard?._synteaPickMcq?.(e.key.toLowerCase().charCodeAt(0) - 97); }
  }

  let closed = false;
  function closeDeck({restoreFocus = true} = {}) {
    if (closed) return;
    closed = true;
    dialog.removeEventListener('keydown', onDialogKeydown);
    if (dialog.open && typeof dialog.close === 'function') dialog.close();
    dialog.remove();
    if (restoreFocus && opener && opener.isConnected && typeof opener.focus === 'function') {
      opener.focus({preventScroll: true});
    }
    onClose?.();
  }

  dialog.addEventListener('cancel', e => { e.preventDefault(); closeDeck(); });
  dialog.addEventListener('mousedown', e => { if (e.target === dialog) closeDeck(); });
  dialog.addEventListener('keydown', onDialogKeydown);

  renderFilterStrip();
  renderDeckBody();
  hostRoot.appendChild(dialog);
  if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
  titleEl.focus({preventScroll: true});

  return {close: closeDeck, dialog};
}
