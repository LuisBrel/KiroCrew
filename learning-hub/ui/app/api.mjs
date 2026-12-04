/** The one path module (fixes U66): every route the GUI calls is built here, and ids
 * are validated and encoded in one place. Two bases exist on the host:
 *  - API_BASE: the permission-scoped App Kit API, proxied to backend/server.py dispatch
 *    (course records, study, and the F7 routes C1 serves).
 *  - GATEWAY_BASE: KiroCrew gateway route hooks (tutor resume/send, publication). */
export const API_BASE = '/apps/learning-hub/api';
export const GATEWAY_BASE = '/api/apps/learning-hub';
const SAFE_ID = /^[A-Za-z0-9][A-Za-z0-9._~-]{0,127}$/;
/** A tutor model id as the host lists it (no ':', so never auto:jev or provider::id). */
export const MODEL_ID = /^[A-Za-z0-9][A-Za-z0-9._/@+\[\]-]{0,127}$/;
/** A ROUTED model id the host serves beside the account's own: "<provider>::<model>"
 *  (e.g. deepseek::deepseek-flash, openrouter::deepseek/deepseek-v4-flash,
 *  qwen::qwen3.8-flash-next). The tutor picker must offer these too — they are the
 *  routes that do NOT spend the owner's Kiro allowance, and backend/isolation.py verify
 *  accepts any concrete id, qualified or not. */
export const ROUTED_MODEL_ID = /^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}::[A-Za-z0-9][A-Za-z0-9._/@+:\[\]-]{0,127}$/;
/** Whether the picker may offer *id*: a concrete account model or a routed one. */
export const isSelectableModelId = id => typeof id === 'string' && (MODEL_ID.test(id) || ROUTED_MODEL_ID.test(id));
const SAFE_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
const ACTIONS = new Set(['accept', 'dismiss']);

export class ApiError extends Error {
  constructor(kind, message, {status = 0, cause = null} = {}) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = status;
    if (cause) this.cause = cause;
  }
}

export function isSafeId(value) { return typeof value === 'string' && SAFE_ID.test(value); }

/** Validate and encode one path segment; a bad id never reaches the network. */
export function seg(value) {
  if (!isSafeId(value)) throw new ApiError('bad-id', 'That item cannot be opened.');
  return encodeURIComponent(value);
}

function query(params) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) if (v !== undefined && v !== null && v !== '') q.set(k, String(v));
  const s = q.toString();
  return s ? '?' + s : '';
}

const course = id => `${API_BASE}/courses/${seg(id)}`;

export const paths = Object.freeze({
  // Existing server.dispatch routes
  courses: () => `${API_BASE}/courses`,
  course,
  degree: () => `${API_BASE}/degree`,
  resume: id => `${course(id)}/resume`,
  sessions: id => `${course(id)}/sessions`,
  sessionTitle: (id, sessionId) => `${course(id)}/sessions/${seg(sessionId)}/title`,
  sessionDelete: (id, sessionId) => `${course(id)}/sessions/${seg(sessionId)}/delete`,
  checkpoint: id => `${course(id)}/checkpoint`,
  attempts: id => `${course(id)}/attempts`,
  confirmAttempt: (id, attemptId) => `${course(id)}/attempts/${seg(attemptId)}/confirm`,
  closeSession: id => `${course(id)}/close`,
  resolveReview: id => `${course(id)}/resolve-review`,
  artifactReviews: id => `${course(id)}/artifact-reviews`,
  artifactReview: (id, artifactId) => `${course(id)}/artifacts/${seg(artifactId)}/review`,
  source: (id, sourceId, {page = 1, offset = 0, limit = 4000} = {}) => `${course(id)}/sources/${seg(sourceId)}${query({page, offset, limit})}`,
  search: (id, q) => `${course(id)}/search${query({q})}`,
  media: id => `${course(id)}/media`,
  mediaJobs: id => `${course(id)}/media/jobs`,
  mediaVideo: (id, clipId) => `${course(id)}/media/${seg(clipId)}/video`,
  mediaReview: (id, clipId) => `${course(id)}/media/${seg(clipId)}/review`,
  mediaDelete: (id, clipId) => `${course(id)}/media/${seg(clipId)}/delete`,
  videoJobs: id => `${course(id)}/video-jobs`,
  videoJob: (id, jobId) => `${course(id)}/video-jobs/${seg(jobId)}`,
  studySummary: () => `${API_BASE}/study/summary`,
  degreeProgress: () => `${API_BASE}/study/degree`,
  germanB2: () => `${API_BASE}/study/german-b2`,
  studyTimer: () => `${API_BASE}/study/timer`,
  studyTimerAction: action => `${API_BASE}/study/timer/${seg(action)}`,
  studyPrefs: () => `${API_BASE}/study/prefs`,
  studyReflection: () => `${API_BASE}/study/reflection`,
  studyReminderHandoff: () => `${API_BASE}/study/reminder-handoff`,
  studyLoop: id => `${API_BASE}/study-loop/${seg(id)}`,
  studyLoopEvent: (id, loopId) => `${API_BASE}/study-loop/${seg(id)}/${seg(loopId)}/event`,
  // F7 routes (served by C1 through server.dispatch)
  outline: id => `${course(id)}/outline`,
  searchGuide: (id, q, limit = 12) => `${course(id)}/search-guide${query({q, limit})}`,
  projectStudio: id => `${course(id)}/project-studio`,
  studyListening: (id, sectionId, studioId) => `${course(id)}/study/${seg(sectionId)}/listening/${seg(studioId)}`,
  studyListeningResult: (id, sectionId, studioId) => `${course(id)}/study/${seg(sectionId)}/listening/${seg(studioId)}/results`,
  studySection: (id, sectionId) => `${course(id)}/study/${seg(sectionId)}`,
  render: () => `${API_BASE}/render`,
  weakAreas: id => `${course(id)}/weak-areas`,
  liveRecommendations: id => `${course(id)}/live-recommendations`,
  voiceSessions: id => `${course(id)}/voice-sessions`,
  ingestVoiceSession: id => `${course(id)}/voice-sessions/ingest`,
  proposals: () => `${API_BASE}/tutor/proposals`,
  proposal: (proposalId, action) => {
    if (!ACTIONS.has(action)) throw new ApiError('bad-id', 'That action is not available.');
    return `${API_BASE}/tutor/proposals/${seg(proposalId)}/${action}`;
  },
  practice: id => `${course(id)}/practice`,
  tenseContrast: (id, sectionId) => `${course(id)}/practice/tense-contrast${query({section_id: sectionId})}`,
  cardReview: cardId => `${API_BASE}/practice/cards/${seg(cardId)}/review`,
  assessmentGrade: () => `${API_BASE}/practice/assessments/grade`,
  mixedPractice: () => `${API_BASE}/practice/mixed`,
  examPlan: id => `${API_BASE}/practice/plan/${seg(id)}`,   // R17 K13 G8: GET the plan, POST {exam_date}
  stepsPractice: () => `${API_BASE}/practice/steps`,                       // R17 K11 G6
  stepAnswer: setId => `${API_BASE}/practice/steps/${seg(setId)}/answer`,  // R17 K11 G6
  contentBackends: () => `${API_BASE}/content/backends`,
  contentSettings: () => `${API_BASE}/content/settings`,
  contentPreviews: () => `${API_BASE}/content/previews`,
  contentPreview: previewId => `${API_BASE}/content/previews/${seg(previewId)}`,
  contentPreviewAudio: previewId => `${API_BASE}/content/previews/${seg(previewId)}/audio`,
  contentJobs: id => `${course(id)}/content/jobs`,
  contentJob: jobId => `${API_BASE}/content/jobs/${seg(jobId)}`,
  contentScript: (id, scriptId) => `${course(id)}/content/scripts/${seg(scriptId)}`,
  contentJobDelete: (id, jobId) => `${course(id)}/content/jobs/${seg(jobId)}/delete`,
  contentJobCaptions: (id, jobId) => `${course(id)}/content/jobs/${seg(jobId)}/captions`,
  content: id => `${course(id)}/content`,
  libraryResources: id => `${course(id)}/library-resources`,
  libraryResourceFile: (id, resourceId) => `${course(id)}/library-resources/${seg(resourceId)}/file`,
  libraryResourceDelete: (id, resourceId) => `${course(id)}/library-resources/${seg(resourceId)}/delete`,
  // Gateway route hooks
  tutorResume: id => `${GATEWAY_BASE}/tutor/${seg(id)}/resume`,
  tutorSend: id => `${GATEWAY_BASE}/tutor/${seg(id)}/send`,
  tutorAttachedImage: (id, slot, digest) => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot) || !/^[a-f0-9]{64}$/.test(digest)) {
      throw new ApiError('bad-id', 'That Tutor image cannot be opened.');
    }
    return `${GATEWAY_BASE}/tutor/${seg(id)}/image/${digest}${query({slot_key: slot})}`;
  },
  tutorMode: id => `${GATEWAY_BASE}/tutor/${seg(id)}/mode`,
  tutorSuggestion: id => `${GATEWAY_BASE}/tutor/${seg(id)}/suggestion`,
  tutorModel: id => `${GATEWAY_BASE}/tutor/${seg(id)}/model`,
  tutorModels: id => `${GATEWAY_BASE}/tutor/${seg(id)}/models`,
  tutorCreateDeck: id => `${GATEWAY_BASE}/tutor/${seg(id)}/create-deck`,
  tutorEffort: id => `${GATEWAY_BASE}/tutor/${seg(id)}/effort`,
  // The course's built Study_Guide.html, read-only (backend/gateway_routes.py:guide). The
  // preview frame and its save-to-device copy both come from this one response.
  guide: id => `${GATEWAY_BASE}/guide/${seg(id)}`,
  // Host routes the manifest grants (app.json permissions.api): the model list and the
  // per-session model switch (kiro_crew dashboard/routes/agents.py:33, routes/chat.py:87).
  models: () => '/api/models',
  chatMode: () => '/api/chat/mode',
  slotModel: slot => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor session cannot be changed.');
    return `/api/chat/slots/${encodeURIComponent(slot)}/model`;
  },
  slotEffort: slot => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor session cannot be changed.');
    return `/api/chat/slots/${encodeURIComponent(slot)}/reasoning-effort`;
  },
  slotCapabilities: slot => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor session cannot be read.');
    return `/api/chat/slots/${encodeURIComponent(slot)}/selection-capabilities`;
  },
  // Stop this conversation's running turn (R16 H1): kiro_crew dashboard/routes/chat.py:68 ->
  // chat_handlers.py:5167 api_chat_slot_stop, which lets an app stop only a slot it owns.
  slotStop: slot => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor reply cannot be stopped.');
    return `/api/chat/slots/${encodeURIComponent(slot)}/stop`;
  },
  // Resolve a pending tool approval on this conversation's own slot. The app echoes the
  // request the host projected (origin/request_id/request_mid) — it never invents one.
  slotApprove: slot => {
    if (typeof slot !== 'string' || !SAFE_SLOT.test(slot)) throw new ApiError('bad-id', 'That tutor request cannot be answered.');
    return `/api/chat/slots/${encodeURIComponent(slot)}/approve`;
  },
  publication: id => `${GATEWAY_BASE}/publication/${seg(id)}`,
  publicationProposals: id => `${GATEWAY_BASE}/publication/${seg(id)}/proposals`,
  publicationProposal: (id, hash) => `${GATEWAY_BASE}/publication/${seg(id)}/proposals/${seg(hash)}`,
  publicationApprove: (id, hash) => `${GATEWAY_BASE}/publication/${seg(id)}/proposals/${seg(hash)}/approve`,
  doneSections: id => `${course(id)}/done-sections`,
  examPrepOverview: id => `${course(id)}/exam-prep/overview`,
  examPrepReadiness: id => `${course(id)}/exam-prep/readiness`,
  bookingGate: id => `${course(id)}/booking-gate`,
  guidelinesStatus: () => `${API_BASE}/guidelines/status`,
  guidelineDetail: slug => `${API_BASE}/guidelines/${seg(slug)}`,
  guidelinesRefresh: () => `${API_BASE}/guidelines/refresh`,
  guidelinesImport: () => `${API_BASE}/guidelines/import`,
  nonExamModules: () => `${API_BASE}/non-exam/modules`,
  nonExamWorkspace: code => `${API_BASE}/non-exam/${seg(code)}`,
  nonExamMilestoneToggle: (code, id) => `${API_BASE}/non-exam/${seg(code)}/milestones/${seg(id)}/toggle`,
  nonExamChecklistToggle: (code, id) => `${API_BASE}/non-exam/${seg(code)}/checklist/${seg(id)}/toggle`,
  nonExamCheckDraft: code => `${API_BASE}/non-exam/${seg(code)}/check-draft`,
  nonExamRubric: code => `${API_BASE}/non-exam/${seg(code)}/rubric`,
  nonExamOralRehearsal: code => `${API_BASE}/non-exam/${seg(code)}/oral-rehearsals`,
  studyPlans: (options = {}) => `${API_BASE}/study-plans${query({course_id: options.courseId, limit: options.limit})}`,
  studyPlansBootstrap: () => `${API_BASE}/study-plans/bootstrap-bottlenecks`,
  studyPlanRebalance: id => `${API_BASE}/study-plans/${seg(id)}/rebalance`,
  examPrepQuestions: (id, {mode = 'all', unit = '', section = '', limit = 300} = {}) =>
    `${course(id)}/exam-prep/questions${query({mode, unit, section, limit})}`,
  examPrepRubric: (id, qid) => `${course(id)}/exam-prep/rubrics/${seg(qid)}`,
  examPrepMaterials: id => `${course(id)}/exam-prep/materials`,
  examPrepMaterialFile: (id, path) => `${course(id)}/exam-prep/materials/file${query({path})}`,
  unitSlides: (id, unit) => `${course(id)}/exam-prep/unit-slides/${seg(unit)}`,
  unitSlideFile: (id, unit, deck) => `${course(id)}/exam-prep/unit-slides/${seg(unit)}/${seg(deck)}`,
  examPrepPodcast: (id, epNum) => `${course(id)}/exam-prep/podcasts/${seg(String(epNum))}`,
  coachingState: (id, {sectionId = '', sessionId = '', mode = ''} = {}) =>
    `${course(id)}/coaching-state${query({section_id: sectionId, session_id: sessionId, mode})}`,
  coachingPlan: id => `${course(id)}/coaching-plan`,
  coachingSettings: () => `${API_BASE}/tutor/coaching-settings`,
  recordCheckAttempt: id => `${course(id)}/checks/attempt`,
  recordWorksheetRun: id => `${course(id)}/worksheet/run`,
  geminiLivePrompt: (id, {sectionId = '', topicId = ''} = {}) => `${course(id)}/gemini-live-prompt${query({section_id: sectionId, topic_id: topicId})}`,
  analyticsOverview: () => `${API_BASE}/analytics/overview`,
  bugReports: () => `${API_BASE}/bug-reports`,
  outreachStatus: () => `${API_BASE}/outreach/status`,
  outreachSettings: () => `${API_BASE}/outreach/settings`,
  outreachRemindersPreview: () => `${API_BASE}/outreach/reminders/preview`,
  outreachRemindersCommit: () => `${API_BASE}/outreach/reminders/commit`,
  outreachImessagePreview: () => `${API_BASE}/outreach/imessage/preview`,
  outreachImessageSend: () => `${API_BASE}/outreach/imessage/send`,
});

const MESSAGES = Object.freeze({
  offline: 'Learning Hub could not reach its server. Check that KiroCrew is running, then try again.',
  timeout: 'This is taking longer than it should. Try again in a moment.',
  'not-found': 'This could not be found. It may have been moved or removed.',
  denied: 'KiroCrew did not allow this request. Reopen Learning Hub from KiroCrew and try again.',
  'bad-id': 'That item cannot be opened.',
  server: 'Something went wrong on the Learning Hub server. Your progress is safe. Try again.',
});

/** Turn any transport failure into an ApiError with a kind; the raw text stays in cause. */
export function classify(err) {
  if (err instanceof ApiError) return err;
  const status = Number(err?.status ?? err?.response?.status ?? (String(err?.message || '').match(/\b([45]\d\d)\b/) || [])[1] ?? 0);
  let kind = 'server';
  if (status === 404) kind = 'not-found';
  else if (status === 401 || status === 403) kind = 'denied';
  else if (!status && (err?.name === 'TypeError' || /network|fetch|offline|unreachable/i.test(String(err?.message || '')))) kind = 'offline';
  return new ApiError(kind, MESSAGES[kind], {status, cause: err});
}

/** A sentence a learner can act on; never a raw server string, id or status code. */
/** The learner-facing sentence for *err*, or *fallback* when there is nothing specific to say.
 *
 * A classified kind -- offline, timeout, not-found, denied, bad-id -- knows more than the call site
 * does, so it wins. `server` is the one that only says "something went wrong", and there the
 * caller's own sentence for what it was doing is the more useful thing to show. A caller that passes
 * no fallback gets exactly the sentence it got before, which is every caller but the voice popup's.
 */
export function friendlyError(err, fallback) {
  const kind = classify(err).kind;
  return kind === 'server' ? (fallback || MESSAGES.server) : MESSAGES[kind];
}

/** Wrap the host transport ({get(path), post(path, body)}) with a timeout and error
 * classification, so no request can leave a view on a skeleton forever (U1). */
export function createApi(transport, {timeoutMs = 30000, win = globalThis} = {}) {
  function withTimeout(promise) {
    if (!(timeoutMs > 0)) return promise;
    let timer;
    const limit = new Promise((_, reject) => {
      timer = win.setTimeout(() => reject(new ApiError('timeout', MESSAGES.timeout)), timeoutMs);
    });
    return Promise.race([promise, limit]).finally(() => win.clearTimeout(timer));
  }
  async function request(method, path, body, init) {
    try {
      const call = method === 'GET' ? (init ? transport.get(path, init) : transport.get(path)) : transport.post(path, body ?? {});
      return await withTimeout(Promise.resolve(call));
    } catch (err) {
      if (init?.signal?.aborted) throw err;
      const classified = classify(err);
      try {
        const EventCtor = win?.CustomEvent || globalThis.CustomEvent;
        if (typeof win?.dispatchEvent === 'function' && EventCtor) win.dispatchEvent(new EventCtor('learning-hub:api-error', {detail: {
          method, path: String(path).split('?')[0].slice(0, 300), status: classified.status || 0,
          message: String(err?.message || classified.kind).slice(0, 300),
        }}));
      } catch { /* diagnostics must never change request behavior */ }
      throw classified;
    }
  }
  return {
    paths,
    get: (path, init) => request('GET', path, undefined, init),
    post: (path, body) => request('POST', path, body),
    courses: () => request('GET', paths.courses()),
    course: id => request('GET', paths.course(id)),
    outline: id => request('GET', paths.outline(id)),
    searchGuide: (id, q, limit = 12) => request('GET', paths.searchGuide(id, q, limit)),
    weakAreas: id => request('GET', paths.weakAreas(id)),
    liveRecommendations: id => request('GET', paths.liveRecommendations(id)),
    voiceSessions: id => request('GET', paths.voiceSessions(id)),
    ingestVoiceSession: (id, body) => request('POST', paths.ingestVoiceSession(id), body),
    render: body => request('POST', paths.render(), body),
  };
}

/* ----- Shaping server records for display: titles only, never raw ids ----- */
const ID_LIKE = /^[^\s]*[-_.:/][^\s]*$/;
const SLUG = /^[a-z][a-z0-9]*(?:[-_][a-z0-9]+)+$/;
const DONE = new Set(['done', 'complete', 'completed', 'mastered', 'passed']);

/** A readable title. Slug ids become words ("math-analysis" -> "Math analysis"); other
 * id-like strings ("P0.5") are replaced by the fallback. */
export function plainTitle(value, fallback) {
  const s = typeof value === 'string' ? value.replace(/\s+/g, ' ').trim() : '';
  if (!s) return fallback;
  if (SLUG.test(s)) { const words = s.replace(/[-_]+/g, ' '); return words[0].toUpperCase() + words.slice(1); }
  if (ID_LIKE.test(s) && /\d/.test(s)) return fallback;
  return s;
}

function isDone(item) {
  if (!item || typeof item !== 'object') return false;
  if (item.done === true || item.complete === true) return true;
  if (typeof item.progress === 'number' && item.progress >= 1) return true;
  return DONE.has(String(item.status || '').toLowerCase());
}

/** A course id as words, for a catalog row with no title ("german" -> "German"). */
export function humanizeId(id) {
  if (typeof id !== 'string' || !/^[a-z][a-z-_]*$/i.test(id)) return null;
  const words = id.replace(/[-_]+/g, ' ').trim();
  return words ? words[0].toUpperCase() + words.slice(1) : null;
}

export function normalizeCourses(raw) {
  const rows = Array.isArray(raw?.courses) ? raw.courses : Array.isArray(raw) ? raw : [];
  return rows.filter(r => r && isSafeId(r.id ?? r.course_id)).map((r, i) => {
    const id = r.id ?? r.course_id;
    const item = {id, title: plainTitle(r.title || r.name, humanizeId(id) || `Course ${i + 1}`),
      weekMinutes: r.study?.this_week_minutes ?? null};
    if (typeof r.sections_total === 'number') item.sectionsTotal = r.sections_total;
    if (typeof r.sections_done === 'number') item.sectionsDone = r.sections_done;
    if (typeof r.status === 'string' && r.status) item.status = r.status;
    if (typeof r.degree_status === 'string' && r.degree_status) item.degreeStatus = r.degree_status;
    if (typeof r.degree_grade === 'string' && r.degree_grade) item.degreeGrade = r.degree_grade;
    if (typeof r.degree_score === 'string' && r.degree_score) item.degreeScore = r.degree_score;
    if (typeof r.degree_completed_at === 'string' && r.degree_completed_at) item.degreeCompletedAt = r.degree_completed_at;
    if (typeof r.degree_module_title === 'string' && r.degree_module_title) item.degreeModuleTitle = r.degree_module_title;
    return item;
  });
}

/** F7 GET /courses/<id>/outline -> {units: [{id, title, sections: [{id, title, done, priority, number?}]}]}.
 * priority is the contract's own label ('' when absent); number only when the outline serves one (for G3). */
const servedNumber = n => (typeof n === 'number' && Number.isFinite(n)) || (typeof n === 'string' && n.trim() !== '');

export function normalizeOutline(raw) {
  const src = raw?.outline && typeof raw.outline === 'object' ? raw.outline : raw;
  const units = (Array.isArray(src?.units) ? src.units : []).filter(u => u && isSafeId(u.id)).map((u, i) => ({
    id: u.id, title: plainTitle(u.title, `Unit ${i + 1}`),
    ...(servedNumber(u.number) ? {number: Number(u.number)} : {}),
    sections: (Array.isArray(u.sections) ? u.sections : []).filter(s => s && isSafeId(s.id))
      .map((s, j) => ({id: s.id, title: plainTitle(s.title, `Section ${j + 1}`), done: isDone(s),
        priority: String(s.priority || ''), ...(servedNumber(s.number) ? {number: String(s.number).trim()} : {})})),
  })).filter(u => u.sections.length);
  return units.length ? {units, source: 'outline'} : null;
}

/** Until C1 serves the outline, build the same shape from the course record's topics:
 * kind "unit" topics become units, their children (parent_id) become sections. */
export function outlineFromTopics(detail) {
  const states = detail?.topics && typeof detail.topics === 'object' && !Array.isArray(detail.topics) ? detail.topics : {};
  const catalog = Array.isArray(detail?.course?.topics) ? detail.course.topics : [];
  const order = catalog.length ? catalog.map(t => t && t.id).filter(Boolean) : Object.keys(states);
  const topics = order.filter(isSafeId).map(id => ({...(catalog.find(t => t && t.id === id) || {}), ...(states[id] || {}), id}));
  const units = topics.filter(t => t.kind === 'unit');
  const section = (t, j) => ({id: t.id, title: plainTitle(t.title || t.label, `Section ${j + 1}`), done: isDone(t)});
  let out = units.map((u, i) => ({id: u.id, title: plainTitle(u.title || u.label, `Unit ${i + 1}`),
    sections: topics.filter(t => t.parent_id === u.id).map(section)}));
  out = out.map(u => (u.sections.length ? u : {...u, sections: [section(topics.find(t => t.id === u.id), 0)]}));
  const placed = new Set(out.flatMap(u => [u.id, ...u.sections.map(s => s.id)]));
  const rest = topics.filter(t => !placed.has(t.id));
  if (rest.length) out.push({id: out.length ? 'more-topics' : 'all-topics', title: out.length ? 'More topics' : 'All topics', sections: rest.map(section)});
  return out.length ? {units: out, source: 'topics'} : null;
}

/** Something on this topic to act on now even when its score is low (B1's proposal triggers). */
function actionable(signals) {
  if (!signals || typeof signals !== 'object') return false;
  return ['overdue_reviews', 'misconceptions', 'due_cards', 'repeat_misses'].some(k => Array.isArray(signals[k]) ? signals[k].length > 0 : Number(signals[k]) > 0);
}

/** F7 GET /courses/<id>/weak-areas, read tolerantly: B1 owns the exact record. A topic B1 did not rank
 * (on track) is a weak spot only when there is something to act on: it used to be listed for any score above 0,
 * and low confidence defaults to 50%, so nearly every touched topic showed as weak (R17 K5). */
export function normalizeWeakAreas(raw) {
  const rows = Array.isArray(raw) ? raw : (raw?.topics || raw?.items || raw?.weak_areas || []);
  const list = (Array.isArray(rows) ? rows : []).filter(r => r && typeof r === 'object');
  const insufficient = list.filter(r => /insufficient/i.test(String(r.label || r.status || ''))).length;
  const weak = list.filter(r => !/insufficient/i.test(String(r.label || r.status || '')) && Number(r.score) > 0)
    .filter(r => r.ranked !== false || actionable(r.signals))
    .sort((a, b) => Number(b.score) - Number(a.score))
    .map((r, i) => ({title: plainTitle(r.title || r.topic_title, `Topic ${i + 1}`), topicId: isSafeId(r.topic_id) ? r.topic_id : null,
      named: !!plainTitle(r.title || r.topic_title, ''),
      why: Array.isArray(r.why) ? r.why.filter(w => typeof w === 'string').join('; ') : (typeof r.why === 'string' ? r.why : '')}));
  return {weak, insufficient, total: list.length};
}
