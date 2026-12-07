/** Inline check cards (`lh-check`) and clickable quick-reply chips (`lh-options`). */
import {h, button, replace} from '../dom.mjs';
import {createRecorder} from '../artifacts/index.mjs';

// Some older model replies used an XML-like exercise instead of the supported JSON fence.
// Recover only the learner-facing instructions. Grading still requires a valid check spec.
export function legacyCheckPractice(markdown) {
  if (!markdown.includes('<lh-check')) return markdown;
  const lines = markdown.split(/\r?\n/);
  let fence = '';
  let changed = false;
  for (let i = 0; i < lines.length; i++) {
    const marker = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(lines[i]);
    if (marker) {
      if (!fence) fence = marker[1];
      else if (marker[1][0] === fence[0] && marker[1].length >= fence.length && !marker[2].trim()) fence = '';
      continue;
    }
    if (fence || (i > 0 && lines[i - 1].trim())
      || !/^ {0,3}<lh-check(?: type="(?:mcq|numeric|cloze)")?>[ \t]*$/.test(lines[i])) continue;
    let end = i + 1;
    const fields = new Map();
    for (; end < lines.length; end++) {
      const field = /^[ \t]*<(function|interval|question|submit|answer|feedback_correct|feedback_incorrect)>(.+)<\/\1>[ \t]*$/.exec(lines[end]);
      if (!field || fields.has(field[1])) break;
      fields.set(field[1], field[2]);
    }
    if (!fields.has('question') || !/^ {0,3}<\/lh-check>[ \t]*$/.test(lines[end] ?? '')
      || (lines[end + 1]?.trim())) continue;
    const question = fields.get('question').replace(/<br\s*\/?>/gi, '\n\n');
    const submit = fields.get('submit') || 'Reply in chat with your answer.';
    const compactQuestion = question.replace(/\s+/g, '');
    const setup = ['function', 'interval'].map(key => fields.get(key))
      .filter(value => value && !compactQuestion.includes(value.replace(/\s+/g, '')));
    const practice = ['**Practice in chat**', ...setup, question, submit].join('\n\n').split('\n');
    lines.splice(i, end - i + 1, ...practice);
    i += practice.length - 1;
    changed = true;
  }
  return changed ? lines.join('\n') : markdown;
}

function parseJsonSafe(raw) {
  try { return JSON.parse(raw); } catch { return null; }
}

// Some models label a practice payload `json` and put the check type inside it.
// Its question and choices are usable in chat. Its answer key is not teaching prose.
export function legacyJsonCheckPractice(markdown, streaming = false) {
  if (!markdown.includes('lh-check')) return markdown;
  const lines = markdown.split(/\r?\n/);
  let fence = '', start = -1, changed = false;
  for (let i = 0; i < lines.length; i++) {
    const marker = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(lines[i]);
    if (!marker) continue;
    if (!fence) {
      fence = marker[1];
      if (marker[2].trim().toLowerCase() === 'json' && (i === 0 || !lines[i - 1].trim())) start = i;
      continue;
    }
    if (marker[1][0] !== fence[0] || marker[1].length < fence.length || marker[2].trim()) continue;
    fence = '';
    if (start < 0) continue;
    const body = lines.slice(start + 1, i).join('\n');
    const spec = body.length <= 8000 ? parseJsonSafe(body) : null;
    if (spec?.type === 'lh-check') {
      const visible = jsonPracticeLines(spec);
      lines.splice(start, i - start + 1, ...visible);
      i = start + visible.length - 1;
      changed = true;
    }
    start = -1;
  }
  if (start >= 0) {
    const body = lines.slice(start + 1).join('\n');
    if (/(?:^\s*\{\s*|\n[ \t]*)"type"\s*:\s*"lh-check"/.test(body)) {
      const notice = streaming ? 'Preparing a practice question.' : 'This practice question could not be displayed.';
      lines.splice(start, lines.length - start, notice);
      changed = true;
    }
  }
  return changed ? lines.join('\n') : markdown;
}

function jsonPracticeLines(spec) {
  const prompt = spec.question ?? spec.prompt;
  const choices = spec.choices ?? spec.options ?? spec.mcq?.options;
  const isMcq = (spec.mode ?? spec.kind) === 'mcq' || choices !== undefined;
  const validLine = (line, max) => typeof line === 'string' && line.trim().length > 0
    && line.length <= max && !/[\r\n]/.test(line) && !/^\s*(?:```|~~~)/.test(line);
  if (!validLine(prompt, 500) || (isMcq && (!Array.isArray(choices) || choices.length < 2
      || choices.length > 8 || !choices.every(choice => validLine(choice, 500))))) {
    return ['This practice question could not be displayed.'];
  }
  const options = isMcq
    ? `\n\n${choices.map((choice, index) => `${String.fromCharCode(65 + index)}. ${choice.trim()}`).join('  \n')}` : '';
  const submit = isMcq ? 'Reply in chat with your choice.' : 'Reply in chat with your answer.';
  return `**Practice in chat**\n\n${prompt.trim()}${options}\n\n${submit}`.split('\n');
}

function normalizeAnswer(text, caseSensitive) {
  const s = String(text ?? '').trim().replace(/\s+/g, ' ');
  return caseSensitive ? s : s.toLowerCase();
}

export const GEMINI_URL_RE = /\bhttps:\/\/gemini\.google\.com\/(?:u\/\d+\/)?(?:app|share)\/[A-Za-z0-9_-]{8,128}\/?/i;

export function extractGeminiLiveUrl(text) {
  const m = GEMINI_URL_RE.exec(String(text || ''));
  return m ? m[0] : '';
}

export function hydrateChecks(root, {api, courseId, sessionId = null, topicId = null, sectionId = null, slotKey = null, messageKey = ''} = {}) {
  for (const [index, host] of Array.from(root.querySelectorAll('.lh-check-host[data-check-spec]')).entries()) {
    if (host.dataset.hydrated === 'true') continue;
    const spec = parseJsonSafe(host.dataset.checkSpec);
    if (!spec || !spec.kind) continue;

    const title = h('p', {class: 'lh-check-prompt', text: spec.prompt});
    const feedbackEl = h('p', {class: 'lh-check-feedback', hidden: true, attrs: {role: 'status'}});
    let hintUsed = false;
    let attemptsCount = 0;
    const logBtn = button('Save to practice log', {
      cls: 'lh-btn-sm',
      onClick: async () => {
        if (!api || !courseId || lastResult === null) return;
        const resolvedTopic = topicId || (!slotKey ? spec.unit_id : null);
        if (!resolvedTopic) {
          logStatus.textContent = 'Not linked to a topic.';
          return;
        }
        logBtn.disabled = true;
        const recorder = createRecorder(api, courseId, {topic_id: resolvedTopic}, {sessionId});
        const res = await recorder({
          result: lastResult ? 'pass' : 'fail',
          stage: 'recall',
          support: ['inline-check'],
          output: `${spec.id}: ${lastOutput}`.slice(0, 1000),
        });
        logStatus.textContent = res.message;
      },
    });
    logBtn.hidden = true;
    const logStatus = h('span', {class: 'lh-small lh-check-log-status'});
    const hintBtn = spec.hint ? button('Hint', {
      cls: 'lh-btn-sm',
      onClick: () => { hintEl.hidden = !hintEl.hidden; hintUsed = true; },
    }) : null;
    const hintEl = spec.hint ? h('p', {class: 'lh-small lh-check-hint', hidden: true, text: spec.hint}) : null;

    let lastResult = null;
    let lastOutput = '';
    let bodyEl;
    let checkAction;

    if (spec.kind === 'mcq' && spec.mcq) {
      let chosen = -1;
      const optionBtns = spec.mcq.options.map((opt, idx) => h('button', {
        type: 'button',
        class: 'lh-check-opt',
        attrs: {'aria-pressed': 'false'},
        text: opt,
        onClick: () => {
          chosen = idx;
          optionBtns.forEach((b, i) => b.setAttribute('aria-pressed', String(i === idx)));
          checkAction.disabled = false;
        },
      }));
      bodyEl = h('div', {class: 'lh-check-options'}, ...optionBtns);
      checkAction = button('Check answer', {
        cls: 'lh-btn-sm',
        primary: true,
        onClick: () => {
          if (chosen < 0) return;
          const ok = chosen === spec.mcq.correct_index;
          lastResult = ok;
          lastOutput = spec.mcq.options[chosen];
          optionBtns.forEach((b, i) => {
            b.dataset.state = i === spec.mcq.correct_index ? 'correct' : (i === chosen && !ok ? 'wrong' : '');
          });
          showFeedback(ok);
        },
      });
      checkAction.disabled = true;
    } else if (spec.kind === 'numeric' && spec.numeric) {
      const input = h('input', {
        type: 'text',
        class: 'lh-check-input',
        attrs: {placeholder: spec.numeric.unit ? `Value (${spec.numeric.unit})` : 'Enter number', 'aria-label': 'Numeric answer'},
      });
      checkAction = button('Check answer', {
        cls: 'lh-btn-sm',
        primary: true,
        onClick: () => {
          const val = Number(input.value.trim().replace(',', '.'));
          if (!Number.isFinite(val)) {
            feedbackEl.hidden = false;
            feedbackEl.dataset.state = 'wrong';
            feedbackEl.textContent = 'Enter a valid number.';
            return;
          }
          const ok = Math.abs(val - spec.numeric.expected) <= spec.numeric.tolerance;
          lastResult = ok;
          lastOutput = input.value.trim();
          showFeedback(ok);
        },
      });
      bodyEl = h('div', {class: 'lh-row lh-check-inline'}, input, spec.numeric.unit ? h('span', {class: 'lh-small', text: spec.numeric.unit}) : null, checkAction);
    } else if (spec.kind === 'cloze' && spec.cloze) {
      const parts = spec.cloze.template.split('{{blank}}');
      const inputs = [];
      const row = h('p', {class: 'lh-check-cloze'});
      parts.forEach((chunk, idx) => {
        if (chunk) row.append(chunk);
        if (idx < spec.cloze.blanks.length) {
          const b = spec.cloze.blanks[idx];
          const inp = h('input', {
            type: 'text',
            class: 'lh-check-blank',
            attrs: {placeholder: b.placeholder || `blank ${idx + 1}`, 'aria-label': `Blank ${idx + 1}`},
          });
          inputs.push(inp);
          row.append(inp);
        }
      });
      bodyEl = row;
      checkAction = button('Check answer', {
        cls: 'lh-btn-sm',
        primary: true,
        onClick: () => {
          const cs = !!spec.cloze.case_sensitive;
          const ok = inputs.every((inp, idx) => {
            const got = normalizeAnswer(inp.value, cs);
            const match = spec.cloze.blanks[idx].accepted.some(acc => normalizeAnswer(acc, cs) === got);
            inp.dataset.state = match ? 'correct' : 'wrong';
            return match;
          });
          lastResult = ok;
          lastOutput = inputs.map(i => i.value.trim()).join(' | ');
          showFeedback(ok);
        },
      });
    }

    function showFeedback(ok) {
      attemptsCount += 1;
      feedbackEl.hidden = false;
      feedbackEl.dataset.state = ok ? 'correct' : 'wrong';
      const label = !ok && spec.feedback?.misconception_label ? `[${spec.feedback.misconception_label}] ` : '';
      feedbackEl.textContent = ok ? spec.feedback.correct : `${label}${spec.feedback.incorrect}`;
      if (api && courseId && (spec.unit_id || topicId)) {
        logBtn.hidden = false;
      }
      const metricPath = api?.paths?.recordCheckAttempt?.(courseId);
      if (metricPath && typeof api.post === 'function') {
        Promise.resolve(api.post(metricPath, {
          check_id: String(spec.id || 'q1').slice(0, 128),
          kind: spec.kind,
          correct: !!ok,
          attempts_count: attemptsCount,
          hint_used: hintUsed,
          section_id: sectionId || undefined,
          topic_id: topicId || undefined,
          slot_key: slotKey || undefined,
          event_id: slotKey && /^[\w.:-]{1,160}$/.test(messageKey) ? `check:${messageKey}:${index}:${attemptsCount}` : undefined,
        })).catch(() => {});
      }
    }

    if (!checkAction) continue;
    const actions = h('div', {class: 'lh-row lh-check-actions'}, spec.kind === 'numeric' ? null : checkAction, hintBtn, logBtn, logStatus);
    replace(
      host,
      h('div', {class: 'lh-check-head'}, h('span', {class: 'lh-badge', text: `Quick check · ${spec.kind.toUpperCase()}`})),
      title,
      bodyEl,
      actions,
      hintEl,
      feedbackEl,
    );
    host.dataset.hydrated = 'true';
    host.dataset.checkMounted = 'true';
  }
}

function isBlockedQuickChip(label) {
  return (
    /\bA\s*=.*\bB\s*=/i.test(label) ||
    /\bA\b.*\breturns\b.*\bB\b.*\breturns\b/i.test(label) ||
    /^\s*(?:A|1)\s*[=:).].*\b(?:B|2)\s*[=:).]/i.test(label) ||
    /\b(?:give|show)\s+(?:me\s+)?(?:the|all)\s+answers?\b/i.test(label) ||
    /^\s*(?:here\s+(?:is|are)\s+)?my\s+(?:diagnostic\s+|initial\s+|calibration\s+)?(?:[A-C,\s&]+\s+)?answers?(?:\s+(?:to|for)\s+.*)?$/i.test(label)
  );
}

const QUICK_REPLY_FENCE = /^ {0,3}(`{3,}|~{3,})(.*)$/;
const BRACKET_OPTIONS_OPEN = /^ {0,3}\[lh-options\][ \t]*(.*)$/i;
const BRACKET_OPTIONS_CLOSE = /^(.*?)\[\/lh-options\][ \t]*$/i;

function quickReplyLabels(body) {
  const parsed = body.length <= 4096 ? parseJsonSafe(body) : null;
  if (!Array.isArray(parsed)) return [];
  return parsed
    .map(item => (typeof item === 'string' ? item : (item && typeof item === 'object' && typeof item.label === 'string' ? item.label : '')))
    .map(label => label.trim())
    .filter(label => label && label.length <= 96 && !/[\x00-\x1f\x7f-\x9f\u2028\u2029]/.test(label));
}

/** Lift top-level reply options before Markdown rendering, including its escaped fallback. */
export function extractQuickReplies(markdown, incomplete = false) {
  if (!/lh-/i.test(markdown)) return {markdown, labels: []};
  const lines = markdown.split(/\r?\n/);
  const prose = [];
  const labels = [];
  let fence = '', fencedOptions = null, bracketOptions = null, bracketGap = false, changed = false;
  for (const [index, line] of lines.entries()) {
    const marker = QUICK_REPLY_FENCE.exec(line);
    if (fence) {
      if (marker && marker[1][0] === fence[0] && marker[1].length >= fence.length && !marker[2].trim()) {
        if (fencedOptions) labels.push(...quickReplyLabels(fencedOptions.join('\n')));
        else prose.push(line);
        fence = '';
        fencedOptions = null;
      } else if (fencedOptions) {
        fencedOptions.push(line);
      } else {
        prose.push(line);
      }
      continue;
    }

    let opening = BRACKET_OPTIONS_OPEN.exec(line);
    if (opening?.[1] && !opening[1].startsWith('[') && !BRACKET_OPTIONS_CLOSE.test(opening[1])) opening = null;
    if (opening) {
      bracketOptions = [];
      bracketGap = false;
      prose.push('');
      changed = true;
    }
    if (bracketOptions) {
      const body = opening ? opening[1] : line;
      const closing = BRACKET_OPTIONS_CLOSE.exec(body);
      if (closing) {
        labels.push(...quickReplyLabels([...bracketOptions, closing[1]].join('\n')));
        bracketOptions = null;
        continue;
      }
      // An unfinished bracket block should not consume a later paragraph or code example.
      if (!body.trim()) {
        bracketGap ||= !opening;
        continue;
      }
      if (!marker && (!bracketGap || /^[ \t]*[\[\]",]/.test(body))) {
        bracketOptions.push(body);
        bracketGap = false;
        continue;
      }
      bracketOptions = null;
    }

    if (marker) {
      fence = marker[1];
      if (marker[2].trim().toLowerCase() === 'lh-options') {
        fencedOptions = [];
        prose.push('');
        changed = true;
        continue;
      }
    }
    if (incomplete && index === lines.length - 1) {
      const partial = (marker?.[2] ?? /^ {0,3}(\[lh-\S*)[ \t]*$/i.exec(line)?.[1] ?? '').trim().toLowerCase();
      const tag = marker ? 'lh-options' : '[lh-options]';
      if (partial.includes('lh-') && tag.startsWith(partial)) {
        changed = true;
        continue;
      }
    }
    prose.push(line);
  }
  return {markdown: changed ? prose.join('\n') : markdown, labels};
}

/** Turn explicit options or trailing 2-4 plain action lines into clickable chips. */
export function enhanceQuickChips(root, {labels: explicit = [], onPick} = {}) {
  let labels = [...explicit];
  for (const pre of Array.from(root.querySelectorAll('pre.md-code[data-lang="lh-options"]'))) {
    if (pre.closest('blockquote')) continue;
    if (typeof onPick === 'function') labels.push(...quickReplyLabels((pre.querySelector('code') || pre).textContent));
    const wrap = pre.closest('.lh-code') || pre;
    wrap.remove();
  }
  if (typeof onPick !== 'function') return;
  if (!labels.length) {
    const paras = Array.from(root.querySelectorAll(':scope > p'));
    const tail = [];
    for (let i = paras.length - 1; i >= 0 && tail.length < 4; i--) {
      const p = paras[i];
      const txt = (p.textContent || '').trim();
      if (
        txt.length >= 5 && txt.length <= 72 &&
        !txt.endsWith('.') && !txt.endsWith(':') && !p.querySelector('math') &&
        /^(here is my|show me|walk me|give me|test|explain|try|start with|check|submit)/i.test(txt)
      ) {
        tail.unshift({el: p, label: txt});
      } else {
        break;
      }
    }
    if (tail.length >= 2) {
      labels = tail.map(t => t.label);
      tail.forEach(t => t.el.remove());
    }
  }
  const unique = [...new Set(labels.filter(label => !isBlockedQuickChip(label)))].slice(0, 4);
  if (!unique.length) return;
  const bar = h('div', {class: 'lh-quick-chips', attrs: {role: 'group', 'aria-label': 'Suggested replies'}},
    ...unique.map(label => h('button', {
      type: 'button',
      class: 'lh-chip',
      text: label,
      onClick: () => onPick(label),
    })));
  root.append(bar);
}
