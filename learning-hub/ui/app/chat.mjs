/** Tutor chat model (PLAN B4; a3 C11, C13, C14, C26, C17). Framework-free; the tutor
 * view (views/tutor.mjs) draws it. One session per course is kept for the life of the
 * page, so a draft, an unconfirmed delivery and the transcript survive switching views
 * and courses (C14). A poll that began before a send can never undo that send (C13).
 * The scroll follower keeps the newest turn in view unless the learner scrolled up
 * (C11). When a turn ends, artifacts the tutor made during it are attached after the
 * reply (C26). Routes: api.mjs paths for the app and gateway; the host slot read below. */
import {paths, friendlyError, ApiError, isSafeId, isSelectableModelId, ROUTED_MODEL_ID} from './api.mjs';
import {normalizeChronology} from './artifacts/tutor-chronology.mjs';
import {normalizeIterator} from './artifacts/tutor-iterator.mjs';
import {validSequencePractice} from './artifacts/sims/sequence-practice.mjs';
import {normalizeClosure} from './artifacts/tutor-closure.mjs';
import {normalizeArea} from './artifacts/tutor-area.mjs';
import {normalizeDistribution} from './artifacts/tutor-distributions.mjs';
import {normalizeExtrema} from './artifacts/tutor-extrema.mjs';
import {normalizeFractionBars} from './artifacts/tutor-fraction-bars.mjs';
import {normalizeFirstLesson} from './artifacts/tutor-first-lesson.mjs';
import {normalizeGermanTicket} from './artifacts/tutor-german-ticket.mjs';
import {normalizeSequenceFoundations} from './artifacts/tutor-sequence-foundations.mjs';
import {normalizeTelescoping} from './artifacts/tutor-telescoping.mjs';
import {normalizeSerEstar} from './artifacts/tutor-ser-estar.mjs';
import {normalizeFold} from './artifacts/tutor-fold.mjs';
import {normalizeWindowRanks} from './artifacts/tutor-window-ranks.mjs';

export const isLocalTutorModel = id => typeof id === 'string' && id.startsWith('localmlx/');
export const isAntigravityTutorModel = id => typeof id === 'string' && id.startsWith('antigravity-cli::');
export const isAppManagedTutorModel = id => isLocalTutorModel(id) || isAntigravityTutorModel(id);

/** The native slot read the SDK's own embed uses (host route, not an app route). */
export const SLOT_PATH = '/api/chat/slots/';
export const TRANSCRIPT_LIMIT = 200;
export const POLL_ACTIVE_MS = 450;
export const POLL_IDLE_MS = 5000;
export const FOLLOW_SLACK_PX = 48;
/** Host push (R15 G7): ui/index.mjs turns the SDK's chat_chunk / chat_done for this app's own slots
 * into this window event, carrying the slot id ONLY (never reply text). A session that owns that slot
 * brings its next slot read forward; what is shown still comes only from that read. */
export const SLOT_ACTIVITY_EVENT = 'learning-hub:slot-activity';
export const PUSH_MIN_GAP_MS = 80;
export const PENDING_TUTOR_MODE = 'learning-hub:pending-tutor-mode';
/** The learner selects a conversation mode. Auto can use a different approach on each turn. */
export const TUTOR_MODE_ITEMS = Object.freeze([
  {id: 'auto', label: 'Auto', icon: 'sparkle', note: 'Let the tutor adapt its approach to your question.',
    placeholder: 'Ask about this section'},
  {id: 'default', label: 'Normal', icon: 'mode-normal', note: 'Get a direct explanation or a worked example.',
    placeholder: 'Ask about this section'},
  {id: 'debate', label: 'Debate', icon: 'mode-debate', note: 'Test a claim by defending it and responding to an objection.',
    placeholder: 'Make a claim or reply to the tutor’s argument'},
  {id: 'coach', label: 'Coach', icon: 'mode-coach', note: 'Solve a problem yourself with one question or hint at a time.',
    placeholder: 'Share a problem, your attempt, or where you got stuck'},
  {id: 'apply', label: 'Apply', icon: 'mode-apply', note: 'Use the topic in a realistic scenario or small project.',
    placeholder: 'Name a concept, real-world problem, or project'},
  {id: 'guided', label: 'Guided', icon: 'mode-guided', note: 'Build one step at a time with quick checks and hints.',
    placeholder: 'Name a topic or share your answer'},
  {id: 'case_study', label: 'Case study', icon: 'mode-case-study', assessmentSlugs: ['case-study'],
    note: 'Compare options and justify a recommendation with evidence.', placeholder: 'Share the case, your assumptions, or a draft paragraph'},
  {id: 'portfolio', label: 'Portfolio', icon: 'mode-portfolio', assessmentSlugs: ['portfolio'],
    note: 'Plan your PebblePad phases and document how your work evolved.', placeholder: 'Share your portfolio phase, artifact idea, or reflection'},
  {id: 'project_report', label: 'Project report', icon: 'mode-project-report', assessmentSlugs: ['project-report'],
    note: 'Tie your project objectives to implementation, evidence, and reflection.', placeholder: 'Share an objective, a result, or a draft paragraph'},
  {id: 'research_essay', label: 'Research essay', icon: 'mode-research-essay', assessmentSlugs: ['research-essay'],
    note: 'Narrow a research question and build an argument across sources.', placeholder: 'Share your research question, sources, or a draft paragraph'},
  {id: 'oral_defense', label: 'Oral exam', icon: 'mode-oral-defense', assessmentSlugs: ['oral-assignment', 'oral-project-report'],
    note: 'Structure your presentation, rehearse to time, and defend your reasoning.', placeholder: 'Share your oral format, slide outline, or rehearsal answer'},
]);
export const TUTOR_MODES = Object.freeze(TUTOR_MODE_ITEMS.map(item => item.id));
/** Thinking effort levels supported by KiroCrew (kiro_crew/effort.py EFFORT_LEVELS). */
export const EFFORT_LEVELS = Object.freeze(['off', 'low', 'medium', 'high', 'xhigh', 'max']);
export const EFFORT_LABELS = Object.freeze({
  off: 'Off',
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  xhigh: 'Extra high',
  max: 'Max',
});

function effortValue(value) {
  const level = typeof value === 'string' ? value.trim().toLowerCase() : '';
  return EFFORT_LEVELS.includes(level) ? level : '';
}

function effortLevels(values) {
  return Array.isArray(values) ? Array.from(new Set(values.map(effortValue).filter(Boolean))) : [];
}

const HAIKU_VERSION_RE = /haiku[-_.]?(\d{1,2})(?:[-_.](\d{1,2}))?(?!\d)/;

/** True when a Haiku model id is version 5.5 or later (mirrors kiro_crew/effort.py::haiku_supports_effort). */
export function haikuSupportsEffort(modelId) {
  if (!modelId || typeof modelId !== 'string') return false;
  const m = HAIKU_VERSION_RE.exec(modelId.toLowerCase());
  if (!m) return false;
  const major = Number(m[1]), minor = Number(m[2] || 0);
  return major > 5 || (major === 5 && minor >= 5);
}

/** Use the active session's capabilities first, followed by its catalog row. Native models also have a static fallback. */
export function modelSupportsEffort(modelId, modelRow = null, capabilities = null) {
  if (!modelId || typeof modelId !== 'string') return false;
  const low = modelId.trim().toLowerCase();
  if (!low || low === 'auto') return false;
  if (capabilities && typeof capabilities === 'object') {
    if (typeof capabilities.effort_supported === 'boolean') return capabilities.effort_supported;
    if (Array.isArray(capabilities.effort_levels) && capabilities.effort_levels.length > 0) return true;
  }
  if (modelRow && typeof modelRow === 'object') {
    if (typeof modelRow.supportsEffort === 'boolean') return modelRow.supportsEffort;
    if (typeof modelRow.supports_effort === 'boolean') return modelRow.supports_effort;
    if (Array.isArray(modelRow.effortLevels) && modelRow.effortLevels.length > 0) return true;
    if (Array.isArray(modelRow.effort_levels) && modelRow.effort_levels.length > 0) return true;
  }
  if (isAppManagedTutorModel(modelId)) {
    return ['qwen4', 'inkling', 'occamy', 'tiel', 'solstice', 'antigravity-cli::'].some(tok => low.includes(tok));
  }
  if (low.includes('haiku')) return haikuSupportsEffort(low);
  const bare = low.includes('::') ? low.split('::', 2)[1] : low;
  if (bare.includes('flash')) return false;
  return ['opus', 'sonnet', 'fable', 'gpt', 'o1', 'o3', 'o4', 'reasoner', 'r1', 'qwq', 'thinking', 'model-deep', 'model-default']
    .some(tok => bare.includes(tok));
}

/** Recommended default thinking effort for a model (mirrors kiro_crew/effort.py guidance:
 * xhigh for Opus/Fable, high for Sonnet/GPT). */
export function defaultEffortForModel(modelId, modelRow = null, fallback = '') {
  const recommended = effortValue(fallback) || effortValue(modelRow?.defaultEffort || modelRow?.default_effort);
  if (recommended) return recommended;
  const low = String(modelId || '').toLowerCase();
  if (low.includes('opus') || low.includes('fable')) return 'xhigh';
  if (low.includes('qwen4') || low.includes('inkling') || low.includes('occamy')) return 'high';
  if (low.includes('sonnet') || low.includes('gpt') || low.includes('o1') || low.includes('o3') || low.includes('o4') || low.includes('deep')) return 'high';
  return 'medium';
}

/** Supported thinking effort levels for *modelId* from live capabilities, /api/models row, or session levels. */
export function modelEffortLevels(modelId, modelRow = null, sessionLevels = null, capabilities = null) {
  if (!modelSupportsEffort(modelId, modelRow, capabilities)) return [];
  const capLevels = effortLevels(capabilities?.effort_levels);
  if (capLevels.length) return capLevels;
  const rowLevels = effortLevels(modelRow?.effortLevels || modelRow?.effort_levels || modelRow?.supported_effort_levels);
  if (rowLevels.length || isAntigravityTutorModel(modelId)) return rowLevels;
  if (String(modelId || '').toLowerCase().includes('qwen4')) return ['off', 'low', 'high', 'xhigh'];
  const saved = effortLevels(sessionLevels);
  return saved.length ? saved : EFFORT_LEVELS.slice();
}
const SAFE_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
export const SPEAKERS = Object.freeze({user: 'You', assistant: 'Tutor', streaming: 'Tutor'});
const NON_MESSAGES = new Set(['done', 'queue', 'inject']);
const SUGGESTION_PROGRESS = Object.freeze({proposed: 0, accepted: 1, failed: 2, executed: 2, declined: 3, completed: 3, superseded: 3});
const LAST_SESSION_KEY = 'learning-hub:tutor-session:v1:';
const DRAFT_KEY = 'learning-hub:tutor-draft:v1:';
const DRAFT_RESOURCE_KEY = 'learning-hub:tutor-resource-draft:v1:';
const MODE_INVITATION_KEY = 'learning-hub:tutor-mode-invitation:v1:';
const MODE_INVITATION_REASONS = Object.freeze({
  acute_struggle: 'A worked step can help you move past the point where you got stuck.',
  objective_weakness: 'Recent checks on this objective point to practising one step at a time.',
  requested_plan: 'You asked for a study path with a clear next step.',
  requested_practice: 'You asked to put this objective into practice.',
  coding_ready: 'Your recent checks support trying an independent application.',
  requested_debate: 'You asked to compare or defend a position.',
  cold_section: 'A short check can establish what you already know about this lesson.',
});

export function slotPath(slot, before = null) {
  if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor session cannot be opened.');
  if (before !== null && (!Number.isSafeInteger(before) || before < 0)) throw new ApiError('bad-id', 'Earlier messages could not be read.');
  return `${SLOT_PATH}${encodeURIComponent(slot)}?limit=${TRANSCRIPT_LIMIT}${before === null ? '' : `&before=${before}`}`;
}

function transcriptCursor(data) {
  if (data?.has_more === false) return 0;
  return data?.has_more === true && Number.isSafeInteger(data.next_before) && data.next_before > 0
    ? data.next_before : null;
}

/** Message content as text: strings as-is, structured parts joined (C17). */
export function contentText(content) {
  if (typeof content === 'string') return content;
  if (Array.isArray(content)) return content.map(p => (typeof p === 'string' ? p : (p && typeof p.text === 'string' ? p.text : ''))).join('');
  return '';
}

/** Hide internal steering annotations from learner-visible tutor messages. */
export function displayText(content, preserveSpacing = false) {
  const visible = contentText(content)
    .replace(/^\s*\[STEERING\b[^\]]*\]\s*$/gim, '')
    .replace(/\[STEERING\b[^\]]*\]/gi, '');
  return preserveSpacing ? visible : visible.replace(/\n{3,}/g, '\n\n').trim();
}

function normalizeCourseReferences(rows) {
  if (!Array.isArray(rows)) return [];
  return rows.slice(0, 2).filter(note => {
    if (typeof note?.id !== 'string' || !/^[a-z0-9-]{1,64}$/.test(note.id)
        || typeof note.title !== 'string' || !note.title.trim() || note.title.length > 90
        || typeof note.text !== 'string' || !note.text.trim() || note.text.length > 480
        || typeof note.url !== 'string' || note.url.length > 300) return false;
    try {
      const url = new URL(note.url);
      return url.protocol === 'https:' && !!url.hostname && !url.username && !url.password;
    } catch {
      return false;
    }
  });
}

/** Match one authenticated learner request to the final successful reply of that turn. */
export function workedVisuals(rows, busy, onCompletedReply, onReply) {
  const byReply = new Map();
  let spec = null, question = null, answer = null, failed = false;
  function finish() {
    if (answer?.completion !== 'complete' || answer.stopped || failed) return;
    if (spec) byReply.set(answer, spec);
    if (question) onCompletedReply?.(answer, question);
  }
  for (const row of rows) {
    if (row.role === 'user') {
      finish();
      spec = row.workedVisual || null;
      question = row;
      answer = null;
      failed = false;
    } else if (row.role === 'assistant' || row.role === 'streaming') {
      if (question) onReply?.(row, question);
      if (spec?.kind === 'interval-entry' && spec.solo) byReply.set(row, {kind: 'interval-pending'});
      if (spec?.stage === 'predict') byReply.set(row, {kind: 'distribution-pending'});
      if (spec?.kind === 'chronology') {
        byReply.set(row, {kind: row.role === 'streaming' && !row.stopped ? 'chronology-pending' : 'chronology-notes'});
      }
      answer = row;
    } else if (row.role === 'stopped' || (row.role === 'error' && !row.retrying)) {
      failed = true;
    }
  }
  if (!busy) finish();
  return byReply;
}

/** Wire rows -> displayable rows. Speaker rows keep their text; other roles become steps.
 * A host stop card (role system, meta.kind 'stop_event'; chat_handlers.py _open_stop_event_card)
 * becomes one 'stopped' row, and the reply it cut short is marked stopped (R16 H1). */
export function normalizeRows(data, courseId) {
  const rows = Array.isArray(data?.messages) ? data.messages : [];
  const out = [];
  let latestReply = null;
  let chronology = false;
  let latestLearnerText = null;
  let latestDistribution = null;
  for (const m of rows) {
    if (!m || typeof m !== 'object') continue;
    if (m.role === 'done' && latestReply && !latestReply.completion) latestReply.completion = 'complete';
    if (NON_MESSAGES.has(String(m.role || ''))) continue;
    const seq = Number.isFinite(m.seq) ? m.seq : null;
    if (isStopRow(m)) {
      let marked = false;
      for (let i = out.length - 1; i >= 0 && out[i].role !== 'user'; i -= 1) {
        if (out[i].role === 'assistant' || out[i].role === 'streaming') { out[i].stopped = true; marked = true; break; }
      }
      out.push({role: 'stopped', content: marked ? 'stopped-reply' : 'stopped-early', seq, cls: ''});
      continue;
    }
    const role = String(m.role || 'step');
    const row = {role, content: ['assistant', 'streaming'].includes(role) ? displayText(m.content, chronology) : contentText(m.content), seq, cls: m.cls || ''};
    if ((row.role === 'system' || row.role === 'notice' || row.role === 'info')
        && /^ℹ?\s*Your kiro-cli telemetry is off\b/i.test(row.content.trim())) {
      continue;
    }
    const mid = m.mid || m.meta?.mid;
    if (typeof mid === 'string' && mid) row.mid = mid;
    if (role === 'user') {
      latestReply = null;
      const firstLesson = normalizeFirstLesson(m.meta?.learningHubFirstLesson, row.content, courseId);
      if (firstLesson) row.firstLesson = firstLesson;
      const visual = m.meta?.learningHubWorkedVisual;
      if (['absolute-distance-line', 'sequence-tolerance', 'function-shift-explorer',
        'spanish-contrast-lab', 'cloud-sla-architecture-sim', 'conv2d-stepper'].includes(visual?.sim_id)) {
        const spec = {sim_id: visual.sim_id, params: visual.params};
        if (visual.sim_id === 'sequence-tolerance' && visual.params?.practice) {
          if (validSequencePractice(visual.params)) row.sequencePractice = spec;
        } else row.workedVisual = spec;
      }
      const entry = m.meta?.learningHubIntervalEntry;
      if (!row.workedVisual && (entry === true || entry === 'solo')) {
        row.workedVisual = {kind: 'interval-entry', solo: entry === 'solo'};
      }
      if (!row.workedVisual) {
        const order = normalizeChronology(m.meta?.learningHubChronology, row.content);
        if (order) row.workedVisual = order;
      }
      if (!row.workedVisual) {
        const area = normalizeArea(m.meta?.learningHubArea, row.content);
        if (area) row.workedVisual = area;
      }
      if (!row.workedVisual) {
        const distribution = normalizeDistribution(m.meta?.learningHubDistribution, row.content, courseId, latestDistribution);
        latestDistribution = distribution;
        if (distribution) row.workedVisual = distribution;
      } else latestDistribution = null;
      if (!row.workedVisual) {
        const telescoping = normalizeTelescoping(m.meta?.learningHubTelescoping, row.content, courseId);
        if (telescoping) row.workedVisual = telescoping;
      }
      if (!row.workedVisual) {
        const iterator = normalizeIterator(m.meta?.learningHubIterator, row.content);
        if (iterator) row.iteratorPractice = iterator;
      }
      if (!row.workedVisual && !row.iteratorPractice) {
        const closure = normalizeClosure(m.meta?.learningHubClosure, row.content, latestLearnerText);
        if (closure) row.closurePractice = closure;
      }
      if (!row.workedVisual && !row.sequencePractice) {
        const extrema = normalizeExtrema(m.meta?.learningHubExtrema, row.content);
        if (extrema) row.extremaPractice = extrema;
      }
      if (!row.workedVisual && !row.sequencePractice && !row.extremaPractice && !row.iteratorPractice && !row.closurePractice) {
        const fold = normalizeFold(m.meta?.learningHubFold, row.content);
        if (fold) row.foldPractice = fold;
      }
      if (!row.workedVisual && !row.sequencePractice) {
        const fractions = normalizeFractionBars(m.meta?.learningHubFractionBars, row.content);
        if (fractions) row.fractionBars = fractions;
      }
      const windowRanks = normalizeWindowRanks(m.meta?.learningHubWindowRanks, row.content, latestLearnerText);
      if (windowRanks) row.windowRanks = windowRanks;
      if (!row.workedVisual && !row.sequencePractice) {
        const cards = normalizeSerEstar(m.meta?.learningHubSerEstar, row.content);
        if (cards) row.serEstarPractice = cards;
      }
      if (!row.workedVisual) {
        const ticket = normalizeGermanTicket(m.meta?.learningHubGermanTicket, row.content);
        if (ticket) row.germanTicket = ticket;
      }
      if (!row.workedVisual) {
        const sequence = normalizeSequenceFoundations(m.meta?.learningHubSequenceFoundations, row.content);
        if (sequence) row.sequenceFoundations = sequence;
      }
      latestLearnerText = row.content;
      chronology = row.workedVisual?.kind === 'chronology';
      const scenario = m.meta?.learningHubRequestedScenario;
      if (!row.workedVisual && ['compare', 'reveal', 'proportion'].includes(scenario)) {
        row.workedVisual = {kind: 'scenario', mode: scenario};
      }
      const references = normalizeCourseReferences(m.meta?.learningHubReferences);
      if (references.length) row.references = references;
      const image = m.meta?.learningHubImage;
      if (typeof image?.name === 'string' && image.name.length <= 100 && /^[a-f0-9]{64}$/.test(image.id)) {
        row.image = {name: image.name, id: image.id};
      }
    }
    if (role === 'assistant' && row.content.trim()) {
      const reason = m.meta?.turn_stats?.stop_reason || m.meta?.stop_reason || m.meta?.finish_reason;
      if (reason) row.completion = ['stop', 'end_turn', 'complete', 'completed'].includes(reason) ? 'complete' : 'incomplete';
      if (m.stopped || m.meta?.stopped || m.meta?.incomplete) row.completion = 'incomplete';
      if (row.completion === 'complete' && m.meta?.learningHubFormattedExplorer) row.formattedExplorer = m.meta.learningHubFormattedExplorer;
      latestReply = row;
    } else if (role === 'streaming') {
      latestReply = null;
    }
    if (row.role === 'error') row.retrying = /^transient_(?:throttle_)?(?:retrying|resuming)$/.test(m.meta?.notice || '')
      || (!m.meta?.notice && /^⟳.*(?:retrying|resuming)/i.test(row.content));
    if (row.role === 'tool') {
      row.tool = m.meta?.purpose || m.meta?.title || m.meta?.tool || m.meta?.name || '';
      row.error = !!(m.meta?.error || m.meta?.is_error || m.meta?.status === 'error');
      if (!row.tool && typeof m.meta?.mcp_server === 'string' && m.meta.mcp_server.startsWith('learning-hub:')) {
        row.tool = m.meta.done ? 'Course reference retrieved' : 'Looking up a course reference…';
      }
      row.done = m.meta?.done;
    }
    if (row.content.trim() || (row.role === 'tool' && row.done === false)) out.push(row);
  }
  return out;
}

/** Is this wire row the host's stop card? meta first (parsed cls), else the JSON content. */
export function isStopRow(m) {
  if (!m || m.role !== 'system') return false;
  if (m.meta && typeof m.meta === 'object') return m.meta.kind === 'stop_event';
  try { const d = JSON.parse(typeof m.content === 'string' ? m.content : ''); return !!d && d.kind === 'stop_event'; } catch { return false; }
}

/** After a stop, the host may leave the partial reply as a 'streaming' row with the slot idle:
 * that text is final now, so it reads as a (stopped) reply. */
export function settleStopped(rows, running) {
  return running ? rows : rows.map(r => (r.role === 'streaming' && r.stopped ? {...r, role: 'assistant'} : r));
}

function norm(s) { return String(s || '').replace(/\s+/g, ' ').trim(); }

/** Did the server transcript receive this pending message? It counts only user rows
 * after the baseline it was sent at, so an older identical message never matches. */
export function isDelivered(rows, pending) {
  const users = rows.filter(r => r.role === 'user');
  const known = pending.lastUser;
  const at = known !== undefined && known !== null ? users.findIndex(u => (u.mid ?? u.seq) === known) : -1;
  const candidates = at >= 0 ? users.slice(at + 1) : users.slice(pending.baseline);
  const want = norm(pending.content);
  return candidates.some(u => norm(u.content) === want || norm(u.content).endsWith(want));
}

/** Server rows plus every pending message the server has not shown yet (C13). */
export function mergeTranscript(rows, pending) {
  const waiting = pending.filter(p => !isDelivered(rows, p));
  return {rows: rows.concat(waiting.map(p => ({role: 'user', content: p.content, seq: null, pending: true, id: p.id}))), waiting};
}

/** The reply to the newest delivered message has finished when the server is idle and
 * the last speaker row after it is a final tutor row, or the learner stopped it (R16 H1). */
export function turnFinished(rows, running) {
  if (running) return false;
  let lastUser = -1;
  rows.forEach((r, i) => { if (r.role === 'user') lastUser = i; });
  const tail = rows.slice(lastUser + 1);
  if (lastUser >= 0 && tail.some(r => r.role === 'stopped')) return true;
  const outcome = tail.findLast(r => SPEAKERS[r.role] || (r.role === 'error' && !r.retrying));
  return outcome?.role === 'assistant' || outcome?.role === 'error';
}

/** Was the newest turn stopped (a stop card after the last user row)? */
export function turnStopped(rows) {
  let lastUser = -1;
  rows.forEach((r, i) => { if (r.role === 'user') lastUser = i; });
  return lastUser >= 0 && rows.slice(lastUser + 1).some(r => r.role === 'stopped');
}

/** A stable key per row: seq when the host sends one, else role + position + length
 * of the text before it, which does not change when a streaming row grows. */
export function rowKeys(rows) {
  let offset = 0;
  return rows.map((r, i) => {
    const key = r.pending ? `p-${r.id}` : r.mid ? `m-${r.mid}` : (r.seq !== null && r.seq !== undefined ? `s-${r.seq}` : `i-${i}-${offset}`);
    offset += r.content.length;
    return key;
  });
}

/** Artifacts in a course record, by id (records without an id cannot be attached). */
export function artifactMap(detail) {
  const list = Array.isArray(detail?.artifacts) ? detail.artifacts : [];
  return new Map(list.filter(a => a && typeof a === 'object' && typeof a.id === 'string').map(a => [a.id, a]));
}

/** Scroll-follow for a transcript element (C11): measured BEFORE new rows land. */
export function createScrollFollower(el, {slack = FOLLOW_SLACK_PX, onChange} = {}) {
  let follow = true;
  const atBottom = () => el.scrollHeight - el.scrollTop - el.clientHeight <= slack;
  const onScroll = () => { const next = atBottom(); if (next !== follow) { follow = next; if (onChange) onChange(follow); } };
  el.addEventListener('scroll', onScroll, {passive: true});
  return {
    following: () => follow,
    /** Call around a DOM update: keeps the bottom pinned when the learner was there. */
    update(mutate) { const pinned = follow; mutate(); if (pinned) el.scrollTop = el.scrollHeight; return pinned; },
    stopFollowing() { follow = false; if (onChange) onChange(false); },
    toBottom() { el.scrollTop = el.scrollHeight; follow = true; if (onChange) onChange(true); },
    dispose() { el.removeEventListener('scroll', onScroll); },
  };
}

function readDraft(storage, course) {
  try { return storage?.getItem(DRAFT_KEY + course) || ''; } catch { return ''; }
}
function writeDraft(storage, course, text) {
  try { if (text) storage?.setItem(DRAFT_KEY + course, text); else storage?.removeItem(DRAFT_KEY + course); } catch { /* storage denied */ }
}


/** A pending tool approval on this slot, as the host projects it on the slot row — or null.
 *  The app only ever echoes these fields back; it never invents a request, and a request it
 *  cannot answer (no request id/mid) is shown without buttons rather than faked. */
export function approvalFrom(data) {
  if (!data || !data.pending_approval) return null;
  const info = data.pending_approval_info && typeof data.pending_approval_info === 'object' ? data.pending_approval_info : {};
  const str = v => (typeof v === 'string' ? v : '');
  return {origin: str(info.origin), tool: str(info.tool), toolInput: str(info.tool_input),
    toolKind: str(info.tool_kind), requestId: str(info.request_id), requestMid: str(info.request_mid)};
}

/** The course MCP server's own tools (the 17 the app ships). The host asks for
 *  approval on each one; an unattended creation would otherwise stall for three
 *  minutes and then be declined. These, and ONLY these, are answered by the app —
 *  host tools (spawn_run, cron_*, computer_*, bash, …) still ask the learner. */
export const TUTOR_TOOL_NAMES = Object.freeze([
  'close_learning_session', 'content_job_status', 'get_course_outline', 'get_exam_prep_overview',
  'get_high_yield_questions', 'get_learning_coach_brief', 'get_open_ended_rubric', 'get_study_section',
  'get_weak_areas', 'link_variant', 'list_course_videos', 'read_course_source', 'record_attempt',
  'request_content', 'request_video', 'resume_learning', 'save_checkpoint',
  'save_content_script', 'save_practice_set', 'save_teaching_artifact',
  'search_course_sources', 'search_study_guide', 'start_learning_session', 'video_job_status',
]);

/** True when *name* is one of the course server's own tools. */
export function isOwnCourseTool(name) {
  const value = String(name || '').trim();
  if (TUTOR_TOOL_NAMES.includes(value)) return true;
  // KiroCrew reports native MCP approvals with the server-qualified name, for
  // example mcp__learning-hub_math-analysis__resume_learning. Recognise only
  // this app's course servers; host tools (bash, spawn_run, computer_*, …) stay
  // human-approval-only.
  const match = /^mcp__learning-hub(?:_|--)[a-z0-9-]+__([a-z0-9_]+)$/.exec(value);
  return !!match && TUTOR_TOOL_NAMES.includes(match[1]);
}

/** The server's own sentence for a refused request, from whichever shape the transport
 * used: a parsed body (err.error/detail, body.error, cause.error) or a message that
 * embeds the JSON. Flattened and capped so a traceback can never take over the panel;
 * '' when there is nothing specific to quote (never invented). */
export function serverReason(err) {
  const text = v => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim() : '');
  const raw = err && err.cause ? err.cause : err;
  const direct = [err?.error, err?.detail, raw?.error, raw?.detail,
    raw?.body?.error, raw?.response?.error, raw?.cause?.error].map(text).find(Boolean);
  if (direct) return direct.slice(0, 240);
  for (const message of [raw?.message, err?.message]) {
    const s = text(message);
    const start = s.indexOf('{');
    if (start < 0) continue;
    try {
      const body = JSON.parse(s.slice(start));
      const reason = text(body && body.error);
      if (reason) return reason.slice(0, 240);
    } catch { /* not the JSON body, try the next one */ }
  }
  return '';
}

/** A plain sentence for a tutor failure; a 409 from the gateway means "not set up", and
 * the reason it sent is appended when it sent one. Every distinct blocker (unresolved
 * install, stale session, oversized checkpoint) used to read as the same sentence, which
 * is what makes an install fault look like a conductor problem. */
export function tutorError(err) {
  if (Number(err?.status ?? err?.cause?.status) === 409) {
    const base = 'The tutor for this course is not ready yet. Ask the Learning Hub conductor in KiroCrew to set it up, then try again.';
    const reason = serverReason(err);
    return reason ? `${base} (${reason})` : base;
  }
  return friendlyError(err);
}

export const MAX_WAIT_MS = 180000;
/** After a Stop that has not taken effect yet, offer Stop again after this long (R16 H1). */
export const STOP_RETRY_MS = 8000;

/** GET /api/models rows -> [{id, label, note, routed}]. The host's wire id is `model_name`
 * (kiro_crew dashboard/handlers/agents.py:2313). 'auto' is dropped (a tutor needs one
 * concrete model), but ROUTED ids are kept: they are the routes that do not spend the
 * owner's Kiro allowance, and backend/isolation.py verify accepts any concrete id. A routed
 * id is labelled readably ("openrouter · deepseek/deepseek-v4-flash") so the picker shows no
 * raw "::" while the value stays exact. */
export function normalizeModels(raw) {
  const rows = Array.isArray(raw) ? raw : (Array.isArray(raw?.models) ? raw.models : []);
  const seen = new Set(), out = [];
  for (const r of rows) {
    if (!r || typeof r !== 'object') continue;
    const id = [r.model_name, r.model_id, r.id].find(v => typeof v === 'string' && v.trim());
    if (!id || !isSelectableModelId(id) || id.toLowerCase() === 'auto' || seen.has(id)) continue;
    seen.add(id);
    const routed = ROUTED_MODEL_ID.test(id);
    const given = [r.display_name, r.name].find(v => typeof v === 'string' && v.trim());
    const fallback = routed ? id.replace('::', ' · ') : id;
    const label = (given || fallback).trim().slice(0, 80);
    const entry = {id, routed, label, note: typeof r.description === 'string' ? r.description.trim().slice(0, 160) : ''};
    if (r.disabled === true) entry.disabled = true;
    if (r.transport === 'antigravity-cli') entry.transport = r.transport;
    if (['chat', 'vision', 'ocr'].includes(r.capability)) entry.capability = r.capability;
    if (typeof r.supports_effort === 'boolean') entry.supportsEffort = r.supports_effort;
    else if (typeof r.supportsEffort === 'boolean') entry.supportsEffort = r.supportsEffort;
    const levels = effortLevels(r.effort_levels || r.supported_effort_levels || r.effortLevels);
    if (levels.length) entry.effortLevels = levels;
    const defaultEffort = effortValue(r.default_reasoning_effort || r.default_effort || r.reasoning_effort || r.defaultEffort);
    if (defaultEffort) entry.defaultEffort = defaultEffort;
    out.push(entry);
  }
  // Routed routes first: they are the ones that do not spend the owner's Kiro allowance,
  // so they are what a learner should reach for. The account's own models keep their order.
  return out.slice().sort((a, b) => (b.routed ? 1 : 0) - (a.routed ? 1 : 0));
}

/** Past tutor conversations from this course record, newest first. */
export function historyFrom(detail) {
  const rows = Array.isArray(detail?.sessions) ? detail.sessions : [];
  const topics = detail?.topics && typeof detail.topics === 'object' ? detail.topics : {};
  const catalog = Array.isArray(detail?.course?.topics) ? detail.course.topics : [];
  const text = v => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim() : '');
  const topicTitle = id => text(topics[id]?.title) || text(catalog.find(t => t && t.id === id)?.title);
  return rows.filter(x => x && isSafeId(x.id) && typeof x.slot_key === 'string' && x.slot_key)
    .map(x => ({id: x.id, topicId: text(x.topic_id), topic: topicTitle(x.topic_id), title: text(x.title),
      titleEdited: x.tutor_title_edited === true, preview: text(x.latest).slice(0, 120), opening: text(x.opening).slice(0, 120),
      guideLocation: isSafeId(x.guide_location?.unit) ? x.guide_location : null,
      started: text(x.started_at), ended: text(x.ended_at)}))
    .sort((a, b) => b.started.localeCompare(a.started));
}

/** Guide routes and Learning Protocol may use different prefixes for the same topic. */
export function tutorTopic(outline, detail, unitId, sectionId) {
  const unit = outline?.units?.find(item => item.id === unitId);
  const target = unit?.sections.find(item => item.id === sectionId) || unit;
  if (!target) return null;
  const topics = detail?.topics || {};
  const catalog = Array.isArray(detail?.course?.topics) ? detail.course.topics : [];
  const ids = [...new Set([...Object.keys(topics), ...catalog.map(item => item?.id).filter(isSafeId)])];
  const key = id => id.toLowerCase().replace(/^(section|sec|s)-/, 's-')
    .replace(/^(?:unit-?|u)(?=\d)/, 'u-').replace(/\./g, '-');
  const title = str => String(str || '').trim().toLowerCase();
  return ids.find(id => id === target.id) || ids.find(id => key(id) === key(target.id))
    || ids.find(id => title(topics[id]?.title || catalog.find(item => item?.id === id)?.title) === title(target.title))
    || null;
}

/** One course and study topic's tutor session. */
export function createChatSession({api, courseId, topicId = null, guideLocation = null, guideTitle = '', win = globalThis, storage = null, now = () => Date.now(), onDetail = null}) {
  let currentStorage = storage || (win ? (() => { try { return win.localStorage || null; } catch { return null; } })() : null);
  let currentOnDetail = onDetail;
  const legacyScope = topicId ? `${courseId}:${topicId}` : courseId;
  const scope = guideLocation ? `${legacyScope}:guide:${guideLocation.unit}:${guideLocation.section || ''}` : legacyScope;
  let requested = null;
  let draftScope = scope;
  const drafts = new Map();
  const saveDraft = () => {
    drafts.set(draftScope, {text: s.draft, resource: s.resourceDraft});
    writeDraft(currentStorage, draftScope, s.draft);
    try {
      if (s.resourceDraft && s.draft) currentStorage?.setItem(DRAFT_RESOURCE_KEY + draftScope, 'true');
      else currentStorage?.removeItem(DRAFT_RESOURCE_KEY + draftScope);
    } catch { /* storage denied */ }
  };
  const s = {courseId, topicId, readOnly: false, historyUnavailable: false, activity: '', queued: false, doneSignal: false, phase: 'idle', error: '', slot: null, sessionId: null, rows: [], running: false, pending: [],
    awaiting: false, awaitSince: 0, sending: false, lock: null, notice: '', draft: readDraft(currentStorage, scope), resourceDraft: false,
    everRead: false, readError: '', known: null, inline: [], reading: false, historyCursor: null,
    model: null, defaultModel: null, hostModel: null, models: [], localModels: [], localAliases: {},
    unavailableLocalModels: [], supervisorOnlyModelIds: [],
    modelsState: 'idle', modelBusy: false,
    reasoningEffort: '', defaultEffort: '', effortSupported: null, effortLevels: [], effortBusy: false,
    history: [], generation: 0, creating: false, carryContext: true, guideLocation,
    stopping: false, stoppedTurn: false, tutorMode: 'auto', modeBusy: false, approach: '', approval: null, approvalBusy: false,
    suggestion: null, suggestionBusy: false, suggestionError: '', modeInvitation: null,
    autoApproved: new Set(), resolvedApprovals: new Set()};
  const listeners = new Set();
  const seenInvitations = new Set();
  let epoch = 0, timer = 0, active = false, disposed = false, nextId = 0, pushTimer = 0, lastPush = -Infinity, stopTimer = 0;
  let capabilityRead = 0;
  const emit = () => { for (const fn of Array.from(listeners)) { try { fn(s); } catch (e) { queueMicrotask(() => { throw e; }); } } };

  function canSend() {
    return s.phase === 'ready' && !s.readOnly && s.everRead && !s.running && !s.awaiting && !s.lock && !s.sending && !s.readError && !s.modelBusy && !s.effortBusy && !s.modeBusy && !s.suggestionBusy;
  }
  const busy = () => s.awaiting || s.sending || !!s.lock || s.running || s.modelBusy || s.effortBusy || s.modeBusy || s.suggestionBusy;
  /** Stop is offered while this conversation's turn runs on the host (after Send was accepted). */
  function canStop() {
    return s.phase === 'ready' && !!s.slot && (s.awaiting || s.running) && !s.sending && !s.lock && !s.stopping && !s.modelBusy && !s.effortBusy;
  }

  async function refreshArtifacts(initial) {
    let detail;
    try { detail = await api.course(courseId); } catch { return null; }
    if (disposed) return null;
    const map = artifactMap(detail);
    s.history = historyFrom(detail);
    if (initial || !s.known) { s.known = new Set(map.keys()); }
    else {
      const fresh = Array.from(map.values()).filter(a => !s.known.has(a.id));
      fresh.forEach(a => s.known.add(a.id));
      if (fresh.length) {
        const keys = rowKeys(s.rows);
        let anchor = null;
        s.rows.forEach((r, i) => { if (r.role === 'assistant') anchor = keys[i]; });
        for (const artifact of fresh) s.inline.push({anchor, artifact});
      }
    }
    if (currentOnDetail) currentOnDetail(courseId, detail);
    emit();
    return detail;
  }

  function apply(rows, running, data) {
    const wasRunning = s.running;
    rows = settleStopped(rows, running);
    s.pending = mergeTranscript(rows, s.pending).waiting;
    if (running && !s.running && !s.awaiting) s.awaitSince = now();
    s.rows = rows; s.running = running; s.everRead = true;
    s.historyCursor = transcriptCursor(data);
    s.queued = !!data?.admission_queued;
    if (!running && !s.awaiting) s.activity = '';
    if (!isAppManagedTutorModel(s.model) && !s.effortBusy && !s.modelBusy && typeof data?.reasoning_effort === 'string') {
      s.reasoningEffort = effortValue(data.reasoning_effort);
    }
    if (Object.hasOwn(data || {}, 'pending_approval')) applyApproval(data);
    if (s.lock) {
      if (isDelivered(rows, s.lock)) {
        s.awaiting = true; s.awaitSince = now();
        if (!s.lock.preserveDraft) { s.draft = ''; s.resourceDraft = false; }
        s.notice = 'Your message reached the tutor.';
      } else s.notice = s.lock.preserveDraft ? 'The resource request did not reach the tutor.'
        : 'Your message did not reach the tutor. It is still in the box below; send it again when you are ready.';
      s.lock = null;
      saveDraft();
    }
    let ended = false;
    if ((s.awaiting || wasRunning || s.stopping) && !s.sending && !s.pending.length && !s.approval && turnFinished(rows, running)) {
      s.awaiting = false; s.activity = ''; ended = true;
      s.stoppedTurn = turnStopped(rows);
      s.notice = s.stoppedTurn ? 'You stopped the reply. What the tutor had written so far is kept above.'
        : (s.stopping ? 'The tutor had already finished its reply.' : '');
    } else if (s.awaiting && !running && !s.sending && !s.approval && (s.doneSignal || now() - s.awaitSince > MAX_WAIT_MS)) {
      if (s.pending.length && !s.draft) {
        const newest = s.pending.at(-1);
        if (!newest.preserveDraft) {
          s.draft = newest.content; s.resourceDraft = newest.resource;
          saveDraft();
        }
      }
      s.pending = [];
      s.awaiting = false;
      s.activity = '';
      s.notice = 'The tutor stopped without an answer. You can try again or choose another model.';
    }
    if (!running && !s.awaiting && s.approval && !Object.hasOwn(data || {}, 'pending_approval') && !s.approvalBusy && ended) s.approval = null;
    if (!s.awaiting && !running && s.stopping) {
      if (!ended) s.notice = 'The reply is no longer running.';
      s.stopping = false;
      win.clearTimeout(stopTimer);
    }
    if (ended) {
      refreshArtifacts(false);
      refreshSelectionCapabilities();
    }
  }

  function applyApproval(data) {
    // The host projects any pending tool approval on this same slot row; the learner answers it
    // from here (tutor view) instead of having to find the conversation in KiroCrew.
    const nextApproval = approvalFrom(data);
    const approvalKey = nextApproval ? (nextApproval.requestId || nextApproval.requestMid || nextApproval.tool) : '';
    s.approval = approvalKey && s.resolvedApprovals.has(approvalKey) ? null : nextApproval;
    // The tutor's OWN course tools are the one class the app may answer without a human: its
    // sessionApproval grant exists for this, and an unattended creation would otherwise wait
    // three minutes and have the whole batch declined. Host tools never auto-approve.
    if (s.approval && isOwnCourseTool(s.approval.tool)) {
      if (approvalKey && !s.autoApproved.has(approvalKey)) {
        s.autoApproved.add(approvalKey);
        queueMicrotask(() => {
          Promise.resolve(decideApproval('approved')).then(ok => {
            if (!ok) s.autoApproved.delete(approvalKey);
          }, () => s.autoApproved.delete(approvalKey));
        });
      }
    }
  }

  let approvalEpoch = -1, readingEpoch = -1;
  async function poll() {
    if (!s.slot || readingEpoch === epoch || disposed) return;
    const mine = epoch;
    readingEpoch = mine;
    s.reading = true;
    try {
      const data = await api.get(slotPath(s.slot));
      if (disposed || mine !== epoch) return;
      const needsApproval = !s.readOnly && (!s.everRead || s.awaiting || s.running || data?.running || s.approval);
      apply(normalizeRows(data, s.courseId), !!data?.running, data);
      s.readError = '';
      // The approval projection is separate on older hosts. It must not block the transcript.
      if (needsApproval && !Object.hasOwn(data || {}, 'pending_approval') && approvalEpoch !== mine) {
        approvalEpoch = mine;
        const slot = s.slot;
        api.get('/api/chat/slots').then(list => {
          if (disposed || mine !== epoch || s.slot !== slot) return;
          const row = Array.isArray(list) ? list.find(item => item?.key === slot) : null;
          if (row) { applyApproval(row); emit(); }
        }).catch(() => {}).finally(() => { if (approvalEpoch === mine) approvalEpoch = -1; });
      }
    } catch (err) {
      if (mine === epoch) s.readError = 'The conversation could not be read just now. It will retry by itself.';
    } finally {
      if (readingEpoch === mine) { readingEpoch = -1; s.reading = false; }
      if (!disposed && mine === epoch) emit();
    }
  }

  /** Read a page of the bound slot without feeding historical rows into live-turn handling. */
  async function readEarlier(before, signal) {
    const slot = s.slot;
    const generation = s.generation;
    if (!slot || disposed || signal?.aborted) return null;
    const page = await api.get(slotPath(slot, before), {signal});
    if (disposed || signal?.aborted || slot !== s.slot || generation !== s.generation) return null;
    const cursor = transcriptCursor(page);
    if (!Array.isArray(page?.messages) || cursor === null || cursor >= before) {
      throw new ApiError('server', 'The cursor for earlier messages did not advance.');
    }
    return {rows: settleStopped(normalizeRows(page, s.courseId), false), cursor};
  }

  /** A push for this session's own slot: one read in flight, at most one per PUSH_MIN_GAP_MS. Events
   * for another slot, or with anything but a slot id string, are ignored. Polling is unchanged. */
  function pushRead() {
    pushTimer = 0;
    if (disposed || !s.slot) return;
    win.clearTimeout(timer);
    timer = 0;
    if (readingEpoch === epoch) { pushTimer = win.setTimeout(pushRead, PUSH_MIN_GAP_MS); return; }
    lastPush = now();
    poll();
    schedule();
  }
  function onSlotActivity(ev) {
    const slot = ev && ev.detail ? ev.detail.slot : null;
    if (disposed || !s.slot || typeof slot !== 'string' || slot !== s.slot) return;
    const type = ev.detail.type;
    if ((s.awaiting || s.running) && (type === 'chat_thinking' || type === 'chat_chunk')) {
      const activity = type === 'chat_thinking' ? 'thinking' : 'writing';
      if (s.activity !== activity) { s.activity = activity; emit(); }
    }
    if (type === 'chat_done' && s.awaiting && !s.sending) s.doneSignal = true;
    if (pushTimer) return;
    pushTimer = win.setTimeout(pushRead, Math.max(0, lastPush + PUSH_MIN_GAP_MS - now()));
  }
  const canListen = !!win && typeof win.addEventListener === 'function';
  if (canListen) win.addEventListener(SLOT_ACTIVITY_EVENT, onSlotActivity);

  function schedule(delay) {
    win.clearTimeout(timer);
    if (disposed || !s.slot) return;
    const busy = s.awaiting || s.running || !!s.lock || s.sending;
    if (!active && !busy) return; // hidden and quiet: nothing to watch
    timer = win.setTimeout(async () => { await poll(); schedule(); }, delay ?? (busy ? POLL_ACTIVE_MS : POLL_IDLE_MS));
  }

  async function bind(wanted = null, {remember = true} = {}) {
    if (s.phase === 'binding' || s.phase === 'ready' || disposed) return;
    s.phase = 'binding'; s.error = ''; emit();
    try {
      let remembered;
      try {
        remembered = currentStorage?.getItem(LAST_SESSION_KEY + scope);
        if (!remembered && guideLocation && topicId) remembered = currentStorage?.getItem(LAST_SESSION_KEY + legacyScope);
      } catch { /* storage denied */ }
      let selected = wanted || (isSafeId(remembered) ? remembered : null);
      const resume = id => api.post(paths.resume(courseId), {mode: 'learn',
        ...(id ? {session_id: id} : {...(topicId ? {topic_id: topicId} : {}),
          ...(guideLocation ? {guide_location: guideLocation} : {})})});
      let app;
      try { app = await resume(selected); }
      catch (err) {
        if (wanted || !selected || ![400, 404].includes(err?.status)) throw err;
        selected = null;
        app = await resume(null);
      }
      const body = app && typeof app.session_id === 'string' ? {session_id: app.session_id} : {};
      const t = await api.post(paths.tutorResume(courseId), selected ? {...body, history_only: true} : body);
      const unavailable = t?.status === 'history_unavailable';
      if (!t || (!unavailable && typeof t.slot_key !== 'string')) throw new ApiError('server', 'The tutor did not answer.');
      if (!unavailable) slotPath(t.slot_key);
      if (disposed) return;
      s.slot = unavailable ? null : t.slot_key;
      s.sessionId = typeof t.session_id === 'string' ? t.session_id : (body.session_id || null);
      s.readOnly = unavailable || t.status === 'history';
      s.historyUnavailable = unavailable;
      s.carryContext = t.carry_context !== false;
      if (isSafeId(t.guide_location?.unit) && (!t.guide_location.section || isSafeId(t.guide_location.section))) {
        s.guideLocation = {unit: t.guide_location.unit, section: t.guide_location.section || null};
      }
      if (TUTOR_MODES.includes(t.mode)) s.tutorMode = t.mode;
      applyTutorTurn(t);
      s.everRead = unavailable;
      draftScope = s.sessionId ? `${courseId}:chat:${s.sessionId}` : scope;
      const saved = drafts.get(draftScope);
      s.draft = s.readOnly ? '' : (saved?.text ?? readDraft(currentStorage, draftScope));
      s.resourceDraft = !s.readOnly && !!saved?.resource;
      if (!s.readOnly && !saved && s.draft) {
        try { s.resourceDraft = currentStorage?.getItem(DRAFT_RESOURCE_KEY + draftScope) === 'true'; } catch { /* storage denied */ }
      }
      if (!s.readOnly && !wanted && !s.draft && !drafts.has(draftScope) && !readDraft(currentStorage, draftScope)) {
        s.draft = readDraft(currentStorage, scope) || (topicId && scope !== legacyScope ? readDraft(currentStorage, legacyScope) : '');
        saveDraft();
        if (draftScope !== scope && s.draft) writeDraft(currentStorage, scope, '');
      }
      if (remember && s.sessionId) {
        try { currentStorage?.setItem(LAST_SESSION_KEY + scope, s.sessionId); } catch { /* storage denied */ }
      }
      // The gateway names the model this course's tutor runs (R15 G4); older gateways do not.
      s.model = typeof t.model === 'string' && t.model ? t.model : null;
      s.defaultModel = typeof t.default_model === 'string' && t.default_model ? t.default_model : s.model;
      s.hostModel = typeof t.host_model === 'string' && t.host_model ? t.host_model
        : isAppManagedTutorModel(s.model) ? null : s.model;
      applyLocalModels(t);
      s.models = s.localModels.slice();
      s.modelsState = 'idle';
      applyModelEffort(t);
      s.phase = 'ready'; emit();
      if (s.model) {
        loadModels();
        refreshSelectionCapabilities();
      }
      await Promise.all([refreshArtifacts(true), poll()]);
    } catch (err) {
      if (disposed) return;
      s.phase = 'error'; s.error = tutorError(err); emit();
    }
    schedule();
  }

  /** A native turn uses the learner's saved mode. Resource requests use their dedicated framing. */
  async function send(text, opts = {}) {
    const message = String(text ?? '').trim();
    const resource = opts.resource === true;
    const preserveDraft = opts.preserveDraft === true;
    if (!message || !canSend()) return false;
    const users = s.rows.filter(r => r.role === 'user');
    const last = users.at(-1);
    const p = {id: (nextId += 1), content: message, baseline: users.length, lastUser: last?.mid ?? last?.seq,
      preserveDraft, resource};
    epoch += 1; // any read already in flight began before this send
    s.pending.push(p); s.activity = ''; s.doneSignal = false; s.awaiting = true; s.awaitSince = now(); s.sending = true; s.notice = ''; s.stoppedTurn = false;
    if (!resource) s.modeInvitation = null;
    if (!preserveDraft) { s.draft = ''; s.resourceDraft = false; saveDraft(); }
    emit();
    // true only when the send was accepted: Create (tutor-create.mjs) trusts it to say "your tutor is
    // writing it", and a refused send used to read as sent, so a card waited 20 minutes (R17 K5).
    let delivered = false;
    try {
      const result = await api.post(paths.tutorSend(courseId), {message, slot_key: s.slot,
        ...(opts.voiceAvailable === true ? {voice_available: true} : {}),
        ...(opts.image ? {image: opts.image} : {}),
        ...(resource ? {resource_request: true} : {})});
      s.sending = false;
      if (opts.image && result?.status === 'confirm-image-text' && typeof result.transcription === 'string') {
        s.pending = s.pending.filter(x => x !== p);
        s.awaiting = false;
        if (!preserveDraft) { s.draft = opts.imageDraft ?? message; saveDraft(); }
        s.notice = 'Review the local transcription before sending it.';
        opts.onImageText?.(result.transcription);
      } else {
        applyTutorTurn(result);
        if (!resource) offerModeInvitation(result);
        s.notice = 'Sent. The tutor is answering.';
        delivered = true;
      }
    } catch (err) {
      s.sending = false;
      s.pending = s.pending.filter(x => x !== p);
      if (!preserveDraft) { s.draft = opts.imageDraft ?? message; s.resourceDraft = resource; }
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      if (status >= 400 && status < 500) {
        s.awaiting = false;
        s.notice = serverReason(err) || tutorError(err);
      } else {
        // The server may have stored the message before failing: check before any retry.
        s.awaiting = false;
        s.lock = {...p};
        epoch += 1;
        s.notice = 'Delivery not confirmed. Checking the conversation before you can send again.';
      }
      saveDraft();
    }
    emit();
    schedule(0);
    return delivered;
  }

  /** Stop THIS conversation's running turn through the host's own stop route (the
   * dashboard's authenticated transport; the host lets an app stop only its own slot).
   * The partial reply stays; the next slot read shows the host's stop card. If the turn
   * is still running after STOP_RETRY_MS, Stop is offered again: the host's second stop
   * of the same turn ends it at once, still for this slot only. */
  async function stop() {
    if (disposed || !canStop()) return false;
    const slot = s.slot;
    s.stopping = true; s.notice = 'Stopping the reply…'; emit();
    try {
      const out = await api.post(paths.slotStop(slot), {});
      if (out && out.ok === false) throw new ApiError('server', 'The reply could not be stopped.');
    } catch (err) {
      if (disposed) return false;
      s.stopping = false;
      s.notice = `The reply could not be stopped. ${friendlyError(err)}`;
      emit();
      return false;
    }
    if (disposed) return false;
    win.clearTimeout(stopTimer);
    stopTimer = win.setTimeout(() => {
      if (disposed || !s.stopping || s.slot !== slot) return;
      if (s.awaiting || s.running) {
        s.stopping = false;
        s.notice = 'The tutor has not stopped yet. Press Stop again to end the reply now.';
        emit();
      }
    }, STOP_RETRY_MS);
    emit();
    schedule(0);
    return true;
  }

  /** Open another conversation of this course (history) in place of the current one. */
  async function reopen(sessionId, {remember = true} = {}) {
    if (sessionId === s.sessionId && s.phase === 'ready') return true;
    if (!isSafeId(sessionId) || disposed || s.phase === 'binding' || busy()) return false;
    epoch += 1; // any read of the old conversation is now stale
    win.clearTimeout(timer);
    Object.assign(s, {phase: 'idle', error: '', slot: null, sessionId: null, rows: [], pending: [], running: false,
      awaiting: false, lock: null, notice: '', draft: '', resourceDraft: false, everRead: false, readError: '', known: null, inline: [], historyCursor: null,
      model: null, defaultModel: null, reasoningEffort: '', defaultEffort: '', effortSupported: null, effortBusy: false, readOnly: false, historyUnavailable: false, activity: '', queued: false, doneSignal: false,
      stopping: false, stoppedTurn: false, tutorMode: 'auto', modeBusy: false, approach: '', approval: null, approvalBusy: false,
      autoApproved: new Set(), resolvedApprovals: new Set(),
      suggestion: null, suggestionBusy: false, suggestionError: '', modeInvitation: null, guideLocation,
      generation: s.generation + 1});
    win.clearTimeout(stopTimer);
    emit();
    requested = sessionId;
    await bind(sessionId, {remember});
    return s.phase === 'ready';
  }

  /** Start a fresh conversation on the course's current topic, then open it. */
  async function startNew({carryContext = true} = {}) {
    if (disposed || s.phase === 'binding' || s.creating || busy()) return false;
    s.creating = true; emit();
    try {
      const detail = topicId ? null : await api.course(courseId);
      const topic = topicId || detail?.progress?.active_topic_id || detail?.course?.topics?.[0]?.id;
      if (!isSafeId(topic)) { s.notice = 'This course has no current topic yet, so a new conversation cannot start.'; return false; }
      const out = await api.post(paths.sessions(courseId), {topic_id: topic, title: guideTitle.slice(0, 200) || 'Tutor conversation',
        ...(guideLocation ? {guide_location: guideLocation} : {}), ...(carryContext ? {} : {carry_context: false})});
      if (!isSafeId(out?.session?.id)) throw new ApiError('server', 'No conversation was started.');
      return await reopen(out.session.id);
    } catch (err) { s.notice = friendlyError(err); return false; }
    finally { s.creating = false; emit(); }
  }

  async function rename(sessionId, title) {
    if (disposed || !isSafeId(sessionId)) return false;
    await api.post(paths.sessionTitle(courseId, sessionId), {title});
    await refreshArtifacts(true);
    return true;
  }

  async function remove(sessionId) {
    if (disposed || !isSafeId(sessionId)) return false;
    const isCurrent = sessionId === s.sessionId;
    if (isCurrent) {
      try {
        if (currentStorage?.getItem(LAST_SESSION_KEY + scope) === sessionId) {
          currentStorage.removeItem(LAST_SESSION_KEY + scope);
        }
      } catch { /* storage denied */ }
    }
    await api.post(paths.sessionDelete(courseId, sessionId), {});
    if (isCurrent) {
      epoch += 1;
      win.clearTimeout(timer);
      Object.assign(s, {phase: 'idle', error: '', slot: null, sessionId: null, rows: [], pending: [], running: false,
        awaiting: false, lock: null, notice: '', draft: '', resourceDraft: false, everRead: false, readError: '', known: null, inline: [], historyCursor: null,
        model: null, defaultModel: null, reasoningEffort: '', defaultEffort: '', effortSupported: null, effortBusy: false, readOnly: false, historyUnavailable: false, activity: '', queued: false, doneSignal: false,
        stopping: false, stoppedTurn: false, tutorMode: 'auto', modeBusy: false, approach: '', approval: null, approvalBusy: false,
        autoApproved: new Set(), resolvedApprovals: new Set(),
        suggestion: null, suggestionBusy: false, suggestionError: '', modeInvitation: null, guideLocation,
        generation: s.generation + 1});
      win.clearTimeout(stopTimer);
      emit();
      requested = null;
      await bind(null, {remember: false});
      return true;
    }
    await refreshArtifacts(true);
    return true;
  }

  async function refreshSelectionCapabilities(slotKey = s.slot, expectedModel = s.model) {
    if (!slotKey || !expectedModel || isAppManagedTutorModel(expectedModel) || disposed) return null;
    const gen = s.generation;
    const read = ++capabilityRead;
    try {
      const cap = await api.get(paths.slotCapabilities(slotKey));
      if (disposed || read !== capabilityRead || gen !== s.generation || s.slot !== slotKey || s.model !== expectedModel) return null;
      if (typeof cap?.effort_supported === 'boolean' || Array.isArray(cap?.effort_levels)) {
        applyModelEffort({effort_supported: cap.effort_supported, effort_levels: cap.effort_levels}, {keepSelection: true});
        emit();
      }
      return cap;
    } catch {
      return null; // Host route absent in offline fixtures or cold slot: keep static/model fallback quietly.
    }
  }

  function applyModelEffort(data, {keepSelection = false} = {}) {
    if (!keepSelection || typeof data?.effort_supported === 'boolean') {
      s.effortSupported = typeof data?.effort_supported === 'boolean' ? data.effort_supported : null;
    }
    if (!keepSelection || Array.isArray(data?.effort_levels)) s.effortLevels = effortLevels(data?.effort_levels);
    if (!keepSelection || typeof data?.reasoning_effort === 'string') s.reasoningEffort = effortValue(data?.reasoning_effort);
    if (!keepSelection || typeof data?.default_reasoning_effort === 'string') s.defaultEffort = effortValue(data?.default_reasoning_effort);
    if (s.effortSupported === false || (s.effortLevels.length && !s.effortLevels.includes(s.reasoningEffort))) {
      s.reasoningEffort = '';
    }
  }

  function applyLocalModels(catalog) {
    s.localModels = normalizeModels(catalog?.local_models).filter(row => isLocalTutorModel(row.id) ||
      (row.transport === 'antigravity-cli' && isAntigravityTutorModel(row.id)));
    s.localAliases = catalog?.local_model_aliases || {};
    s.supervisorOnlyModelIds = catalog?.supervisor_only_model_ids || [];
  }

  let lastModelRead = -Infinity;
  /** Read both host routes and the live local catalog when the picker is opened. */
  async function loadModels() {
    if (!s.model || s.modelsState === 'loading' || disposed ||
        (s.modelsState === 'ready' && now() - lastModelRead < 5_000)) return;
    const generation = s.generation;
    s.modelsState = 'loading'; emit();
    const [hosted, local] = await Promise.all([
      api.get(paths.models()).catch(() => []),
      api.get(paths.tutorModels(courseId)).catch(() => null),
    ]);
    if (disposed || generation !== s.generation) return;
    if (local) applyLocalModels(local);
    else s.localModels = [];
    s.unavailableLocalModels = local?.unavailable_local_models || [];
    const supervisorOnly = new Set(s.supervisorOnlyModelIds);
    s.models = [...s.localModels, ...normalizeModels(hosted).filter(row =>
      !isAppManagedTutorModel(row.id) && !Object.hasOwn(s.localAliases, row.id) && !supervisorOnly.has(row.id))];
    s.modelsState = s.models.length ? 'ready' : 'unavailable';
    lastModelRead = now();
    emit();
  }

  const labelFor = id => s.models.find(m => m.id === (Object.hasOwn(s.localAliases, id) ? s.localAliases[id] : id))?.label || id;

  /** Persist the model in this conversation. Host models first update the native session. */
  async function setModel(choice) {
    const target = choice || s.defaultModel;
    if (s.phase !== 'ready' || s.readOnly || !s.slot || !s.model || !target || target === s.model || busy()) return false;
    const managed = isAppManagedTutorModel(target);
    const listed = managed ? s.localModels.some(m => m.id === target && !m.disabled)
      : s.modelsState === 'ready' && s.models.some(m => m.id === target && !m.disabled);
    if (target !== s.defaultModel && !(listed && isSelectableModelId(target))) return false;
    const before = s.model;
    const beforeHost = s.hostModel;
    const changeHost = !managed && beforeHost !== target;
    s.modelBusy = true; s.notice = ''; emit();
    try {
      if (changeHost) {
        const out = await api.post(paths.slotModel(s.slot), {model: target});
        if (out?.ok === false || out?.deferred) throw new ApiError('server', out.error || 'The model change did not take effect.');
      }
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      s.modelBusy = false;
      s.notice = status === 409 ? 'The tutor is still answering. Change the model when it has finished.'
        : status === 400
          ? (target === s.defaultModel
              ? 'Returning to the course default model needs a fresh conversation — click + (New conversation) in the top-right corner.'
              : 'KiroCrew does not accept that model for this tutor. Pick another one.')
          : friendlyError(err);
      emit();
      return false;
    }
    try {
      const result = await api.post(paths.tutorModel(courseId), {slot_key: s.slot, model: target === s.defaultModel ? null : target});
      if (result?.status === 'blocked') throw new ApiError('server', result.error || 'The model could not be saved for this course.');
      s.model = result?.model || target;
      s.hostModel = result?.host_model || (managed ? beforeHost : target);
      applyModelEffort(result);
      refreshSelectionCapabilities();
      s.notice = `The tutor now answers with ${labelFor(target)}.`;
    } catch {
      if (changeHost && beforeHost) {
        try { await api.post(paths.slotModel(s.slot), {model: beforeHost}); } catch { /* the next resume restores it */ }
      }
      s.notice = `The change could not be saved for this course, so the tutor stays on ${labelFor(before)}.`;
    }
    s.modelBusy = false;
    emit();
    return s.model === target;
  }

  /** Persist thinking effort for the active Tutor model, applying native settings through the host. */
  async function setEffort(choice) {
    const target = effortValue(choice);
    if (choice && !target) return false;
    if (s.phase !== 'ready' || s.readOnly || !s.slot || !s.model || target === s.reasoningEffort || busy()) return false;
    const row = s.models.find(m => m.id === s.model) || null;
    const cap = s.effortSupported === null ? null : {effort_supported: s.effortSupported, effort_levels: s.effortLevels};
    if (!modelSupportsEffort(s.model, row, cap)) return false;
    const allowed = modelEffortLevels(s.model, row, s.effortLevels, cap);
    if (target && !allowed.includes(target)) return false;
    const managed = isAppManagedTutorModel(s.model);
    const before = s.reasoningEffort || '';
    s.effortBusy = true; s.notice = ''; emit();
    try {
      if (!managed) {
        const out = await api.post(paths.slotEffort(s.slot), {reasoning_effort: target});
        if (out?.ok === false || out?.deferred) throw new ApiError('server', out.error || 'The thinking effort change did not take effect.');
      }
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      s.effortBusy = false;
      s.notice = status === 409 ? 'The tutor is still answering. Change thinking effort when it has finished.'
        : status === 400 ? 'KiroCrew does not accept that thinking effort for this model.' : friendlyError(err);
      emit();
      return false;
    }
    try {
      const result = await api.post(paths.tutorEffort(courseId), {slot_key: s.slot, reasoning_effort: target || null});
      if (result?.status === 'blocked') throw new ApiError('server', result.error || 'Thinking effort could not be saved.');
      applyModelEffort({reasoning_effort: target, ...result}, {keepSelection: true});
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      if (managed || status !== 404) {
        if (!managed) {
          try { await api.post(paths.slotEffort(s.slot), {reasoning_effort: before}); } catch { /* ignore */ }
        }
        s.effortBusy = false;
        s.notice = serverReason(err) || 'Thinking effort could not be saved for this course.';
        emit();
        return false;
      }
      s.reasoningEffort = target;
    }
    const rec = defaultEffortForModel(s.model, row, s.defaultEffort);
    const word = s.reasoningEffort ? EFFORT_LABELS[s.reasoningEffort]
      : allowed.includes(rec) ? `Default (${EFFORT_LABELS[rec]})` : 'Model default';
    s.notice = `Thinking effort set to ${word} for ${labelFor(s.model)}.`;
    s.effortBusy = false;
    emit();
    return true;
  }

  /** Answer the tutor's pending tool request from inside the app.
   *
   *  The body is the host's own slot projection echoed back verbatim (origin/request_id/
   *  request_mid), so nothing the host did not ask for can be approved from here. Only a
   *  NATIVE request — the kiro-cli permission path a course tutor uses — carries what the
   *  route requires; the view surfaces any other kind read-only rather than faking a decision.
   *  Resolving needs the app's session-approval permission; without it the host answers 403
   *  and the learner is told plainly where to approve instead. */
  async function decideApproval(action) {
    const a = s.approval;
    if (!a || !s.slot || s.approvalBusy || disposed) return false;
    if (action !== 'approved' && action !== 'rejected') return false;
    if (a.origin !== 'native' || !a.requestId || !a.requestMid) return false;
    s.approvalBusy = true; s.notice = ''; emit();
    try {
      const approvalKey = a.requestId || a.requestMid || a.tool;
      await api.post(paths.slotApprove(s.slot),
        {action, origin: 'native', request_id: a.requestId, request_mid: a.requestMid});
      if (approvalKey) s.resolvedApprovals.add(approvalKey);
      s.notice = action === 'approved' ? 'Approved. Your tutor will carry on.' : 'Declined. Your tutor will not do that.';
      s.approval = null;
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      s.notice = status === 403
        ? 'Learning Hub is not allowed to answer tutor approvals yet, so approve this one in KiroCrew.'
        : friendlyError(err);
      s.approvalBusy = false; emit();
      return false;
    }
    s.approvalBusy = false; emit();
    schedule(0);
    return true;
  }

  function applyTutorTurn(result) {
    if (!result || typeof result !== 'object') return;
    if (TUTOR_MODES.includes(result.mode)) s.tutorMode = result.mode;
    if (s.tutorMode !== 'auto') s.modeInvitation = null;
    if (TUTOR_MODES.includes(result.approach)) s.approach = result.approach;
    if (Object.hasOwn(result, 'suggestion')) applySuggestion(result.suggestion);
  }

  function offerModeInvitation(result) {
    if (result?.trigger === 'quick_lookup') return;
    const approach = result?.approach;
    const details = result?.mode_invitation;
    const reason = typeof details?.reason === 'string' && details.reason.trim()
      ? details.reason.trim() : MODE_INVITATION_REASONS[result?.trigger];
    const objective = typeof details?.objective === 'string' ? details.objective.trim() : '';
    const objectiveId = s.guideLocation?.section || topicId || '';
    if (s.tutorMode !== 'auto' || !s.sessionId || !objectiveId
        || !['coach', 'guided', 'apply', 'debate'].includes(approach) || !reason) return;
    const key = `${MODE_INVITATION_KEY}${courseId}:${s.sessionId}:${objectiveId}:${approach}`;
    if (seenInvitations.has(key)) return;
    try { if (currentStorage?.getItem(key)) return; } catch { /* storage denied */ }
    seenInvitations.add(key);
    try { currentStorage?.setItem(key, 'shown'); } catch { /* storage denied */ }
    s.modeInvitation = {approach, objective, reason};
  }

  function dismissModeInvitation() {
    if (!s.modeInvitation) return;
    s.modeInvitation = null;
    emit();
  }

  function applySuggestion(next) {
    if (next && (typeof next.id !== 'string' || !Number.isSafeInteger(next.attempt)
        || !Object.hasOwn(SUGGESTION_PROGRESS, next.state))) return;
    const old = s.suggestion;
    if (!next || !old || next.id !== old.id || next.attempt > old.attempt
        || (next.attempt === old.attempt && SUGGESTION_PROGRESS[next.state] >= SUGGESTION_PROGRESS[old.state])) {
      s.suggestion = next;
    }
  }

  async function setTutorMode(mode) {
    if (disposed || !s.slot || s.readOnly || busy() || !TUTOR_MODES.includes(mode) || mode === s.tutorMode) return false;
    s.modeBusy = true;
    s.notice = '';
    emit();
    try {
      const result = await api.post(paths.tutorMode(courseId), {slot_key: s.slot, mode});
      if (disposed) return false;
      if (result?.mode !== mode) throw new ApiError('server', 'The mode was not confirmed.');
      applyTutorTurn(result);
      return true;
    } catch (err) {
      if (!disposed) s.notice = friendlyError(err, 'Your mode choice could not be saved. Try again.');
      return false;
    } finally {
      s.modeBusy = false;
      if (!disposed) emit();
    }
  }

  async function decideSuggestion(id, decision, {attempt, announce = true} = {}) {
    if (disposed || s.readOnly || !s.slot || !Number.isSafeInteger(attempt)
        || (announce && (id !== s.suggestion?.id || attempt !== s.suggestion.attempt || busy()))) return null;
    const generation = s.generation, slot = s.slot;
    if (announce) { s.suggestionBusy = true; s.suggestionError = ''; emit(); }
    try {
      const result = await api.post(paths.tutorSuggestion(courseId), {slot_key: slot, id, decision, attempt});
      if (disposed || s.generation !== generation) return null;
      if (result?.suggestion?.id !== id || !Number.isSafeInteger(result.suggestion.attempt) || typeof result.changed !== 'boolean') {
        throw new ApiError('server', 'The activity state was not confirmed.');
      }
      if (s.suggestion?.id === id) applySuggestion(result.suggestion);
      return result;
    } catch (err) {
      if (!disposed && s.generation === generation && s.suggestion?.id === id && s.suggestion.attempt === attempt) {
        s.suggestionError = friendlyError(err, 'The activity state could not be saved. Try again.');
      }
      return null;
    } finally {
      if (!disposed && s.generation === generation) {
        if (announce) s.suggestionBusy = false;
        emit();
      }
    }
  }

  return {
    state: () => s,
    canSend,
    canStop,
    busy,
    bind, poll, readEarlier, send, stop, reopen, startNew, rename, remove, loadModels, setModel, setEffort, setTutorMode,
    decideSuggestion, decideApproval, dismissModeInvitation,
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
    setDraft(text, {resource = s.resourceDraft} = {}) {
      if (!s.readOnly) { s.draft = String(text ?? ''); s.resourceDraft = !!s.draft && resource; saveDraft(); }
    },
    setOnDetail(fn) { currentOnDetail = fn; },
    setStorage(strg) {
      if (strg) {
        currentStorage = strg;
        if (!s.draft) {
          s.draft = readDraft(currentStorage, draftScope);
        }
      }
    },
    setActive(on) {
      active = !!on;
      if (active && s.phase === 'idle') bind();
      else schedule(active ? 0 : undefined);
    },
    retry() { if (s.phase === 'error') { s.phase = 'idle'; bind(requested); } else schedule(0); },
    refreshArtifacts,
    dispose() {
      disposed = true; win.clearTimeout(timer); win.clearTimeout(pushTimer); win.clearTimeout(stopTimer); listeners.clear();
      if (canListen) win.removeEventListener(SLOT_ACTIVITY_EVENT, onSlotActivity);
    },
  };
}

/** Sessions live per api object and course for the life of the page (C14). */
const REGISTRY = new WeakMap();
export function chatSession(api, courseId, options = {}) {
  let byCourse = REGISTRY.get(api);
  if (!byCourse) { byCourse = new Map(); REGISTRY.set(api, byCourse); }
  const scope = options.topicId ? `${courseId}:${options.topicId}` : courseId;
  const loc = options.guideLocation;
  const key = loc ? `${scope}:guide:${loc.unit}:${loc.section || ''}` : scope;
  let session = byCourse.get(key);
  if (!session) {
    session = createChatSession({api, courseId, ...options});
    byCourse.set(key, session);
  } else {
    if (typeof options.onDetail === 'function' && typeof session.setOnDetail === 'function') {
      session.setOnDetail(options.onDetail);
    }
    if (options.storage && typeof session.setStorage === 'function') {
      session.setStorage(options.storage);
    }
  }
  return session;
}
export function disposeChatSessions(api) {
  const byCourse = REGISTRY.get(api);
  if (!byCourse) return;
  for (const session of byCourse.values()) session.dispose();
  REGISTRY.delete(api);
}
