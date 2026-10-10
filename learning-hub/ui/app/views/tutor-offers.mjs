/** Tutor resource offers (R16 H3). A tutor reply may end with one fenced `lh-offer`
 * block; backend/render_bridge.py lifts it out, validates it and returns it as
 * `render.offers` ([{kind, topic, label}], at most three). This module turns those into
 * what the learner chose in Tutor settings (GET/POST /tutor/settings, key "offers"):
 *  - off:  nothing is shown;
 *  - ask:  a suggestion chip at the end of the reply, with Dismiss; nothing is made
 *          until the learner clicks it (the default);
 *  - auto: each offer is made once, after a visible few-second note with Cancel.
 * Idempotent: offers are keyed by course + reply text + kind + topic, and what happened to
 * each (dismissed, made, cancelled, failed) is remembered for the page and in local
 * storage, so a re-render, a reopen or a poll never makes anything twice or shows a second
 * chip. Auto never acts on a reply replayed from history: only on a reply that finishes
 * after this view saw the tutor busy. Every string reaches the page through textContent.
 * createResource (H2) appends its own card through ctx.appendCard, so this module never
 * appends what it returns (R16 contract amendment). Every button is type=button.
 * Contract: mountOffers(ctx) -> {destroy()} (tutor.mjs builds ctx; H1). */
import {createResource as createFromStudio} from './tutor-create.mjs';

export const OFFER_KINDS = Object.freeze(['image', 'diagram', 'narration', 'podcast', 'video', 'flashcards', 'quiz', 'explainer']);
export const OFFER_MODES = Object.freeze(['off', 'ask', 'auto']);
export const DEFAULT_MODE = 'ask';
export const MAX_OFFERS = 3;                 // render_bridge.MAX_OFFERS
export const MAX_TOPIC = 160;                // render_bridge.MAX_OFFER_TOPIC
export const MAX_LABEL = 120;                // render_bridge.MAX_OFFER_LABEL
export const AUTO_DELAY_MS = 5000;
export const SETTINGS_PATH = '/apps/learning-hub/api/tutor/settings';
export const MEMORY_KEY = 'learning-hub:tutor-offers:v1:';
const MEMORY_MAX = 400;
const BUSY_POLL_MS = 400;
export const SETTINGS_WAIT_MS = 4000;       // a slow settings read never holds the chips back longer

export const MODE_TEXT = Object.freeze({
  off: Object.freeze({label: 'Off', help: 'The tutor\u2019s suggestions are never shown.'}),
  ask: Object.freeze({label: 'Ask', help: 'A suggestion appears under the reply. Nothing is made until you click it.'}),
  auto: Object.freeze({label: 'Auto', help: 'Suggested resources are made straight away, after a few seconds in which you can cancel.'}),
});

const WHAT = Object.freeze({image: 'An image of', diagram: 'A diagram of', narration: 'A narrated explanation of',
  podcast: 'A podcast on', video: 'A video explainer of', flashcards: 'Flashcards on', quiz: 'A quiz on',
  explainer: 'A step-by-step explainer of'});
const ASK = Object.freeze({image: 'Make an image of', diagram: 'Make a diagram of', narration: 'Make a narrated explanation of',
  podcast: 'Make a podcast on', video: 'Make a video explainer of', flashcards: 'Make flashcards on', quiz: 'Make a quiz on',
  explainer: 'Make a step-by-step explainer of'});
// Control, zero-width and bidi-override characters (render_bridge._INVISIBLE).
const INVISIBLE = /[\u0000-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]/g;

function clean(value, limit) {
  if (typeof value !== 'string') return null;
  const text = value.replace(/\s+/g, ' ').replace(INVISIBLE, '').replace(/\s+/g, ' ').trim();
  return text && text.length <= limit ? text : null;
}

/** The chip question for an offer with no label ("Make a diagram of Bayes' rule?"). */
export function defaultLabel(kind, topic) {
  const head = ASK[kind] || 'Make something on';
  const room = MAX_LABEL - head.length - 2;
  return `${head} ${topic.length <= room ? topic : topic.slice(0, room - 1).trimEnd() + '\u2026'}?`;
}

/** What an offer makes, as a phrase ("A diagram of Bayes' rule"). */
export function describe(offer) { return `${WHAT[offer.kind] || 'Something on'} ${offer.topic}`; }

/** render.offers -> at most three valid, distinct {kind, topic, label}; anything else is ignored. */
export function normalizeOffers(render) {
  const list = Array.isArray(render?.offers) ? render.offers : [];
  const out = [], seen = new Set();
  for (const o of list) {
    if (out.length >= MAX_OFFERS) break;
    if (!o || typeof o !== 'object' || !OFFER_KINDS.includes(o.kind)) continue;
    const topic = clean(o.topic, MAX_TOPIC);
    if (!topic) continue;
    const key = `${o.kind}|${topic.toLowerCase()}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({kind: o.kind, topic, label: clean(o.label, MAX_LABEL) || defaultLabel(o.kind, topic)});
  }
  return out;
}

export function normalizeMode(value) { return OFFER_MODES.includes(value) ? value : null; }

/** A stable key for one reply: course + text length + FNV-1a of the text. */
export function replyKey(courseId, text) {
  const s = String(text ?? '');
  let hash = 0x811c9dc5;
  for (let i = 0; i < s.length; i += 1) { hash ^= s.charCodeAt(i); hash = Math.imul(hash, 0x01000193) >>> 0; }
  return `${String(courseId || '')}:${s.length}:${hash.toString(36)}`;
}

export function offerKey(reply, offer) { return `${reply}|${offer.kind}|${offer.topic.toLowerCase()}`; }

/* What happened to each offer: one map per course for the page, mirrored to local storage
 * (newest MEMORY_MAX kept), so every mount of the tutor for that course sees the same record. */
const PAGE_MEMORY = new Map();
function memoryFor(win, courseId) {
  const key = MEMORY_KEY + String(courseId || '');
  let map = PAGE_MEMORY.get(key);
  if (!map) {
    map = new Map();
    try {
      const saved = JSON.parse(win.localStorage?.getItem(key) || '{}');
      if (saved && typeof saved === 'object' && !Array.isArray(saved)) {
        for (const [k, v] of Object.entries(saved)) if (typeof v === 'string') map.set(k, v);
      }
    } catch { /* storage denied or damaged: the page record only */ }
    PAGE_MEMORY.set(key, map);
  }
  return {
    get: k => map.get(k) || '',
    set(k, state) {
      map.delete(k);
      map.set(k, state);
      while (map.size > MEMORY_MAX) map.delete(map.keys().next().value);
      try { win.localStorage?.setItem(key, JSON.stringify(Object.fromEntries(map))); } catch { /* storage denied */ }
    },
  };
}

/* ------------------------------------------------------------------ styles */
const CSS = `
.lh-app .lh-offers { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.lh-app .lh-offer { display: inline-flex; align-items: stretch; max-width: 100%; border: 1px solid color-mix(in srgb, var(--lh-accent) 42%, var(--lh-border));
  border-radius: var(--lh-r-pill); background: var(--lh-soft); color: var(--lh-text); overflow: hidden; }
.lh-app .lh-offer button { margin: 0; border: 0; background: transparent; color: inherit; font: 13px/1.4 var(--lh-sans); cursor: pointer; }
.lh-app .lh-offer button:hover:not(:disabled) { background: color-mix(in srgb, var(--lh-accent) 12%, var(--lh-card)); }
.lh-app .lh-offer button:focus-visible, .lh-app .lh-offer-note button:focus-visible { outline: 2px solid var(--lh-focus); outline-offset: -2px; }
.lh-app .lh-offer-make { display: inline-flex; gap: 7px; align-items: baseline; min-width: 0; padding: 6px 12px; text-align: left; overflow-wrap: anywhere; }
.lh-app .lh-offer-make .mark { color: var(--lh-accent); font-weight: 700; }
.lh-app .lh-offer-make .eyebrow { font-size: 11px; font-weight: 650; letter-spacing: .4px; text-transform: uppercase; color: var(--lh-muted); }
.lh-app .lh-offer-dismiss { padding: 6px 11px; border-left: 1px solid color-mix(in srgb, var(--lh-accent) 30%, var(--lh-border)) !important; color: var(--lh-muted) !important; }
.lh-app .lh-offer-note { display: inline-flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; max-width: 100%; margin: 0; padding: 6px 12px;
  border: 1px dashed var(--lh-border); border-radius: var(--lh-r-pill); background: var(--lh-card); color: var(--lh-muted); font: 13px/1.4 var(--lh-sans); overflow-wrap: anywhere; }
.lh-app .lh-offer-note[data-state="made"] { color: var(--lh-success); border-style: solid; border-color: color-mix(in srgb, var(--lh-success) 35%, var(--lh-border)); }
.lh-app .lh-offer-note[data-state="failed"] { color: var(--lh-danger); border-style: solid; border-color: color-mix(in srgb, var(--lh-danger) 35%, var(--lh-border)); }
.lh-app .lh-offer-note button { padding: 2px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r-pill); background: var(--lh-card);
  color: var(--lh-text); font: 600 12px/1.4 var(--lh-sans); cursor: pointer; }
.lh-app .lh-offer-note button:hover { border-color: var(--lh-accent); }
.lh-app .lh-offer-clock { flex-basis: 100%; height: 3px; border-radius: 3px; background: var(--lh-border); overflow: hidden; }
.lh-app .lh-offer-clock > span { display: block; height: 100%; background: var(--lh-accent); transform-origin: left; animation: lh-offer-clock var(--lh-offer-delay, 5s) linear forwards; }
@keyframes lh-offer-clock { from { transform: scaleX(1); } to { transform: scaleX(0); } }
.lh-app .lh-offer-settings { display: grid; gap: 8px; min-width: 0; margin: 0 0 12px; padding: 0; border: 0; }
.lh-app .lh-offer-settings legend { margin: 0 0 4px; padding: 0; font: 650 13px/1.4 var(--lh-sans); color: var(--lh-text); }
.lh-app .lh-offer-settings .intro { margin: 0; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-offer-opt { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: 8px; row-gap: 2px; align-items: baseline;
  padding: 7px 10px; border: 1px solid var(--lh-border); border-radius: var(--lh-r); background: var(--lh-card); }
.lh-app .lh-offer-opt:has(input:checked) { border-color: var(--lh-accent); background: var(--lh-soft); }
.lh-app .lh-offer-opt input { margin: 0; accent-color: var(--lh-accent); }
.lh-app .lh-offer-opt label { font: 600 13px/1.4 var(--lh-sans); color: var(--lh-text); cursor: pointer; }
.lh-app .lh-offer-opt .help { grid-column: 2; font-size: 12px; line-height: 1.45; color: var(--lh-muted); }
.lh-app .lh-offer-status { min-height: 1.2em; margin: 0; font-size: 12px; color: var(--lh-muted); }
.lh-app .lh-offer-status[data-tone="warning"] { color: var(--lh-warning); }
@media (prefers-reduced-motion: reduce) { .lh-app .lh-offer-clock > span { animation: none; transform: scaleX(.5); } }
@media (forced-colors: active) { .lh-app .lh-offer, .lh-app .lh-offer-note, .lh-app .lh-offer-opt { border: 1px solid CanvasText; } }
`;
const STYLED = new WeakSet();
function ensureStyles(doc) {
  if (!doc || STYLED.has(doc)) return;
  STYLED.add(doc);
  try {
    const sheet = new doc.defaultView.CSSStyleSheet();
    sheet.replaceSync(CSS);
    doc.adoptedStyleSheets = [...doc.adoptedStyleSheets, sheet];
  } catch {
    const style = doc.createElement('style');
    style.dataset.lhOffers = 'learning-hub';
    style.textContent = CSS;
    doc.head.appendChild(style);
  }
}

/* ------------------------------------------------------------------ mount */

/** mountOffers(ctx) -> {destroy()}. `options` exists for tests only: {createResource, autoDelayMs}. */
export function mountOffers(ctx, options = {}) {
  const win = ctx?.win || globalThis;
  const doc = ctx?.root?.ownerDocument || win.document;
  const create = typeof options.createResource === 'function' ? options.createResource : createFromStudio;
  const delay = Number.isFinite(options.autoDelayMs) ? Math.max(0, options.autoDelayMs) : AUTO_DELAY_MS;
  const memory = memoryFor(win, ctx?.courseId);
  const replies = new Map();   // reply key -> {key, el, offers, live, host}
  const pending = new Map();   // offer key -> auto countdown timer
  const inflight = new Set();  // offer keys being made right now
  const seen = new Set();      // every reply key reported to this mount, with offers or not
  const madeHere = new Set();  // offers made by this mount ("added below" is only true here)
  let mode = DEFAULT_MODE, confirmed = DEFAULT_MODE, chosen = false, destroyed = false, liveTurn = false;
  let saving = false, queued = null;
  ensureStyles(doc);

  const el = (tag, props = {}, ...kids) => {
    const node = doc.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === 'text') node.textContent = String(v);
      else if (k === 'class') node.className = v;
      else if (k === 'dataset') Object.assign(node.dataset, v);
      else if (k.startsWith('on') && typeof v === 'function') node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? '' : String(v));
    }
    for (const kid of kids) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
    return node;
  };

  /* -------- settings (Tutor settings popover) */
  const name = `lh-offers-mode-${Math.random().toString(36).slice(2, 9)}`;
  const status = el('p', {class: 'lh-offer-status', role: 'status', 'aria-live': 'polite'});
  const radios = {};
  const rows = OFFER_MODES.map(m => {
    const id = `${name}-${m}`;
    const input = el('input', {type: 'radio', name, value: m, id, 'aria-describedby': `${id}-help`});
    input.checked = m === mode;
    input.addEventListener('change', () => { if (input.checked && m !== mode) save(m); });
    radios[m] = input;
    return el('div', {class: 'lh-offer-opt', dataset: {mode: m}}, input, el('label', {for: id, text: MODE_TEXT[m].label}),
      el('span', {class: 'help', id: `${id}-help`, text: MODE_TEXT[m].help}));
  });
  const settings = el('fieldset', {class: 'lh-offer-settings', dataset: {lhOffers: 'settings'}},
    el('legend', {text: 'Resource suggestions'}),
    el('p', {class: 'intro', text: 'When the tutor thinks an image, diagram, quiz or other resource would help:'}),
    ...rows, status);
  if (ctx?.settingsSlot && typeof ctx.settingsSlot.append === 'function') ctx.settingsSlot.append(settings);

  const say = (text, tone = '') => { status.textContent = text; if (tone) status.dataset.tone = tone; else delete status.dataset.tone; };
  const show = m => { for (const [k, r] of Object.entries(radios)) r.checked = k === m; };

  function setMode(next) {
    if (next === mode) return;
    mode = next;
    show(mode);
    if (mode !== 'auto') for (const key of Array.from(pending.keys())) stopCountdown(key, 'cancelled');
    for (const entry of replies.values()) apply(entry);
  }

  const unread = () => { if (!destroyed && !chosen) say('Your saved choice could not be read, so Ask is used.', 'warning'); };
  const read = Promise.resolve().then(() => ctx?.api?.get(SETTINGS_PATH)).then(out => {
    const got = normalizeMode(out?.offers);
    if (destroyed || chosen) return;
    if (got) { confirmed = got; setMode(got); } else unread();
  }, unread);
  // Chips wait for the saved choice (so Off never flashes a chip), but never for long.
  const ready = Promise.race([read, new Promise(done => win.setTimeout(done, SETTINGS_WAIT_MS))]);

  /** Radios stay enabled (a disabled radio drops keyboard focus); the newest pick wins. */
  async function save(next) {
    if (destroyed) return;
    chosen = true;
    setMode(next);
    if (saving) { queued = next; return; }
    saving = true;
    say('Saving\u2026');
    let target = next, failed = false;
    for (;;) {
      try {
        const out = await ctx.api.post(SETTINGS_PATH, {offers: target});
        confirmed = normalizeMode(out?.offers) || target;
        failed = false;
      } catch { failed = true; }
      if (destroyed) return;
      if (queued === null || queued === target) break;
      target = queued;
      queued = null;
    }
    queued = null;
    saving = false;
    setMode(confirmed);
    if (failed) say(`That could not be saved, so ${MODE_TEXT[confirmed].label} stays on. Try again in a moment.`, 'warning');
    else say(`Saved: ${MODE_TEXT[confirmed].label}.`);
  }

  /* -------- live turns: Auto acts only on a reply that finished after the tutor was busy */
  const busyNow = () => {
    try {
      const s = ctx?.session?.state?.();
      return !!(s && (s.awaiting || s.sending || s.running || s.lock));
    } catch { return false; }
  };
  // A turn already running when the view mounted is not counted: its reply may arrive in
  // the same replay as the history, and history is never auto-made.
  let wasBusy = busyNow();
  const watch = () => { const b = busyNow(); if (b && !wasBusy) liveTurn = true; wasBusy = b; };
  let unsubscribe = null, busyTimer = 0;
  if (typeof ctx?.session?.subscribe === 'function') unsubscribe = ctx.session.subscribe(watch);
  else busyTimer = win.setInterval(watch, BUSY_POLL_MS);

  /* -------- one reply's offers */
  // ctx.onReply's el may be the reply bubble itself, whose children a re-render replaces: the
  // suggestions are put back at the end (the same element, so nothing is drawn twice).
  const Observer = win.MutationObserver;
  function guard(entry) {
    if (entry.obs || typeof Observer !== 'function') return;
    entry.obs = new Observer(() => {
      if (!destroyed && entry.host && !entry.host.isConnected && entry.el.isConnected) entry.el.append(entry.host);
    });
    entry.obs.observe(entry.el, {childList: true});
  }
  function unguard(entry) { entry.obs?.disconnect(); entry.obs = null; }

  function dropHost(entry) {
    const old = entry.host;
    entry.host = null; // first, so the guard never puts it back
    old?.remove();
  }

  function host(entry) {
    if (entry.host && entry.host.isConnected && entry.host.parentNode === entry.el) return entry.host;
    dropHost(entry);
    entry.host = el('div', {class: 'lh-offers', role: 'group', 'aria-label': 'Tutor suggestions', dataset: {reply: entry.key}});
    entry.el.append(entry.host);
    guard(entry);
    return entry.host;
  }

  function chip(entry, offer, k) {
    const failed = memory.get(k) === 'failed';
    const make = el('button', {type: 'button', class: 'lh-offer-make', dataset: {action: 'make'}},
      el('span', {class: 'mark', 'aria-hidden': 'true', text: '\u2726'}),
      failed ? el('span', {class: 'eyebrow', text: 'Try again'}) : null,
      el('span', {class: 'text', text: offer.label}));
    make.addEventListener('click', () => makeIt(entry, offer, k));
    const dismiss = el('button', {type: 'button', class: 'lh-offer-dismiss', dataset: {action: 'dismiss'},
      'aria-label': `Dismiss: ${offer.label}`, title: 'Dismiss this suggestion'}, el('span', {'aria-hidden': 'true', text: '\u00d7'}));
    dismiss.addEventListener('click', () => dismissIt(entry, offer, k));
    return el('div', {class: 'lh-offer', dataset: {offer: k, kind: offer.kind, state: failed ? 'failed' : 'ask'}}, make, dismiss);
  }

  function note(k, state, text, ...buttons) {
    return el('p', {class: 'lh-offer-note', role: 'status', dataset: {offer: k, state}}, el('span', {class: 'text', text}), ...buttons);
  }

  function item(entry, offer, k) {
    const state = memory.get(k);
    if (pending.has(k)) {
      const cancel = el('button', {type: 'button', dataset: {action: 'cancel'}, 'aria-label': `Cancel: ${describe(offer)}`, text: 'Cancel'});
      cancel.addEventListener('click', () => stopCountdown(k, 'cancelled', entry, offer));
      const clock = el('span', {class: 'lh-offer-clock', 'aria-hidden': 'true'}, el('span'));
      clock.style.setProperty('--lh-offer-delay', `${delay}ms`);
      return note(k, 'auto', `${describe(offer)} will be made in a few seconds.`, cancel, clock);
    }
    if (inflight.has(k)) return note(k, 'making', `Making ${lower(describe(offer))}\u2026`);
    if (state === 'made') return madeHere.has(k) ? note(k, 'made', `${describe(offer)}: added below.`) : null;
    if (state === 'created' || state === 'dismissed') return null;
    return chip(entry, offer, k);
  }

  function signature(entry) {
    return [mode, ...entry.offers.map(o => {
      const k = offerKey(entry.key, o);
      return `${k}=${memory.get(k)}/${pending.has(k) ? 1 : 0}${inflight.has(k) ? 1 : 0}${madeHere.has(k) ? 1 : 0}|${o.label}`;
    })].join('\n');
  }

  function draw(entry) {
    const sig = signature(entry);
    const placed = entry.host && entry.host.isConnected && entry.host.parentNode === entry.el;
    if (sig === entry.sig && (placed || !entry.host)) return;
    entry.sig = sig;
    const items = mode === 'off' ? [] : entry.offers.map(o => item(entry, o, offerKey(entry.key, o))).filter(Boolean);
    if (!items.length) { dropHost(entry); return; }
    host(entry).replaceChildren(...items);
  }

  const findItem = (entry, k) => Array.from(entry.host?.querySelectorAll('[data-offer]') || []).find(x => x.dataset.offer === k) || null;

  function apply(entry) {
    if (destroyed) return;
    const auto = mode === 'auto' && entry.live;
    entry.live = false; // decided once, on arrival: switching to Auto later never makes old replies
    if (auto) {
      for (const offer of entry.offers) {
        const k = offerKey(entry.key, offer);
        if (!memory.get(k) && !pending.has(k) && !inflight.has(k)) startCountdown(entry, offer, k);
      }
    }
    draw(entry);
  }

  function startCountdown(entry, offer, k) {
    pending.set(k, win.setTimeout(() => { pending.delete(k); makeIt(entry, offer, k); }, delay));
  }

  function stopCountdown(k, state, entry = null, offer = null) {
    if (!pending.has(k)) return;
    win.clearTimeout(pending.get(k));
    pending.delete(k);
    memory.set(k, state);
    for (const e of replies.values()) {
      if (!e.offers.some(o => offerKey(e.key, o) === k)) continue;
      draw(e);
      if (entry === e && offer) findItem(e, k)?.querySelector('[data-action="make"]')?.focus();
    }
  }

  async function makeIt(entry, offer, k) {
    const before = memory.get(k);
    if (destroyed || inflight.has(k) || before === 'created' || before === 'made' || before === 'dismissed') return;
    inflight.add(k);
    memory.set(k, 'created'); // before the call, so a reload mid-way never makes it twice
    draw(entry);
    // No prompt: create_resources reads a prompt as the LEARNER's focus, so an instruction sentence here was
    // shown as "Focus: …", used as a picture's caption and sent decks to the tutor instead of the study guide
    // (R17 K5). The offer's topic is the subject; the tutor already has the conversation.
    try {
      await create(ctx, offer.kind, {topic: offer.topic}); // it appends its own card
      if (destroyed) return;
      memory.set(k, 'made');
      madeHere.add(k);
    } catch {
      if (destroyed) return;
      memory.set(k, 'failed');
    } finally {
      inflight.delete(k);
    }
    for (const e of replies.values()) if (e.offers.some(o => offerKey(e.key, o) === k)) draw(e);
  }

  /** Dismiss one chip; focus moves to the suggestion that took its place, else the message box. */
  function dismissIt(entry, offer, k) {
    const before = Array.from(entry.host?.querySelectorAll('[data-offer]') || []);
    const at = Math.max(0, before.findIndex(x => x.dataset.offer === k));
    memory.set(k, 'dismissed');
    draw(entry);
    const rest = Array.from(entry.host?.querySelectorAll('[data-offer]') || []);
    const target = rest[Math.min(at, rest.length - 1)]?.querySelector('button')
      || ctx?.composerSlot?.closest?.('form, .lh-composer')?.querySelector('textarea')
      || ctx?.root?.querySelector?.('textarea');
    if (target && typeof target.focus === 'function') target.focus();
  }

  /* -------- ctx.onReply: once per finished reply (and again on a re-render or reopen) */
  function onReply(reply) {
    if (destroyed || !reply || !reply.el || typeof reply.el.append !== 'function') return;
    const offers = normalizeOffers(reply.render);
    const key = replyKey(ctx?.courseId, reply.text);
    let entry = replies.get(key);
    const fresh = !seen.has(key) && !offers.some(o => memory.get(offerKey(key, o)));
    seen.add(key);
    watch();
    const live = fresh && liveTurn && !wasBusy;
    if (fresh && !wasBusy) liveTurn = false; // the turn that made the tutor busy has its reply
    if (!offers.length) return;
    if (entry && entry.el !== reply.el) { unguard(entry); dropHost(entry); entry.sig = ''; entry.el = reply.el; }
    if (!entry) { entry = {key, el: reply.el, offers, live, host: null, sig: '', obs: null}; replies.set(key, entry); }
    else entry.offers = offers;
    ready.then(() => apply(entry));
  }
  const off = typeof ctx?.onReply === 'function' ? ctx.onReply(onReply) : null;

  return {
    destroy() {
      if (destroyed) return;
      destroyed = true;
      for (const t of pending.values()) win.clearTimeout(t);
      pending.clear();
      if (busyTimer) win.clearInterval(busyTimer);
      if (typeof unsubscribe === 'function') unsubscribe();
      if (typeof off === 'function') off();
      for (const entry of replies.values()) { unguard(entry); dropHost(entry); }
      replies.clear();
      settings.remove();
    },
  };
}

function lower(s) { return s ? s[0].toLowerCase() + s.slice(1) : s; }
