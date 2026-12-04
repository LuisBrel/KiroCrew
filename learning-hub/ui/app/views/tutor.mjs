/** Tutor chat (PLAN B4, R15 G4, R16 H1; a3 C1, C2, C11, C13, C14, C26, C37). The transcript,
 * drafts and delivery state live in chat.mjs sessions, one per course, so nothing is lost
 * when the learner switches views or courses. Tutor replies render through the one server
 * renderer the guide uses (math as MathML, tables, highlighted code with a Copy button,
 * diagrams drawn by the guide's SVG engine); the learner's own words stay plain text.
 * R16 H1: a KiroCrew-style composer bar (composer.mjs): the box grows with its text, Enter
 * sends, Shift+Enter breaks the line, and Send becomes Stop while the tutor's turn runs.
 * The model picker (host GET /api/models + the per-session switch) sits in the bar.
 * The mode picker saves the learner's selection for this conversation. Auto can choose
 * a different approach for each turn. The Study evidence control reads measured outcomes.
 * The side lists past conversations; quick actions open the shared quiz and flashcard
 * dialogs, ask for a worked solution or another explanation, and show weak areas.
 *
 * Add-ons (R16 hook contract): one ctx per open conversation is handed to H2's
 * mountCreate, H3's mountOffers and H4's mountSessionPack. ctx = {root, win, api, courseId,
 * sectionId, sectionTitle, session {state, canSend, fill, send, slot}, composerSlot,
 * headerSlot, settingsSlot (inside the "Tutor settings" popover), appendCard(el), onReply(fn)}.
 * Every add-on is destroyed and its slots emptied when the conversation changes. */
import {h, replace, button, uid} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {findSection} from '../store.mjs';
import {friendlyError, plainTitle, paths} from '../api.mjs';
import {disposeChatSessions, createScrollFollower, mergeTranscript, rowKeys, SPEAKERS, tutorTopic, historyFrom, TUTOR_MODE_ITEMS,
  PENDING_TUTOR_MODE, EFFORT_LABELS, modelSupportsEffort, modelEffortLevels, defaultEffortForModel, isOwnCourseTool,
  isLocalTutorModel, isAntigravityTutorModel, isAppManagedTutorModel, workedVisuals} from '../chat.mjs';
import {copyGeminiLivePrompt, voiceOutcomeText} from '../voice-prompt.mjs';
import {createRenderClient, ensureStyles, enhanceCode, enhanceTutorTables} from '../render-client.mjs';
import {containTutorMath, learnerMathFragment, mathSpans, updateTutorMathOverflow} from '../tutor-math.mjs';
import {createComposer, createModelMenu, attachPopover} from '../composer.mjs';
import {formatClock} from '../timer.mjs';
import {artifactCard} from '../artifacts/index.mjs';
import {normalizeWeak, plainWhy, LEVEL_WORDS} from '../quiz.mjs';
import {mountCreate} from './tutor-create.mjs';
import {mountOffers} from './tutor-offers.mjs';
import {mountVoice} from './tutor-voice.mjs';
import {mountSessionPack} from './tutor-pack.mjs';
import {mount as mountJourney} from './journey.mjs';
import {openWorksheet, worksheetLanguage} from './tutor-worksheet.mjs';
import {mountTutorHints, tutorHint} from './tutor-hints.mjs';
import {hydrateChecks, enhanceQuickChips, extractQuickReplies, extractGeminiLiveUrl, legacyCheckPractice, legacyJsonCheckPractice} from './tutor-checks.mjs';
import {appendFormattedExplorer, appendWorkedVisual, discloseUnavailableSimulatorSources, hydrateSimulators} from '../artifacts/sims/registry.mjs';
import {createProjectQuickCard, hydrateProjectCards, setActiveProject} from './tutor-project.mjs';
import {openOutreachDialog} from './tutor-outreach.mjs';
import {openTenseContrast, TENSE_CONTRAST_SECTION} from './tutor-tense-practice.mjs';
import {createLessonFind} from '../lesson-find.mjs';
import {appendIntervalPractice} from './tutor-interval.mjs';
import {chronologyReply} from '../artifacts/tutor-chronology.mjs';
import {appendIterator} from '../artifacts/tutor-iterator.mjs';
import {appendClosure} from '../artifacts/tutor-closure.mjs';
import {prependArea} from '../artifacts/tutor-area.mjs';
import {prependDistribution} from '../artifacts/tutor-distributions.mjs';
import {appendExtrema} from '../artifacts/tutor-extrema.mjs';
import {appendFractionBars} from '../artifacts/tutor-fraction-bars.mjs';
import {appendFirstLesson} from '../artifacts/tutor-first-lesson.mjs';
import {appendGermanTicket} from '../artifacts/tutor-german-ticket.mjs';
import {appendSequenceFoundations} from '../artifacts/tutor-sequence-foundations.mjs';
import {appendTelescoping} from '../artifacts/tutor-telescoping.mjs';
import {appendSerEstar} from '../artifacts/tutor-ser-estar.mjs';
import {appendFold} from '../artifacts/tutor-fold.mjs';
import {appendWindowRanks} from '../artifacts/tutor-window-ranks.mjs';
import {hydrateProportions} from './tutor-proportion.mjs';

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }
const TUTOR_SURFACE_KEY = 'learning-hub:tutor-surface:v1:';
const GUIDED_OPEN_KEY = 'learning-hub:tutor-guided:v1:';
const DEFAULT = '__course_default__';
const DEFAULT_EFFORT = '__model_default__';
const FULL_CHAT_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;
const ARTIFACT_SOURCE_REQUEST = /\b(?:html|xml|css|javascript|typescript|markdown|markup|source|code|snippet|implementation|implement|program|literal|syntax|tags?|quellcode|c[oó]digo)\b|```|~~~|<\/?(?:lh-sim|lh-check|simulator)\b/i;
const OPTION_SOURCE_REQUEST = /\blh-options\b|\b(?:raw|literal)\s+(?:json|markdown|markup|source|syntax|tags?|text)\b|\b(?:json|markdown|markup|xml)\s+source\b|\b(?:show|print|quote|copy|paste|display)\b[^.!?\n]{0,40}\b(?:markup|source|quellcode|c[oó]digo fuente)\b/i;

const exclusiveActivity = row => row.germanTicket || row.firstLesson || row.sequenceFoundations;
const nativeActivity = row => exclusiveActivity(row) || row.iteratorPractice || row.closurePractice || row.extremaPractice
  || row.foldPractice || row.windowRanks || row.serEstarPractice || row.sequencePractice || row.fractionBars;
const TEXT_ATTACHMENT_ACCEPT = '.txt,.md,.py,.sql,.json,.csv';
const TEXT_ATTACHMENT_EXTENSIONS = new Set(TEXT_ATTACHMENT_ACCEPT.split(','));
const MAX_ATTACHMENT_CHARS = 12000;
const MAX_IMAGE_BYTES = 4 * 1024 * 1024;
const IMAGE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'};
const SUPPORTED_IMAGES = new Set(Object.values(IMAGE_TYPES));
const IMAGE_QUESTION = 'What can you read in this image?';

function attachmentMime(file) {
  const mime = file.type?.toLowerCase();
  const suffix = file.name?.slice(file.name.lastIndexOf('.')).toLowerCase();
  return SUPPORTED_IMAGES.has(mime) ? mime : IMAGE_TYPES[suffix];
}

function imageData(win, file) {
  return new Promise((resolve, reject) => {
    const reader = new win.FileReader();
    reader.onload = () => resolve(String(reader.result).split(',')[1]);
    reader.onerror = () => reject(new Error('The image could not be opened.'));
    reader.readAsDataURL(file);
  });
}

/** The dashboard's native chat route for this app-owned slot. */
export function fullChatHref(slot) {
  return typeof slot === 'string' && FULL_CHAT_SLOT.test(slot)
    ? `/chat?sid=${encodeURIComponent(slot)}`
    : '';
}

function attachmentPrefix({name, ext, content}) {
  // A Markdown attachment can itself contain fenced code. Pick a fence that stays open through it.
  const lengths = {'`': 3, '~': 3};
  for (const [, run] of content.matchAll(/^ {0,3}(`{3,}|~{3,})[ \t]*\r?$/gm)) {
    lengths[run[0]] = Math.max(lengths[run[0]], run.length + 1);
  }
  const fence = lengths['`'] <= lengths['~'] ? '`'.repeat(lengths['`']) : '~'.repeat(lengths['~']);
  return `[Attached file: ${name}]\n${fence}${ext}\n${content}\n${fence}\n\n`;
}

export const MODE_ITEMS = TUTOR_MODE_ITEMS;

/** The add-ons mounted on every open conversation, in order (R16 hook contract). */
export const HOOKS = Object.freeze([['create', mountCreate], ['offers', mountOffers], ['pack', mountSessionPack],
                                    ['voice', mountVoice]]);

const ASSESSMENT_ANGLES = {
  case_study: 'Help me frame the decision, identify what I need to assume, and compare plausible options.',
  portfolio: 'Help me choose a feasible artifact and a learning hypothesis I can test across the PebblePad phases.',
  project_report: 'Help me narrow my project objective and choose a measurable success criterion and a baseline.',
  research_essay: 'Help me narrow my topic to an answerable research question and explain why it matters.',
  oral_defense: 'Help me turn my main question or project objective into a clear presentation angle.',
};

/** Opening prompts. They fill the box (never send by themselves) so the learner's
 * first message is always their own. */
export function prompts(sectionTitle, course = '', hasHistory = false, mode = 'default') {
  const assessment = MODE_ITEMS.find(item => item.id === mode && item.assessmentSlugs);
  if (assessment) {
    const work = assessment.id === 'oral_defense' ? 'slides' : 'draft';
    return [
      ['Find an angle', `${ASSESSMENT_ANGLES[mode]} Ask me for the task brief and what I have so far.`],
      ['Connect the argument', `Check the Roter Faden in my ${work}. Ask me to share the current section and suggest specific connecting words or transitions to the next point.`],
      ['Plan my next 20 minutes', `Break the next part of my ${work} into 10–20 minute micro-steps with one concrete output per step. Ask me where I am first.`],
      ['Review against the IU rubric', `Ask me for my brief and an excerpt of my ${work}. Use the applicable IU rubric and its weights to identify what works and the highest-priority revision.`],
    ];
  }
  const topic = sectionTitle ? `“${sectionTitle}”` : 'the current topic';
  const kind = /\b(sql|database|relational)\b/i.test(sectionTitle) ? 'sql'
    : /python/.test(course) ? 'python'
    : /statistics/.test(course) ? 'statistics'
    : /math/.test(course) ? 'math'
    : /german/.test(course) ? 'german' : 'general';
  const specific = {
    sql: ['Write a query', `Give me a small SQL exercise on ${topic} with a synthetic table and expected output. Let me write the query before showing yours.`],
    python: ['Predict the output', `Give me a small runnable Python example for ${topic} and ask me to predict its output or find a bug. Wait for my answer.`],
    statistics: ['Interpret a result', `Give me a small synthetic dataset for ${topic}. Ask me to interpret one result in context, including one assumption.`],
    math: ['Test a claim', `Give me one claim about ${topic} to prove or disprove. Wait for my reasoning before giving feedback.`],
    german: ['Practise a dialogue', `Start a short, level-appropriate German dialogue using ${topic}. Give me one line to respond to, then correct one useful point.`],
    general: ['Try a real example', `Give me one realistic scenario where ${topic} matters and a decision to make. Wait for my reasoning.`],
  };
  return [
    ['How to study this course', `I want to learn the whole course book for ${course || 'this course'} step by step. Show me where I stand, where to start today with exact timed steps, how to stay consistent, and which mode fits best.`],
    ['Explain the idea', `Explain ${topic} with one small example and a quick check for understanding.`],
    specific[kind],
    hasHistory
      ? ['Review my progress', `Use the saved learning evidence in this course to suggest one thing to review for ${topic}. Say if there is too little evidence.`]
      : ['Try a question', `Give me one practice question on ${topic} and wait for my answer.`],
  ];
}

/** Requests the quick actions put in the box; the learner still presses Send. */
export const ACTION_TEXT = Object.freeze({
  worked: t => `Give me a worked solution for the exercise we are discussing. If there is no open exercise, pick one for “${t}”. `
    + 'Show what to check before starting, the main formula or method and why it applies, and numbered steps with the reason for each. '
    + 'Then show a concise exam-sheet version and where the marks are earned. Offer one valid alternate method or equivalent formula '
    + 'when useful and say when to choose it. End with a common mistake, a best practice, and an independent check of the answer.',
  exam: t => `Give me two university exam-style exercises for “${t}”. Use clear command verbs, point values and any necessary assumptions. `
    + 'Show the questions first and wait for my attempt. After I try or ask for the solution, walk through the setup, formulas and '
    + 'reasoning step by step, then show a short exam-sheet answer, mark allocation, one valid alternative when useful, and a quick check.',
  differently: t => `Please explain “${t}” in a different way from before: start from an everyday picture or analogy, `
    + 'connect it back to the exact idea, and finish with one quick question to check that I understood.',
  weak: t => `I keep struggling with “${t}”. Ask me one question first to find where I go wrong, then help me fix it step by step.`,
});

/** "12 Oct, 14:05" for a stored ISO time, or '' when it cannot be read. */
export function whenText(iso, locale) {
  const d = new Date(iso);
  if (!iso || Number.isNaN(d.getTime())) return '';
  try { return d.toLocaleString(locale, {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}); } catch { return ''; }
}

/** Why the model picker is off, in words for its tooltip; '' when it can be used. */
export function modelBlock(s, busy) {
  if (s.phase !== 'ready') return 'The model can be chosen once the tutor is connected.';
  if (s.readOnly) return 'The model can be chosen in a writable conversation.';
  if (!s.model) return 'This copy of Learning Hub does not report which model the tutor uses, so it cannot be changed here. The tutor uses its course default.';
  if (s.modelBusy) return 'Switching the model…';
  if (busy) return 'Wait for the tutor to finish answering, then change the model.';
  return '';
}

/** Why the thinking-effort picker is off, in words for its tooltip; '' when it can be used. */
export function effortBlock(s, busy, supports, modelLabel = '') {
  if (s.phase !== 'ready') return 'Thinking effort can be chosen once the tutor is connected.';
  if (s.readOnly) return 'Thinking effort can be chosen in a writable conversation.';
  if (!s.model) return 'This copy of Learning Hub does not report which model the tutor uses.';
  if (!supports) {
    const who = modelLabel || s.model;
    return `${who} manages reasoning internally; native effort controls are unavailable.`;
  }
  if (s.effortBusy) return 'Switching thinking effort…';
  if (busy) return 'Wait for the tutor to finish answering, then change thinking effort.';
  return '';
}

const EFFORT_NOTES = Object.freeze({
  off: 'Disables thinking entirely.',
  low: 'Fast responses with minimal thinking.',
  medium: 'Balanced reasoning depth and speed.',
  high: 'Common tasks (default for Qwen 4).',
  xhigh: 'Complex tasks where quality matters most.',
  max: 'Maximum thinking budget.',
});

/** The composer's mode for a session state: Stop while the turn runs on the host. */
export function composerMode(session) {
  const s = session.state();
  if (s.stopping) return 'stopping';
  return session.canStop() ? 'stop' : 'send';
}

/** Study-focus control text. In focus mode the tutor chat fills the whole Hub area so the
 *  learner studies inside the Hub (no new browser window, unlike "Open in full chat").
 *  Exported so a pure-module test can pin the labels and titles without a browser. */
export function focusControl(expanded) {
  const on = !!expanded;
  return {
    label: on ? 'Exit full screen' : 'Study full screen',
    title: on ? 'Leave full-screen study and show the Hub again. Escape also exits.'
      : 'Study this chat full screen inside the Hub, hiding the rest of the page.',
    pressed: on ? 'true' : 'false',
  };
}

/** What the focus-mode chat header shows as the topic being studied; '' falls back in the view. */
export function focusTitle(sectionTitle) {
  const t = typeof sectionTitle === 'string' ? sectionTitle.trim() : '';
  return t ? `Studying: ${t}` : 'Studying with your tutor';
}

/** Whether binding a course should auto-open the Study Loop card, given the two stored flags.
 *  A chat must behave like a chat: a fresh visit or reload never re-opens the card on its own,
 *  so the answer is always `false` regardless of what a finished or abandoned loop left behind.
 *  The flags carry only the learner's last explicit open/close; they must not resurrect the card.
 *  Returns the decision plus whether a stale flag is present so the view can clear it on bind.
 *  Exported so a pure-module test can pin it without a browser. */
export function guidedRestoreDecision(storedOpen, storedSurface) {
  const stale = storedOpen === 'true' || storedSurface === 'guided';
  return {open: false, clearStale: stale};
}

export function mount(el, ctx, {win = window, hooks = HOOKS} = {}) {
  const {api, store, dialog, toast, findTools} = ctx;
  ensureStyles(el);
  const render = createRenderClient(api, {win});
  const storage = safeStorage(win);
  const logId = uid('lh-log'), modelNoteId = uid('lh-model-note');
  let session = null, unsubscribe = null, items = new Map(), cards = new Map(), visible = false, courseId = null;
  let guidedOpen = false, projectOpen = false, chatExpanded = false, journeyDispose = null, guidedAlignTimer = 0, guidedAlignUntil = 0;
  let generation = -1, shownDraft = null, historyDialog = null, practiceModel = null, topicId = null, guideKey = '', wantedHistory = null;
  let worksheet = null, requestedMode = '';
  // Add-on state for the open conversation (R16 hook contract).
  let hookKey = '', hookMods = [], hookLife = null, replySubs = new Set(), replyBaseline = null, fired = new Set(), extras = [];

  const statusBox = h('div', {dataset: {part: 'tutor-status'}});
  let approvalKey = '', approvalCard = null;
  /** The tutor is waiting for the learner's yes/no on one tool request. Rendered above the
   *  transcript so it cannot be missed, and answered by echoing the host's own request back
   *  (chat.mjs decideApproval). A request this app cannot answer is shown read-only — the
   *  learner is told where to answer it rather than being offered a button that would fail. */
  function renderApproval(s) {
    const a = s && s.approval;
    if (!a) return null;
    const answerable = a.origin === 'native' && a.requestId && a.requestMid;
    const rawWhat = String(a.tool || a.toolKind || 'a step').trim();
    const shortWhat = rawWhat.length > 72 ? `${rawWhat.slice(0, 69)}…` : rawWhat;
    const ownTool = isOwnCourseTool(rawWhat);
    const detail = a.toolInput ? h('pre', {class: 'lh-approval-input', text: String(a.toolInput).slice(0, 600)}) : null;
    return h('section', {class: 'lh-banner', attrs: {role: 'alert'}, dataset: {state: 'tutor-approval', part: 'approval'}},
      icon('alert'),
      h('div', {class: 'lh-banner-body'},
        h('h2', {text: 'Your tutor is waiting for your approval'}),
        h('p', null, 'It wants to use ', h('code', {text: shortWhat}), '. Nothing happens until you choose.'),
        !ownTool ? h('p', {class: 'lh-small', text: 'Course tutors should use course tools, not shell or filesystem commands.'}) : null,
        detail,
        answerable
          ? h('div', {class: 'lh-row'},
            button('Approve', {icon: 'check', primary: true, onClick: () => session.decideApproval('approved')}),
            button('Decline', {icon: 'close', onClick: () => session.decideApproval('rejected')}),
            !ownTool ? button('Decline & use course tools', {icon: 'swap', onClick: async () => {
              const target = session;
              if (!await target.decideApproval('rejected') || target !== session) return;
              const request = 'Use the course tools to answer my question. Do not run shell or filesystem commands.';
              fill([composer.value().trim(), request].filter(Boolean).join('\n\n'));
              note.textContent = 'Tool declined. Review the follow-up in the message box before sending it.';
            }}) : null)
          : h('p', {class: 'lh-small', text: 'Answer this one in KiroCrew — Learning Hub can only show it.'})));
  }

  /** The running-turn line: how long the tutor has been working on this reply. The session
   *  already carries the anchor (`awaitSince`), so the view only has to tick it — one second at
   *  a time, and only while a turn is in flight. role="timer" with an aria-label mirrors the
   *  study clock (timer.mjs): a per-second live region would be noise, so this is not aria-live. */
  const elapsed = h('p', {class: 'lh-small', hidden: true, attrs: {role: 'timer'},
    dataset: {part: 'turn-elapsed'}});
  let elapsedTimer = 0, elapsedSince = 0;
  function stopElapsed() { win.clearInterval(elapsedTimer); elapsedTimer = 0; elapsedSince = 0; elapsed.hidden = true; }
  function renderElapsed(s) {
    const since = Number(s.awaitSince) || 0;
    if (!(s.awaiting || s.sending || s.running) || !since) { stopElapsed(); return; }
    if (elapsedTimer && since === elapsedSince) return;
    stopElapsed();
    elapsedSince = since;
    const paint = () => {
      const clock = formatClock(Math.max(0, Math.floor((Date.now() - since) / 1000)));
      elapsed.textContent = s.approval ? `Waiting for your approval · ${clock}` : `Tutor working · ${clock}`;
      if (!s.approval && Date.now() - since >= 45000) elapsed.textContent += ' · Taking longer than usual. Stop to switch models.';
      elapsed.setAttribute('aria-label', s.approval ? 'Waiting for your approval' : 'Tutor reply elapsed time');
    };
    paint();
    elapsed.hidden = false;
    elapsedTimer = win.setInterval(paint, 1000);
  }
  const log = h('ol', {id: logId, class: 'lh-log', attrs: {role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversation with your tutor'}});
  const sizeEquations = () => updateTutorMathOverflow(log);
  const equationLayout = win.ResizeObserver ? new win.ResizeObserver(sizeEquations) : null;
  equationLayout?.observe(log);
  log.addEventListener('toggle', sizeEquations, true);
  const chatFind = createLessonFind(el, {
    scope: 'conversation',
    roots: pane => pane.querySelectorAll(':scope > .lh-msg > .lh-bubble > .lh-chat-message-content, :scope > .lh-chat-event, :scope > .lh-step, :scope > .lh-stopped'),
    keyFor: root => {
      const data = root.closest('li[data-key]')?.dataset;
      return data?.findKey || data?.key || null;
    },
    onQuery: query => {
      findingHistory = !!query;
      if (query) searchEarlierMessages();
      else cancelHistoryRead();
    },
    onClose: () => { findingHistory = false; cancelHistoryRead(); },
    onRetry: () => searchEarlierMessages({retry: true}),
    onReveal: () => follower.stopFollowing(),
    overlayAnchor: () => head,
  });
  const typing = h('span', {class: 'lh-typing', hidden: true, dataset: {part: 'typing'}, attrs: {role: 'status'}});
  const jump = button('Jump to the newest message', {icon: 'arrow', cls: 'lh-jump', onClick: () => follower.toBottom()});
  jump.hidden = true;

  let detectedGeminiUrl = '';
  let skippedGeminiUrl = '';
  let attachment = null, attachmentVersion = 0, readingAttachment = false;
  const geminiBar = h('div', {class: 'lh-gemini-bar', hidden: true, dataset: {part: 'gemini-confirm-bar'}, attrs: {role: 'status'}},
    h('span', {class: 'lh-small', text: 'Gemini Live link detected — import doubts & flashcards via Ego Lite?'}),
    button('Import voice session with Ego Lite', {cls: 'lh-btn-sm', primary: true, onClick: () => runGeminiImport()}),
    button('Send as normal message', {cls: 'lh-btn-sm', onClick: () => {
      skippedGeminiUrl = detectedGeminiUrl;
      geminiBar.hidden = true;
      composer.submit();
    }}));

  function syncGeminiConfirmBar(rawText) {
    const found = extractGeminiLiveUrl(rawText);
    detectedGeminiUrl = found;
    if (!found || found === skippedGeminiUrl) {
      geminiBar.hidden = true;
      return '';
    }
    geminiBar.hidden = false;
    return found;
  }

  async function runGeminiImport() {
    const target = session, id = target?.state().sessionId;
    if (!detectedGeminiUrl || !courseId || !target) return;
    const urlToImport = detectedGeminiUrl;
    geminiBar.hidden = true;
    note.textContent = 'Scanning Gemini Live chat with Ego Lite…';
    try {
      const res = await api.ingestVoiceSession(courseId, {mode: 'url', chat_url: urlToImport,
        ...(id ? {session_id: id} : {})});
      if (session !== target || target.state().sessionId !== id) return;
      composer.setValue('');
      session?.setDraft('');
      detectedGeminiUrl = '';
      skippedGeminiUrl = '';
      toast(res?.ingested?.tutor_activity?.linked ? 'Gemini Live report imported and linked to your Tutor activity.'
        : 'Gemini Live report imported.');
      note.textContent = voiceOutcomeText(res?.ingested);
    } catch (err) {
      if (session !== target || target.state().sessionId !== id) return;
      note.textContent = friendlyError(err);
      toast(friendlyError(err));
    }
  }

  const composer = createComposer({win, label: 'Message your tutor', placeholder: 'Ask about this section',
    renderMathPreview: text => learnerMathFragment(document, render, text, mathSpans(text).slice(0, 3), true),
    onSubmit: text => submitText(text), onStop: () => { if (session) session.stop(); },
    onEmpty: () => {
      if (attachment || readingAttachment) return submitText('');
      note.textContent = 'Type a message or attach a file first.';
      return false;
    },
    onInput: text => {
      if (session) session.setDraft(text);
      if (extractGeminiLiveUrl(text) !== skippedGeminiUrl) skippedGeminiUrl = '';
      syncGeminiConfirmBar(text);
    }});
  const {input, note} = composer;
  const allAttachments = `${TEXT_ATTACHMENT_ACCEPT},${Object.keys(IMAGE_TYPES).join(',')}`;
  const fileInput = h('input', {type: 'file', accept: allAttachments, hidden: true});
  const attachButton = button('Attach file', {icon: 'file', cls: 'lh-tutor-attach', onClick: () => fileInput.click(),
    title: 'Attach a text file or a PNG, JPEG or WebP image'});
  attachButton.dataset.part = 'attach';
  const attachmentName = h('span', {class: 'lh-attachment-name', attrs: {role: 'status'}});
  const attachmentPreview = h('img', {class: 'lh-tutor-image-preview', hidden: true, alt: 'Attached image preview'});
  const removeAttachment = button('Remove attachment', {icon: 'close', iconOnly: true, onClick: () => {
    clearAttachment();
    attachButton.focus();
  }});
  const attachmentChip = h('div', {class: 'lh-attachment-chip', hidden: true, dataset: {part: 'attachment'}},
    attachmentPreview, attachmentName, removeAttachment);
  const transcription = h('textarea', {rows: 4, maxlength: 6000, dataset: {part: 'image-transcription'}});
  const transcriptionLabel = h('label', null, h('span', {text: 'Review local image transcription'}));
  const transcriptionReview = h('div', {class: 'lh-image-transcription', hidden: true},
    transcriptionLabel,
    h('p', {class: 'lh-small', text: 'Check the words, signs and symbols before sending. This Tutor receives the text you approve.'}));
  input.before(attachmentChip, transcriptionReview);
  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    fileInput.value = '';
    readAttachment(file);
  });
  composer.form.addEventListener('paste', event => {
    if (attachButton.disabled) return;
    const clipboard = event.clipboardData;
    const file = [...(clipboard?.files || [])].find(item => attachmentMime(item)) ||
      [...(clipboard?.items || [])].find(item => item.kind === 'file' && SUPPORTED_IMAGES.has(item.type))?.getAsFile();
    if (!file) return;
    event.preventDefault();
    readAttachment(file);
  });

  async function readAttachment(file) {
    if (!file) return;
    const version = ++attachmentVersion;
    readingAttachment = true;
    const rawName = typeof file.name === 'string' ? file.name : '';
    const dot = rawName.lastIndexOf('.');
    const ext = dot >= 0 ? rawName.slice(dot).toLowerCase() : '';
    const nativeAttachments = 'Use Open in full chat for other file types.';
    const tooLong = 'Choose a text file with at most 12,000 characters.';
    try {
      const mime = attachmentMime(file);
      if (mime) {
        if (file.size > MAX_IMAGE_BYTES) throw new Error('Choose an image no larger than 4 MB.');
        const data = await imageData(win, file);
        if (!data) throw new Error('The image is empty.');
        if (version !== attachmentVersion) return;
        const fallbackExt = mime === 'image/jpeg' ? 'jpg' : mime === 'image/webp' ? 'webp' : 'png';
        const name = (rawName || `Pasted image.${fallbackExt}`).replace(/[\u0000-\u001f\u007f]/g, ' ').slice(0, 100);
        showAttachment({name, image: {name, mime, data}});
        return;
      }
      if (!TEXT_ATTACHMENT_EXTENSIONS.has(ext)) throw new Error(nativeAttachments);
      if (file.size > 4 * MAX_ATTACHMENT_CHARS + 3) throw new Error(tooLong);
      let content;
      try {
        content = new TextDecoder('utf-8', {fatal: true}).decode(await file.arrayBuffer());
      } catch {
        throw new Error(`Choose a UTF-8 text file. ${nativeAttachments}`);
      }
      if (version !== attachmentVersion) return;
      if (/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/.test(content)) throw new Error(nativeAttachments);
      if ([...content].length > MAX_ATTACHMENT_CHARS) throw new Error(tooLong);
      const name = file.name.replace(/[\u0000-\u001f\u007f]/g, ' ');
      showAttachment({name, ext: ext.slice(1), content});
    } catch (err) {
      if (version === attachmentVersion) toast(err.message);
    } finally {
      if (version === attachmentVersion) readingAttachment = false;
    }
  }

  function showAttachment(item) {
    attachment = item;
    attachmentChip.hidden = false;
    attachmentName.textContent = item.name;
    attachmentName.title = item.name;
    attachmentPreview.hidden = !item.image;
    if (item.image) attachmentPreview.src = `data:${item.image.mime};base64,${item.image.data}`;
    else attachmentPreview.removeAttribute('src');
    transcriptionReview.hidden = true;
    transcription.value = '';
    transcription.remove();
  }

  function clearAttachment() {
    attachmentVersion += 1;
    readingAttachment = false;
    attachment = null;
    attachmentChip.hidden = true;
    attachmentPreview.hidden = true;
    attachmentPreview.removeAttribute('src');
    attachmentName.textContent = '';
    attachmentName.removeAttribute('title');
    transcriptionReview.hidden = true;
    transcription.value = '';
    transcription.remove();
  }

  const modelMenu = createModelMenu({label: 'Tutor model', preferAbove: true, onOpen: () => { if (session) session.loadModels(); }, onPick: id => pickModel(id)});
  const effortMenu = createModelMenu({label: 'Thinking effort', kicker: 'Thinking', part: 'effort',
    hint: 'Choose the thinking effort for this model.', preferAbove: true, inlineNote: true,
    onOpen: () => { if (session) session.loadModels(); },
    onPick: val => pickEffort(val)});
  const modelNote = h('p', {id: modelNoteId, class: 'lh-model-note', attrs: {'aria-live': 'polite'}, dataset: {part: 'model-note'}});
  const modeMenu = createModelMenu({label: 'Tutor mode', kicker: 'Mode', part: 'mode',
    hint: 'A manual choice stays active until you choose Auto.', preferAbove: true, inlineNote: true,
    onPick: id => { session?.setTutorMode(id); }});
  const approachNote = h('p', {class: 'lh-small lh-tutor-approach', hidden: true, dataset: {part: 'tutor-approach'}});
  const composerOptions = h('div', {class: 'lh-composer-options'}, modelMenu.el, effortMenu.el, modeMenu.el);
  const optionsBtn = button('Options', {icon: 'tools', cls: 'lh-tutor-options-button', attrs: {'aria-haspopup': 'dialog'},
    onClick: () => {
      const options = dialog({title: 'Reply options', body: () => composerOptions});
      options.done.then(() => composer.tools.prepend(composerOptions));
    }});
  composer.tools.append(composerOptions, optionsBtn, attachButton, fileInput);
  composer.form.insertBefore(geminiBar, note);
  composer.form.insertBefore(modelNote, note);

  const newChat = button('New conversation', {icon: 'plus', iconOnly: true, cls: 'lh-chat-expand',
    title: 'Start a new chat for the current section', onClick: () => openNewChat()});
  newChat.dataset.part = 'new-conversation';
  const fullChat = h('a', {class: 'lh-btn', dataset: {part: 'full-chat'}, attrs: {
    target: '_blank', rel: 'noopener', title: 'Open this conversation in KiroCrew for other attachments and dictation',
  }}, icon('chat'), h('span', {text: 'Open in full chat'}));
  const headerSlot = h('div', {class: 'lh-chat-tools', dataset: {part: 'header-slot'}});
  const projectBtn = button('Projects', {icon: 'code', attrs: {'aria-expanded': 'false',
    title: 'View course projects and open the full Projects Studio tab'}});
  projectBtn.dataset.part = 'project-studio-button';
  projectBtn.addEventListener('click', () => toggleProjectQuick(!projectOpen, {focus: true}));
  const guidedBtn = button('Guided study', {icon: 'list', attrs: {'aria-expanded': 'false',
    title: 'Open the saved five-phase Study Loop inside this chat'}});
  guidedBtn.dataset.part = 'guided-study-button';
  guidedBtn.addEventListener('click', () => (guidedOpen ? closeGuided({focus: true}) : openGuided({focus: true})));
  const expandBtn = h('button', {type: 'button', class: 'lh-chat-expand', attrs: {'aria-controls': logId}}, icon('expand'));
  expandBtn.dataset.part = 'expand-chat-button';
  expandBtn.addEventListener('click', () => setChatExpanded(!chatExpanded, {focus: true}));
  const liveVoiceBtn = button('Gemini Live prompt', {icon: 'mic', attrs: {
    title: 'Copy a live-voice study prompt for Gemini Live (tailored to this course and section)',
  }, onClick: () => openVoicePrompt()});
  liveVoiceBtn.dataset.part = 'gemini-live-prompt';
  function tutorSectionId() { return session?.state().guideLocation?.section || store.get().route.section || ''; }
  function voiceAvailable() {
    return win.navigator.onLine !== false && typeof api.paths.geminiLivePrompt === 'function'
      && !!tutorSectionId() && ['german', 'german-c1', 'spanish', 'communication-business'].includes(courseId);
  }
  function openVoicePrompt(options) {
    const s = session?.state();
    return copyGeminiLivePrompt(ctx, {includeHistory: s?.carryContext !== false, sessionId: s?.sessionId,
      guideLocation: s?.guideLocation, ...options});
  }
  const coachingSettingsBox = h('div', {class: 'lh-tutor-coaching-settings'},
    button('Study evidence', {icon: 'chart', cls: 'lh-btn-sm', onClick: () => {
      settings.close(false);
      showCoachingEvidence();
    }}),
    button('Reminders & iMessage', {cls: 'lh-btn-sm', onClick: () => {
      settings.close(false);
      openOutreachDialog({api, dialog, toast, courseId});
    }}));
  const settingsSlot = h('div', {class: 'lh-settings-slot', dataset: {part: 'settings-slot'}});
  const settingsBtn = button('Tutor settings', {icon: 'gear', iconOnly: true, cls: 'lh-chat-expand',
    attrs: {'aria-haspopup': 'dialog', 'aria-label': 'Tutor settings'},
    title: 'Open study evidence, Reminders, voice settings and study packs'});
  settingsBtn.appendChild(h('span', {class: 'lh-vh', text: 'Tutor settings'}));
  settingsBtn.dataset.part = 'tutor-settings-button';
  const settingsPanel = h('div', {id: 'lh-tutor-settings-panel', class: 'lh-pop', attrs: {role: 'dialog', 'aria-label': 'Tutor settings'}, dataset: {part: 'tutor-settings'}},
    h('h3', {text: 'Tutor settings'}), coachingSettingsBox, settingsSlot, h('p', {class: 'lh-settings-empty', text: 'Nothing to set here yet.'}));
  const settings = attachPopover(settingsBtn, settingsPanel);
  const settingsAnchor = h('span', {class: 'lh-pop-anchor'}, settingsBtn, settingsPanel);
  const focusTopic = h('p', {class: 'lh-focus-topic', dataset: {part: 'focus-topic'}, hidden: true});
  const headActions = h('div', {class: 'lh-chat-head-actions'}, settingsAnchor, expandBtn, newChat);
  if (!findTools) headActions.append(chatFind.trigger);
  else findTools.append(chatFind.trigger);
  const head = h('div', {class: 'lh-chat-head'},
    h('div', null, h('h2', {text: 'Course tutor'}), focusTopic, approachNote),
    headActions);
  const chips = h('div', {class: 'lh-prompts', dataset: {part: 'prompts'}});
  const history = h('ul', {class: 'lh-history', dataset: {part: 'history'}});
  const chatsBtn = button('Chats', {icon: 'chat', cls: 'lh-tutor-chats',
    title: 'Reopen a conversation from this course', onClick: () => openHistory()});
  const ideasBtn = button('Suggestions', {icon: 'sparkle', cls: 'lh-tutor-chats',
    title: 'Choose a starting point and edit it before sending', onClick: () => openIdeas()});
  const moreBtn = button('More', {icon: 'list', attrs: {'aria-haspopup': 'dialog'},
    title: 'Open flashcards, weak areas, voice tools and tutor help'});
  const worksheetBtn = button('Worksheet', {
    icon: 'code',
    title: 'Write, run and check Python, SQL, statistics or math locally',
    onClick: () => openPracticeWorksheet()});
  function syncWorksheetButton(id) {
    const writing = ['german', 'german-c1', 'spanish', 'communication-business', 'interdisciplinary-knowledge'].includes(id);
    const span = worksheetBtn.querySelector('span');
    if (span) span.textContent = writing ? 'Scratchpad' : 'Worksheet';
    worksheetBtn.title = writing
      ? 'Draft and review short writing or language exercises locally'
      : 'Write, run and check Python, SQL, statistics or math locally';
    const prevIcon = worksheetBtn.querySelector('svg');
    if (prevIcon) prevIcon.replaceWith(icon(writing ? 'book' : 'code'));
  }
  const morePanel = h('div', {class: 'lh-pop', attrs: {role: 'dialog', 'aria-label': 'More tutor actions'}},
    h('div', {class: 'lh-chat-tools'},
      button('Flashcards', {icon: 'note', title: 'Review cards for this section and check your recall', onClick: () => practise('flashcards')}),
      button('Practice & Exam prep', {icon: 'target', title: 'Open quizzes, Syntea exam prep, and mock exams', onClick: () => ctx.navigate({view: 'exam-prep'})}),
      button('Progress & Timer', {icon: 'chart', title: 'Open study progress, weekly goals, and focus timer', onClick: () => ctx.navigate({view: 'progress'})}),
      button('Explain it differently', {icon: 'swap', title: 'Draft a request for another explanation of this topic', onClick: () => fill(ACTION_TEXT.differently(topicTitle()))}),
      button('My weak areas', {icon: 'chart', title: 'See topics to review based on saved practice', onClick: () => showWeakAreas()}),
      liveVoiceBtn,
      button('Import Gemini Live session', {icon: 'mic', title: 'Add a report from a Gemini Live study session to this course',
        onClick: () => openVoicePrompt({initialView: 'ingest'})}),
      fullChat, headerSlot,
      button('Tutor controls', {icon: 'book', title: 'See what the tutor controls do', onClick: () => openControlHelp()})));
  const more = attachPopover(moreBtn, morePanel);
  morePanel.addEventListener('click', e => { if (e.target.closest('button, a[href]')) more.close(morePanel.contains(document.activeElement)); });
  const tools = h('div', {class: 'lh-chat-tools lh-chat-footer-tools', attrs: {role: 'group', 'aria-label': 'Conversation controls'}},
    guidedBtn, worksheetBtn, projectBtn, h('span', {class: 'lh-pop-anchor'}, moreBtn, morePanel), chatsBtn, ideasBtn);
  const showFullBtn = button('Show full answer', {icon: 'arrow', title: 'Skip Socratic steps and show the complete worked explanation now',
    onClick: () => sendText('Show me the full explanation and worked solution now.')});
  showFullBtn.dataset.part = 'show-full-answer';
  showFullBtn.hidden = true;
  let tenseDialog = null;
  const tensePractice = button('Tense contrast', {icon: 'target', onClick: () => showTenseContrast()});
  tensePractice.hidden = true;
  const actions = h('div', {class: 'lh-chat-actions', attrs: {role: 'group', 'aria-label': 'Quick actions'}, dataset: {part: 'actions'}},
    tensePractice,
    button('Quiz me', {icon: 'target', title: 'Open a quiz from the current section when available', onClick: () => practise('quiz')}),
    button('Worked solution', {icon: 'check', title: 'Draft a request for a worked example and a check you can try', onClick: () => fill(ACTION_TEXT.worked(topicTitle()))}),
    button('Exam exercise', {icon: 'sparkle', title: 'Draft exam questions with marks and a worked review after you try',
      onClick: () => fill(ACTION_TEXT.exam(topicTitle()))}),
    showFullBtn);
  const guidedHost = h('div', {class: 'lh-tutor-guided-host', dataset: {part: 'guided-tutor'}});
  const guidedClose = button('Close', {icon: 'close', attrs: {title: 'Close Guided Study and keep this conversation'}});
  guidedClose.dataset.part = 'guided-study-close';
  guidedClose.addEventListener('click', () => closeGuided({focus: true}));
  const guidedShell = h('li', {class: 'lh-guided-inline', hidden: true,
    attrs: {'aria-label': 'Guided Study conversation card'}, dataset: {part: 'guided-artifact', role: 'artifact'}},
    h('div', {class: 'lh-guided-inline-head'},
      h('div', null, h('p', {class: 'lh-kicker', text: 'Study Loop'}),
        h('p', {class: 'lh-small', text: 'The saved five-phase journey appears here in the conversation. Your tutor and message box stay available.'})),
      guidedClose),
  guidedHost);
  const projectQuick = createProjectQuickCard({
    api,
    getCourseId: () => courseId,
    onOpenProjectsTab: pid => {
      if (pid) setActiveProject(courseId, pid);
      ctx.navigate({view: 'projects'});
    },
    onClose: () => toggleProjectQuick(false, {focus: true}),
  });
  const suggestionBox = h('div', {class: 'lh-tutor-next-activity', hidden: true, dataset: {part: 'adaptive-suggestion'}});
  const modeInvitation = h('section', {class: 'lh-tutor-mode-invitation', hidden: true,
    attrs: {'aria-label': 'Tutor mode invitation'}});
  const chatBody = h('div', {class: 'lh-chat-body', dataset: {part: 'tutor-conversation'}},
    statusBox, log, suggestionBox, modeInvitation, h('div', {class: 'lh-chat-activity'}, typing, elapsed, jump));
  const chat = h('section', {class: 'lh-card lh-chat', attrs: {'aria-label': 'Course tutor'}},
    head, chatBody, projectQuick.el, h('div', {class: 'lh-chat-controls'}, actions, tools), composer.form);
  const historyCard = h('section', {class: 'lh-card'}, h('h2', {text: 'Your conversations'}), history);
  const ideasCard = h('section', {class: 'lh-card lh-tutor-ideas'},
    h('h2', {text: 'Suggestions'}), chips);
  const side = h('aside', {class: 'lh-stack lh-tutor-side', attrs: {'aria-label': 'Suggestions and conversations'}}, ideasCard, historyCard);
  function openHistory() {
    historyDialog = dialog({title: 'Your conversations', body: () => history});
    historyDialog.done.then(() => { historyCard.appendChild(history); historyDialog = null; });
  }
  function openIdeas() {
    ideasDialog = dialog({title: 'Suggestions', body: () => chips});
    ideasDialog.done.then(() => { ideasCard.appendChild(chips); ideasDialog = null; });
  }
  function openControlHelp() {
    const entries = [
      ['Expand', 'Give the conversation more room inside Learning Hub. Press Escape to return.'],
      ['New conversation (+)', 'Start a separate chat on the selected topic and choose whether to use earlier course study.'],
      ['Guided study', 'Work through warm-up, reading, tutor discussion, quiz and summary.'],
      ['Quiz me', 'Use existing practice questions for the most relevant available scope.'],
      ['Worked solution / Exam exercise', 'Put an editable prompt in the message box. You decide when to send it.'],
      ['Model / Thinking / Mode', 'Choose who replies, how much thinking effort the model uses, and how the tutor teaches.'],
      ['Create', 'Choose a format and course scope, then make a study resource.'],
      ['Worksheet', 'Edit and run Python, SQL, statistics, or math. Share your attempt in the composer when you want feedback.'],
      ['Tutor settings', 'Choose when the tutor offers resources or a session pack.'],
    ];
    dialog({title: 'Tutor controls', body: () => h('dl', {class: 'lh-tutor-control-help'},
      entries.map(([label, text]) => [h('dt', {text: label}), h('dd', {text})]))});
  }
  function openPracticeWorksheet(fromCode) {
    const target = session;
    const id = target?.state().sessionId;
    if (worksheet || !id) return;
    const handle = openWorksheet({root: el, win, dialog, render, api, course: courseId, sessionId: id,
      sectionId: tutorSectionId(), slotKey: target.state().slot, topic: topicTitle(), fromCode,
      onAsk: prompt => {
        const current = composer.value().trim();
        if (target === session) fill(current ? `${current}\n\n${prompt}` : prompt);
      }});
    worksheet = handle;
    handle.done.then(() => { if (worksheet === handle) worksheet = null; });
    return handle;
  }
  function openNewChat() {
    if (!session) return;
    const target = session;
    const useContext = h('input', {type: 'checkbox', checked: true});
    const choice = dialog({title: 'New conversation', description: sectionTitle(store.get()) || topicTitle(),
      body: () => h('div', {class: 'lh-tutor-context-choice'},
        h('label', null, useContext, h('span', {text: 'Use earlier study from this course'})),
        h('p', {class: 'lh-small', text: 'Includes recent questions, study checkpoints and confirmed attempts when available. Turn it off to start with this topic and its materials.'})),
      actions: [{label: 'Cancel'}, {label: 'Start conversation', value: 'start', primary: true}],
    });
    choice.done.then(async action => {
      if (action === 'start' && target === session && await target.startNew({carryContext: useContext.checked}) && target === session) input.focus();
    });
  }
  async function toggleProjectQuick(next, {focus = false} = {}) {
    projectOpen = !!next;
    projectQuick.el.hidden = !projectOpen;
    projectBtn.setAttribute('aria-expanded', String(projectOpen));
    projectBtn.setAttribute('aria-pressed', String(projectOpen));
    if (projectOpen) {
      await projectQuick.refresh();
      if (focus) projectQuick.el.querySelector('button')?.focus?.();
    } else if (focus) {
      projectBtn.focus();
    }
  }
  const tutorLayout = h('div', {class: 'lh-tutor', dataset: {guidedOpen: 'false', expanded: 'false'}}, chat, side);
  el.append(chatFind.bar, tutorLayout);
  const disposeHints = mountTutorHints(el, win);
  for (const control of el.querySelectorAll('.lh-chat-controls [title], .lh-chat-head-actions [title]')) tutorHint(control);
  /** Escape leaves study-focus mode and returns focus to the control, matching the shell's own
   *  focus mode. Scoped to this panel and only while focus mode is on, so it never swallows the
   *  Escape other controls (the model list, the settings popover) rely on. */
  const onFocusKey = event => {
    if (event.key !== 'Escape' || !chatExpanded) return;
    event.preventDefault();
    event.stopPropagation();
    setChatExpanded(false, {focus: true});
  };
  el.addEventListener('keydown', onFocusKey);
  const follower = createScrollFollower(log, {onChange: following => { if (following) jump.hidden = true; }});
  let findingHistory = false, historyRead = null, olderCursor = null, historyError = false;
  let archive = [], archiveKeys = [], lastLiveRows = null, lastLiveCursor = null;
  function cancelHistoryRead() {
    historyRead?.abort();
    historyRead = null;
    historyError = false;
    chatFind.setCoverage();
  }

  function resetHistoryFind() {
    chatFind.setPane(null);
    cancelHistoryRead();
    olderCursor = null;
    archive = [];
    archiveKeys = [];
    lastLiveRows = null;
    lastLiveCursor = null;
  }

  function retainRowsThatLeaveTheLivePage(s) {
    if (lastLiveRows === s.rows) return;
    if (olderCursor !== null && lastLiveRows && s.historyCursor > lastLiveCursor) {
      const seen = new Set(rowKeys(s.rows));
      const previousKeys = rowKeys(lastLiveRows);
      const boundary = previousKeys.findIndex(key => seen.has(key) && !key.startsWith('i-'));
      if (boundary < 0) {
        cancelHistoryRead();
        olderCursor = null;
        archive = [];
        archiveKeys = [];
      } else if (boundary > 0) {
        archive.push(...lastLiveRows.slice(0, boundary));
        archiveKeys.push(...previousKeys.slice(0, boundary).map(key => key.startsWith('i-') ? `archive-tail-${lastLiveCursor}-${key}` : key));
      }
    }
    lastLiveRows = s.rows;
    lastLiveCursor = s.historyCursor;
  }

  async function searchEarlierMessages({retry = false} = {}) {
    const target = session, s = target?.state();
    if (!findingHistory || !s || historyRead || (historyError && !retry)) return;
    if (!s.everRead || s.readError) {
      chatFind.setCoverage(s.readError ? 'Partial coverage. The conversation could not be read.' : 'Reading the conversation…');
      return;
    }
    if (s.historyUnavailable) {
      chatFind.setCoverage('The saved conversation is unavailable.');
      return;
    }
    let before = olderCursor ?? s.historyCursor;
    if (before === 0) { chatFind.setCoverage(); return; }
    if (before === null) {
      chatFind.setCoverage('Partial coverage. Earlier messages could not be verified.', true);
      if (retry) void target.poll();
      return;
    }
    const request = new win.AbortController();
    olderCursor = before;
    historyRead = request;
    historyError = false;
    chatFind.setCoverage('Searching earlier messages…');
    try {
      while (before > 0 && !request.signal.aborted) {
        const page = await target.readEarlier(before, request.signal);
        if (!page || request.signal.aborted || session !== target) return;
        const keys = rowKeys(page.rows).map(key => key.startsWith('i-') ? `archive-${before}-${key}` : key);
        archive = [...page.rows, ...archive];
        archiveKeys = [...keys, ...archiveKeys];
        olderCursor = before = page.cursor;
        drawLog(s);
        await Promise.allSettled(keys.map(key => items.get(key)?.done));
      }
      if (!request.signal.aborted) chatFind.setCoverage();
    } catch {
      if (!request.signal.aborted && session === target) {
        historyError = true;
        chatFind.setCoverage('Partial coverage. Earlier messages could not be loaded.', true);
      }
    } finally {
      if (historyRead === request) historyRead = null;
    }
  }

  const stopGuidedAutoAlign = () => { guidedAlignUntil = 0; };
  log.addEventListener('scroll', () => log.toggleAttribute('data-scrolled', log.scrollTop > 1), {passive: true});
  log.addEventListener('pointerdown', stopGuidedAutoAlign);
  log.addEventListener('wheel', stopGuidedAutoAlign, {passive: true});
  log.addEventListener('touchstart', stopGuidedAutoAlign, {passive: true});

  const pin = () => {
    if (guidedOpen && Date.now() < guidedAlignUntil) { alignGuided(); return; }
    if (follower.following()) log.scrollTop = log.scrollHeight;
    else jump.hidden = false;
  };

  const EXPANDED_KEY = 'learning-hub:tutor-expanded:v1:';
  /** The Hub root (.lh-app). Study-focus mode sets data-tutor-focus on it so CSS can overlay
   *  the tutor chat across the whole Hub, hiding the sidebar, top bar, header and tab strip —
   *  all in-Hub, unlike "Open in full chat" which opens a separate KiroCrew browser window. */
  function appRoot() { return el.closest('.lh-app') || null; }
  function fitChat() {
    if (!visible || !chat.isConnected) return;
    const viewport = win.visualViewport;
    const root = appRoot();
    const viewportHeight = viewport?.height || win.innerHeight;
    const compactKeyboard = input.ownerDocument.activeElement === input && viewportHeight < 540;
    if (root) root.toggleAttribute('data-compact-keyboard', compactKeyboard);
    const viewportTop = viewport?.offsetTop || 0;
    // Safari can pan both the layout and visual viewports to the old textarea location.
    // The compact chat already fits the keyboard viewport; keep it at the document origin.
    if (compactKeyboard && viewportTop > 0 && win.scrollY > 0) win.scrollTo({top: 0, behavior: 'instant'});
    const top = Math.max(viewportTop, chat.getBoundingClientRect().top);
    const height = viewportTop + viewportHeight - top - 4;
    tutorLayout.style.setProperty('--lh-chat-available', `${Math.max(220, Math.floor(height))}px`);
  }
  win.addEventListener('resize', fitChat);
  win.visualViewport?.addEventListener('resize', fitChat);
  win.visualViewport?.addEventListener('scroll', fitChat);
  input.addEventListener('focus', fitChat);
  input.addEventListener('blur', fitChat);
  function storedExpanded(id) {
    try { return storage?.getItem(EXPANDED_KEY + id) === 'true'; } catch { return false; }
  }
  function syncTutorLayout() {
    const fullWidth = guidedOpen || chatExpanded;
    tutorLayout.dataset.guidedOpen = guidedOpen ? 'true' : 'false';
    tutorLayout.dataset.expanded = chatExpanded ? 'true' : 'false';
    side.hidden = fullWidth;
    const ctl = focusControl(chatExpanded);
    expandBtn.setAttribute('aria-label', ctl.label);
    expandBtn.setAttribute('aria-pressed', ctl.pressed);
    tutorHint(expandBtn, ctl.title);
    const shape = chatExpanded ? 'collapse' : 'expand';
    if (expandBtn.firstChild.dataset.icon !== shape) expandBtn.replaceChildren(icon(shape));
    const currentTopic = sectionTitle(store.get());
    focusTopic.hidden = !chatExpanded && !currentTopic;
    focusTopic.textContent = chatExpanded ? focusTitle(currentTopic) : currentTopic;
    const root = appRoot();
    if (root) root.dataset.tutorFocus = (chatExpanded && visible) ? 'true' : 'false';
    const findPlacement = chatExpanded && visible ? headActions : findTools || headActions;
    if (chatFind.trigger.parentNode !== findPlacement) findPlacement.append(chatFind.trigger);
    if (visible) win.requestAnimationFrame(fitChat);
  }
  function setChatExpanded(next, {focus = false, remember = true} = {}) {
    chatExpanded = !!next;
    syncTutorLayout();
    pin();
    if (focus) expandBtn.focus({preventScroll: true});
    if (remember && courseId) {
      try { storage?.setItem(EXPANDED_KEY + courseId, chatExpanded ? 'true' : 'false'); } catch { /* storage denied */ }
    }
  }

  function readGuidedFlags(id) {
    try {
      return guidedRestoreDecision(storage?.getItem(GUIDED_OPEN_KEY + id), storage?.getItem(TUTOR_SURFACE_KEY + id));
    } catch { return {open: false, clearStale: false}; }
  }

  function clearGuidedFlags(id) {
    try { storage?.removeItem(GUIDED_OPEN_KEY + id); } catch { /* storage denied */ }
    try { storage?.removeItem(TUTOR_SURFACE_KEY + id); } catch { /* storage denied */ }
  }

  function disposeJourney() {
    if (typeof journeyDispose === 'function') {
      try { journeyDispose(); } catch { /* the Tutor chat still needs to close */ }
    }
    journeyDispose = null;
    guidedHost.replaceChildren();
  }

  function placeGuided() {
    if (guidedOpen && log.lastChild !== guidedShell) log.appendChild(guidedShell);
    if (!guidedOpen) guidedShell.remove();
  }

  function alignGuided() {
    if (!guidedOpen || !guidedShell.isConnected) return;
    const top = guidedShell.getBoundingClientRect().top - log.getBoundingClientRect().top + log.scrollTop;
    if (typeof log.scrollTo === 'function') log.scrollTo({top: Math.max(0, top - 4)});
    else log.scrollTop = Math.max(0, top - 4);
    guidedShell.dataset.aligned = 'true';
  }

  function scheduleGuidedAlign() {
    guidedAlignUntil = Date.now() + 4000;
    win.clearTimeout(guidedAlignTimer);
    guidedAlignTimer = 0;
    alignGuided();
    if (typeof win.requestAnimationFrame === 'function') win.requestAnimationFrame(alignGuided);
    guidedAlignTimer = win.setTimeout(() => {
      guidedAlignTimer = 0;
      alignGuided();
    }, 180);
  }

  function mountGuided() {
    if (!visible || !guidedOpen || journeyDispose) return;
    journeyDispose = mountJourney(guidedHost, ctx, {embedded: true, onReady: scheduleGuidedAlign});
  }

  function openGuided({focus = false, remember = true} = {}) {
    guidedOpen = true;
    follower.stopFollowing();
    guidedShell.hidden = false;
    guidedBtn.setAttribute('aria-expanded', 'true');
    guidedBtn.setAttribute('aria-pressed', 'true');
    tutorLayout.dataset.guidedOpen = 'true';
    syncTutorLayout();
    if (session) session.setActive(visible);
    mountGuided();
    placeGuided();
    scheduleGuidedAlign();
    if (focus) guidedBtn.focus({preventScroll: true});
    if (remember && courseId) {
      try { storage?.setItem(GUIDED_OPEN_KEY + courseId, 'true'); } catch { /* storage denied */ }
    }
  }

  function closeGuided({focus = false, remember = true} = {}) {
    guidedOpen = false;
    guidedAlignUntil = 0;
    win.clearTimeout(guidedAlignTimer);
    guidedAlignTimer = 0;
    guidedShell.hidden = true;
    guidedBtn.setAttribute('aria-expanded', 'false');
    guidedBtn.setAttribute('aria-pressed', 'false');
    tutorLayout.dataset.guidedOpen = 'false';
    syncTutorLayout();
    disposeJourney();
    guidedShell.remove();
    follower.toBottom();
    if (focus) guidedBtn.focus({preventScroll: true});
    if (remember && courseId) {
      try { storage?.setItem(GUIDED_OPEN_KEY + courseId, 'false'); } catch { /* storage denied */ }
    }
  }

  const artifactRows = new WeakMap();
  let lastActionAt = 0;

  function fillWithoutHijack(text) {
    if (!session) return;
    if (session.state().readOnly) { toast('Open a writable conversation to use this prompt.'); return; }
    composer.setValue(text);
    session.setDraft(text, {resource: false});
    if (follower.following()) input.focus({preventScroll: true});
    note.textContent = 'Draft ready in composer. Read or edit it, then press Send.';
  }

  function defaultActionWorksheetLang() {
    if (courseId === 'sql-databases') return 'sql';
    if (['german', 'german-c1', 'spanish', 'interdisciplinary-knowledge', 'communication-business'].includes(courseId)) return 'scratchpad';
    return 'python';
  }

  const LH_ACTION_HANDLERS = Object.freeze({
    open_section: p => {
      const outline = store.get().course.outline;
      const unit = outline?.units?.find(u => (!p.unit_id || p.unit_id === u.id) && u.sections?.some(s => s.id === p.section_id));
      if (!unit) { toast('That lesson is unavailable. Continue with your question in this chat.'); return false; }
      ctx.navigate({unit: unit.id, section: p.section_id, view: 'study'});
      return true;
    },
    open_tab: p => ctx.navigate({view: p.tab}),
    start_timer: p => api.post(api.paths.studyTimerAction('start'), {
      course_id: courseId,
      topic_id: p.topic_id || topicId || undefined,
      preset: 'custom',
      focus_minutes: p.minutes || 25,
    }).then(() => toast(`Started ${p.minutes || 25}-minute focus timer.`), err => toast(friendlyError(err))),
    review_flashcards: (p, opts) => practise('flashcards', {...opts, scope: p.scope}),
    open_worksheet: p => {
      const lang = p.language === 'scratchpad' ? 'scratchpad' : (worksheetLanguage(p.language) || defaultActionWorksheetLang());
      if (p.section_id && p.section_id !== tutorSectionId()) return false;
      return openPracticeWorksheet({language: lang, text: p.seed_text || ''});
    },
    copy_gemini_prompt: (p, opts) => voiceAvailable() && (!p.section_id || p.section_id === tutorSectionId()) &&
      openVoicePrompt({activity: opts?.handoff}),
    open_voice_import: () => openVoicePrompt({initialView: 'ingest'}),
    draft_reminders_preview: () => openOutreachDialog({api, dialog, toast, courseId, initialPreview: 'reminders'}),
    start_quiz: (p, opts) => practise('quiz', {...opts, sectionId: p.section_id}),
    start_tense_contrast: (p, opts) => p.section_id === TENSE_CONTRAST_SECTION &&
      opts?.current?.() && showTenseContrast(p.response_type),
    open_guided_study: () => { openGuided({focus: false}); return true; },
    run_worked_solution: p => fillWithoutHijack(ACTION_TEXT.worked(p.topic || topicTitle())),
    run_exam_exercise: p => fillWithoutHijack(ACTION_TEXT.exam(p.topic || topicTitle())),
    start_trivia: () => practise('trivia'),
    start_mixed_practice: () => practise('mixed'),
    start_mock_exam: (_params, activity) => {
      ctx.store?.set?.({practiceIntent: activity?.handoff
        ? {view: 'exam', courseId, handoff: activity.handoff}
        : 'exam'});
      ctx.navigate({view: 'practice'});
      return store.get().route.view === 'practice';
    },
    start_exam_steps: p => practise('steps', {sectionId: p.section_id}),
    open_project_studio: p => {
      if (p?.project_id) setActiveProject(courseId, p.project_id);
      ctx.navigate({view: 'projects'});
      return store.get().route.view === 'projects';
    },
    show_weak_areas: () => showWeakAreas(),
    open_end_session: () => {
      const endBtn = headerSlot.querySelector('button');
      if (endBtn) endBtn.click();
      else toast('End session is available once this conversation has activity.');
    },
  });

  function runAllowlistedAction(act, options) {
    const handler = act?.kind && Object.hasOwn(LH_ACTION_HANDLERS, act.kind) ? LH_ACTION_HANDLERS[act.kind] : null;
    return handler?.(act?.params || {}, options);
  }

  // Historical render blocks never choose the learner's mode or open a handoff.
  // Native suggestions own activities that require an explicit learner decision.
  const NATIVE_HANDOFFS = new Set(['open_worksheet', 'open_project_studio', 'copy_gemini_prompt',
    'start_quiz', 'start_mock_exam', 'review_flashcards', 'start_tense_contrast']);
  function appendActions(renderOut, staged) {
    const acts = (Array.isArray(renderOut?.actions) ? renderOut.actions : [])
      .filter(act => Object.hasOwn(LH_ACTION_HANDLERS, act?.kind) && !NATIVE_HANDOFFS.has(act.kind));
    if (!acts.length) return;
    staged.append(h('div', {class: 'lh-action-bar', dataset: {part: 'action-bar'}, attrs: {role: 'group', 'aria-label': 'Coaching actions'}},
      ...acts.map(act => {
        const btn = button(act.label, {cls: 'lh-btn-sm lh-action-pill', onClick: () => {
          const now = Date.now();
          if (session?.state().readOnly || btn.dataset.busy === '1' || now - lastActionAt < 400) return;
          lastActionAt = now;
          btn.dataset.busy = '1';
          win.setTimeout(() => { delete btn.dataset.busy; }, 400);
          runAllowlistedAction(act);
        }});
        btn.dataset.actionKind = act.kind;
        return btn;
      })));
  }

  let lastSuggestionRender = '', activityInFlight = null, pendingReceipt = null;

  async function decideActivity(id, presentedAttempt, choice) {
    const target = session;
    if (!target || activityInFlight || target.busy()) return;
    const state = target.state();
    const generation = state.generation;
    const sameConversation = () => target === session && target.state().generation === generation;
    const current = () => sameConversation() && visible;
    const suggestion = state.suggestion;
    if (suggestion?.id !== id || suggestion.attempt !== presentedAttempt) return;
    activityInFlight = {id, target};
    renderActivity(state);
    try {
      if (choice === 'acknowledge') {
        const receipt = pendingReceipt;
        if (!receipt || receipt.attempt !== presentedAttempt) return;
        const result = await target.decideSuggestion(id, receipt.decision, {attempt: receipt.attempt});
        if (result && pendingReceipt === receipt) pendingReceipt = null;
        return;
      }
      const result = await target.decideSuggestion(id, choice, {attempt: presentedAttempt});
      if (choice === 'declined') {
        if (result && current()) input.focus({preventScroll: true});
        return;
      }
      if (!result?.changed || result.suggestion.state !== 'accepted') return;
      const {attempt} = result.suggestion;
      const handoff = {id, attempt, session_id: state.sessionId};
      let executed = false;
      try {
        if (current()) executed = !!await runAllowlistedAction(result.suggestion.action, {current, handoff, strict: true});
      } catch (err) { if (current()) toast(friendlyError(err, 'This activity could not open.')); }
      const decision = executed ? 'executed' : 'failed';
      const receipt = {id, attempt, decision};
      if (sameConversation()) pendingReceipt = receipt;
      const ack = await target.decideSuggestion(id, decision, {attempt, announce: false});
      if (ack && pendingReceipt === receipt) pendingReceipt = null;
    } finally {
      if (activityInFlight?.target === target && activityInFlight.id === id) activityInFlight = null;
      if (current()) renderActivity(target.state());
    }
  }

  function renderActivity(s) {
    const offer = s.suggestion;
    const actionable = offer?.state === 'proposed' || offer?.state === 'failed';
    const needsReceipt = !!offer && offer.id === pendingReceipt?.id && offer.attempt === pendingReceipt.attempt;
    const show = !s.readOnly && Number.isSafeInteger(offer?.attempt)
      && (NATIVE_HANDOFFS.has(offer.action?.kind) || offer.action?.kind === 'open_guided_study')
      && (actionable || needsReceipt || offer.state === 'accepted');
    suggestionBox.hidden = !show;
    if (!show) {
      lastSuggestionRender = '';
      replace(suggestionBox);
      return;
    }
    const waiting = !!activityInFlight || session.busy();
    const signature = JSON.stringify([offer, needsReceipt, waiting, s.suggestionError]);
    if (signature === lastSuggestionRender) return;
    lastSuggestionRender = signature;
    const startLabel = offer.state === 'failed' ? 'Try again' : offer.action.kind === 'start_mock_exam' ? 'Open exam setup' : 'Start activity';
    const start = button(needsReceipt ? 'Retry saving' : startLabel, {icon: 'arrow', primary: true,
      onClick: () => decideActivity(offer.id, offer.attempt, needsReceipt ? 'acknowledge' : 'accepted')});
    const stay = button('Stay in chat', {onClick: () => decideActivity(offer.id, offer.attempt, 'declined')});
    start.dataset.choice = 'start';
    stay.dataset.choice = 'stay';
    const focus = suggestionBox.contains(el.ownerDocument.activeElement) ? el.ownerDocument.activeElement.dataset.choice : '';
    start.disabled = stay.disabled = waiting;
    replace(suggestionBox,
      h('section', {attrs: {'aria-label': 'Suggested activity', tabindex: '-1'}},
        h('h3', {text: offer.activity}),
        h('p', {class: 'lh-small', text: offer.objective}),
        h('p', {text: offer.reason}),
        h('p', null, h('strong', {text: 'Success means '}), offer.success_criterion),
        h('p', {class: 'lh-small', attrs: {role: 'status'},
          text: s.suggestionError || (offer.state === 'failed' ? 'The activity could not open. Try again or stay in chat.'
            : offer.state === 'accepted' && !waiting && !needsReceipt ? 'This activity was already accepted.' : '')}),
        (actionable || needsReceipt) ? h('div', {class: 'lh-row'}, start, actionable && !needsReceipt ? stay : null) : null));
    if (focus) {
      const target = !waiting && suggestionBox.querySelector(`[data-choice="${focus}"]`);
      (target || suggestionBox.firstElementChild).focus({preventScroll: true});
    }
  }

  function rowItem(row, key, writable) {
    if (row.role === 'error' || row.role === 'system' || row.role === 'notice') {
      return {li: h('li', {class: 'lh-chat-event', dataset: {key, role: row.role, retrying: row.retrying ? 'true' : null}},
        icon(row.role === 'error' ? (row.retrying ? 'retry' : 'alert') : 'chat'), h('span', {text: row.content})), done: null};
    }
    if (row.role === 'stopped') {
      const marked = row.content === 'stopped-reply';
      return {li: h('li', {class: 'lh-stopped', dataset: {key, role: 'stopped', marked: marked ? 'true' : 'false'},
        text: marked ? 'Reply stopped.' : 'You stopped the reply before the tutor wrote anything.'}), done: null};
    }
    if (!SPEAKERS[row.role]) {
      let toolIcon = icon('tool-spinner', {className: 'lh-icon lh-step-icon'});
      const stepTitle = h('span', {dataset: {part: 'step-title'}});
      const summary = h('summary', null, toolIcon, stepTitle);
      const output = h('pre');
      const details = h('details', null, summary, output);
      const li = h('li', {class: 'lh-step', dataset: {key, role: row.role}}, details);
      const update = next => {
        const status = next.role === 'error' || next.error ? 'error'
          : next.role === 'tool' && next.done === false ? 'running' : 'done';
        li.dataset.status = status;
        toolIcon = icon(status === 'running' ? 'tool-spinner' : status === 'error' ? 'tool-alert' : 'tool-check', {className: 'lh-icon lh-step-icon'});
        summary.replaceChildren(toolIcon, stepTitle);
        stepTitle.textContent = next.tool || (next.role === 'thinking' ? 'Tutor activity' : 'A step the tutor took');
        output.textContent = next.content;
      };
      update(row);
      return {li, done: null, update};
    }
    const me = row.role === 'user';
    const owner = session, ownerGeneration = owner?.state().generation;
    const current = () => owner === session && owner?.state().generation === ownerGeneration;
    const content = h('div', {class: 'lh-chat-message-content'});
    const bubble = h('div', {class: me ? 'lh-bubble' : 'lh-bubble lh-rich'}, content);
    const status = h('div', {class: 'lh-state', hidden: true});
    const li = h('li', {class: `lh-msg ${me ? 'me' : 'tutor'}`, dataset: {key}},
      h('div', {class: 'lh-who', text: me ? 'You' : 'Tutor'}), bubble, status);
    const item = {li, bubble, done: null, update};
    let version = 0, lastRenderAt = 0, renderTimer = 0, pendingRender = null;
    let referencePanel = null;
    function update(next) {
      Object.assign(li.dataset, {role: next.role, pending: String(!!next.pending), stopped: String(!!next.stopped)});
      bubble.dataset.streaming = String(next.role === 'streaming');
      if (next.role !== 'streaming') delete bubble.dataset.streaming;
      status.dataset.state = next.stopped ? 'stopped' : '';
      status.textContent = next.pending ? 'Sending…' : next.stopped ? 'Stopped: the tutor did not finish this reply.' : '';
      status.hidden = !status.textContent;
      if (me) {
        const revision = ++version;
        const words = h('div', {text: next.content});
        if (next.image && owner?.state().slot) {
          const url = paths.tutorAttachedImage(courseId, owner.state().slot, next.image.id);
          content.replaceChildren(h('img', {class: 'lh-message-tutor-image', src: url, alt: next.image.name, loading: 'lazy'}), words);
        } else {
          content.replaceChildren(words);
        }
        const formulas = mathSpans(next.content);
        item.done = formulas.length
          ? learnerMathFragment(content.ownerDocument, render, next.content, formulas).then(fragment => {
            if (revision === version) {
              words.replaceChildren(fragment);
              containTutorMath(words);
              updateTutorMathOverflow(words);
            }
            return {render: null, bubble};
          }) : Promise.resolve({render: null, bubble});
        if (next.references?.length && !referencePanel) {
          referencePanel = h('aside', {class: 'lh-tutor-reference', attrs: {'aria-label': 'Course reference'}},
            h('div', {class: 'lh-tutor-reference-label', text: 'Course reference'}),
            next.references.map(note => h('div', {dataset: {referenceId: note.id}},
              h('a', {href: note.url, target: '_blank', rel: 'noopener noreferrer', text: note.title}),
              h('p', {text: note.text}))));
          li.appendChild(referencePanel);
        } else if (!next.references?.length && referencePanel) {
          referencePanel.remove();
          referencePanel = null;
        }
        return;
      }
      const streaming = next.role === 'streaming';
      const now = Date.now();
      if (streaming && lastRenderAt && now - lastRenderAt < 250) {
        version += 1;
        pendingRender = next;
        if (!renderTimer) renderTimer = win.setTimeout(() => {
          renderTimer = 0;
          const latest = pendingRender; pendingRender = null;
          if (latest) renderMessage(latest, false);
        }, Math.max(0, 250 - (now - lastRenderAt)));
        return;
      }
      if (!streaming) {
        win.clearTimeout(renderTimer); renderTimer = 0; pendingRender = null;
      }
      renderMessage(next, !streaming);
    }
    function renderMessage(next, hydrate) {
      if (!current()) return;
      lastRenderAt = Date.now();
      const id = ++version;
      const markdown = next.replyVisual?.stage === 'predict' ? '' : next.practiceMarkdown ?? next.content;
      const incomplete = !hydrate || next.stopped || next.completion === 'incomplete';
      const options = next.preserveOptionSource ? {markdown, labels: []} : extractQuickReplies(markdown, incomplete);
      if (['chronology', 'chronology-notes'].includes(next.replyVisual?.kind)) {
        content.replaceChildren();
        chronologyReply(content, options.markdown, next.replyVisual.kind === 'chronology' ? next.replyVisual : null, win);
        bubble.dataset.render = 'escaped';
        delete bubble.dataset.truncated;
        item.done = Promise.resolve({render: null, bubble});
        pin();
        return;
      }
      const staged = h('div');
      const scenario = hydrate && next.replyVisual?.kind === 'scenario' ? next.replyVisual.mode : undefined;
      item.done = render.intoResult(staged, options.markdown, {scenario}).then(out => {
        if (id === version && current()) {
          if (hydrate) {
            const wsHandler = writable ? (language, text) => openPracticeWorksheet({language: worksheetLanguage(language), text}) : null;
            enhanceCode(staged, {win, onWorksheet: wsHandler});
            const curState = session?.state?.();
            hydrateChecks(staged, {
              api: writable ? api : null,
              courseId,
              sessionId: curState?.sessionId || null,
              topicId: topicId || curState?.topicId || null,
              sectionId: tutorSectionId(),
              slotKey: curState?.slot || null,
              messageKey: key.startsWith('m-') || key.startsWith('s-') ? key : '',
            });
            if (next.replyVisual && !staged.dataset.truncated) {
              if (next.replyVisual.kind === 'interval-entry') appendIntervalPractice(staged, next.replyVisual.solo);
              else if (next.replyVisual.kind === 'signed-area') prependArea(staged, next.replyVisual);
              else if (next.replyVisual.kind === 'telescoping-partial-sums') appendTelescoping(staged);
              else if (['geometric-series', 'binomial-distribution'].includes(next.replyVisual.kind)) {
                prependDistribution(staged, next.replyVisual);
              }
              else if (!scenario) appendWorkedVisual(staged, next.replyVisual, next.content);
            }
            if (next.foldModelSimulatorSource && next.replyVisual?.sim_id !== 'conv2d-stepper' && !staged.dataset.truncated) {
              discloseUnavailableSimulatorSources(staged, next.content);
            }
            for (const comparison of staged.querySelectorAll('[data-part="scenario"][data-mode="compare"]')) {
              const group = uid('lh-scenario');
              for (const details of comparison.querySelectorAll(':scope > details')) details.name = group;
            }
            for (const explanation of staged.querySelectorAll('[data-part="scenario"] .lh-scenario-body[hidden]')) {
              const reveal = explanation.parentElement;
              reveal.addEventListener('toggle', () => { explanation.hidden = !reveal.open; });
            }
            if (scenario === 'proportion') hydrateProportions(staged);
            if (next.formattedExplorer && !next.stopped && !staged.dataset.truncated) appendFormattedExplorer(staged, next.formattedExplorer);
            hydrateSimulators(staged, {onWorksheet: wsHandler});
            if (writable) hydrateProjectCards(staged, async spec => {
              const cid = courseId;
              const files = Array.isArray(spec?.files) ? spec.files : [];
              if (cid && api?.paths?.projectStudio && files.length) {
                try {
                  const applied = await api.post(api.paths.projectStudio(cid), {action: 'apply-skeleton', title: spec.title, runner: spec.runner, files});
                  if (applied?.project?.project_id) setActiveProject(cid, applied.project.project_id);
                  ctx.navigate({view: 'projects'});
                  toast?.('Skeleton applied — workspace opened in Projects tab.');
                } catch (err) { toast?.(friendlyError(err, 'Could not apply project skeleton.')); }
              }
            });
          }
          if (!next.preserveOptionSource) enhanceQuickChips(staged, {
            labels: options.labels,
            onPick: writable && !incomplete ? label => {
              if (/^here is my answer/i.test(label) || /^submit my answer/i.test(label)) {
                fill(`${label}: `, true, {resource: false});
              } else {
                sendText(label);
              }
            } : null,
          });
          if (hydrate && writable) appendActions(out.render, staged);
          if (next.nativeActivity) staged.querySelectorAll('.lh-sim-error').forEach(node => node.remove());
          enhanceTutorTables(staged);
          containTutorMath(staged);
          content.replaceChildren(...staged.childNodes);
          updateTutorMathOverflow(content);
          bubble.dataset.render = staged.dataset.render;
          if (staged.dataset.truncated) bubble.dataset.truncated = staged.dataset.truncated;
          else delete bubble.dataset.truncated;
          pin();
        }
        return {render: out.render, bubble};
      });
    }
    update(row);
    return item;
  }

  /** Reconcile the transcript without moving rows that are already in place. */
  function syncRows(s) {
    const {rows} = mergeTranscript(s.rows, s.pending);
    const keys = rowKeys(rows);
    const activeKeys = new Set(keys);
    const busy = s.sending || s.awaiting || s.running || s.stopping;
    const modelSources = new Set();
    const practices = new Map();
    const nativeCompanions = new Set();
    const exclusiveCompanions = new Set();
    const optionSources = new Set();
    const visuals = workedVisuals([...archive.filter((_row, index) => !activeKeys.has(archiveKeys[index])), ...rows], busy,
      (answer, question) => {
        if (exclusiveActivity(question) || question.workedVisual?.stage === 'predict') return;
        if (ARTIFACT_SOURCE_REQUEST.test(question.content)) return;
        if (/<(?:lh-sim|simulator)(?=[\s>])/.test(answer.content)) modelSources.add(answer);
        const practice = legacyCheckPractice(practices.get(answer) ?? answer.content);
        if (practice !== answer.content) practices.set(answer, practice);
      }, (answer, question) => {
        if (OPTION_SOURCE_REQUEST.test(question.content)) optionSources.add(answer);
        if (exclusiveActivity(question)) {
          exclusiveCompanions.add(answer);
          return;
        }
        if (question.workedVisual?.stage === 'predict') return;
        if (nativeActivity(question) || ['geometric-series', 'binomial-distribution'].includes(question.workedVisual?.kind)) {
          nativeCompanions.add(answer);
        }
        if (ARTIFACT_SOURCE_REQUEST.test(question.content)) return;
        const practice = legacyJsonCheckPractice(answer.content, answer.role === 'streaming' && !answer.stopped);
        if (practice !== answer.content) practices.set(answer, practice);
      });
    function reconcile(raw, key, writable) {
      const replyVisual = visuals.get(raw);
      let row = raw;
      if (replyVisual?.kind === 'interval-pending') {
        row = {...raw, content: raw.stopped ? 'The interval exercise stopped.' : 'Waiting for the complete exercise.'};
      } else if (replyVisual?.kind === 'distribution-pending') {
        row = {...raw, content: raw.stopped ? 'The prediction activity stopped.' : 'Preparing the prediction activity.'};
      } else if (replyVisual?.kind === 'chronology-pending') {
        row = {...raw, content: 'Preparing the chronology exercise.'};
      } else if (replyVisual) {
        row = {...raw, replyVisual};
      }
      if (modelSources.has(raw)) row = {...row, foldModelSimulatorSource: true};
      if (practices.has(raw)) row = {...row, practiceMarkdown: practices.get(raw)};
      if (nativeCompanions.has(raw)) row = {...row, nativeActivity: true};
      if (optionSources.has(raw)) row = {...row, preserveOptionSource: true};
      let item = items.get(key);
      if (item?.writable !== writable) item = null;
      if (item && (item.row.content !== row.content || item.row.role !== row.role || !!item.row.pending !== !!row.pending
        || !!item.row.stopped !== !!row.stopped || item.row.done !== row.done || item.row.error !== row.error || item.row.tool !== row.tool ||
        item.row.retrying !== row.retrying || !!item.row.references !== !!row.references ||
        !!item.row.foldModelSimulatorSource !== !!row.foldModelSimulatorSource ||
        item.row.completion !== row.completion || !!item.row.preserveOptionSource !== !!row.preserveOptionSource ||
        item.row.practiceMarkdown !== row.practiceMarkdown || !!item.row.nativeActivity !== !!row.nativeActivity ||
        JSON.stringify(item.row.replyVisual) !== JSON.stringify(row.replyVisual) ||
        JSON.stringify(item.row.formattedExplorer) !== JSON.stringify(row.formattedExplorer))) {
        if (item.update && (item.row.role === row.role || (item.row.role === 'streaming' && row.role === 'assistant'))) item.update(row);
        else item = null;
      }
      if (!item) { item = rowItem(row, key, writable); items.set(key, item); }
      item.row = row;
      item.writable = writable;
      return item;
    }
    follower.update(() => {
      const ordered = [];
      const archiveSeen = new Set(activeKeys);
      const exclusiveCompanionKeys = new Set();
      // These activities fulfill the turn in the Tutor while preserving the original signed reply.
      function skipExclusiveCompanion(row, key) {
        if (!exclusiveCompanions.has(row)) return false;
        items.delete(key);
        exclusiveCompanionKeys.add(key);
        return true;
      }
      function addRow(row, item) {
        ordered.push(item.li);
        const spec = nativeActivity(row);
        if (!spec) {
          delete item.activity;
          return;
        }
        const binding = JSON.stringify(spec);
        if (item.activity?.binding !== binding) {
          const node = h('li', {class: 'lh-msg tutor', dataset: {role: 'activity'}});
          if (row.firstLesson) appendFirstLesson(node, spec);
          else if (row.iteratorPractice) appendIterator(node, spec);
          else if (row.closurePractice) appendClosure(node, spec);
          else if (row.extremaPractice) appendExtrema(node, spec);
          else if (row.foldPractice) appendFold(node, spec);
          else if (row.windowRanks) appendWindowRanks(node, spec);
          else if (row.serEstarPractice) appendSerEstar(node, spec);
          else if (row.germanTicket) appendGermanTicket(node, spec);
          else if (row.fractionBars) appendFractionBars(node, spec);
          else if (row.sequenceFoundations) appendSequenceFoundations(node, spec);
          else {
            appendWorkedVisual(node, spec);
            hydrateSimulators(node);
          }
          item.activity = {binding, node};
        }
        if (item.activity.node.firstElementChild) ordered.push(item.activity.node);
      }
      archive.forEach((row, i) => {
        const key = archiveKeys[i];
        if (archiveSeen.has(key)) return;
        archiveSeen.add(key);
        if (!skipExclusiveCompanion(row, key)) addRow(row, reconcile(row, key, false));
      });
      const addExtras = index => { for (const x of extras) if (x.after === index) ordered.push(x.li); };
      addExtras(0);
      let turn = 'initial', reply = 0;
      rows.forEach((row, i) => {
        const key = keys[i];
        if (skipExclusiveCompanion(row, key)) { addExtras(i + 1); return; }
        const item = reconcile(row, key, !s.readOnly);
        if (row.role === 'user') { turn = key; reply = 0; }
        // A host streaming row carries the newest chunk's sequence, which changes as it grows.
        if (row.role === 'assistant' || row.role === 'streaming') item.li.dataset.findKey = `${turn}:reply-${reply++}`;
        addRow(row, item);
        addExtras(i + 1);
      });
      for (const x of extras) if (x.after > rows.length) ordered.push(x.li);
      for (const key of items.keys()) if (!archiveSeen.has(key)) items.delete(key);
      for (const {anchor, artifact} of s.inline) {
        if (exclusiveCompanionKeys.has(anchor)) continue;
        let card = cards.get(artifact.id);
        if (!card) {
          card = artifactCard(artifact, {api, courseId: s.courseId, render, sessionId: s.sessionId});
          cards.set(artifact.id, card);
        }
        const bubble = anchor && items.get(anchor)?.bubble;
        if (bubble) {
          if (card.parentNode !== bubble) bubble.appendChild(card);
        } else {
          let wrapper = artifactRows.get(card);
          if (!wrapper) {
            wrapper = h('li', {class: 'lh-msg tutor', dataset: {role: 'artifact'}});
            artifactRows.set(card, wrapper);
          }
          if (card.parentNode !== wrapper) wrapper.appendChild(card);
          ordered.push(wrapper);
        }
      }
      if (guidedOpen) ordered.push(guidedShell);
      let cursor = log.firstChild;
      for (const node of ordered) {
        if (node === cursor) cursor = cursor.nextSibling;
        else log.insertBefore(node, cursor);
      }
      while (cursor) { const next = cursor.nextSibling; cursor.remove(); cursor = next; }
      const last = rows.at(-1);
      const activity = !busy || s.approval ? '' : s.sending ? 'Sending your message…'
        : s.queued ? 'Waiting for the tutor to start…'
        : last?.retrying ? last.content
        : last?.role === 'streaming' || s.activity === 'writing' ? 'The tutor is writing…'
        : last?.role === 'tool' && last.done === false ? (last.tool || 'The tutor is using a course tool…')
        : s.activity === 'thinking' ? 'The tutor is thinking…'
        : 'The tutor is working on your reply…';
      if (typing.textContent !== activity) typing.textContent = activity;
      typing.hidden = !activity;
      if (guidedOpen && Date.now() < guidedAlignUntil) alignGuided();
    });
    if (!follower.following() && rows.length) jump.hidden = false;
    return {rows, keys};
  }

  /** Draw the transcript (or its empty line); add-on cards stay in place either way. */
  function drawLog(s) {
    if (s.everRead && !archive.length && !s.rows.length && !s.pending.length && !s.running && !s.awaiting) {
      typing.hidden = true;
      if (!log.querySelector('[data-part="empty"]') || extras.some(entry => entry.li.parentNode !== log)) {
        follower.update(() => log.replaceChildren(h('li', {class: 'lh-small', dataset: {part: 'empty'}, text: s.historyUnavailable
          ? 'The saved transcript for this earlier conversation is unavailable.'
          : s.readOnly ? 'This earlier conversation has no saved messages.' : 'No messages yet. Ask your first question below.'}),
          ...extras.map(x => x.li)));
      }
      placeGuided();
      if (guidedOpen && Date.now() < guidedAlignUntil) alignGuided();
      items.clear();
      return {rows: [], keys: []};
    }
    const empty = log.querySelector('[data-part="empty"]');
    if (empty) empty.remove();
    return syncRows(s);
  }

  function renderModel(s) {
    const blocked = modelBlock(s, session.busy());
    const equivalent = Object.hasOwn(s.localAliases, s.defaultModel) ? s.localAliases[s.defaultModel] : null;
    const defaultRow = s.models.find(m => m.id === (equivalent || s.defaultModel));
    const unavailableDefault = !!equivalent && (!defaultRow || defaultRow.disabled);
    const defaultLabel = s.model ? `Course default (${defaultRow?.label || s.defaultModel})` : 'Course default';
    const list = [{id: DEFAULT, label: unavailableDefault ? `${defaultLabel} · Unavailable` : defaultLabel,
      short: 'Course default', disabled: unavailableDefault}];
    if (s.model) list.push(...s.models.filter(m => m.id !== s.defaultModel && m.id !== equivalent));
    const activeMissing = s.model !== s.defaultModel && isAppManagedTutorModel(s.model) && !s.models.some(m => m.id === s.model && !m.disabled);
    if (s.model && s.model !== s.defaultModel && !list.some(m => m.id === s.model)) {
      const activeLabel = isLocalTutorModel(s.model) ? s.model.slice('localmlx/'.length)
        : isAntigravityTutorModel(s.model) ? s.model.slice('antigravity-cli::'.length) : s.model;
      list.push({id: s.model, label: activeMissing ? `${activeLabel} · Unavailable` : activeLabel,
        disabled: activeMissing});
    }
    const loading = s.modelsState === 'loading' ? 'Loading Tutor models…'
      : s.modelsState === 'unavailable' ? 'The model list could not be loaded just now. Open the list again to retry.' : '';
    modelMenu.update({items: list, value: !s.model || s.model === s.defaultModel ? DEFAULT : s.model, disabled: !!blocked, reason: blocked,
      state: !s.model ? 'unsupported' : (s.modelBusy ? 'switching' : s.modelsState), note: s.model ? loading : '',
      unavailable: s.unavailableLocalModels});
    tutorHint(modelMenu.trigger);
    modelNote.textContent = activeMissing || (s.model === s.defaultModel && unavailableDefault)
      ? 'This model is unavailable. Choose an available Tutor model.'
      : isLocalTutorModel(s.model)
        ? 'Runs on this Mac. The model answers in chat. The app can open existing practice when available.'
        : isAntigravityTutorModel(s.model) ? 'Antigravity answers in Tutor chat.' : s.model ? loading : '';
  }

  let suggestionKey = '';
  let ideasDialog = null;

  /** The mode picker and the box's hint follow this conversation's mode (R17 K9). */
  function renderMode(s) {
    const ready = s.phase === 'ready' && !s.readOnly;
    const blocked = !ready ? 'The mode can be chosen in a writable conversation.'
      : s.modeBusy ? 'Saving your mode choice…' : session.busy() ? 'Change the mode after the tutor finishes.' : '';
    modeMenu.update({items: MODE_ITEMS, value: s.tutorMode, disabled: !!blocked, reason: blocked,
      state: s.modeBusy ? 'switching' : 'ready'});
    tutorHint(modeMenu.trigger);
    input.placeholder = (MODE_ITEMS.find(item => item.id === s.tutorMode) || MODE_ITEMS[0]).placeholder;
    const approach = MODE_ITEMS.find(item => item.id === s.approach);
    approachNote.hidden = s.tutorMode !== 'auto' || !approach || s.readOnly;
    approachNote.textContent = approach ? `Latest turn approach · ${approach.id === 'default' ? 'Direct explanation' : approach.label}` : '';
    showFullBtn.hidden = s.tutorMode !== 'guided' && !(s.tutorMode === 'auto' && s.approach === 'guided');
    renderChips(store.get(), s.tutorMode);
  }

  let lastModeInvite = '';
  function renderModeInvitation(s) {
    const choice = s.modeInvitation;
    const approach = choice && MODE_ITEMS.find(item => item.id === choice.approach);
    modeInvitation.hidden = !approach || s.tutorMode !== 'auto' || s.readOnly
      || ['proposed', 'failed', 'accepted'].includes(s.suggestion?.state);
    if (modeInvitation.hidden) {
      lastModeInvite = '';
      replace(modeInvitation);
      return;
    }
    const busy = session.busy();
    const objective = choice.objective || sectionTitle(store.get()) || topicTitle();
    const signature = JSON.stringify([choice, objective, busy]);
    if (signature === lastModeInvite) return;
    lastModeInvite = signature;
    const target = session;
    const keep = button(`Keep using ${approach.label} for this chat`, {primary: true, onClick: async () => {
      if (await target.setTutorMode(approach.id) && target === session) input.focus({preventScroll: true});
    }});
    keep.disabled = busy;
    replace(modeInvitation, h('p', {class: 'lh-small'}, h('strong', {text: objective}), ' · ', choice.reason),
      h('div', {class: 'lh-row'}, keep, button('Stay in Auto', {onClick: () => {
        target.dismissModeInvitation();
        if (target === session) input.focus({preventScroll: true});
      }})));
  }

  /** Per-model thinking effort selector, automatically synced to the active model's KiroCrew config. */
  function renderEffort(s) {
    const row = s.models.find(m => m.id === s.model) || null;
    const cap = s.effortSupported === null ? null : {effort_supported: s.effortSupported, effort_levels: s.effortLevels};
    const supports = modelSupportsEffort(s.model, row, cap);
    const blocked = effortBlock(s, session.busy(), supports, row?.label || s.model || '');
    if (!supports && s.model) {
      effortMenu.update({
        items: [{id: DEFAULT_EFFORT, label: 'Fixed (managed by model)', short: 'Fixed', note: blocked}],
        value: DEFAULT_EFFORT,
        disabled: true,
        reason: blocked,
        state: 'unsupported',
      });
      return;
    }
    const levels = modelEffortLevels(s.model, row, s.effortLevels, cap);
    const rec = defaultEffortForModel(s.model, row, s.defaultEffort);
    const recLabel = levels.includes(rec) ? ` (${EFFORT_LABELS[rec]})` : '';
    const list = [
      {
        id: DEFAULT_EFFORT,
        label: `Model default${recLabel}`,
        short: `Default${recLabel}`,
        note: 'Use the default thinking effort for this model.',
      },
      ...levels.map(lvl => ({
        id: lvl,
        label: EFFORT_LABELS[lvl] || lvl,
        short: EFFORT_LABELS[lvl] || lvl,
        note: EFFORT_NOTES[lvl] || '',
      })),
    ];
    const activeVal = s.reasoningEffort && levels.includes(s.reasoningEffort) ? s.reasoningEffort : DEFAULT_EFFORT;
    effortMenu.update({
      items: list,
      value: activeVal,
      disabled: !!blocked,
      reason: blocked,
      state: !s.model ? 'unsupported' : (s.effortBusy ? 'switching' : 'ready'),
    });
  }

  function pickModel(id) {
    if (session) session.setModel(id === DEFAULT ? null : id).then(() => renderState(session.state()));
  }

  function pickEffort(val) {
    if (session) session.setEffort(!val || val === DEFAULT_EFFORT ? '' : val).then(() => renderState(session.state()));
  }

  let historyRender = [];
  const visiblePreviews = new Map();
  let lastPreviewRows = null;
  function rememberVisiblePreview(s) {
    if (s.rows === lastPreviewRows || !s.sessionId || s.running) return;
    lastPreviewRows = s.rows;
    const messages = s.rows.filter(row => row.role === 'user' && typeof row.content === 'string');
    if (!messages.length) return;
    const clip = row => row.content.replace(/\s+/g, ' ').trim().slice(0, 116);
    const key = `${courseId}:${s.sessionId}`;
    const next = {opening: clip(messages[0]), preview: clip(messages.at(-1))};
    const old = visiblePreviews.get(key);
    if (old?.opening === next.opening && old?.preview === next.preview) return;
    visiblePreviews.set(key, next);
    historyRender = [];
  }
  function historyTitle(row, fallback) {
    if (row.titleEdited) return row.title;
    if (row.opening) {
      const words = row.opening.split(' ');
      return words.length > 9 ? words.slice(0, 9).join(' ').replace(/[,.!?…]$/, '') + '…' : row.opening;
    }
    return row.title && !['Continue learning', 'Tutor conversation'].includes(row.title) ? row.title : fallback;
  }

  function renameChat(row, title) {
    const target = session;
    const field = h('input', {type: 'text', value: title, maxLength: 80, required: true, attrs: {'aria-label': 'Conversation title'}});
    const message = h('p', {class: 'lh-small', attrs: {role: 'alert'}});
    const save = h('button', {type: 'submit', class: 'lh-btn primary', text: 'Save title'});
    const form = h('form', {class: 'lh-stack'}, field, message, save);
    const rename = dialog({title: 'Rename conversation', body: () => form, actions: [{label: 'Cancel'}]});
    field.select();
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const next = field.value.trim();
      if (!next) { message.textContent = 'Enter a title.'; return; }
      save.disabled = true;
      try {
        await target.rename(row.id, next);
        rename.close();
        if (target === session && (chatExpanded || guidedOpen || !side.getClientRects().length)) openHistory();
      } catch (error) {
        message.textContent = friendlyError(error);
        save.disabled = false;
      }
    });
  }

  function deleteChat(row, title) {
    const target = session;
    const body = h('div', {class: 'lh-stack'},
      h('p', {text: `Delete "${title}" from Your conversations?`}),
      h('p', {class: 'lh-small', text: 'This removes the conversation from your course list. You can start a new conversation anytime.'}));
    const confirm = dialog({
      title: 'Delete conversation',
      body: () => body,
      actions: [{label: 'Cancel'}, {label: 'Delete', value: 'delete', primary: true}],
    });
    confirm.done.then(async action => {
      if (action !== 'delete') return;
      try {
        await target.remove(row.id);
        if (target === session && (chatExpanded || guidedOpen || !side.getClientRects().length)) openHistory();
      } catch (error) {
        toast?.(friendlyError(error));
      }
    });
  }

  function renderHistory(s) {
    const {course, route} = store.get();
    const next = [course.detail?.sessions || s.history, course.outline, route, s.sessionId, session.busy()];
    if (next.every((value, index) => value === historyRender[index])) return;
    historyRender = next;
    const rows = course.detail?.sessions ? historyFrom(course.detail) : s.history;
    if (!rows.length) {
      replace(history, h('li', {class: 'lh-small', text: 'Earlier conversations appear here.'}));
      return;
    }
    const topics = new Map();
    for (const unit of course.outline?.units || []) {
      for (const section of [null, ...unit.sections]) {
        const id = tutorTopic(course.outline, course.detail, unit.id, section?.id);
        if (id && (!topics.has(id) || section)) topics.set(id, {unit, section});
      }
    }
    const groups = new Map();
    for (const row of rows) {
      const saved = row.guideLocation && findSection(course.outline, row.guideLocation.unit, row.guideLocation.section);
      const place = saved?.unit ? saved : topics.get(row.topicId);
      const isColdOnboarding = !saved?.unit && (!row.topicId || row.topicId === 'course-onboarding');
      const unit = place?.unit || (row.topicId.startsWith('P0.') ? {id: 'foundations', title: 'Unit 0 · Foundations'} : (isColdOnboarding ? {id: 'onboarding', title: 'Course onboarding'} : null));
      const group = unit?.id || 'other';
      if (!groups.has(group)) groups.set(group, {title: unit?.title || 'Other course topics', sections: new Map()});
      const {sections} = groups.get(group);
      const secKey = isColdOnboarding ? 'course-onboarding' : row.topicId;
      const rawLabel = place?.section?.title || row.topic || 'Course conversation';
      const label = isColdOnboarding ? 'Onboarding & diagnostic' : (rawLabel.charAt(0).toUpperCase() + rawLabel.slice(1));
      if (!sections.has(secKey)) sections.set(secKey, {label, rows: [], place});
      const fallback = visiblePreviews.get(`${courseId}:${row.id}`);
      sections.get(secKey).rows.push(fallback && !row.opening ? {...row, ...fallback} : row);
    }
    function historyEntry(row, place) {
      const current = row.id === s.sessionId;
      const move = place && (place.unit.id !== route.unit || (place.section?.id || null) !== route.section);
      const date = whenText(row.started);
      const title = historyTitle(row, place?.section?.title || row.topic || place?.unit?.title || 'Tutor conversation');
      const meta = [current ? 'Open now' : '', row.ended ? 'Ended' : '', date].filter(Boolean);
      const preview = row.preview && row.preview !== title ? row.preview : '';
      return h('li', {class: 'lh-history-entry'}, h('button', {type: 'button', class: 'lh-history-open', disabled: current || (!move && session.busy()),
        attrs: {'aria-current': current ? 'true' : null}, onClick: () => {
          historyDialog?.close();
          if (move) {
            wantedHistory = row.id;
            ctx.navigate({unit: place.unit.id, section: place.section?.id || null, view: 'tutor'});
          } else session.reopen(row.id, {remember: row.topicId === topicId || !topicId});
        }},
        h('span', {class: 'lh-history-title', text: title, attrs: {title}}),
        preview ? h('span', {class: 'lh-history-preview', text: preview, attrs: {title: preview}}) : null,
        h('span', {class: 'when', text: meta.join(' · ')})),
      button(`Rename ${title}`, {icon: 'edit', iconOnly: true, cls: 'lh-history-rename',
        title: 'Rename conversation', onClick: () => {
          historyDialog?.close();
          renameChat(row, title);
        }}),
      button(`Delete ${title}`, {icon: 'trash', iconOnly: true, cls: 'lh-history-delete',
        title: 'Delete conversation', onClick: () => {
          historyDialog?.close();
          deleteChat(row, title);
        }}));
    }
    const unitNodes = [...groups.values()].map(({title, sections}) => {
      const sectionNodes = [...sections.values()].map(({label, rows: entries, place}) =>
        h('div', {class: 'lh-history-section'}, h('h4', {text: label}),
          h('ul', null, entries.map(row => historyEntry(row, place)))));
      return h('li', {class: 'lh-history-unit'}, h('h3', {text: title}), sectionNodes);
    });
    replace(history, unitNodes);
  }

  function renderState(s) {
    if (s.generation !== generation) {
      generation = s.generation;
      resetHistoryFind();
      pendingReceipt = null;
      activityInFlight = null;
      worksheet?.close();
      destroyHooks();
      for (const card of cards.values()) card.dispose();
      items = new Map(); cards = new Map(); log.replaceChildren(); follower.toBottom();
    }
    if (s.phase === 'error') {
      stopElapsed();
      const errText = s.error === 'This could not be found. It may have been moved or removed.'
        ? 'The tutor service or saved session could not be reached. Click Try again to start a fresh chat, or check that the gateway is running.'
        : s.error;
      replace(statusBox, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'tutor-error'}}, icon('alert'),
        h('div', null, h('h2', {text: 'The tutor could not connect'}), h('p', {text: errText}),
          h('div', {class: 'lh-row'}, button('Try again', {icon: 'retry', primary: true, onClick: () => session.retry()})))));
    } else if (s.phase === 'binding' || (s.phase === 'ready' && !s.everRead && !s.readError)) {
      stopElapsed();
      replace(statusBox, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Opening your tutor'}}, h('span'), h('span')));
    } else if (s.readError) {
      stopElapsed();
      replace(statusBox, h('p', {class: 'lh-banner', attrs: {role: 'status'}, dataset: {state: 'read-error'}}, icon('alert'), h('span', {text: s.readError})));
    } else {
      const key = s.approval ? JSON.stringify(s.approval) : '';
      if (key !== approvalKey) {
        approvalKey = key;
        approvalCard = s.approval ? renderApproval(s) : null;
      }
      renderElapsed(s);
      if (statusBox.firstChild !== approvalCard) replace(statusBox, approvalCard);
    }
    chatFind.setPane(visible && s.phase === 'ready' ? log : null);
    retainRowsThatLeaveTheLivePage(s);
    const drawn = drawLog(s);
    if (findingHistory) void searchEarlierMessages();
    composer.setMode(composerMode(session), {canSend: session.canSend()});
    input.readOnly = !!s.lock || s.readOnly;
    attachButton.disabled = s.phase !== 'ready' || input.readOnly;
    fileInput.accept = allAttachments;
    attachButton.title = 'Attach a text file or a PNG, JPEG or WebP image (you can also paste an image)';
    newChat.disabled = session.busy() || s.creating || s.phase === 'binding';
    worksheetBtn.disabled = !s.sessionId;
    const href = s.phase === 'ready' && !isAppManagedTutorModel(s.model) && fullChatHref(s.slot);
    if (href) { fullChat.href = href; fullChat.removeAttribute('aria-disabled'); }
    else { fullChat.removeAttribute('href'); fullChat.setAttribute('aria-disabled', 'true'); }
    note.textContent = s.historyUnavailable ? 'Choose another conversation or start a new one.'
      : s.readOnly ? 'This earlier chat is available to read. Choose New conversation to continue studying.'
        : s.notice;
    if (shownDraft !== s.sessionId) {
      clearAttachment();
      shownDraft = s.sessionId;
      composer.setValue(s.draft);
    } else if (s.draft && !composer.value()) composer.setValue(s.draft);
    note.dataset.tone = s.lock ? 'warning' : '';
    renderModel(s);
    renderEffort(s);
    tutorHint(effortMenu.trigger);
    renderMode(s);
    renderModeInvitation(s);
    renderActivity(s);
    if (requestedMode && s.phase === 'ready' && !s.readOnly && !session.busy()) {
      const mode = requestedMode;
      requestedMode = '';
      void session.setTutorMode(mode);
    }
    rememberVisiblePreview(s);
    renderHistory(s);
    syncHooks(s, drawn);
    if (guidedOpen) mountGuided();
  }

  /* ----- add-ons (R16 hook contract) ----- */
  function hookFailed(name, err) {
    el.dataset.hookError = name;
    try { win.console.warn(`Learning Hub tutor: the ${name} add-on failed and was left out.`, err); } catch { /* no console */ }
  }

  function destroyHooks() {
    if (hookLife) hookLife.alive = false;
    for (const {name, handle} of hookMods.slice().reverse()) {
      try { if (handle && typeof handle.destroy === 'function') handle.destroy(); } catch (err) { hookFailed(name, err); }
    }
    hookMods = []; hookLife = null; hookKey = ''; replySubs = new Set(); replyBaseline = null; fired = new Set();
    composer.slot.replaceChildren(); headerSlot.replaceChildren(); settingsSlot.replaceChildren(); settings.close(false);
    for (const x of extras) x.li.remove();
    extras = [];
  }

  /** ctx.appendCard: a non-message card after the newest row, following the scroll. */
  function appendCard(card) {
    if (!session || !card || typeof card.nodeType !== 'number') return null;
    const s = session.state();
    const li = h('li', {class: 'lh-chat-card', dataset: {role: 'card', part: 'tutor-card'}}, card);
    extras.push({li, after: mergeTranscript(s.rows, s.pending).rows.length});
    drawLog(s);
    pin();
    return li;
  }

  /** ctx.session.send: send text as the learner's message (the box is left as it is). */
  function sendText(text) {
    const message = String(text ?? '');
    if (!session || !session.canSend() || !message.trim()) return Promise.resolve(false);
    follower.toBottom();
    return session.send(message, {resource: true, preserveDraft: true});
  }

  function buildHookCtx(s) {
    const life = {alive: true};
    const mine = session, conversation = s.slot;
    hookLife = life;
    const sessionApi = Object.freeze({
      state: () => mine.state(),
      canSend: () => life.alive && mine.canSend(),
      fill: text => { if (life.alive) fill(String(text ?? ''), true, {resource: true}); },
      send: text => (life.alive ? sendText(text) : Promise.resolve(false)),
      // The Create card's own rows: it shows the live model and lets the learner change it, so this
      // has to carry the whole model part of the session -- `state()` for the current model, the
      // list and the switch itself. Without them the row still RENDERS the current model and its
      // switch does nothing at all, which is worse than not offering it: a dead control that looks
      // live. Same object the composer's own picker uses, so there is one model state, not two.
      loadModels: () => mine.loadModels(),
      setModel: id => mine.setModel(id),
      subscribe: fn => mine.subscribe(fn),
      busy: () => life.alive && typeof mine.busy === 'function' ? !!mine.busy() : false,
      get slot() { return life.alive ? mine.state().slot : conversation; },
    });
    return Object.freeze({
      root: el, win, api, courseId, dialog, toast,
      get courseTitle() { return store.get().course.detail?.course?.title || ''; },
      get unitId() { return store.get().route.unit || null; },
      get sectionId() { return store.get().route.section || null; },
      get sectionTitle() { return sectionTitle(store.get()); },
      session: sessionApi,
      composerSlot: composer.slot, headerSlot, settingsSlot,
      appendCard: card => (life.alive ? appendCard(card) : null),
      onReply: fn => {
        if (!life.alive || typeof fn !== 'function') return () => {};
        replySubs.add(fn);
        return () => replySubs.delete(fn);
      },
    });
  }

  /** Mount the add-ons once per open conversation; tell onReply subscribers about each reply
   * that finishes while it is open (not the replies already there, not a stopped one). */
  function syncHooks(s, drawn) {
    const key = s.phase === 'ready' && s.everRead && s.slot ? `${courseId}|${s.generation}|${s.slot}` : '';
    if (key !== hookKey) {
      destroyHooks();
      if (key) {
        hookKey = key;
        replyBaseline = new Set(drawn.keys.filter((k, i) => drawn.rows[i].role === 'assistant'));
        const hctx = buildHookCtx(s);
        for (const [name, fn] of hooks) {
          try { hookMods.push({name, handle: fn(hctx)}); } catch (err) { hookFailed(name, err); }
        }
      }
    }
    if (!hookKey || s.awaiting || s.running || s.pending.length || s.stoppedTurn) return;
    let last = -1;
    drawn.rows.forEach((r, i) => { if (r.role === 'user') last = i; });
    let at = -1;
    for (let i = drawn.rows.length - 1; i > last; i -= 1) if (drawn.rows[i].role === 'assistant') { at = i; break; }
    if (at < 0 || drawn.rows[at].stopped) return;
    const rowKey = drawn.keys[at];
    if (replyBaseline.has(rowKey) || fired.has(rowKey)) return;
    const item = items.get(rowKey);
    if (!item || !item.done) return;
    fired.add(rowKey);
    const life = hookLife, text = drawn.rows[at].content;
    item.done.then(({render: r, bubble}) => {
      if (!life || !life.alive || hookLife !== life || !bubble.isConnected) return;
      const payload = {text, render: r ? {...r, offers: r.offers.slice()} : {html: '', engine: 'escaped', truncated: false, offers: []}, el: bubble};
      for (const fn of Array.from(replySubs)) {
        try { fn(payload); } catch (err) { hookFailed('reply', err); }
      }
    });
  }

  function sectionTitle(st) {
    const hit = st.course.state === 'ready' && st.route.unit ? findSection(st.course.outline, st.route.unit, st.route.section) : null;
    return hit?.section?.title || hit?.unit?.title || '';
  }
  /** The topic the quick actions are about: the open section, else the course's current topic. */
  function topicTitle() {
    const st = store.get();
    const current = st.course.detail?.progress?.current_topic;
    return sectionTitle(st) || plainTitle(typeof current === 'string' ? current : '', '') || 'this topic';
  }
  function renderChips(st, mode = session?.state().tutorMode) {
    const topic = sectionTitle(st);
    const hasHistory = session?.state().carryContext !== false
      && (st.course.detail?.sessions || []).some(row => row.ended_at || row.checkpoints?.length);
    const key = JSON.stringify([topic, st.course.id, hasHistory, mode]);
    if (key === suggestionKey) return;
    suggestionKey = key;
    replace(chips, prompts(topic, st.course.id, hasHistory, mode).map(([label, text]) => h('button', {
      type: 'button', class: 'lh-suggestion', attrs: {title: text},
      onClick: () => { ideasDialog?.close(); fill(text); },
    }, h('span', {text: label}), icon('arrow'))));
  }

  /** Put a request in the box for the learner to read, edit and send (never sent here). */
  function fill(text, announce = true, options = {resource: false}) {
    if (!session) return;
    if (session.state().readOnly) { toast('Open a writable conversation to use this prompt.'); return; }
    composer.setValue(text); session.setDraft(text, options); input.focus();
    if (announce) note.textContent = 'Your request is in the box. Read it, change it if you like, then press Send.';
  }

  /** The composer's Send (Enter or the button): the box is cleared when this returns true. */
  function submitText(text) {
    if (!session || !session.canSend()) return false;
    if (readingAttachment) {
      note.textContent = 'Wait for the attachment to finish loading.';
      return false;
    }
    if (!attachment && !text.trim()) return false;
    if (syncGeminiConfirmBar(text)) {
      note.textContent = 'Confirm importing this Gemini Live link or choose “Send as normal message”.';
      return false;
    }
    input.focus(); // Send turns into Stop during the turn: focus must not fall to the page
    follower.toBottom();
    const target = session;
    if (attachment?.image) {
      const selected = attachment;
      const message = text.trim() || IMAGE_QUESTION;
      const reviewing = !transcriptionReview.hidden;
      const reviewed = reviewing ? transcription.value.trim() : '';
      if (reviewing && !reviewed) {
        note.textContent = 'Enter the reviewed image text or remove the attachment.';
        return false;
      }
      const outgoing = reviewing ? `${message}\n\n[Local image transcription reviewed by the learner]\n${reviewed}` : message;
      target.send(outgoing, {image: reviewing ? undefined : selected.image, imageDraft: text,
        voiceAvailable: voiceAvailable(), onImageText: value => {
          if (session !== target || attachment !== selected) return;
          transcription.value = value;
          transcriptionLabel.append(transcription);
          transcriptionReview.hidden = false;
          transcription.focus();
        }}).then(delivered => {
          if (session !== target || attachment !== selected) return;
          if (delivered) clearAttachment();
          else if (!composer.value()) composer.setValue(target.state().draft);
        });
      return true;
    }
    const message = attachment ? attachmentPrefix(attachment) + text : text;
    clearAttachment();
    target.send(message, {resource: target.state().resourceDraft, voiceAvailable: voiceAvailable()}).then(() => {
      if (session === target && target.state().draft && !composer.value()) composer.setValue(target.state().draft);
    });
    return true;
  }

  function showTenseContrast(responseType) {
    if (tensePractice.hidden || !visible || tutorSectionId() !== TENSE_CONTRAST_SECTION) return false;
    const {handle, opened} = openTenseContrast({api, dialog, win}, TENSE_CONTRAST_SECTION, responseType);
    tenseDialog = handle;
    handle.done.then(() => { if (tenseDialog === handle) tenseDialog = null; });
    return opened;
  }

  /** Quiz, flashcards, trivia, mixed practice, and steps via Practice's model inside Tutor. */
  async function practise(kind, opts = {}) {
    const id = store.get().course.id;
    const current = opts.current || (() => true);
    const history = session?.state().carryContext !== false;
    try {
      const mod = await import('./practice.mjs');
      if (!current()) return null;
      if (!practiceModel) practiceModel = mod.createPracticeModel(ctx);
      const model = practiceModel;
      await model.load(id, {quiet: true, history});
      if (!current()) return null;
      if (kind === 'trivia') return model.startTrivia();
      if (kind === 'mixed') return model.startMixed();
      if (kind === 'steps') {
        const outline = model.entry(id)?.data?.guide?.outline || [];
        const allSecs = outline.flatMap(u => u.sections || []);
        const secId = opts.sectionId || tutorSectionId();
        const hit = allSecs.find(s => s.id === secId);
        if (!hit) { ctx.toast('Open a study section with a worked example to start step practice.'); return null; }
        return model.startSteps({id: hit.id, title: hit.title || ''});
      }
      const sc = model.scopes();
      if (opts.strict) {
        const scope = opts.scope || (opts.sectionId ? `section:${opts.sectionId}` : '');
        if (!scope || (scope.startsWith('section:') && scope !== `section:${tutorSectionId()}`)) return null;
        const title = scope === 'course' ? 'This course' : sc.section?.title || topicTitle();
        if (kind === 'flashcards' && !model.savedFor(id, scope, kind)?.due) return null;
        return model.start(kind, {scope, title}, {current, history});
      }
      const target = [sc.section, sc.unit, sc.course].find(t => t && t[kind] > 0);
      if (target) return model.start(kind, {scope: target.scope, title: target.title}, {history});
      const words = sc.section ? 'This section' : (sc.unit ? 'This unit' : 'This course');
      fill(mod.tutorRequest(kind, topicTitle(), words));
      ctx.toast(`The study guide has no ${kind === 'quiz' ? 'quiz' : 'flashcards'} here yet, so a request to your tutor is in the box.`);
    } catch (err) { ctx.toast(friendlyError(err)); }
    return null;
  }

  function showCoachingEvidence() {
    const s = session?.state();
    const sectionId = tutorSectionId();
    const section = sectionTitle(store.get());
    const request = new win.AbortController();
    const line = h('p', {class: 'lh-small', attrs: {role: 'status'}, text: 'Loading study evidence…'});
    const body = h('div', {class: 'lh-stack'}, line);
    const report = dialog({title: 'Study evidence', description: section, body: () => body});
    report.done.then(() => request.abort());
    if (!sectionId) {
      line.textContent = 'Open a lesson to see its evidence.';
      return;
    }
    const pair = (row, numerator = 'correct', denominator = 'attempts') => {
      if (!Number.isSafeInteger(row?.[numerator]) || !Number.isSafeInteger(row?.[denominator])) return 'Unavailable';
      return `${row[numerator]} of ${row[denominator]}`;
    };
    api.get(api.paths.coachingState(courseId, {sectionId, sessionId: s?.sessionId, mode: s?.tutorMode}), {signal: request.signal}).then(result => {
      if (request.signal.aborted) return;
      const evidence = result?.metrics?.evidence;
      if (!Number.isSafeInteger(evidence?.window_days)) {
        line.textContent = 'Study evidence is temporarily unavailable.';
        return;
      }
      const protocol = evidence.confirmed_protocol || {};
      const listening = evidence.listening_practice?.conditions || {};
      const flash = result.flashcards;
      const rows = [
        ['Quick checks correct', pair(evidence.graded_checks)],
        ['Assisted quick checks correct', pair(evidence.assisted_checks)],
        ['Independent quick checks correct', pair(evidence.independent_checks)],
        ['Worksheet runs that executed successfully', pair(evidence.worksheet_execution, 'succeeded', 'runs')],
        ['Confirmed transfer successes', pair(protocol.transfer)],
        ['Confirmed delayed retention successes', pair(protocol.delayed_retention)],
        ['Flashcards due now', Number.isSafeInteger(flash?.due_count) ? String(flash.due_count) : 'Unavailable'],
      ];
      for (const [mode, title] of Object.entries({
        audio_played: 'Listening questions correct after reported playback',
        assisted_after_playback: 'Assisted listening questions correct after reported playback',
        transcript_without_playback: 'Transcript practice questions correct',
        answers_without_playback: 'Answer-only practice questions correct',
      })) {
        if (listening[mode]?.results) rows.push([title, pair(listening[mode], 'correct', 'questions')]);
      }
      line.textContent = result.evidence_state?.history === 'session-only'
        ? `Past ${evidence.window_days} days in this conversation.`
        : `Past ${evidence.window_days} days in this lesson, with current flashcard counts.`;
      body.append(h('dl', {class: 'lh-coaching-evidence'}, rows.map(([title, value]) =>
        [h('dt', {text: title}), h('dd', {text: value})])));
    }).catch(err => {
      if (!request.signal.aborted) line.textContent = friendlyError(err, 'Study evidence could not be loaded.');
    });
  }

  /** Weak areas from B1's engine (GET weak-areas), with a one-click request per topic. */
  async function showWeakAreas() {
    const id = store.get().course.id;
    let data;
    try { data = normalizeWeak(await api.weakAreas(id), id); } catch (err) { ctx.toast(friendlyError(err)); return; }
    const rows = data.rows.filter(r => r.level !== 'ok').slice(0, 8);
    ctx.dialog({title: 'Your weak areas', description: 'Picked from your quizzes, flashcards and tutor sessions in this course.', className: 'lh-weak-dialog',
      body: handle => (rows.length ? h('ul', {class: 'lh-weak-list', dataset: {part: 'weak-areas'}}, rows.map(r => {
        const title = plainTitle(r.title, 'A topic in this course');
        const [word, tone] = LEVEL_WORDS[r.level] || LEVEL_WORDS.watch;
        return h('li', null, h('div', {class: 'lh-row lh-between'}, h('strong', {text: title}), h('span', {class: `lh-badge lh-pill ${tone}`, text: word})),
          h('div', {class: 'lh-why', text: plainWhy(r)}),
          h('div', {class: 'lh-row'}, button('Work on this with the tutor', {primary: true, onClick: () => { handle.close(); fill(ACTION_TEXT.weak(title)); }})));
      })) : h('p', {dataset: {part: 'weak-areas'}, text: data.insufficient
        ? 'Practise a few more questions first. A topic shows up after at least two scored tries.' : 'Nothing needs another look right now.'}))});
  }

  function onDetail(id, detail) {
    const st = store.get();
    if (st.course.id === id && st.course.state === 'ready' && detail && typeof detail === 'object') store.set({course: {...st.course, detail}});
  }

  function bindCourse(id, nextTopic) {
    resetHistoryFind();
    pendingReceipt = null;
    activityInFlight = null;
    requestedMode = '';
    worksheet?.close();
    const changedCourse = courseId !== id;
    if (changedCourse) clearAttachment();
    if (unsubscribe) unsubscribe();
    if (session) session.setActive(false);
    disposeJourney();
    destroyHooks();
    for (const card of cards.values()) card.dispose();
    items = new Map(); cards = new Map(); log.replaceChildren(); courseId = id; topicId = nextTopic; practiceModel = null;
    syncWorksheetButton(id);
    session = ctx.chatSession(id);
    session.setOnDetail(onDetail);
    generation = session.state().generation;
    composer.setValue(session.state().draft);
    unsubscribe = session.subscribe(renderState);
    renderState(session.state());
    // A chat behaves like a chat: a fresh bind (visit, reload, route change) never re-opens the
    // Study Loop card on its own. Clear any stale flag an old or abandoned loop left behind so it
    // cannot resurrect the card; the card opens only on an explicit user action (button / Home intent).
    const guided = readGuidedFlags(id);
    if (guided.clearStale) clearGuidedFlags(id);
    closeGuided({remember: false});
    if (changedCourse) setChatExpanded(storedExpanded(id), {remember: false});
    const requested = wantedHistory;
    wantedHistory = null;
    const target = session;
    if (visible && requested) target.reopen(requested).then(opened => {
      if (!opened && target === session && target.busy()) toast('Wait for the reply to finish before switching chats in this section.');
    });
    session.setActive(visible);
  }

  function onState(st, prev) {
    if (st.course.state !== 'ready' || st.course.id !== st.route.course) {
      tensePractice.hidden = true;
      tenseDialog?.close();
      if (visible) { visible = false; chatFind.setPane(null); session?.setActive(false); }
      return;
    }
    const nowVisible = st.route.view === 'tutor';
    tensePractice.hidden = !(nowVisible && st.course.id === 'spanish' && st.route.section === TENSE_CONTRAST_SECTION);
    if (tensePractice.hidden) tenseDialog?.close();
    const nextTopic = tutorTopic(st.course.outline, st.course.detail, st.route.unit, st.route.section);
    const hit = st.route.unit ? findSection(st.course.outline, st.route.unit, st.route.section) : null;
    const location = hit?.unit ? {unit: hit.unit.id, section: hit.section?.id || null} : null;
    const nextGuideKey = location ? `${location.unit}:${location.section || ''}` : '';
    if (courseId !== st.course.id || topicId !== nextTopic || guideKey !== nextGuideKey) {
      visible = nowVisible;
      guideKey = nextGuideKey;
      bindCourse(st.course.id, nextTopic);
    }
    else if (nowVisible !== visible) {
      visible = nowVisible;
      if (visible) {
        if (guidedOpen) openGuided({remember: false});
        if (session) {
          session.setActive(true);
          renderState(session.state());
        }
        pin();
        composer.setValue(session.state().draft);
        syncTutorLayout();
      } else {
        chatFind.setPane(null);
        worksheet?.close();
        session.setActive(false);
        disposeJourney();
        const root = appRoot();
        if (root && root.dataset.tutorFocus === 'true') root.dataset.tutorFocus = 'false';
        root?.removeAttribute('data-compact-keyboard');
      }
    }
    const pendingMode = st[PENDING_TUTOR_MODE];
    if (nowVisible && session && pendingMode) {
      if (MODE_ITEMS.some(item => item.id === pendingMode && item.assessmentSlugs)) {
        closeGuided();
        requestedMode = pendingMode;
      }
      store.set({[PENDING_TUTOR_MODE]: null});
      renderState(session.state());
    }
    const intent = st.tutorIntent === 'guided' || st.tutorIntent === 'chat' ? st.tutorIntent : '';
    if (nowVisible && intent) {
      if (intent === 'guided') openGuided({focus: true});
      else { closeGuided(); input.focus(); }
      store.set({tutorIntent: null});
    }
    renderChips(st);
    if (visible && session) renderHistory(session.state());
    if (!prev || st.route !== prev.route || st.course.outline !== prev.course?.outline) {
      focusTopic.textContent = focusTitle(sectionTitle(st));
      if (projectOpen && nowVisible) projectQuick.refresh();
    }
  }
  const offStore = store.subscribe(onState);
  onState(store.get(), null);

  return () => {
    offStore();
    tenseDialog?.close();
    chatFind.dispose();
    chatFind.trigger.remove();
    equationLayout?.disconnect();
    log.removeEventListener('toggle', sizeEquations, true);
    win.removeEventListener('resize', fitChat);
    win.visualViewport?.removeEventListener('resize', fitChat);
    win.visualViewport?.removeEventListener('scroll', fitChat);
    input.removeEventListener('focus', fitChat);
    input.removeEventListener('blur', fitChat);
    stopElapsed();
    historyDialog?.close();
    el.removeEventListener('keydown', onFocusKey);
    const root = appRoot();
    if (root && root.dataset.tutorFocus) delete root.dataset.tutorFocus;
    root?.removeAttribute('data-compact-keyboard');
    disposeJourney();
    if (unsubscribe) unsubscribe();
    destroyHooks();
    for (const card of cards.values()) card.dispose();
    follower.dispose();
    modelMenu.destroy(); effortMenu.destroy(); modeMenu.destroy(); settings.destroy(); more.destroy(); composer.destroy();
    worksheet?.close();
    projectQuick?.dispose();
    disposeHints();
    disposeChatSessions(api);
  };
}
