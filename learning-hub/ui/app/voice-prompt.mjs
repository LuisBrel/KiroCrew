/** Personalized Gemini Live Voice study prompt builder + deterministic weak-spot/revisit selector
 * + End-Session Report & Ego Lite chat-link ingestion modal (desktop & iPhone WKWebView safe). */
import {findSection, outlineStats} from './store.mjs';
import {normalizeWeakAreas} from './api.mjs';

export const REPORT_START_SENTINEL = '<<<LEARNING_HUB_SESSION_REPORT_START>>>';
export const REPORT_END_SENTINEL = '<<<LEARNING_HUB_SESSION_REPORT_END>>>';

const LIVE_MODES = [
  {id: 'teach', label: 'Teach me'},
  {id: 'quiz', label: 'Exam-style oral drill'},
  {id: 'weak', label: 'Weak spots'},
  {id: 'german', label: 'German coach'},
];
const GERMAN_COURSES = new Set(['german', 'german-c1']);

function normalizeLiveMode(mode, courseId) {
  const raw = String(mode || '').trim().toLowerCase();
  if (raw === 'oral' || raw === 'quiz') return 'quiz';
  if (raw === 'teach' || raw === 'weak' || raw === 'german') return raw;
  return GERMAN_COURSES.has(courseId) ? 'german' : 'teach';
}

function clean(text, limit = 260) {
  return String(text || '').replace(/\s+/g, ' ').trim().slice(0, limit);
}

function activeGermanBand(german, sectionInfo) {
  const levels = Array.isArray(german?.guide?.levels) ? german.guide.levels : [];
  const unitTitle = clean(sectionInfo?.unit?.title || '', 120);
  const bandPattern = /\b(A1|A2|B1|B2|C1|C2)\b/i;
  const match = bandPattern.exec(clean(sectionInfo?.unit?.level, 16)) || bandPattern.exec(unitTitle);
  if (match) {
    const code = match[1].toUpperCase();
    return levels.find(l => String(l.level || '').toUpperCase() === code) || {level: code};
  }
  return levels[0] || null;
}

function buildEndSessionProtocol(courseId, mode) {
  return [
    'END-SESSION REPORT PROTOCOL (CRITICAL — TRIGGER: "END SESSION"):',
    'NEVER read aloud or mention IDs, the JSON schema, or sentinel lines during voice conversation.',
    'Whenever I say "end session", "finish session", or ask for the session report after hanging up:',
    '1. If still in voice mode, give a brief 1-sentence spoken wrap-up ("Done — I\'ve written your full Learning Hub report into the chat.") and immediately output the full written report below in chat text.',
    '2. Write a concise, accurate Markdown summary covering ONLY what actually happened in this call: (a) Units, topics, and subtopics practiced; (b) Provisional wins (only what I answered/derived aloud myself); (c) Remaining doubts, questions, and misconceptions; (d) Symbols, formulas, or grammar rules struggled with; (e) Concrete next drills.',
    '3. ANTI-HALLUCINATION & JSON HYGIENE RULES (STRICT):',
    '   - Include ONLY topics actually discussed in this call. If the call was short or a category had zero occurrences, output an empty array `[]` — NEVER invent placeholder entries.',
    '   - Put an item in `"mastered"` ONLY if I actively solved, explained, or produced it aloud with minimal/no giveaway (never for concepts you merely lectured on).',
    '   - Leave `"scored_responses"` empty unless you observed an actual spoken response and assessed it against an explicit criterion. For each scored response, record {"topic":"the topic","response":"the learner’s actual words","criterion":"what was assessed","modality":"spoken","score":0.0,"assisted":false}. Use a score from 0 to 1 and say whether the learner received help. Typed answers cannot establish pronunciation.',
    '   - Copy exact `unit_id` and `topic_id` values from the context above whenever available; otherwise use `null`.',
    '   - Inside JSON strings, NEVER use raw LaTeX backslashes (e.g. `\\frac`, `\\theta` break JSON parsing). Use clean Unicode/plain-ASCII notation instead (e.g., `∀`, `∈`, `≤`, `≠`, `→`, `∑`, `∫`, `√`, `a_(n+1)`, `P(A|B)`).',
    '   - Allowed enums ONLY: `severity`: `"low" | "medium" | "high"`; `action_type`: `"drill" | "re-read" | "flashcards" | "tutor_chat" | "unit0_repair"`; `confidence_score_1_to_5`: integer `1` to `5`; `duration_weight`: number `0.1` to `1.0` summing to `1.0`.',
    `4. Directly after the Markdown summary, output ONE valid JSON block wrapped on its own lines by these exact sentinels:\n${REPORT_START_SENTINEL}\n\`\`\`json\n{\n  "schema_version": "1.0",\n  "course_id": "${courseId}",\n  "session_mode": "${mode}",\n  "evidence_status": "provisional_voice_unconfirmed",\n  "units_and_topics_practiced": [{"unit_id": "string or null", "topic_id": "string or null", "topic": "string", "duration_weight": 1.0}],\n  "subtopics": ["string"],\n  "scored_responses": [],\n  "mastered": [{"topic_id": "string or null", "topic": "string", "subtopic": "string", "evidence": "Exact thing I answered or derived aloud"}],\n  "doubts_and_questions": [{"topic_id": "string or null", "topic": "string", "subtopic": "string", "question": "Exact doubt/question", "resolved_in_session": false, "resolution_notes": "What remains open or how it was resolved"}],\n  "mistakes_and_misconceptions": [{"topic_id": "string or null", "topic": "string", "subtopic": "string", "misconception": "What I confused", "correction": "Accurate rule", "severity": "high"}],\n  "symbols_or_formulas_struggled": [{"topic_id": "string or null", "topic": "string", "symbol_or_formula": "Unicode/ASCII notation only", "issue": "What tripped me up"}],\n  "confidence_by_topic": [{"topic_id": "string or null", "topic": "string", "confidence_score_1_to_5": 3, "rationale": "Observed spoken fluency"}],\n  "recommended_next_steps": [{"action_type": "drill", "topic_id": "string or null", "topic": "string", "description": "Concrete follow-up"}],\n  "suggested_flashcards": [{"topic_id": "string or null", "topic": "string", "subtopic": "string", "front": "Recall question", "back": "Concise answer", "tags": ["gemini-live"]}]\n}\n\`\`\`\n${REPORT_END_SENTINEL}`,
  ].join('\n');
}

export function buildGeminiLivePrompt({
  course,
  outline,
  detail,
  weak,
  german,
  route,
  mode = 'teach',
  liveData = null,
  includeHistory = true,
  includeWeak = true,
  selectedWeakIds = null,
  selectedTopics = [],
  customFocus = '',
  activity = null,
} = {}) {
  const courseId = clean(course?.id || route?.course || 'course', 80);
  const canonicalMode = normalizeLiveMode(mode, courseId);
  const isGermanSession = GERMAN_COURSES.has(courseId) || canonicalMode === 'german';
  const isSpanishSession = courseId === 'spanish';
  const courseTitle = clean(course?.title || detail?.course?.title || courseId, 140);
  const sec = outline ? findSection(outline, route?.unit, route?.section) : null;
  const stats = includeHistory && outline ? outlineStats(outline) : null;
  const progress = includeHistory ? detail?.progress : null;
  const cp = progress?.checkpoint || {};
  const nextAction = clean(cp.exact_next_action || progress?.next_action || '', 320);
  const currentTopic = clean(progress?.current_topic || cp.topic_title || '', 160);

  const recRowsRaw = Array.isArray(liveData?.recommended) ? liveData.recommended : [];
  const legacyWeak = (normalizeWeakAreas(weak).weak || []).map(w => ({
    topic_id: w.topic_id || w.id || null,
    unit_id: w.unit_id || null,
    title: w.title,
    priority_pct: Number.isFinite(Number(w.score)) ? Math.round(Number(w.score) * 100) : null,
    scored_attempts: Number.isFinite(Number(w.attempts)) ? Number(w.attempts) : null,
    reasons: [w.why || w.label].filter(Boolean),
    unresolved_voice_doubts: [],
    struggled_formulas: [],
    recent_misses: [],
  }));
  const allWeak = recRowsRaw.length ? recRowsRaw : legacyWeak;
  const activeWeak = !includeHistory || !includeWeak
    ? []
    : (selectedWeakIds instanceof Set
      ? allWeak.filter(w => selectedWeakIds.has(w.topic_id))
      : allWeak.slice(0, 4));
  const openDoubts = includeHistory && includeWeak && Array.isArray(liveData?.unresolved_doubts)
    ? liveData.unresolved_doubts.slice(0, 5) : [];

  const formatTopicAnchor = (t) => {
    const ids = [
      t.unitId || t.unit_id ? `unit_id="${clean(t.unitId || t.unit_id, 60)}"` : null,
      t.sectionId || t.topic_id || t.id ? `topic_id="${clean(t.sectionId || t.topic_id || t.id, 60)}"` : null,
    ].filter(Boolean).join(', ');
    return ids ? ` [JSON ONLY: ${ids}]` : '';
  };

  const formatWeakLines = (rows) => rows.map((r, i) => {
    const extra = [];
    if (r.struggled_formulas?.length) extra.push(`Struggled symbols/rules: ${r.struggled_formulas.join('; ')}`);
    if (r.recent_misses?.length) extra.push(`Recent misconceptions: ${r.recent_misses.join(' | ')}`);
    const pctNum = Number.isFinite(Number(r.priority_pct))
      ? Math.round(Number(r.priority_pct))
      : (Number.isFinite(Number(r.priority_score)) ? Math.round(Number(r.priority_score) * 100) : null);
    const evidenceTag = Number.isFinite(Number(r.scored_attempts)) && Number(r.scored_attempts) < 2
      ? 'provisional signal (<2 scored attempts)'
      : (pctNum != null ? `${pctNum}% need score` : 'flagged for review');
    return `${i + 1}. ${clean(r.title, 90)} (${evidenceTag})${formatTopicAnchor(r)}\n`
      + `   - Flagged because: ${(r.reasons || []).join('; ') || 'Needs review'}`
      + (extra.length ? `\n   - ${extra.join('\n   - ')}` : '');
  }).join('\n');

  const lines = [];
  if (/^sg-[0-9a-f]{24}$/.test(activity?.id) && Number.isSafeInteger(activity.attempt) && activity.attempt > 0) {
    lines.push(`Learning Hub activity reference: ${activity.id}/${activity.attempt}`);
    lines.push('Keep the activity reference in the written conversation and skip it when speaking.');
  }
  if (isGermanSession) {
    const pacing = includeHistory && courseId === 'german' ? german : null;
    const band = activeGermanBand(pacing, sec);
    const bandCode = clean(band?.level || (courseId === 'german-c1' ? 'C1' : 'A1'), 16);
    const immersion = /^[BC][12]/i.test(bandCode)
      ? 'Use 95% German immersion; switch to brief English only if I explicitly ask or get stuck twice.'
      : 'Use roughly 65% natural German and 35% concise English grammar anchors.';
    const goalMin = pacing?.daily_goal?.minutes;
    const blockMin = Number.isFinite(Number(goalMin)) && Number(goalMin) > 0 ? Math.round(Number(goalMin)) : 15;
    const sevenDays = pacing?.recorded?.last_7_days_minutes;
    const pace = pacing?.current_rate?.minutes_per_day;
    lines.push(
      GERMAN_COURSES.has(courseId)
        ? `Act as my live voice German coach for Gemini Live (${courseTitle}, target C1, mode: "${canonicalMode}").`
        : `Act as my bilingual German/English study coach for Gemini Live while reviewing "${courseTitle}".`,
      `Working curriculum placement: ${bandCode} (treat this as study placement, not certified CEFR mastery).`
    );
    if (selectedTopics.length) {
      lines.push('TOPICS CHOSEN TO REVISIT (never read bracketed IDs aloud):\n' + selectedTopics.map((t, i) => `${i + 1}. ${clean(t.unitTitle, 80)} — ${clean(t.title, 120)}${formatTopicAnchor(t)}`).join('\n'));
    } else if (sec?.section) {
      lines.push(`Current lesson: ${clean(sec.unit?.title, 120)} — ${clean(sec.section.title, 120)}${formatTopicAnchor({unit_id: sec.unit?.id || route?.unit, topic_id: sec.section?.id || route?.section})}.`);
    } else if (currentTopic) {
      lines.push(`Current topic: ${currentTopic}.`);
    }
    if (clean(customFocus, 240)) lines.push(`My specific focus/question today: ${clean(customFocus, 240)}.`);
    if (nextAction) lines.push(`Latest Learning Hub checkpoint: ${nextAction}`);
    if (Number.isFinite(Number(sevenDays)) || Number.isFinite(Number(pace))) {
      lines.push(`Recent recorded German study: ${sevenDays ?? 0} min in the last 7 days (${pace ?? 0} min/day; daily target ${blockMin} min).`);
    }
    if (activeWeak.length) {
      lines.push('Priority weak spots to drill:\n' + formatWeakLines(activeWeak));
    }
    if (openDoubts.length) {
      lines.push('Unresolved doubts from past sessions:\n' + openDoubts.map((d, i) => `${i + 1}. [${clean(d.topic, 60)}]${formatTopicAnchor(d)} ${clean(d.question, 160)}`).join('\n'));
    }
    const germanPlan = canonicalMode === 'quiz'
      ? `ORAL EXAM DRILL (~${blockMin} min): Run a realistic ${bandCode} Goethe/Telc-style spoken exam (short position statement, follow-up questions, situational reaction). Grade clarity/grammar/register strictly before moving on.`
      : canonicalMode === 'weak'
        ? `WEAK-SPOT DRILL (~${blockMin} min): Start immediately with the priority weak spots and open doubts above. Diagnose my exact grammar/vocab slip, then drill 3-5 varied spoken sentences until clean.`
        : `SESSION PLAN (~${blockMin} min): (1) 2-minute spoken warm-up from the chosen/current topic, (2) targeted grammar and vocabulary drill on my weak spots, (3) short everyday or exam-style roleplay, (4) concrete drills for Learning Hub.`;
    lines.push(
      `VOICE RULES: Keep each turn to 2-4 spoken sentences, ask one question or prompt at a time, and wait for my spoken reply. Never read bracketed JSON IDs aloud. ${immersion}`,
      courseId === 'german-c1'
        ? 'Use the selected lesson to practise register, sustained argument or spoken mediation. Assess the assigned skill and ask me to apply the feedback to one fresh prompt.'
        : 'Let me finish speaking. Recast the sentence, give one brief rule for the error, and ask me to say the corrected sentence before moving on.',
      germanPlan,
      buildEndSessionProtocol(courseId, canonicalMode),
      'Start now by greeting me briefly, confirming our focus, and giving the first spoken prompt.'
    );
    return lines.join('\n\n');
  }

  lines.push(isSpanishSession
    ? `Act as my live spoken Spanish tutor for "${courseTitle}" (course_id: "${courseId}", mode: "${canonicalMode}").`
    : `Act as my personal live voice tutor for "${courseTitle}" (course_id: "${courseId}", mode: "${canonicalMode}").`);
  if (selectedTopics.length) {
    lines.push('TOPICS SELECTED TO REVISIT (never read bracketed IDs aloud):\n' + selectedTopics.map((t, i) => `${i + 1}. ${clean(t.unitTitle, 80)} — ${clean(t.title, 120)}${formatTopicAnchor(t)}`).join('\n'));
  } else if (sec?.section) {
    lines.push(`Current section: ${clean(sec.unit?.title, 120)} — ${clean(sec.section.title, 140)}${formatTopicAnchor({unit_id: sec.unit?.id || route?.unit, topic_id: sec.section?.id || route?.section})}.`);
  } else if (currentTopic) {
    lines.push(`Current topic: ${currentTopic}.`);
  }
  if (clean(customFocus, 240)) {
    lines.push(`SPECIFIC SUBTOPIC / DOUBT TO FOCUS ON TODAY: ${clean(customFocus, 240)}.`);
  }
  if (stats && stats.total > 0) {
    lines.push(`Study guide reading progress: ${stats.done} of ${stats.total} sections marked read (reading != verified mastery).`);
  }
  if (nextAction) lines.push(`Latest Learning Hub checkpoint: ${nextAction}`);

  if (activeWeak.length) {
    lines.push('PRIORITY WEAK SPOTS & GAPS TO ADDRESS (treat <2 scored attempts as provisional signals to verify first):\n' + formatWeakLines(activeWeak));
  }
  if (openDoubts.length) {
    lines.push('UNRESOLVED DOUBTS FROM PAST GEMINI LIVE SESSIONS:\n' + openDoubts.map((d, i) => `${i + 1}. [${clean(d.topic, 60)}]${formatTopicAnchor(d)} ${clean(d.question, 160)}`).join('\n'));
  }

  const focusGoal = canonicalMode === 'quiz'
    ? 'Conduct an oral exam drill: ask progressive exam-style questions (using phrasing like Determine, Show that, Justify), make me state hidden constraints and edge-case assumptions aloud, and grade my reasoning strictly.'
    : canonicalMode === 'weak' && activeWeak.length
      ? 'Target my priority weak spots and past doubts above first: diagnose exact misconceptions using intuitive everyday examples before formal notation, then drill me until solid.'
      : 'Teach the selected topic interactively. Start with one concrete example, then ask me to use the idea in a different situation.';

  lines.push(
    isSpanishSession
      ? 'Use natural spoken Spanish at the level of the selected lesson. Give one prompt and wait for my response. Give focused feedback on the assigned listening, production, interaction or mediation goal and invite a fresh response. Use another explanation language when I ask.'
      : 'Keep each spoken turn to 2–4 short sentences. Ask one question or step at a time and wait for my spoken answer. Say formulas and symbols in the requested response language. Track what I can explain, where I hesitate and what I misunderstand.',
    `SESSION FLOW: ${focusGoal} Use progressive hints if I hesitate, never give away the answer on the first try.`,
    buildEndSessionProtocol(courseId, canonicalMode),
    'Begin now with a brief greeting confirming our focus topics and asking your first diagnostic question.'
  );
  return lines.join('\n\n');
}

/** The write starts inside the click gesture. Report success after the browser confirms it. */
async function writeClipboard(text, textarea, doc) {
  const nav = doc?.defaultView?.navigator || (typeof navigator !== 'undefined' ? navigator : null);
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
  if (!nav?.clipboard?.writeText) return false;
  try { await nav.clipboard.writeText(text); return true; }
  catch { return false; }
}

function scoredSpeechCount(ingested) {
  const count = ingested?.scored_responses;
  return ingested?.outcome_status === 'scored' && Number.isSafeInteger(count) && count > 0 ? count : 0;
}

export function voiceOutcomeText(ingested) {
  const count = scoredSpeechCount(ingested);
  if (count > 0) {
    return `The imported report lists ${count} scored spoken ${count === 1 ? 'response' : 'responses'}. Audio verification is unavailable.`;
  }
  return ingested?.outcome_status === 'provisional' ? 'Saved as a provisional report. Audio verification is unavailable.' : 'The speaking outcome is unknown.';
}

export function openGeminiLiveDialog(ctx, {courseId, mode, initialView = 'prompt', includeHistory = true,
  sessionId = null, activity = null, guideLocation = null, doc = typeof document !== 'undefined' ? document : null} = {}) {
  const s = ctx.store.get();
  const id = courseId || s.course.id || s.route.course;
  if (!id) {
    ctx.toast?.('Open a course first to build a Gemini Live prompt.');
    return null;
  }
  const d = doc || document;
  let activeMode = normalizeLiveMode(mode, id);
  let activeMainTab = initialView === 'ingest' ? 'ingest' : 'prompt';
  let userEdited = false;
  let includeWeak = includeHistory;
  let selectedWeakIds = null;
  const selectedTopicMap = new Map();
  let customFocus = '';

  const course = (s.courses.list || []).find(c => c.id === id) || s.course.detail?.course || {id, title: id};
  const outline = s.course.id === id ? s.course.outline : null;
  const fetched = {
    course,
    outline,
    detail: includeHistory && s.course.id === id ? s.course.detail : null,
    weak: null,
    german: null,
    liveData: null,
    route: guideLocation ? {...s.route, ...guideLocation} : s.route,
  };

  const makeEl = (tag, attrs = {}, children = []) => {
    const node = d.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null) continue;
      if (k === 'className') node.className = v;
      else if (k === 'textContent') node.textContent = v;
      else if (k === 'checked') node.checked = Boolean(v);
      else if (k === 'disabled') node.disabled = Boolean(v);
      else if (k === 'hidden') node.hidden = Boolean(v);
      else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2).toLowerCase(), v);
      else node.setAttribute(k, String(v));
    }
    for (const child of children) if (child) node.appendChild(typeof child === 'string' ? d.createTextNode(child) : child);
    return node;
  };

  const statusPill = makeEl('span', {className: includeHistory ? 'lh-badge lh-tone-warning' : 'lh-badge lh-tone-success',
    textContent: includeHistory ? 'Loading course evidence…' : 'Ready', 'aria-live': 'polite'});
  const editHintEl = makeEl('span', {className: 'lh-small lh-muted', hidden: true, textContent: 'Custom edits active — click Reset to sync checkbox changes.'});
  const textarea = makeEl('textarea', {
    className: 'lh-input lh-live-prompt-ta',
    rows: '6',
    'aria-label': 'Gemini Live voice prompt',
    onInput: () => { userEdited = true; editHintEl.hidden = false; },
  });

  function rebuildPrompt(force = false) {
    if (userEdited && !force) return;
    if (force) editHintEl.hidden = true;
    textarea.value = buildGeminiLivePrompt({
      ...fetched,
      mode: activeMode,
      includeHistory,
      activity,
      includeWeak,
      selectedWeakIds,
      selectedTopics: Array.from(selectedTopicMap.values()),
      customFocus,
    });
  }

  /* ----- Top Modal Workspace Tabs (Build Prompt vs Save Report / Scan Link) ----- */
  const promptPane = makeEl('div', {className: 'lh-live-pane', hidden: activeMainTab !== 'prompt'});
  const ingestPane = makeEl('div', {className: 'lh-live-pane', hidden: activeMainTab !== 'ingest'});
  const topTabBtns = [
    {id: 'prompt', label: '1. Launch Voice Prompt'},
    {id: 'ingest', label: '2. End-Session Report & Chat Link'},
  ].map(t => makeEl('button', {
    type: 'button',
    role: 'tab',
    className: `lh-study-tab${t.id === activeMainTab ? ' is-active' : ''}`,
    'aria-selected': String(t.id === activeMainTab),
    textContent: t.label,
    onClick: () => {
      activeMainTab = t.id;
      for (const b of topTabBtns) {
        const sel = b.dataset.pane === activeMainTab;
        b.classList.toggle('is-active', sel);
        b.setAttribute('aria-selected', String(sel));
      }
      promptPane.hidden = activeMainTab !== 'prompt';
      ingestPane.hidden = activeMainTab !== 'ingest';
    },
  }));
  topTabBtns[0].dataset.pane = 'prompt';
  topTabBtns[1].dataset.pane = 'ingest';

  /* ----- Pane 1: Deterministic Recommendations + Revisit Topic Picker + Prompt ----- */
  const recBox = makeEl('div', {className: 'lh-live-rec-box', hidden: !includeHistory});
  const includeWeakCb = makeEl('input', {
    type: 'checkbox',
    checked: true,
    onChange: e => {
      includeWeak = e.target.checked;
      recBox.classList.toggle('is-muted', !includeWeak);
      rebuildPrompt();
    },
  });
  const weakListEl = makeEl('div', {className: 'lh-live-weak-list'}, [
    makeEl('p', {className: 'lh-small', textContent: 'Checking weak spots, quiz/recall misses, overdue cards, and past voice doubts…'}),
  ]);
  recBox.appendChild(makeEl('div', {className: 'lh-row lh-between'}, [
    makeEl('strong', {className: 'lh-live-subhead', textContent: 'Needs Most Help · Suggested to Revisit'}),
    makeEl('label', {className: 'lh-live-toggle'}, [includeWeakCb, 'Include in prompt']),
  ]));
  recBox.appendChild(weakListEl);

  const revisitSelect = makeEl('select', {className: 'lh-select lh-live-select', 'aria-label': 'Choose unit or topic to revisit'});
  revisitSelect.appendChild(makeEl('option', {value: '', textContent: 'Add a specific unit / section / topic to revisit…'}));
  const selectedTagsEl = makeEl('div', {className: 'lh-live-chip-row'});
  const customInput = makeEl('input', {
    type: 'text',
    className: 'lh-input',
    placeholder: 'Optional subtopic or exact doubt (e.g. "epsilon-N proofs", "matrix invertibility")…',
    onInput: e => { customFocus = e.target.value; rebuildPrompt(); },
  });

  function renderSelectedTopicChips() {
    selectedTagsEl.replaceChildren();
    for (const [tid, item] of selectedTopicMap.entries()) {
      const chip = makeEl('button', {
        type: 'button',
        className: 'lh-badge lh-tone-accent lh-live-chip',
        title: 'Click to remove',
        textContent: `${item.title} ×`,
        onClick: () => {
          selectedTopicMap.delete(tid);
          renderSelectedTopicChips();
          rebuildPrompt();
        },
      });
      selectedTagsEl.appendChild(chip);
    }
  }

  revisitSelect.addEventListener('change', () => {
    const val = revisitSelect.value;
    if (!val) return;
    const opt = revisitSelect.options[revisitSelect.selectedIndex];
    selectedTopicMap.set(val, {
      id: val,
      title: opt.dataset.title || opt.textContent,
      unitTitle: opt.dataset.unitTitle || '',
    });
    revisitSelect.value = '';
    renderSelectedTopicChips();
    rebuildPrompt();
  });

  function populateRevisitOptions(units) {
    revisitSelect.replaceChildren(makeEl('option', {value: '', textContent: 'Add a unit or topic/subtopic to revisit…'}));
    for (const u of units || []) {
      const og = makeEl('optgroup', {label: u.title || u.id});
      og.appendChild(makeEl('option', {
        value: `unit:${u.id}`,
        textContent: `Whole unit: ${u.title}`,
        'data-title': `Whole unit (${u.title})`,
        'data-unit-title': u.title || u.id,
      }));
      for (const sec of u.sections || []) {
        og.appendChild(makeEl('option', {
          value: sec.id,
          textContent: sec.title,
          'data-title': sec.title,
          'data-unit-title': u.title || u.id,
        }));
      }
      revisitSelect.appendChild(og);
    }
  }
  if (outline?.units?.length) populateRevisitOptions(outline.units);

  const revisitBox = makeEl('div', {className: 'lh-live-revisit-box'}, [
    makeEl('strong', {className: 'lh-live-subhead', textContent: 'Revisit a Specific Topic / Subtopic / Unit'}),
    revisitSelect,
    selectedTagsEl,
    customInput,
  ]);

  const modes = LIVE_MODES.filter(m => m.id !== 'german' || GERMAN_COURSES.has(id));
  const tabButtons = modes.map(m => makeEl('button', {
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
      if (includeHistory && id === 'german' && activeMode === 'german' && !fetched.german && ctx.api?.paths?.germanB2) {
        ctx.api.get(ctx.api.paths.germanB2()).then(g => { fetched.german = g; rebuildPrompt(true); }).catch(() => {});
      }
      rebuildPrompt(true);
    },
  }));
  tabButtons.forEach((b, idx) => { b.dataset.mode = modes[idx].id; });

  const copyBtn = makeEl('button', {
    type: 'button',
    className: 'lh-btn primary',
    textContent: 'Copy prompt',
    onClick: async () => {
      const ok = await writeClipboard(textarea.value, textarea, d);
      copyBtn.textContent = ok ? '✓ Copied' : 'Select & Copy';
      ctx.toast?.(ok ? 'Gemini Live prompt copied (includes "end session" report trigger).' : 'Tap inside the box and Select All → Copy.');
      setTimeout(() => { copyBtn.textContent = 'Copy prompt'; }, 1800);
    },
  });

  promptPane.appendChild(recBox);
  promptPane.appendChild(revisitBox);
  promptPane.appendChild(makeEl('div', {className: 'lh-study-tabs', role: 'tablist', 'aria-label': 'Voice coaching mode'}, tabButtons));
  promptPane.appendChild(textarea);
  if (activity) promptPane.appendChild(makeEl('p', {className: 'lh-small',
    textContent: 'Use this prompt in a new Gemini chat. Return to this Tutor conversation and scan the chat link to attach the report.'}));
  promptPane.appendChild(editHintEl);
  promptPane.appendChild(makeEl('div', {className: 'lh-row lh-between lh-live-actions-bar', style: 'gap:8px;flex-wrap:wrap'}, [
    makeEl('span', {className: 'lh-small', textContent: 'Tip: Say "end session" after hanging up to get your structured Learning Hub report.'}),
    makeEl('div', {className: 'lh-row', style: 'gap:8px'}, [
      makeEl('button', {
        type: 'button',
        className: 'lh-btn',
        textContent: 'Reset',
        onClick: () => { userEdited = false; rebuildPrompt(true); },
      }),
      copyBtn,
    ]),
  ]));

  /* ----- Pane 2: Scan Gemini URL via Ego Lite OR Paste Report ----- */
  const urlInput = makeEl('input', {
    type: 'url',
    className: 'lh-input',
    placeholder: 'https://gemini.google.com/app/... or https://gemini.google.com/share/...',
    'aria-label': 'Gemini chat URL',
  });
  const pasteArea = makeEl('textarea', {
    className: 'lh-input lh-live-prompt-ta',
    rows: '6',
    placeholder: 'Paste the full response after saying "end session" in Gemini (including the LEARNING_HUB_SESSION_REPORT JSON block, or raw transcript text)…',
    'aria-label': 'Gemini End-Session Report or transcript',
  });
  const ingestResultEl = makeEl('div', {className: 'lh-live-ingest-result', 'aria-live': 'polite'});
  const historyListEl = makeEl('div', {className: 'lh-live-history-list'});

  function renderSavedSessions(list) {
    if (!Array.isArray(list) || !list.length) {
      historyListEl.replaceChildren(makeEl('p', {className: 'lh-small', textContent: 'No Gemini Live sessions saved for this course yet.'}));
      return;
    }
    historyListEl.replaceChildren(...list.map(sess => {
      const rep = sess.report || {};
      const topics = (rep.units_and_topics_practiced || []).map(t => t.topic).filter(Boolean).join(', ') || 'General review';
      const doubts = (rep.doubts_and_questions || []).filter(q => !q.resolved_in_session).length;
      const misc = (rep.mistakes_and_misconceptions || []).length;
      return makeEl('div', {className: 'lh-live-sess-row'}, [
        makeEl('div', {className: 'lh-row lh-between'}, [
          makeEl('strong', {textContent: clean(topics, 90)}),
          makeEl('span', {className: 'lh-badge', textContent: String(sess.ingested_at || '').slice(0, 10)}),
        ]),
        makeEl('p', {className: 'lh-small', textContent: `Source: ${sess.source_type === 'ego_lite_url' ? 'Ego Lite Chat Scan' : 'Report Paste'} · Doubts open: ${doubts} · Misconceptions: ${misc}`}),
        sess.human_summary ? makeEl('p', {className: 'lh-small lh-muted', textContent: clean(sess.human_summary, 180)}) : null,
      ]);
    }));
  }

  async function runIngest(modeKind, btn, busyText) {
    if (typeof ctx.api?.ingestVoiceSession !== 'function') {
      ingestResultEl.replaceChildren(makeEl('p', {className: 'lh-banner error', textContent: 'Session ingestion endpoint is unavailable in this preview.'}));
      return;
    }
    if (modeKind === 'url') {
      const rawUrl = urlInput.value.trim();
      if (!/^https:\/\/gemini\.google\.com\/(?:u\/\d+\/)?(?:app|share)\/[A-Za-z0-9_-]{4,}/i.test(rawUrl)) {
        ingestResultEl.replaceChildren(makeEl('div', {className: 'lh-banner error', textContent: 'Enter a valid https://gemini.google.com/app/... or /share/... chat link.'}));
        return;
      }
    } else if (!pasteArea.value.trim()) {
      ingestResultEl.replaceChildren(makeEl('div', {className: 'lh-banner error', textContent: 'Paste the Gemini End-Session Report text or transcript first.'}));
      return;
    }
    const prevLabel = btn.textContent;
    scanBtn.disabled = true;
    ingestPasteBtn.disabled = true;
    btn.textContent = busyText;
    ingestResultEl.replaceChildren(makeEl('p', {className: 'lh-small', textContent: busyText}));
    try {
      const payload = modeKind === 'url'
        ? {mode: 'url', chat_url: urlInput.value.trim()}
        : {mode: 'paste', raw_text: pasteArea.value};
      if (sessionId) payload.session_id = sessionId;
      const res = await ctx.api.ingestVoiceSession(id, payload);
      const ing = res.ingested || {};
      if (includeHistory) {
        fetched.liveData = fetched.liveData || {};
        fetched.liveData.recommended = res.recommendations || fetched.liveData.recommended;
        fetched.liveData.recent_sessions = res.recent_sessions || fetched.liveData.recent_sessions;
        fetched.liveData.unresolved_doubts = res.unresolved_doubts || fetched.liveData.unresolved_doubts;
        renderRecommendations(fetched.liveData);
        renderSavedSessions(res.recent_sessions || []);
      }
      if (modeKind === 'url') urlInput.value = '';
      else pasteArea.value = '';
      ingestResultEl.replaceChildren(makeEl('div', {className: 'lh-live-ingest-ok'}, [
        makeEl('strong', {textContent: 'Saved Gemini Live report'}),
        makeEl('p', {className: 'lh-small', textContent: voiceOutcomeText(ing)}),
        ing.tutor_activity?.linked
          ? makeEl('p', {className: 'lh-small', textContent: 'Report linked to this Tutor activity.'}) : null,
        ing.topics_practiced?.length
          ? makeEl('p', {className: 'lh-small', textContent: `Topics practised · ${ing.topics_practiced.join(', ')}`}) : null,
        Number.isSafeInteger(ing.added_flashcards) && ing.added_flashcards > 0
          ? makeEl('p', {className: 'lh-small', textContent: `Saved ${ing.added_flashcards} follow-up ${ing.added_flashcards === 1 ? 'flashcard' : 'flashcards'}.`}) : null,
      ]));
      rebuildPrompt();
      ctx.toast?.('Gemini Live report imported.');
    } catch (err) {
      const msg = err?.cause?.error || err?.message || 'Could not ingest session report.';
      ingestResultEl.replaceChildren(makeEl('div', {className: 'lh-banner error', textContent: String(msg)}));
    } finally {
      scanBtn.disabled = false;
      ingestPasteBtn.disabled = false;
      btn.textContent = prevLabel;
    }
  }

  const scanBtn = makeEl('button', {
    type: 'button',
    className: 'lh-btn primary',
    textContent: 'Scan with Ego Lite',
    onClick: () => runIngest('url', scanBtn, 'Scanning Gemini chat in Ego Lite…'),
  });
  const ingestPasteBtn = makeEl('button', {
    type: 'button',
    className: 'lh-btn primary',
    textContent: 'Save Report to Learning Hub',
    onClick: () => runIngest('paste', ingestPasteBtn, 'Saving & syncing…'),
  });
  urlInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') { e.preventDefault(); scanBtn.click(); }
  });

  ingestPane.appendChild(makeEl('div', {className: 'lh-live-ingest-card'}, [
    makeEl('strong', {className: 'lh-live-subhead', textContent: 'Option A · Scan Gemini Chat Link via Ego Lite'}),
    makeEl('p', {className: 'lh-small', textContent: 'Paste your gemini.google.com chat link; Learning Hub opens it via Ego Lite, extracts turns & reports, updates your weak spots, and informs your Course Tutor.'}),
    makeEl('div', {className: 'lh-row', style: 'gap:8px;flex-wrap:wrap'}, [urlInput, scanBtn]),
  ]));
  ingestPane.appendChild(makeEl('div', {className: 'lh-live-ingest-card'}, [
    makeEl('strong', {className: 'lh-live-subhead', textContent: 'Option B · Paste Gemini End-Session Report or Transcript'}),
    pasteArea,
    makeEl('div', {className: 'lh-row', style: 'justify-content:flex-end'}, [ingestPasteBtn]),
  ]));
  ingestPane.appendChild(ingestResultEl);
  ingestPane.appendChild(makeEl('div', {className: 'lh-live-history-wrap'}, [
    makeEl('strong', {className: 'lh-live-subhead', textContent: 'Saved Gemini Live Sessions (Synced to Tutor)'}),
    historyListEl,
  ]));

  function renderRecommendations(data) {
    const recs = Array.isArray(data?.recommended) ? data.recommended : [];
    if (!recs.length) {
      weakListEl.replaceChildren(makeEl('p', {className: 'lh-small', textContent: 'No weak spots flagged yet — choose any unit or topic below to practice.'}));
      return;
    }
    if (selectedWeakIds === null) {
      selectedWeakIds = new Set(recs.slice(0, 3).map(r => r.topic_id));
    } else {
      const validIds = new Set(recs.map(r => r.topic_id));
      for (const tid of Array.from(selectedWeakIds)) {
        if (!validIds.has(tid)) selectedWeakIds.delete(tid);
      }
    }
    weakListEl.replaceChildren(...recs.slice(0, 6).map(r => {
      const cb = makeEl('input', {
        type: 'checkbox',
        checked: selectedWeakIds.has(r.topic_id),
        onChange: e => {
          if (e.target.checked) selectedWeakIds.add(r.topic_id);
          else selectedWeakIds.delete(r.topic_id);
          rebuildPrompt();
        },
      });
      const pct = Number.isFinite(Number(r.priority_pct))
        ? Math.round(Number(r.priority_pct))
        : Math.round(Number(r.priority_score ?? r.score ?? 0.5) * 100);
      const tone = pct >= 60 ? 'lh-tone-danger' : pct >= 35 ? 'lh-tone-warning' : 'lh-tone-accent';
      return makeEl('label', {className: 'lh-live-weak-row'}, [
        cb,
        makeEl('div', {className: 'lh-live-weak-main'}, [
          makeEl('div', {className: 'lh-row lh-between', style: 'gap:6px'}, [
            makeEl('strong', {textContent: r.title}),
            makeEl('span', {className: `lh-badge ${tone}`, textContent: `${pct}% need`}),
          ]),
          makeEl('span', {className: 'lh-small', textContent: (r.reasons || []).join(' · ')}),
        ]),
      ]);
    }));
  }

  rebuildPrompt(true);

  if (typeof ctx.dialog === 'function') {
    ctx.dialog({
      title: 'Gemini Live Coach & Session Sync',
      description: 'Personalize what to practice or revisit, say "end session" when finished, then scan your Gemini chat link or paste the report.',
      className: 'lh-live-modal',
      body: () => makeEl('div', {className: 'lh-live-modal-body'}, [
        makeEl('div', {className: 'lh-row lh-between', style: 'margin-bottom:10px;gap:8px;flex-wrap:wrap'}, [
          makeEl('div', {className: 'lh-study-tabs', role: 'tablist', 'aria-label': 'Gemini Live workflow'}, topTabBtns),
          statusPill,
        ]),
        promptPane,
        ingestPane,
      ]),
    });
  } else {
    void writeClipboard(textarea.value, null, d).then(ok => {
      ctx.toast?.(ok ? 'Gemini Live voice prompt copied.' : 'The browser could not copy the Gemini Live prompt.');
    });
  }

  if (!includeHistory) {
    renderSavedSessions([]);
    return textarea.value;
  }
  const detailReq = fetched.detail ? Promise.resolve(fetched.detail) : ctx.api.course(id);
  const weakReq = ctx.api.weakAreas(id);
  const liveReq = typeof ctx.api?.liveRecommendations === 'function'
    ? ctx.api.liveRecommendations(id)
    : Promise.resolve(null);
  const germanReq = id === 'german' && ctx.api.paths?.germanB2
    ? ctx.api.get(ctx.api.paths.germanB2())
    : Promise.resolve(null);

  Promise.allSettled([detailReq, weakReq, liveReq, germanReq]).then(([detailRes, weakRes, liveRes, germanRes]) => {
    if (detailRes.status === 'fulfilled') fetched.detail = detailRes.value;
    if (weakRes.status === 'fulfilled') fetched.weak = weakRes.value;
    if (liveRes.status === 'fulfilled' && liveRes.value) {
      fetched.liveData = liveRes.value;
      renderRecommendations(liveRes.value);
      if (Array.isArray(liveRes.value.syllabus_units) && liveRes.value.syllabus_units.length) {
        populateRevisitOptions(liveRes.value.syllabus_units);
      }
      renderSavedSessions(liveRes.value.recent_sessions || []);
    } else {
      renderRecommendations({recommended: (normalizeWeakAreas(fetched.weak).weak || []).map(w => ({
        topic_id: w.topic_id || w.title,
        title: w.title,
        priority_pct: Math.round(Number(w.score || 0.5) * 100),
        reasons: [w.why || w.label].filter(Boolean),
      }))});
      renderSavedSessions([]);
    }
    if (germanRes.status === 'fulfilled') fetched.german = germanRes.value;
    statusPill.className = 'lh-badge lh-tone-success';
    statusPill.textContent = 'Ready';
    rebuildPrompt(false);
  });

  return textarea.value;
}

export function copyGeminiLivePrompt(ctx, opts = {}) {
  return openGeminiLiveDialog(ctx, opts);
}
