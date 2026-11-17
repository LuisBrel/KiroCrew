/** One-click Gemini Live Voice study prompt modal + synchronous clipboard copy (desktop & iPhone WKWebView safe). */
import {findSection, outlineStats} from './store.mjs';
import {normalizeWeakAreas} from './api.mjs';

const LIVE_MODES = [
  {id: 'teach', label: 'Teach me'},
  {id: 'quiz', label: 'Exam-style oral drill'},
  {id: 'weak', label: 'Weak spots'},
  {id: 'german', label: 'German coach'},
];

function clean(text, limit = 260) {
  return String(text || '').replace(/\s+/g, ' ').trim().slice(0, limit);
}

function activeGermanBand(german, sectionInfo) {
  const levels = Array.isArray(german?.guide?.levels) ? german.guide.levels : [];
  if (!levels.length) return null;
  const unitTitle = clean(sectionInfo?.unit?.title || '', 120);
  const match = /\b(A1|A2|B1|B2)\b/i.exec(unitTitle);
  if (match) {
    const code = match[1].toUpperCase();
    return levels.find(l => String(l.level || '').toUpperCase() === code) || levels[0];
  }
  return levels[0];
}

export function buildGeminiLivePrompt({course, outline, detail, weak, german, route, mode = 'teach'} = {}) {
  const courseId = clean(course?.id || route?.course || 'course', 80);
  const courseTitle = clean(course?.title || detail?.course?.title || courseId, 140);
  const sec = outline ? findSection(outline, route?.unit, route?.section) : null;
  const stats = outline ? outlineStats(outline) : null;
  const cp = detail?.progress?.checkpoint || {};
  const nextAction = clean(cp.exact_next_action || detail?.progress?.next_action || '', 320);
  const currentTopic = clean(detail?.progress?.current_topic || cp.topic_title || '', 160);
  const weakRows = (normalizeWeakAreas(weak).weak || []).slice(0, 4);

  const lines = [];
  if (mode === 'german' || courseId === 'german') {
    const band = activeGermanBand(german, sec);
    const bandCode = clean(band?.level || 'A1', 16);
    const immersion = /^B[12]/i.test(bandCode)
      ? 'Use 95% German immersion; switch to brief English only if I explicitly ask or get stuck twice.'
      : 'Use roughly 65% natural German and 35% concise English grammar anchors.';
    const goalMin = german?.daily_goal?.minutes;
    const blockMin = Number.isFinite(Number(goalMin)) && Number(goalMin) > 0 ? Math.round(Number(goalMin)) : 15;
    const sevenDays = german?.recorded?.last_7_days_minutes;
    const pace = german?.current_rate?.minutes_per_day;
    lines.push(
      courseId === 'german'
        ? `Act as my live voice German coach for Gemini Live (${courseTitle}, target B2).`
        : `Act as my bilingual German/English study coach for Gemini Live while reviewing "${courseTitle}".`,
      `Working curriculum placement: ${bandCode} (treat this as study placement, not certified CEFR mastery).`
    );
    if (sec?.section) {
      lines.push(`Current lesson: ${clean(sec.unit?.title, 120)} — ${clean(sec.section.title, 120)}.`);
    } else if (currentTopic) {
      lines.push(`Current topic: ${currentTopic}.`);
    }
    if (nextAction) lines.push(`Latest Learning Hub checkpoint: ${nextAction}`);
    if (Number.isFinite(Number(sevenDays)) || Number.isFinite(Number(pace))) {
      lines.push(`Recent recorded German study: ${sevenDays ?? 0} min in the last 7 days (${pace ?? 0} min/day; daily target ${blockMin} min).`);
    }
    if (weakRows.length) {
      lines.push('Priority weak spots to drill: ' + weakRows.map(r => `${clean(r.title, 80)} (${clean(r.why || r.label, 120)})`).join('; ') + '.');
    }
    lines.push(
      `VOICE RULES: Keep each turn to 2-4 spoken sentences, ask one question or prompt at a time, and wait for my spoken reply. ${immersion}`,
      'ERROR CORRECTION (Recast -> Micro-Rule -> Elicit): Let me finish speaking. Acknowledge what I meant, recast the natural German sentence, give a one-line rule (focusing on der/die/das gender, Akkusativ/Dativ cases, V2/Nebensatz word order, or separable verbs), and ask me to say the corrected sentence aloud before moving on.',
      `SESSION PLAN (~${blockMin} min): (1) 2-minute spoken warm-up from the current lesson, (2) targeted grammar and vocabulary drill on my weak spots, (3) short everyday or exam-style roleplay, (4) one concrete next step I should log in Learning Hub. Start now with the first spoken warm-up prompt.`
    );
    return lines.join('\n\n');
  }

  lines.push(`Act as my live voice university tutor for "${courseTitle}" (B.Sc. Applied Artificial Intelligence).`);
  if (sec?.section) {
    lines.push(`Current section: ${clean(sec.unit?.title, 120)} — ${clean(sec.section.title, 140)}.`);
  } else if (currentTopic) {
    lines.push(`Current topic: ${currentTopic}.`);
  }
  if (stats && stats.total > 0) {
    lines.push(`Course progress: ${stats.done} of ${stats.total} sections completed.`);
  }
  if (nextAction) lines.push(`Latest Learning Hub checkpoint: ${nextAction}`);
  if (weakRows.length) {
    lines.push('Weak spots to prioritize: ' + weakRows.map(r => `${clean(r.title, 80)} (${clean(r.why || r.label, 120)})`).join('; ') + '.');
  }
  const focusGoal = mode === 'quiz'
    ? 'Conduct an oral exam drill: ask rapid-fire exam-style questions, make me justify every step and state edge-case conditions aloud, and grade my reasoning.'
    : mode === 'weak'
      ? 'Focus on repairing my weak spots above first, using concrete intuitive examples before formal definitions.'
      : 'Teach me this section interactively: check what I already know, explain one core idea clearly, then test me on it.';
  lines.push(
    'VOICE RULES: Keep each turn under 3-4 spoken sentences. Ask one question or one step at a time and wait for my spoken answer. Never read Markdown tables or raw LaTeX backslashes—verbalize all math and formulas in plain spoken English (for example "P of A given B equals...").',
    `SESSION FLOW: ${focusGoal} Use progressive hints if I hesitate, never just give away the answer on the first try, and end with one concrete action to record back in Learning Hub. Begin now with a brief diagnostic question.`
  );
  return lines.join('\n\n');
}

/** Synchronous clipboard write inside a live click gesture (iOS WKWebView / Safari safe). */
export function writeClipboardSync(text, textarea, doc) {
  const nav = doc?.defaultView?.navigator || (typeof navigator !== 'undefined' ? navigator : null);
  let triggeredAsync = false;
  if (nav?.clipboard?.writeText) {
    try {
      nav.clipboard.writeText(text).catch(() => {});
      triggeredAsync = true;
    } catch { /* fall through */ }
  }
  if (textarea && typeof textarea.select === 'function' && doc?.execCommand) {
    const prevStart = textarea.selectionStart;
    const prevEnd = textarea.selectionEnd;
    textarea.focus();
    textarea.select();
    try { textarea.setSelectionRange(0, text.length); } catch { /* ignore */ }
    let execOk = false;
    try { execOk = doc.execCommand('copy'); } catch { execOk = false; }
    try { textarea.setSelectionRange(prevStart ?? 0, prevEnd ?? 0); } catch { /* ignore */ }
    if (execOk) return true;
  }
  return triggeredAsync;
}

export function openGeminiLiveDialog(ctx, {courseId, mode, doc = typeof document !== 'undefined' ? document : null} = {}) {
  const s = ctx.store.get();
  const id = courseId || s.course.id || s.route.course;
  if (!id) {
    ctx.toast?.('Open a course first to build a Gemini Live prompt.');
    return null;
  }
  const d = doc || document;
  let activeMode = mode || (id === 'german' ? 'german' : 'teach');
  let userEdited = false;
  const course = (s.courses.list || []).find(c => c.id === id) || s.course.detail?.course || {id, title: id};
  const outline = s.course.id === id ? s.course.outline : null;
  const fetched = {
    course,
    outline,
    detail: s.course.id === id ? s.course.detail : null,
    weak: null,
    german: null,
    route: s.route,
  };

  const makeEl = (tag, attrs = {}, children = []) => {
    const node = d.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null) continue;
      if (k === 'className') node.className = v;
      else if (k === 'textContent') node.textContent = v;
      else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
      else node.setAttribute(k, String(v));
    }
    for (const child of children) if (child) node.appendChild(typeof child === 'string' ? d.createTextNode(child) : child);
    return node;
  };

  const statusPill = makeEl('span', {className: 'lh-badge lh-tone-warning', textContent: 'Loading course context…', 'aria-live': 'polite'});
  const textarea = makeEl('textarea', {
    className: 'lh-input lh-live-prompt-ta',
    rows: '10',
    'aria-label': 'Gemini Live voice prompt',
    onInput: () => { userEdited = true; },
  });
  const copyBtn = makeEl('button', {
    type: 'button',
    className: 'lh-btn primary',
    textContent: 'Copy prompt',
    onClick: () => {
      const ok = writeClipboardSync(textarea.value, textarea, d);
      copyBtn.textContent = ok ? '✓ Copied' : 'Select & Copy';
      ctx.toast?.(ok ? 'Gemini Live voice prompt copied.' : 'Tap inside the box and choose Select All → Copy.');
      setTimeout(() => { copyBtn.textContent = 'Copy prompt'; }, 1800);
    },
  });

  const tabButtons = LIVE_MODES.map(m => makeEl('button', {
    type: 'button',
    role: 'tab',
    className: `lh-study-tab${m.id === activeMode ? ' is-active' : ''}`,
    'aria-selected': String(m.id === activeMode),
    textContent: m.label,
    onClick: () => {
      activeMode = m.id;
      userEdited = false;
      for (const b of tabButtons) {
        const isSel = b.dataset.mode === activeMode;
        b.classList.toggle('is-active', isSel);
        b.setAttribute('aria-selected', String(isSel));
      }
      textarea.value = buildGeminiLivePrompt({...fetched, mode: activeMode});
    },
  }));
  tabButtons.forEach((b, idx) => { b.dataset.mode = LIVE_MODES[idx].id; });

  textarea.value = buildGeminiLivePrompt({...fetched, mode: activeMode});

  if (typeof ctx.dialog === 'function') {
    ctx.dialog({
      title: 'Gemini Live Voice Prompt',
      description: 'Paste into Gemini Live (iPhone or Web) for spoken coaching.',
      className: 'lh-live-modal',
      body: () => makeEl('div', {className: 'lh-live-modal-body'}, [
        makeEl('div', {className: 'lh-row lh-between', style: 'margin-bottom:10px'}, [statusPill]),
        makeEl('div', {className: 'lh-study-tabs', role: 'tablist', 'aria-label': 'Voice coaching mode'}, tabButtons),
        textarea,
        makeEl('div', {className: 'lh-row', style: 'justify-content:flex-end;gap:8px;margin-top:12px'}, [
          makeEl('button', {
            type: 'button',
            className: 'lh-btn',
            textContent: 'Reset',
            onClick: () => { userEdited = false; textarea.value = buildGeminiLivePrompt({...fetched, mode: activeMode}); },
          }),
          copyBtn,
        ]),
      ]),
    });
  } else {
    writeClipboardSync(textarea.value, null, d);
    ctx.toast?.('Gemini Live voice prompt copied.');
  }

  const detailReq = fetched.detail ? Promise.resolve(fetched.detail) : ctx.api.course(id);
  const weakReq = ctx.api.weakAreas(id);
  const germanReq = (id === 'german' || activeMode === 'german') && ctx.api.paths?.germanB2
    ? ctx.api.get(ctx.api.paths.germanB2())
    : Promise.resolve(null);

  Promise.allSettled([detailReq, weakReq, germanReq]).then(([detailRes, weakRes, germanRes]) => {
    if (detailRes.status === 'fulfilled') fetched.detail = detailRes.value;
    if (weakRes.status === 'fulfilled') fetched.weak = weakRes.value;
    if (germanRes.status === 'fulfilled') fetched.german = germanRes.value;
    statusPill.className = 'lh-badge lh-tone-success';
    statusPill.textContent = 'Ready';
    if (!userEdited) textarea.value = buildGeminiLivePrompt({...fetched, mode: activeMode});
  });

  return textarea.value;
}

export function copyGeminiLivePrompt(ctx, opts = {}) {
  return openGeminiLiveDialog(ctx, opts);
}
