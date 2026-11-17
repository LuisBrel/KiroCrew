/** Tutor chat model (PLAN B4; a3 C11, C13, C14, C26, C17). Framework-free; the tutor
 * view (views/tutor.mjs) draws it. One session per course is kept for the life of the
 * page, so a draft, an unconfirmed delivery and the transcript survive switching views
 * and courses (C14). A poll that began before a send can never undo that send (C13).
 * The scroll follower keeps the newest turn in view unless the learner scrolled up
 * (C11). When a turn ends, artifacts the tutor made during it are attached after the
 * reply (C26). Routes: api.mjs paths for the app and gateway; the host slot read below. */
import {paths, friendlyError, ApiError, isSafeId, isSelectableModelId, ROUTED_MODEL_ID} from './api.mjs';

/** The native slot read the SDK's own embed uses (host route, not an app route). */
export const SLOT_PATH = '/api/chat/slots/';
export const TRANSCRIPT_LIMIT = 200;
export const POLL_ACTIVE_MS = 1500;
export const POLL_IDLE_MS = 5000;
export const FOLLOW_SLACK_PX = 48;
/** Host push (R15 G7): ui/index.mjs turns the SDK's chat_chunk / chat_done for this app's own slots
 * into this window event, carrying the slot id ONLY (never reply text). A session that owns that slot
 * brings its next slot read forward; what is shown still comes only from that read. */
export const SLOT_ACTIVITY_EVENT = 'learning-hub:slot-activity';
export const PUSH_MIN_GAP_MS = 250;
/** Tutor modes for one learner message (R17 K9, G2; backend/tutor_modes.py MODES). 'default' goes
 * on the wire as no mode at all, so a normal turn is sent exactly as before. */
export const TUTOR_MODES = Object.freeze(['default', 'debate']);
/** Thinking effort levels supported by KiroCrew (kiro_crew/effort.py EFFORT_LEVELS). */
export const EFFORT_LEVELS = Object.freeze(['low', 'medium', 'high', 'xhigh', 'max']);
export const EFFORT_LABELS = Object.freeze({
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  xhigh: 'Extra high',
  max: 'Max',
});

/** Whether a model supports thinking effort (mirrors kiro_crew/effort.py::model_supports_effort
 * plus any explicit capabilities advertised on GET /api/models rows). */
export function modelSupportsEffort(modelId, modelRow = null) {
  if (!modelId || typeof modelId !== 'string') return false;
  const low = modelId.trim().toLowerCase();
  if (!low || low === 'auto') return false;
  if (modelRow && typeof modelRow === 'object') {
    if (typeof modelRow.supportsEffort === 'boolean') return modelRow.supportsEffort;
    if (typeof modelRow.supports_effort === 'boolean') return modelRow.supports_effort;
    if (Array.isArray(modelRow.effortLevels) && modelRow.effortLevels.length > 0) return true;
    if (Array.isArray(modelRow.effort_levels) && modelRow.effort_levels.length > 0) return true;
  }
  if (low.includes('haiku')) return false;
  const bare = low.includes('::') ? low.split('::', 2)[1] : low;
  if (bare.includes('flash')) return false;
  return ['opus', 'sonnet', 'fable', 'gpt', 'o1', 'o3', 'o4', 'reasoner', 'r1', 'qwq', 'thinking', 'model-deep', 'model-default']
    .some(tok => bare.includes(tok));
}

/** Recommended default thinking effort for a model (mirrors kiro_crew/effort.py guidance:
 * xhigh for Opus/Fable, high for Sonnet/GPT). */
export function defaultEffortForModel(modelId, modelRow = null, fallback = '') {
  const fb = typeof fallback === 'string' ? fallback.trim().toLowerCase() : '';
  if (fb && EFFORT_LEVELS.includes(fb)) return fb;
  const rowDef = typeof (modelRow?.defaultEffort || modelRow?.default_effort) === 'string'
    ? String(modelRow.defaultEffort || modelRow.default_effort).trim().toLowerCase() : '';
  if (rowDef && EFFORT_LEVELS.includes(rowDef)) return rowDef;
  const low = String(modelId || '').toLowerCase();
  if (low.includes('opus') || low.includes('fable')) return 'xhigh';
  if (low.includes('sonnet') || low.includes('gpt') || low.includes('o1') || low.includes('o3') || low.includes('o4') || low.includes('deep')) return 'high';
  return 'medium';
}

/** Supported thinking effort levels for *modelId* from KiroCrew's model row or session levels. */
export function modelEffortLevels(modelId, modelRow = null, sessionLevels = null) {
  if (!modelSupportsEffort(modelId, modelRow)) return [];
  const rowLevels = modelRow?.effortLevels || modelRow?.effort_levels || modelRow?.supported_effort_levels;
  if (Array.isArray(rowLevels) && rowLevels.length) {
    const valid = rowLevels.map(v => String(v || '').trim().toLowerCase()).filter(v => EFFORT_LEVELS.includes(v));
    if (valid.length) return valid;
  }
  if (Array.isArray(sessionLevels) && sessionLevels.length) {
    const valid = sessionLevels.map(v => String(v || '').trim().toLowerCase()).filter(v => EFFORT_LEVELS.includes(v));
    if (valid.length) return valid;
  }
  return EFFORT_LEVELS.slice();
}
const SAFE_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
export const SPEAKERS = Object.freeze({user: 'You', assistant: 'Tutor', streaming: 'Tutor'});
const NON_MESSAGES = new Set(['done', 'queue']);
const DRAFT_KEY = 'learning-hub:tutor-draft:v1:';

export function slotPath(slot) {
  if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor session cannot be opened.');
  return `${SLOT_PATH}${encodeURIComponent(slot)}?limit=${TRANSCRIPT_LIMIT}`;
}

/** Message content as text: strings as-is, structured parts joined (C17). */
export function contentText(content) {
  if (typeof content === 'string') return content;
  if (Array.isArray(content)) return content.map(p => (typeof p === 'string' ? p : (p && typeof p.text === 'string' ? p.text : ''))).join('');
  return '';
}

/** Wire rows -> displayable rows. Speaker rows keep their text; other roles become steps.
 * A host stop card (role system, meta.kind 'stop_event'; chat_handlers.py _open_stop_event_card)
 * becomes one 'stopped' row, and the reply it cut short is marked stopped (R16 H1). */
export function normalizeRows(data) {
  const rows = Array.isArray(data?.messages) ? data.messages : [];
  const out = [];
  for (const m of rows) {
    if (!m || typeof m !== 'object' || NON_MESSAGES.has(String(m.role || ''))) continue;
    const seq = Number.isFinite(m.seq) ? m.seq : null;
    if (isStopRow(m)) {
      let marked = false;
      for (let i = out.length - 1; i >= 0 && out[i].role !== 'user'; i -= 1) {
        if (out[i].role === 'assistant' || out[i].role === 'streaming') { out[i].stopped = true; marked = true; break; }
      }
      out.push({role: 'stopped', content: marked ? 'stopped-reply' : 'stopped-early', seq, cls: ''});
      continue;
    }
    const row = {role: String(m.role || 'step'), content: contentText(m.content), seq, cls: m.cls || ''};
    if (row.content.trim().length > 0) out.push(row);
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
  if (users.length <= pending.baseline) return false;
  const want = norm(pending.content);
  return users.slice(pending.baseline).some(u => norm(u.content) === want || norm(u.content).endsWith(want));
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
  const after = tail.filter(r => SPEAKERS[r.role]);
  return after.length > 0 && after[after.length - 1].role === 'assistant';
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
    const key = r.pending ? `p-${r.id}` : (r.seq !== null && r.seq !== undefined ? `s-${r.seq}` : `i-${i}-${offset}`);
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
  'close_learning_session', 'content_job_status', 'get_course_outline', 'get_weak_areas',
  'link_variant', 'list_course_videos', 'read_course_source', 'record_attempt',
  'request_content', 'request_video', 'resume_learning', 'save_checkpoint',
  'save_content_script', 'save_practice_set', 'save_teaching_artifact',
  'search_course_sources', 'start_learning_session', 'video_job_status',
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
    if (typeof r.supports_effort === 'boolean') entry.supportsEffort = r.supports_effort;
    else if (typeof r.supportsEffort === 'boolean') entry.supportsEffort = r.supportsEffort;
    const rawLevels = r.effort_levels || r.supported_effort_levels || r.effortLevels;
    if (Array.isArray(rawLevels) && rawLevels.length) {
      const levels = rawLevels.map(x => String(x || '').trim().toLowerCase()).filter(x => EFFORT_LEVELS.includes(x));
      if (levels.length) entry.effortLevels = levels;
    }
    const rawDef = r.default_effort || r.reasoning_effort || r.defaultEffort;
    if (typeof rawDef === 'string' && EFFORT_LEVELS.includes(rawDef.trim().toLowerCase())) {
      entry.defaultEffort = rawDef.trim().toLowerCase();
    }
    out.push(entry);
  }
  // Routed routes first: they are the ones that do not spend the owner's Kiro allowance,
  // so they are what a learner should reach for. The account's own models keep their order.
  return out.slice().sort((a, b) => (b.routed ? 1 : 0) - (a.routed ? 1 : 0));
}

/** Past tutor conversations in a course record (sessions bound to a tutor slot), newest
 * first. Only titles and dates are kept for display; ids stay internal. */
export function historyFrom(detail) {
  const rows = Array.isArray(detail?.sessions) ? detail.sessions : [];
  const topics = detail?.topics && typeof detail.topics === 'object' ? detail.topics : {};
  const catalog = Array.isArray(detail?.course?.topics) ? detail.course.topics : [];
  const text = v => (typeof v === 'string' ? v.replace(/\s+/g, ' ').trim() : '');
  const topicTitle = id => text(topics[id]?.title) || text(catalog.find(t => t && t.id === id)?.title);
  return rows.filter(x => x && isSafeId(x.id) && typeof x.slot_key === 'string' && x.slot_key)
    .map(x => ({id: x.id, topic: topicTitle(x.topic_id), started: text(x.started_at), ended: text(x.ended_at)}))
    .sort((a, b) => b.started.localeCompare(a.started));
}

/** One course's tutor session: bind, poll, send, drafts, delivery lock, artifacts. */
export function createChatSession({api, courseId, win = globalThis, storage = null, now = () => Date.now(), onDetail = null}) {
  let currentStorage = storage || (win ? (() => { try { return win.localStorage || null; } catch { return null; } })() : null);
  let currentOnDetail = onDetail;
  const s = {courseId, phase: 'idle', error: '', slot: null, sessionId: null, rows: [], running: false, pending: [],
    awaiting: false, awaitSince: 0, sending: false, lock: null, notice: '', draft: readDraft(currentStorage, courseId),
    everRead: false, readError: '', known: null, inline: [], reading: false,
    model: null, defaultModel: null, models: [], modelsState: 'idle', modelBusy: false,
    reasoningEffort: '', defaultEffort: '', effortLevels: EFFORT_LEVELS.slice(), effortBusy: false,
    history: [], generation: 0,
    stopping: false, stoppedTurn: false, tutorMode: 'default', approval: null, approvalBusy: false,
    autoApproved: new Set(), resolvedApprovals: new Set()};
  const listeners = new Set();
  let epoch = 0, timer = 0, active = false, disposed = false, nextId = 0, pushTimer = 0, lastPush = -Infinity, stopTimer = 0;
  const emit = () => { for (const fn of Array.from(listeners)) { try { fn(s); } catch (e) { queueMicrotask(() => { throw e; }); } } };

  function canSend() {
    return s.phase === 'ready' && s.everRead && !s.awaiting && !s.lock && !s.sending && !s.readError && !s.modelBusy && !s.effortBusy;
  }
  const busy = () => s.awaiting || s.sending || !!s.lock || s.running || s.modelBusy || s.effortBusy;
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
    rows = settleStopped(rows, running);
    s.pending = mergeTranscript(rows, s.pending).waiting;
    s.rows = rows; s.running = running; s.everRead = true;
    if (data && typeof data.reasoning_effort === 'string' && !s.effortBusy) {
      const slotEffort = data.reasoning_effort.trim().toLowerCase();
      if (!slotEffort || EFFORT_LEVELS.includes(slotEffort)) s.reasoningEffort = slotEffort;
    }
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
        queueMicrotask(() => { decideApproval('approved').catch(() => {}); });
      }
    }
    if (s.lock) {
      if (isDelivered(rows, s.lock)) {
        s.awaiting = true; s.awaitSince = now(); s.draft = '';
        s.notice = 'Your message reached the tutor.';
      } else s.notice = 'Your message did not reach the tutor. It is still in the box below; send it again when you are ready.';
      s.lock = null;
      writeDraft(currentStorage, courseId, s.draft);
    }
    let ended = false;
    if (s.awaiting && !s.pending.length && turnFinished(rows, running)) {
      s.awaiting = false; ended = true;
      s.stoppedTurn = turnStopped(rows);
      s.notice = s.stoppedTurn ? 'You stopped the reply. What the tutor had written so far is kept above.'
        : (s.stopping ? 'The tutor had already finished its reply.' : '');
    } else if (s.awaiting && !running && !s.pending.length && now() - s.awaitSince > MAX_WAIT_MS) {
      s.awaiting = false;
      s.notice = 'The tutor has not answered yet. You can send another message.';
    }
    if (!s.awaiting && !running && s.stopping) { s.stopping = false; win.clearTimeout(stopTimer); }
    if (ended) refreshArtifacts(false);
  }

  async function poll() {
    if (!s.slot || s.reading || disposed) return;
    const mine = epoch;
    s.reading = true;
    try {
      let data = await api.get(slotPath(s.slot));
      // KiroCrew's individual slot read carries the transcript and running state;
      // its slot-list projection carries pending tool approval. Merge the latter
      // only while a turn can be waiting so idle polling keeps its smaller wire cost.
      if (!s.everRead || s.awaiting || s.running || data?.running || s.approval) {
        try {
          const rows = await api.get('/api/chat/slots');
          const row = Array.isArray(rows) ? rows.find(item => item && item.key === s.slot) : null;
          if (row) data = {...data, pending_approval: row.pending_approval,
            pending_approval_info: row.pending_approval_info};
        } catch { /* the transcript read still remains usable */ }
      }
      if (disposed || mine !== epoch) return; // began before a send: stale, never applied (C13)
      apply(normalizeRows(data), !!data?.running, data);
      s.readError = '';
    } catch (err) {
      if (mine === epoch) s.readError = 'The conversation could not be read just now. It will retry by itself.';
    } finally {
      s.reading = false;
      if (!disposed) { emit(); if (mine !== epoch) schedule(0); }
    }
  }

  /** A push for this session's own slot: one read in flight, at most one per PUSH_MIN_GAP_MS. Events
   * for another slot, or with anything but a slot id string, are ignored. Polling is unchanged. */
  function pushRead() {
    pushTimer = 0;
    if (disposed || !s.slot) return;
    if (s.reading) { pushTimer = win.setTimeout(pushRead, PUSH_MIN_GAP_MS); return; }
    lastPush = now();
    poll();
  }
  function onSlotActivity(ev) {
    const slot = ev && ev.detail ? ev.detail.slot : null;
    if (disposed || !s.slot || typeof slot !== 'string' || slot !== s.slot || pushTimer) return;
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

  async function bind(wanted = null) {
    if (s.phase === 'binding' || s.phase === 'ready' || disposed) return;
    s.phase = 'binding'; s.error = ''; emit();
    try {
      const app = await api.post(paths.resume(courseId), wanted ? {mode: 'learn', session_id: wanted} : {mode: 'learn'});
      const body = app && typeof app.session_id === 'string' ? {session_id: app.session_id} : {};
      const t = await api.post(paths.tutorResume(courseId), body);
      if (!t || typeof t.slot_key !== 'string') throw new ApiError('server', 'The tutor did not answer.');
      slotPath(t.slot_key);
      if (disposed) return;
      s.slot = t.slot_key; s.sessionId = typeof t.session_id === 'string' ? t.session_id : (body.session_id || null);
      // The gateway names the model this course's tutor runs (R15 G4); older gateways do not.
      s.model = typeof t.model === 'string' && t.model ? t.model : null;
      s.defaultModel = typeof t.default_model === 'string' && t.default_model ? t.default_model : s.model;
      s.reasoningEffort = typeof t.reasoning_effort === 'string' && EFFORT_LEVELS.includes(t.reasoning_effort.trim().toLowerCase())
        ? t.reasoning_effort.trim().toLowerCase() : '';
      s.defaultEffort = typeof t.default_reasoning_effort === 'string' && EFFORT_LEVELS.includes(t.default_reasoning_effort.trim().toLowerCase())
        ? t.default_reasoning_effort.trim().toLowerCase() : '';
      s.effortLevels = Array.isArray(t.effort_levels) && t.effort_levels.length
        ? t.effort_levels.map(x => String(x || '').trim().toLowerCase()).filter(x => EFFORT_LEVELS.includes(x))
        : EFFORT_LEVELS.slice();
      s.phase = 'ready'; emit();
      if (s.model) loadModels();
      await refreshArtifacts(true);
      await poll();
    } catch (err) {
      if (disposed) return;
      s.phase = 'error'; s.error = tutorError(err); emit();
    }
    schedule();
  }

  /** opts.mode: one of TUTOR_MODES for this message only (the learner's own composer send);
   * add-on sends pass none, so a resource request is never framed as a debate (R17 K9). */
  async function send(text, opts = {}) {
    const message = String(text ?? '').trim();
    const mode = opts && TUTOR_MODES.includes(opts.mode) && opts.mode !== 'default' ? opts.mode : null;
    if (!message || !canSend()) return false;
    const p = {id: (nextId += 1), content: message, baseline: s.rows.filter(r => r.role === 'user').length};
    epoch += 1; // any read already in flight began before this send
    s.pending.push(p); s.awaiting = true; s.awaitSince = now(); s.sending = true; s.notice = ''; s.stoppedTurn = false;
    s.draft = ''; writeDraft(currentStorage, courseId, '');
    emit();
    // true only when the send was accepted: Create (tutor-create.mjs) trusts it to say "your tutor is
    // writing it", and a refused send used to read as sent, so a card waited 20 minutes (R17 K5).
    let delivered = false;
    try {
      await api.post(paths.tutorSend(courseId), mode ? {message, slot_key: s.slot, mode} : {message, slot_key: s.slot});
      s.sending = false;
      s.notice = 'Sent. The tutor is answering.';
      delivered = true;
    } catch (err) {
      s.sending = false;
      s.pending = s.pending.filter(x => x !== p);
      s.draft = message;
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      if (status >= 400 && status < 500) {
        s.awaiting = false;
        s.notice = status === 409 ? 'The tutor is still answering your last message. Wait a moment, then send this one.' : friendlyError(err);
      } else {
        // The server may have stored the message before failing: check before any retry.
        s.awaiting = false;
        s.lock = {...p};
        epoch += 1;
        s.notice = 'Delivery not confirmed. Checking the conversation before you can send again.';
      }
      writeDraft(currentStorage, courseId, s.draft);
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
  async function reopen(sessionId) {
    if (!isSafeId(sessionId) || disposed || s.phase === 'binding' || busy()) return false;
    epoch += 1; // any read of the old conversation is now stale
    win.clearTimeout(timer);
    Object.assign(s, {phase: 'idle', error: '', slot: null, sessionId: null, rows: [], pending: [], running: false,
      awaiting: false, lock: null, notice: '', everRead: false, readError: '', known: null, inline: [],
      model: null, defaultModel: null, reasoningEffort: '', defaultEffort: '', effortBusy: false,
      stopping: false, stoppedTurn: false, tutorMode: 'default', approval: null, approvalBusy: false,
      generation: s.generation + 1});
    win.clearTimeout(stopTimer);
    emit();
    await bind(sessionId);
    return s.phase === 'ready';
  }

  /** Start a fresh conversation on the course's current topic, then open it. */
  async function startNew() {
    if (disposed || s.phase === 'binding' || busy()) return false;
    try {
      const detail = await api.course(courseId);
      const topic = detail?.progress?.active_topic_id || detail?.course?.topics?.[0]?.id;
      if (!isSafeId(topic)) { s.notice = 'This course has no current topic yet, so a new conversation cannot start.'; emit(); return false; }
      const out = await api.post(paths.sessions(courseId), {topic_id: topic, title: 'Tutor conversation'});
      if (!isSafeId(out?.session?.id)) throw new ApiError('server', 'No conversation was started.');
      return reopen(out.session.id);
    } catch (err) { s.notice = friendlyError(err); emit(); return false; }
  }

  /** The models KiroCrew offers (host GET /api/models), read when the picker is opened. */
  async function loadModels() {
    if (!s.model || s.modelsState === 'loading' || s.modelsState === 'ready' || disposed) return;
    s.modelsState = 'loading'; emit();
    try {
      s.models = normalizeModels(await api.get(paths.models()));
      s.modelsState = s.models.length ? 'ready' : 'unavailable';
    } catch { s.modelsState = 'unavailable'; }
    emit();
  }

  const labelFor = id => (s.models.find(m => m.id === id) || {}).label || id;

  /** Switch THIS conversation's session through the host (the dashboard's own authenticated
   * transport; the app holds no credential), then record the pick for this slot only. Only a
   * model in the host's latest GET /api/models answer, or the course default, can be chosen. */
  async function setModel(choice) {
    const target = choice || s.defaultModel;
    if (s.phase !== 'ready' || !s.slot || !s.model || !target || target === s.model || busy()) return false;
    const listed = s.modelsState === 'ready' && s.models.some(m => m.id === target);
    if (target !== s.defaultModel && !(listed && isSelectableModelId(target))) return false;
    const before = s.model;
    s.modelBusy = true; s.notice = ''; emit();
    try {
      await api.post(paths.slotModel(s.slot), {model: target});
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      s.modelBusy = false;
      s.notice = status === 409 ? 'The tutor is still answering. Change the model when it has finished.'
        : status === 400 ? 'KiroCrew does not accept that model for this tutor. Pick another one.' : friendlyError(err);
      emit();
      return false;
    }
    try {
      await api.post(paths.tutorModel(courseId), {slot_key: s.slot, model: target === s.defaultModel ? null : target});
      s.model = target;
      const targetRow = s.models.find(m => m.id === target) || null;
      if (!modelSupportsEffort(target, targetRow)) {
        s.reasoningEffort = '';
      } else {
        const validLevels = modelEffortLevels(target, targetRow, s.effortLevels);
        if (s.reasoningEffort && !validLevels.includes(s.reasoningEffort)) s.reasoningEffort = '';
      }
      s.notice = `The tutor now answers with ${labelFor(target)}.`;
    } catch {
      try { await api.post(paths.slotModel(s.slot), {model: before}); } catch { /* the next resume restores it */ }
      s.notice = `The change could not be saved for this course, so the tutor stays on ${labelFor(before)}.`;
    }
    s.modelBusy = false;
    emit();
    return s.model === target;
  }

  /** Switch THIS conversation's thinking effort (reasoning_effort) through the host's own
   * POST /api/chat/slots/{slot}/reasoning-effort endpoint and persist it for this course slot. */
  async function setEffort(choice) {
    const raw = typeof choice === 'string' ? choice.trim().toLowerCase() : '';
    const target = raw && EFFORT_LEVELS.includes(raw) ? raw : '';
    if (s.phase !== 'ready' || !s.slot || !s.model || target === (s.reasoningEffort || '') || busy()) return false;
    const row = s.models.find(m => m.id === s.model) || null;
    if (!modelSupportsEffort(s.model, row)) return false;
    const allowed = modelEffortLevels(s.model, row, s.effortLevels);
    if (target && !allowed.includes(target)) return false;
    const before = s.reasoningEffort || '';
    s.effortBusy = true; s.notice = ''; emit();
    try {
      const out = await api.post(paths.slotEffort(s.slot), {reasoning_effort: target});
      if (out && out.ok === false) throw new ApiError('server', out.error || 'Thinking effort could not be changed.');
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      s.effortBusy = false;
      s.notice = status === 409 ? 'The tutor is still answering. Change thinking effort when it has finished.'
        : status === 400 ? 'KiroCrew does not accept that thinking effort for this model.' : friendlyError(err);
      emit();
      return false;
    }
    try {
      await api.post(paths.tutorEffort(courseId), {slot_key: s.slot, reasoning_effort: target || null});
    } catch (err) {
      const status = Number(err?.status ?? err?.cause?.status) || 0;
      if (status !== 404) {
        try { await api.post(paths.slotEffort(s.slot), {reasoning_effort: before}); } catch { /* ignore */ }
        s.effortBusy = false;
        s.notice = 'Thinking effort could not be saved for this course.';
        emit();
        return false;
      }
    }
    s.reasoningEffort = target;
    const rec = defaultEffortForModel(s.model, row, s.defaultEffort);
    const word = target ? (EFFORT_LABELS[target] || target) : `Default (${EFFORT_LABELS[rec] || rec})`;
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
    }
    s.approvalBusy = false; emit();
    return true;
  }

  /** The learner's mode for their next messages (R17 K9): kept for the life of the page. */
  function setTutorMode(mode) {
    if (disposed || !TUTOR_MODES.includes(mode) || mode === s.tutorMode) return false;
    s.tutorMode = mode;
    s.notice = mode === 'debate'
      ? 'Debate is on: the tutor takes a side on your next message, you argue back, and it judges your reasoning.'
      : 'Back to normal: the tutor explains and answers.';
    emit();
    return true;
  }

  return {
    state: () => s,
    canSend,
    canStop,
    busy,
    bind, poll, send, stop, reopen, startNew, loadModels, setModel, setEffort, setTutorMode, decideApproval,
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
    setDraft(text) { s.draft = String(text ?? ''); writeDraft(currentStorage, courseId, s.draft); },
    setOnDetail(fn) { currentOnDetail = fn; },
    setStorage(strg) {
      if (strg) {
        currentStorage = strg;
        if (!s.draft) {
          s.draft = readDraft(currentStorage, courseId);
        }
      }
    },
    setActive(on) {
      active = !!on;
      if (active && s.phase === 'idle') bind();
      else schedule(active ? 0 : undefined);
    },
    retry() { if (s.phase === 'error') { s.phase = 'idle'; bind(); } else schedule(0); },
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
  let session = byCourse.get(courseId);
  if (!session) {
    session = createChatSession({api, courseId, ...options});
    byCourse.set(courseId, session);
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
