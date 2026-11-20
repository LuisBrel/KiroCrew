/** Tutor chat (PLAN B4, R15 G4, R16 H1; a3 C1, C2, C11, C13, C14, C26, C37). The transcript,
 * drafts and delivery state live in chat.mjs sessions, one per course, so nothing is lost
 * when the learner switches views or courses. Tutor replies render through the one server
 * renderer the guide uses (math as MathML, tables, highlighted code with a Copy button,
 * diagrams drawn by the guide's SVG engine); the learner's own words stay plain text.
 * R16 H1: a KiroCrew-style composer bar (composer.mjs): the box grows with its text, Enter
 * sends, Shift+Enter breaks the line, and Send becomes Stop while the tutor's turn runs.
 * The model picker (host GET /api/models + the per-session switch) sits in the bar.
 * R17 K9 (G2): beside it, the mode picker (Normal / Debate). Debate goes with the learner's own
 * messages only; the tutor's lh-debate turn is drawn as cards by the server renderer.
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
import {friendlyError, plainTitle} from '../api.mjs';
import {chatSession, disposeChatSessions, createScrollFollower, mergeTranscript, rowKeys, SPEAKERS,
  EFFORT_LABELS, modelSupportsEffort, modelEffortLevels, defaultEffortForModel, isOwnCourseTool} from '../chat.mjs';
import {copyGeminiLivePrompt} from '../voice-prompt.mjs';
import {createRenderClient, ensureStyles, enhanceCode} from '../render-client.mjs';
import {createComposer, createModelMenu, attachPopover} from '../composer.mjs';
import {formatClock} from '../timer.mjs';
import {artifactCard} from '../artifacts/index.mjs';
import {normalizeWeak, plainWhy, LEVEL_WORDS} from '../quiz.mjs';
import {mountCreate} from './tutor-create.mjs';
import {mountOffers} from './tutor-offers.mjs';
import {mountVoice} from './tutor-voice.mjs';
import {mountSessionPack} from './tutor-pack.mjs';
import {mount as mountJourney} from './journey.mjs';

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }
const TUTOR_SURFACE_KEY = 'learning-hub:tutor-surface:v1:';
const GUIDED_OPEN_KEY = 'learning-hub:tutor-guided:v1:';
const DEFAULT = '__course_default__';
const DEFAULT_EFFORT = '__model_default__';
const FULL_CHAT_SLOT = /^[A-Za-z0-9][A-Za-z0-9._:~@-]{0,199}$/;

/** The dashboard's native chat route for this app-owned slot. The native composer is
 * the supported attachment and dictation surface; this app keeps its course-specific
 * transcript for normal tutoring and hands that richer composer off explicitly. */
export function fullChatHref(slot) {
  return typeof slot === 'string' && FULL_CHAT_SLOT.test(slot)
    ? `/chat?sid=${encodeURIComponent(slot)}`
    : '';
}

/** The tutor modes the composer offers (chat.mjs TUTOR_MODES, backend/tutor_modes.py MODES). */
export const MODE_ITEMS = Object.freeze([
  Object.freeze({id: 'default', label: 'Normal', short: 'Normal', note: 'The tutor explains and answers your questions.'}),
  Object.freeze({id: 'debate', label: 'Debate', short: 'Debate',
    note: 'The tutor takes a side, you argue back, it counters, then it judges your reasoning.'}),
]);

/** The add-ons mounted on every open conversation, in order (R16 hook contract). */
export const HOOKS = Object.freeze([['create', mountCreate], ['offers', mountOffers], ['pack', mountSessionPack],
                                    ['voice', mountVoice]]);

/** Opening prompts. They fill the box (never send by themselves) so the learner's
 * first message is always their own. */
export function prompts(sectionTitle) {
  const topic = sectionTitle ? `“${sectionTitle}”` : 'the current topic';
  return [
    `Explain ${topic}, starting from what I already know.`,
    `Give me one practice question on ${topic} and wait for my answer.`,
    'Where did I go wrong last time, and what should I try next?',
    `Show me a worked example for ${topic}, one step at a time.`,
  ];
}

/** Requests the quick actions put in the box; the learner still presses Send. */
export const ACTION_TEXT = Object.freeze({
  worked: t => `Give me a worked solution for “${t}” as a method card: the method in one line, when to use it, `
    + 'numbered steps with the reason for each, one fully worked example, the most common mistake, and how to check the answer. '
    + 'Then give me a similar problem to try on my own before you help.',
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
  if (!s.model) return 'This copy of Learning Hub does not report which model the tutor uses, so it cannot be changed here. The tutor uses its course default.';
  if (s.modelBusy) return 'Switching the model…';
  if (busy) return 'Wait for the tutor to finish answering, then change the model.';
  return '';
}

/** Why the thinking-effort picker is off, in words for its tooltip; '' when it can be used. */
export function effortBlock(s, busy, supports) {
  if (s.phase !== 'ready') return 'Thinking effort can be chosen once the tutor is connected.';
  if (!s.model) return 'This copy of Learning Hub does not report which model the tutor uses.';
  if (!supports) return 'This model uses a fixed thinking effort and does not offer selectable effort levels.';
  if (s.effortBusy) return 'Switching thinking effort…';
  if (busy) return 'Wait for the tutor to finish answering, then change thinking effort.';
  return '';
}

const EFFORT_NOTES = Object.freeze({
  low: 'Quick, lighter reasoning pass.',
  medium: 'Balanced reasoning depth and speed.',
  high: 'Thorough step-by-step reasoning.',
  xhigh: 'Deep reasoning for hard problems (recommended for Opus).',
  max: 'Maximum thinking budget.',
});

/** The composer's mode for a session state: Stop while the turn runs on the host. */
export function composerMode(session) {
  const s = session.state();
  if (s.stopping) return 'stopping';
  return session.canStop() ? 'stop' : 'send';
}

export function mount(el, ctx, {win = window, hooks = HOOKS} = {}) {
  const {api, store, dialog, toast} = ctx;
  ensureStyles(el);
  const render = createRenderClient(api, {win});
  const storage = safeStorage(win);
  const logId = uid('lh-log'), modelNoteId = uid('lh-model-note');
  let session = null, unsubscribe = null, items = new Map(), cards = new Map(), visible = false, courseId = null;
  let guidedOpen = false, chatExpanded = false, journeyDispose = null, guidedAlignTimer = 0, guidedAlignUntil = 0;
  let generation = -1, practiceModel = null;
  // Add-on state for the open conversation (R16 hook contract).
  let hookKey = '', hookMods = [], hookLife = null, replySubs = new Set(), replyBaseline = null, fired = new Set(), extras = [];

  const statusBox = h('div', {dataset: {part: 'tutor-status'}});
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
              await session.decideApproval('rejected');
              if (session.canSend()) session.send('Do not run shell or filesystem commands. Use your @learning-hub course MCP tools (resume_learning, get_course_outline, search_course_sources, read_course_source) instead.');
            }}) : null)
          : h('p', {class: 'lh-small', text: 'Answer this one in KiroCrew — Learning Hub can only show it.'})));
  }

  /** The running-turn line: how long the tutor has been working on this reply. The session
   *  already carries the anchor (`awaitSince`), so the view only has to tick it — one second at
   *  a time, and only while a turn is in flight. role="timer" with an aria-label mirrors the
   *  study clock (timer.mjs): a per-second live region would be noise, so this is not aria-live. */
  const elapsed = h('p', {class: 'lh-small', hidden: true, attrs: {role: 'timer'},
    dataset: {part: 'turn-elapsed'}});
  let elapsedTimer = 0;
  function stopElapsed() { win.clearInterval(elapsedTimer); elapsedTimer = 0; elapsed.hidden = true; }
  function renderElapsed(s) {
    stopElapsed();
    const since = Number(s.awaitSince) || 0;
    if (!(s.awaiting || s.sending || s.running) || !since) return;
    const paint = () => {
      const clock = formatClock(Math.max(0, Math.floor((Date.now() - since) / 1000)));
      elapsed.textContent = `Tutor working · ${clock}`;
      elapsed.setAttribute('aria-label', `The tutor has been working for ${clock}`);
    };
    paint();
    elapsed.hidden = false;
    elapsedTimer = win.setInterval(paint, 1000);
  }
  const log = h('ol', {id: logId, class: 'lh-log', attrs: {role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversation with your tutor'}});
  const typing = h('li', {class: 'lh-typing', hidden: true, dataset: {part: 'typing'}, text: 'The tutor is thinking…'});
  const jump = button('Jump to the newest message', {icon: 'arrow', cls: 'lh-jump', onClick: () => follower.toBottom()});
  jump.hidden = true;

  const composer = createComposer({win, label: 'Message your tutor', placeholder: 'Ask about this section',
    onSubmit: text => submitText(text), onStop: () => { if (session) session.stop(); },
    onEmpty: () => { note.textContent = 'Type a message first.'; },
    onInput: text => { if (session) session.setDraft(text); }});
  const {input, note} = composer;
  const modelMenu = createModelMenu({label: 'Tutor model', onOpen: () => { if (session) session.loadModels(); }, onPick: id => pickModel(id)});
  const effortMenu = createModelMenu({label: 'Thinking effort', kicker: 'Thinking', part: 'effort',
    hint: 'Choose the thinking effort for this model.',
    onOpen: () => { if (session) session.loadModels(); },
    onPick: val => pickEffort(val)});
  const modelNote = h('p', {id: modelNoteId, class: 'lh-model-note', attrs: {'aria-live': 'polite'}, dataset: {part: 'model-note'}});
  const modeMenu = createModelMenu({label: 'Tutor mode', kicker: 'Mode', part: 'mode',
    hint: 'Normal: the tutor explains. Debate: it takes a side, you argue back, and it judges your reasoning.',
    onPick: id => { if (session) session.setTutorMode(id); }});
  composer.tools.appendChild(modelMenu.el);
  composer.tools.appendChild(effortMenu.el);
  composer.tools.appendChild(modeMenu.el);
  composer.form.insertBefore(modelNote, note);

  const newChat = button('New conversation', {icon: 'chat', onClick: () => session && session.startNew()});
  newChat.dataset.part = 'new-conversation';
  const fullChat = button('Open in full chat', {icon: 'chat', attrs: {
    title: 'Open this conversation in KiroCrew for attachments and dictation',
  }});
  fullChat.dataset.part = 'full-chat';
  fullChat.addEventListener('click', () => {
    const target = fullChatHref(session?.state().slot);
    if (!target) {
      note.textContent = 'The full chat can open once this conversation is connected.';
      return;
    }
    const opened = win.open(target, '_blank', 'noopener');
    if (!opened) note.textContent = 'The browser blocked the full-chat window. Allow pop-ups for KiroCrew and try again.';
  });
  const headerSlot = h('div', {class: 'lh-chat-tools', dataset: {part: 'header-slot'}});
  const guidedBtn = button('Guided study', {icon: 'list', attrs: {'aria-expanded': 'false',
    title: 'Open the saved five-phase Study Loop inside this chat'}});
  guidedBtn.dataset.part = 'guided-study-button';
  guidedBtn.addEventListener('click', () => (guidedOpen ? closeGuided({focus: true}) : openGuided({focus: true})));
  const expandBtn = button('Expand chat', {icon: 'swap', attrs: {
    'aria-expanded': 'false', 'aria-pressed': 'false',
    title: 'Expand or collapse the tutor chat inside this view',
  }});
  expandBtn.dataset.part = 'expand-chat-button';
  expandBtn.addEventListener('click', () => setChatExpanded(!chatExpanded, {focus: true}));
  const liveVoiceBtn = button('Gemini Live prompt', {icon: 'mic', attrs: {
    title: 'Copy a live-voice study prompt for Gemini Live (tailored to this course and section)',
  }, onClick: () => copyGeminiLivePrompt(ctx)});
  liveVoiceBtn.dataset.part = 'gemini-live-prompt';
  const settingsSlot = h('div', {class: 'lh-settings-slot', dataset: {part: 'settings-slot'}});
  const settingsBtn = button('Tutor settings', {icon: 'tools', attrs: {'aria-haspopup': 'dialog'}});
  settingsBtn.dataset.part = 'tutor-settings-button';
  const settingsPanel = h('div', {class: 'lh-pop', attrs: {role: 'dialog', 'aria-label': 'Tutor settings'}, dataset: {part: 'tutor-settings'}},
    h('h3', {text: 'Tutor settings'}), settingsSlot, h('p', {class: 'lh-settings-empty', text: 'Nothing to set here yet.'}));
  const settings = attachPopover(settingsBtn, settingsPanel);
  const head = h('div', {class: 'lh-chat-head'},
    h('div', null, h('h2', {text: 'Course tutor'}), h('p', {class: 'lh-small', text: 'Your tutor knows this course and your recent practice. Formulas, tables, code and diagrams are shown properly.'})),
    h('div', {class: 'lh-chat-tools'}, headerSlot, guidedBtn, expandBtn, liveVoiceBtn,
      h('span', {class: 'lh-pop-anchor'}, settingsBtn, settingsPanel), fullChat, newChat));
  const actions = h('div', {class: 'lh-chat-actions', attrs: {role: 'group', 'aria-label': 'Quick actions'}, dataset: {part: 'actions'}},
    button('Quiz me', {icon: 'target', onClick: () => practise('quiz')}),
    button('Flashcards', {icon: 'note', onClick: () => practise('flashcards')}),
    button('Worked solution', {icon: 'check', onClick: () => fill(ACTION_TEXT.worked(topicTitle()))}),
    button('Exam exercise', {icon: 'sparkle', onClick: () => fill(`Give me 2 university exam-style exercises for "${topicTitle()}" phrased exactly like an exam (with points and command verbs like Prove, Determine, or Show that). Wait for my solution before revealing the answer.`)}),
    button('Import Gemini Live session', {icon: 'mic', onClick: () => copyGeminiLivePrompt(ctx, {initialView: 'ingest'})}),
    button('Explain it differently', {icon: 'swap', onClick: () => fill(ACTION_TEXT.differently(topicTitle()))}),
    button('My weak areas', {icon: 'chart', onClick: () => showWeakAreas()}));
  const chips = h('div', {class: 'lh-prompts', dataset: {part: 'prompts'}});
  const history = h('ul', {class: 'lh-history', dataset: {part: 'history'}});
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
  const chatBody = h('div', {class: 'lh-chat-body', dataset: {part: 'tutor-conversation'}},
    statusBox, log, jump);
  const chat = h('section', {class: 'lh-card lh-chat', attrs: {'aria-label': 'Course tutor'}},
    head, chatBody, actions, composer.form);
  const side = h('aside', {class: 'lh-stack', attrs: {'aria-label': 'Ideas and conversations'}},
    h('div', {class: 'lh-card'}, h('h2', {text: 'Ideas to ask'}), h('p', {class: 'lh-small', text: 'Pick one to put it in the message box. You can change it before sending.'}), chips),
    h('div', {class: 'lh-card'}, h('h2', {text: 'Your conversations'}), h('p', {class: 'lh-small', text: 'Reopen an earlier conversation with this course’s tutor.'}), history));
  const tutorLayout = h('div', {class: 'lh-tutor', dataset: {guidedOpen: 'false', expanded: 'false'}}, chat, side);
  el.appendChild(tutorLayout);
  const follower = createScrollFollower(log, {onChange: following => { if (following) jump.hidden = true; }});
  const stopGuidedAutoAlign = () => { guidedAlignUntil = 0; };
  log.addEventListener('pointerdown', stopGuidedAutoAlign);
  log.addEventListener('wheel', stopGuidedAutoAlign, {passive: true});
  log.addEventListener('touchstart', stopGuidedAutoAlign, {passive: true});

  const pin = () => { if (follower.following()) log.scrollTop = log.scrollHeight; else jump.hidden = false; };

  const EXPANDED_KEY = 'learning-hub:tutor-expanded:v1:';
  function storedExpanded(id) {
    try { return storage?.getItem(EXPANDED_KEY + id) === 'true'; } catch { return false; }
  }
  function syncTutorLayout() {
    const fullWidth = guidedOpen || chatExpanded;
    tutorLayout.dataset.guidedOpen = guidedOpen ? 'true' : 'false';
    tutorLayout.dataset.expanded = chatExpanded ? 'true' : 'false';
    side.hidden = fullWidth;
    expandBtn.setAttribute('aria-expanded', chatExpanded ? 'true' : 'false');
    expandBtn.setAttribute('aria-pressed', chatExpanded ? 'true' : 'false');
    expandBtn.lastChild.textContent = chatExpanded ? 'Collapse chat' : 'Expand chat';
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

  function storedGuidedOpen(id) {
    try {
      return storage?.getItem(GUIDED_OPEN_KEY + id) === 'true'
        || storage?.getItem(TUTOR_SURFACE_KEY + id) === 'guided';
    } catch { return false; }
  }

  function disposeJourney() {
    if (typeof journeyDispose === 'function') {
      try { journeyDispose(); } catch { /* the Tutor chat still needs to close */ }
    }
    journeyDispose = null;
    guidedHost.replaceChildren();
  }

  function placeGuided() {
    guidedShell.remove();
    if (guidedOpen) log.appendChild(guidedShell);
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
    if (session) session.setActive(visible);
    follower.toBottom();
    if (focus) guidedBtn.focus({preventScroll: true});
    if (remember && courseId) {
      try { storage?.setItem(GUIDED_OPEN_KEY + courseId, 'false'); } catch { /* storage denied */ }
    }
  }

  /** A bubble and a promise of its render ({render, bubble}); the learner's own text stays text. */
  function bubbleFor(row) {
    const bubble = h('div', {class: row.role === 'user' ? 'lh-bubble' : 'lh-bubble lh-rich'});
    if (row.role === 'user') { bubble.textContent = row.content; return {bubble, done: Promise.resolve({render: null, bubble})}; }
    if (row.role === 'streaming') bubble.dataset.streaming = 'true';
    const done = render.intoResult(bubble, row.content).then(out => { enhanceCode(bubble, {win}); pin(); return {render: out.render, bubble}; });
    return {bubble, done};
  }

  function rowItem(row, key) {
    if (row.role === 'stopped') {
      const marked = row.content === 'stopped-reply';
      return {li: h('li', {class: 'lh-stopped', dataset: {key, role: 'stopped', marked: marked ? 'true' : 'false'},
        text: marked ? 'Reply stopped.' : 'You stopped the reply before the tutor wrote anything.'}), done: null};
    }
    if (!SPEAKERS[row.role]) {
      return {li: h('li', {class: 'lh-step', dataset: {key, role: row.role}},
        h('details', null, h('summary', {text: 'A step the tutor took'}), h('pre', {text: row.content}))), done: null};
    }
    const me = row.role === 'user';
    const {bubble, done} = bubbleFor(row);
    const state = row.pending ? h('div', {class: 'lh-state', text: 'Sending…'})
      : row.stopped ? h('div', {class: 'lh-state', dataset: {state: 'stopped'}, text: 'Stopped: the tutor did not finish this reply.'}) : null;
    const li = h('li', {class: `lh-msg ${me ? 'me' : 'tutor'}`, dataset: {key, role: row.role, pending: row.pending ? 'true' : 'false', stopped: row.stopped ? 'true' : 'false'}},
      h('div', {class: 'lh-who', text: me ? 'You' : 'Tutor'}), bubble, state);
    return {li, done};
  }

  /** Cards an add-on placed with ctx.appendCard, kept after the row that was newest then. */
  function placeExtras(after) { for (const x of extras) if (x.after === after) log.appendChild(x.li); }

  /** Reconcile the transcript: keep unchanged rows, re-render changed ones, keep order. */
  function syncRows(s) {
    const {rows} = mergeTranscript(s.rows, s.pending);
    const keys = rowKeys(rows);
    const seen = new Set();
    follower.update(() => {
      placeExtras(0);
      rows.forEach((row, i) => {
        const key = keys[i];
        seen.add(key);
        let item = items.get(key);
        if (item && (item.row.content !== row.content || item.row.role !== row.role || !!item.row.pending !== !!row.pending
          || !!item.row.stopped !== !!row.stopped)) { item.li.remove(); item = null; }
        if (!item) { item = {row, ...rowItem(row, key)}; items.set(key, item); }
        log.appendChild(item.li);
        placeExtras(i + 1);
      });
      for (const x of extras) if (x.after > rows.length) log.appendChild(x.li);
      for (const [key, item] of items) if (!seen.has(key)) { item.li.remove(); items.delete(key); }
      for (const {anchor, artifact} of s.inline) {
        let card = cards.get(artifact.id);
        if (!card) {
          card = artifactCard(artifact, {api, courseId: s.courseId, render, sessionId: s.sessionId});
          cards.set(artifact.id, card);
        }
        const host = anchor && items.get(anchor);
        const bubble = host ? host.li.querySelector('.lh-bubble') : null;
        if (bubble) bubble.appendChild(card); else log.appendChild(h('li', {class: 'lh-msg tutor', dataset: {role: 'artifact'}}, card));
      }
      const streaming = rows.length && rows[rows.length - 1].role === 'streaming';
      typing.hidden = !(s.awaiting && !s.pending.length && !streaming);
      placeGuided();
      if (guidedOpen && Date.now() < guidedAlignUntil) alignGuided();
      log.appendChild(typing);
    });
    if (!follower.following() && rows.length) jump.hidden = false;
    return {rows, keys};
  }

  /** Draw the transcript (or its empty line); add-on cards stay in place either way. */
  function drawLog(s) {
    if (s.everRead && !s.rows.length && !s.pending.length) {
      follower.update(() => log.replaceChildren(h('li', {class: 'lh-small', dataset: {part: 'empty'}, text: 'No messages yet. Ask your first question below.'}),
        ...extras.map(x => x.li)));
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
    const list = s.model ? [{id: DEFAULT, label: `Course default (${(s.models.find(m => m.id === s.defaultModel) || {}).label || s.defaultModel})`, short: 'Course default'}]
      .concat(s.models.filter(m => m.id !== s.defaultModel)) : [{id: DEFAULT, label: 'Course default', short: 'Course default'}];
    if (s.model && s.model !== s.defaultModel && !list.some(m => m.id === s.model)) list.push({id: s.model, label: s.model});
    const loading = s.modelsState === 'loading' ? 'Loading the models KiroCrew offers…'
      : s.modelsState === 'unavailable' ? 'The model list could not be loaded just now. Open the list again to retry.' : '';
    modelMenu.update({items: list, value: !s.model || s.model === s.defaultModel ? DEFAULT : s.model, disabled: !!blocked, reason: blocked,
      state: !s.model ? 'unsupported' : (s.modelBusy ? 'switching' : s.modelsState), note: s.model ? loading : ''});
    modelNote.textContent = s.model ? loading : '';
  }

  /** The mode picker and the box's hint follow this conversation's mode (R17 K9). */
  function renderMode(s) {
    const ready = s.phase === 'ready';
    modeMenu.update({items: MODE_ITEMS, value: s.tutorMode || 'default', disabled: !ready,
      reason: ready ? '' : 'The mode can be chosen once the tutor is connected.'});
    input.placeholder = s.tutorMode === 'debate' ? 'Ask a question to debate, or argue your side' : 'Ask about this section';
  }

  /** Per-model thinking effort selector, automatically synced to the active model's KiroCrew config. */
  function renderEffort(s) {
    const row = s.models.find(m => m.id === s.model) || null;
    const supports = modelSupportsEffort(s.model, row);
    const blocked = effortBlock(s, session.busy(), supports);
    if (!supports && s.model) {
      effortMenu.update({
        items: [{id: DEFAULT_EFFORT, label: 'Standard (fixed by model)', short: 'Standard'}],
        value: DEFAULT_EFFORT,
        disabled: true,
        reason: blocked,
        state: 'unsupported',
      });
      return;
    }
    const levels = modelEffortLevels(s.model, row, s.effortLevels);
    const rec = defaultEffortForModel(s.model, row, s.defaultEffort);
    const recLabel = EFFORT_LABELS[rec] || rec || 'Default';
    const list = [
      {
        id: DEFAULT_EFFORT,
        label: `Model default (${recLabel})`,
        short: `Default (${recLabel})`,
        note: 'Use KiroCrew’s recommended thinking effort for this model.',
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

  function renderHistory(s) {
    const rows = s.history;
    if (!rows.length) { replace(history, h('li', {class: 'lh-small', text: 'Earlier conversations appear here.'})); return; }
    replace(history, rows.slice(0, 30).map((r, i) => {
      const current = r.id === s.sessionId;
      const label = r.topic || `Conversation ${rows.length - i}`;
      const b = h('button', {type: 'button', attrs: {'aria-current': current ? 'true' : null},
        onClick: () => { if (!current) session.reopen(r.id); }},
      h('span', {text: label}), h('span', {class: 'when', text: [current ? 'Open now' : '', whenText(r.started)].filter(Boolean).join(' · ')}));
      b.disabled = !current && session.busy();
      return h('li', null, b);
    }));
  }

  function renderState(s) {
    if (s.generation !== generation) {
      generation = s.generation;
      destroyHooks();
      for (const card of cards.values()) card.dispose();
      items = new Map(); cards = new Map(); log.replaceChildren(); follower.toBottom();
    }
    if (s.phase === 'error') {
      stopElapsed();
      replace(statusBox, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'tutor-error'}}, icon('alert'),
        h('div', null, h('h2', {text: 'The tutor could not connect'}), h('p', {text: s.error}),
          h('div', {class: 'lh-row'}, button('Try again', {icon: 'retry', primary: true, onClick: () => session.retry()})))));
    } else if (s.phase === 'binding' || (s.phase === 'ready' && !s.everRead && !s.readError)) {
      stopElapsed();
      replace(statusBox, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Opening your tutor'}}, h('span'), h('span')));
    } else if (s.readError) {
      stopElapsed();
      replace(statusBox, h('p', {class: 'lh-banner', attrs: {role: 'status'}, dataset: {state: 'read-error'}}, icon('alert'), h('span', {text: s.readError})));
    } else {
      const waiting = renderApproval(s);
      renderElapsed(s);
      replace(statusBox, ...(waiting ? [waiting, elapsed] : [elapsed]));
    }
    const drawn = drawLog(s);
    composer.setMode(composerMode(session), {canSend: session.canSend()});
    input.readOnly = !!s.lock;
    newChat.disabled = session.busy() || s.phase === 'binding';
    fullChat.disabled = s.phase !== 'ready' || !fullChatHref(s.slot);
    note.textContent = s.notice || (s.awaiting ? 'The tutor is answering. Press Stop to end the reply, or type your next message meanwhile.' : '');
    note.dataset.tone = s.lock ? 'warning' : '';
    renderModel(s);
    renderEffort(s);
    renderMode(s);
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
    return session.send(message);
  }

  function buildHookCtx(s) {
    const life = {alive: true};
    const mine = session, conversation = s.slot;
    hookLife = life;
    const sessionApi = Object.freeze({
      state: () => mine.state(),
      canSend: () => life.alive && mine.canSend(),
      fill: text => { if (life.alive) fill(String(text ?? '')); },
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
  function renderChips(st) {
    replace(chips, prompts(sectionTitle(st)).map(text => h('button', {type: 'button', class: 'lh-chip', text,
      onClick: () => fill(text, false)})));
  }

  /** Put a request in the box for the learner to read, edit and send (never sent here). */
  function fill(text, announce = true) {
    if (!session) return;
    composer.setValue(text); session.setDraft(text); input.focus();
    if (announce) note.textContent = 'Your request is in the box. Read it, change it if you like, then press Send.';
  }

  /** The composer's Send (Enter or the button): the box is cleared when this returns true. */
  function submitText(text) {
    if (!session || !session.canSend() || !String(text).trim()) return false;
    input.focus(); // Send turns into Stop during the turn: focus must not fall to the page
    follower.toBottom();
    session.send(text, {mode: session.state().tutorMode}).then(() => { if (session.state().draft && !composer.value()) composer.setValue(session.state().draft); });
    return true;
  }

  /** Quiz and flashcards: the Practice view's own model and dialogs (no copy of either). */
  async function practise(kind) {
    const id = store.get().course.id;
    try {
      const mod = await import('./practice.mjs');
      if (!practiceModel) practiceModel = mod.createPracticeModel(ctx);
      await practiceModel.load(id, {quiet: true});
      const sc = practiceModel.scopes();
      const target = [sc.section, sc.unit, sc.course].find(t => t && t[kind] > 0);
      if (target) return practiceModel.start(kind, {scope: target.scope, title: target.title});
      const words = sc.section ? 'This section' : (sc.unit ? 'This unit' : 'This course');
      fill(mod.tutorRequest(kind, topicTitle(), words));
      ctx.toast(`The study guide has no ${kind === 'quiz' ? 'quiz' : 'flashcards'} here yet, so a request to your tutor is in the box.`);
    } catch (err) { ctx.toast(friendlyError(err)); }
    return null;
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

  function bindCourse(id) {
    if (unsubscribe) unsubscribe();
    if (session) session.setActive(false);
    disposeJourney();
    destroyHooks();
    for (const card of cards.values()) card.dispose();
    items = new Map(); cards = new Map(); log.replaceChildren(); courseId = id; practiceModel = null;
    session = chatSession(api, id, {win, storage, onDetail});
    generation = session.state().generation;
    composer.setValue(session.state().draft);
    unsubscribe = session.subscribe(renderState);
    renderState(session.state());
    if (storedGuidedOpen(id)) openGuided({remember: false});
    else {
      closeGuided({remember: false});
      follower.toBottom();
    }
    setChatExpanded(storedExpanded(id), {remember: false});
  }

  function onState(st, prev) {
    if (st.course.state !== 'ready' || st.course.id !== st.route.course) return;
    const nowVisible = st.route.view === 'tutor';
    if (courseId !== st.course.id) { visible = nowVisible; bindCourse(st.course.id); }
    else if (nowVisible !== visible) {
      visible = nowVisible;
      if (visible) {
        if (guidedOpen) openGuided({remember: false});
        if (session) session.setActive(true);
        pin();
        composer.setValue(session.state().draft);
      } else {
        session.setActive(false);
        disposeJourney();
      }
    }
    const intent = st.tutorIntent === 'guided' || st.tutorIntent === 'chat' ? st.tutorIntent : '';
    if (nowVisible && intent) {
      if (intent === 'guided') openGuided({focus: true});
      else { closeGuided(); input.focus(); }
      store.set({tutorIntent: null});
    }
    if (!prev || st.route !== prev.route || st.course.outline !== prev.course?.outline) renderChips(st);
  }
  const offStore = store.subscribe(onState);
  onState(store.get(), null);

  return () => {
    offStore();
    stopElapsed();
    disposeJourney();
    if (unsubscribe) unsubscribe();
    destroyHooks();
    for (const card of cards.values()) card.dispose();
    follower.dispose();
    modelMenu.destroy(); effortMenu.destroy(); modeMenu.destroy(); settings.destroy(); composer.destroy();
    disposeChatSessions(api);
  };
}
