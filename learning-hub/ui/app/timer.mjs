/** The focus timer, ported from the old StudyTimer with a3 U43-U49 fixed. Study time
 * counts only while a focus phase the learner started is running: pauses freeze it,
 * breaks never count, and Finish writes the measured span to the study record. One
 * timer runs at a time across every course; the server refuses a second one (409).
 * Routes: GET /study/timer, POST /study/timer/<start|pause|resume|phase|stop|cancel>. */
import {h, replace, button, uid} from './dom.mjs';
import {friendlyError} from './api.mjs';
import {formatMinutes} from './store.mjs';
import {createCustomSelect} from './select-menu.mjs';

export const POLL_MS = 30000;
export const DEFAULT_REASONS = Object.freeze(['ran out of time', 'interrupted', 'lost focus', 'wrong material', 'felt unwell', 'other']);

/** A unique id per request, so a retried request is applied at most once. */
export function opId(action, rand = Math.random, now = Date.now) {
  return `${action}-${now()}-${rand().toString(36).slice(2, 10)}`;
}

const num = v => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** Counted focus seconds now. U49: the live part is anchored on the moment THIS client
 * received the view, so a client clock that is ahead of the server adds nothing. */
export function liveFocusSeconds(view, receivedAt, nowMs) {
  const base = num(view?.counted_focus_seconds) ?? 0;
  if (!view || view.status !== 'running' || view.phase !== 'focus' || !Number.isFinite(receivedAt)) return base;
  return base + Math.max(0, Math.floor((nowMs - receivedAt) / 1000));
}

/** Seconds in the current phase (focus or break) now; null without an anchor. */
export function livePhaseSeconds(view, receivedAt, nowMs) {
  const base = num(view?.phase_elapsed_seconds);
  if (base === null) return null;
  if (view.status !== 'running' || !Number.isFinite(receivedAt)) return base;
  return base + Math.max(0, Math.floor((nowMs - receivedAt) / 1000));
}

/** mm:ss, or h:mm:ss past an hour; '--:--' when unknown. */
export function formatClock(seconds) {
  if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) return '--:--';
  const total = Math.floor(seconds);
  const hh = Math.floor(total / 3600), mm = Math.floor((total % 3600) / 60), ss = total % 60;
  const pad = n => String(n).padStart(2, '0');
  return hh > 0 ? `${hh}:${pad(mm)}:${pad(ss)}` : `${mm}:${pad(ss)}`;
}

/** Whole minutes from seconds; null stays null (unknown, never a made-up zero). */
export function secondsToMinutes(seconds) {
  return typeof seconds === 'number' && Number.isFinite(seconds) ? Math.floor(seconds / 60) : null;
}

/** U44: what failed, for THIS action. A 409 on start means another timer runs; on any
 * other action it means the timer changed elsewhere (another window stopped it). */
export function timerError(action, err) {
  const status = Number(err?.status ?? err?.cause?.status) || 0;
  if (status === 409) {
    return action === 'start'
      ? 'Another focus timer is already running. Finish or discard it before starting a new one.'
      : 'The timer changed somewhere else, for example in another window. This panel now shows where it stands.';
  }
  if (status === 400) return 'The timer did not accept that. Check the session length and try again.';
  return friendlyError(err);
}

/** U43: the start form defaults to the server's first preset, never to a guessed id. */
export function defaultPreset(presets) {
  return Array.isArray(presets) && presets.length && presets[0] && presets[0].id ? String(presets[0].id) : 'custom';
}

export function presetLabel(p) {
  const f = num(p?.focus_minutes), b = num(p?.break_minutes);
  if (f !== null && b !== null) return `${f} min focus · ${b} min break`;
  return String(p?.label || 'Session');
}

/** Custom lengths: whole minutes, focus 1-240, break 1-120. */
export function parseCustom(focus, brk) {
  const f = String(focus ?? '').trim(), b = String(brk ?? '').trim();
  if (!/^\d+$/.test(f) || Number(f) < 1 || Number(f) > 240) return {error: 'Focus must be 1 to 240 whole minutes.'};
  if (!/^\d+$/.test(b) || Number(b) < 1 || Number(b) > 120) return {error: 'Break must be 1 to 120 whole minutes.'};
  return {focus: Number(f), brk: Number(b), error: ''};
}

/** Topics the server accepts for a timer: the course record's catalog topics. */
export function timerTopics(detail) {
  const catalog = Array.isArray(detail?.course?.topics) ? detail.course.topics : [];
  const states = detail?.topics && typeof detail.topics === 'object' && !Array.isArray(detail.topics) ? detail.topics : {};
  const ids = catalog.length ? catalog.map(t => t && t.id).filter(Boolean) : Object.keys(states);
  return ids.filter(id => typeof id === 'string').map((id, i) => {
    const t = catalog.find(x => x && x.id === id) || states[id] || {};
    const title = typeof t.title === 'string' && t.title.trim() ? t.title.trim() : (typeof t.label === 'string' && t.label.trim() ? t.label.trim() : `Topic ${i + 1}`);
    return {id, title};
  });
}

/** The timer card. course() -> {id, title, detail}; courseTitle(id) names a foreign
 * course; onChanged() runs after a write so totals refresh. Polls only while active. */
export function createTimer(ctx, {course, courseTitle = () => '', onChanged = () => {}, win = window} = {}) {
  const {api} = ctx;
  const T = api.paths;
  let env = null, receivedAt = NaN, loadError = '', busy = false, seq = 0, active = false, disposed = false;
  let tick = 0, poll = 0, open = null, lastCourse = null; // open: 'finish' | 'discard' | null
  const form = {preset: null, focus: '40', brk: '8', topic: null, goal: '', note: '', reason: '', custom: ''};
  const ids = {title: uid('lh-timer'), preset: uid('lh-t-preset'), topic: uid('lh-t-topic'), goal: uid('lh-t-goal'),
    focus: uid('lh-t-focus'), brk: uid('lh-t-break'), note: uid('lh-t-note'), reason: uid('lh-t-reason'), custom: uid('lh-t-custom')};
  const status = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'timer-notice'}});
  const alert = h('div', {attrs: {'aria-live': 'assertive'}, dataset: {part: 'timer-error'}});
  const badge = h('span', {class: 'lh-badge lh-pill', hidden: true, dataset: {part: 'timer-badge'}});
  const body = h('div', {dataset: {part: 'timer-body'}});
  const el = h('section', {class: 'lh-card', attrs: {'aria-labelledby': ids.title}, dataset: {part: 'timer'}},
    h('div', {class: 'lh-row lh-between'}, h('h2', {id: ids.title, text: 'Focus timer'}), badge), status, alert, body);

  function setError(message) {
    replace(alert, message ? h('p', {class: 'lh-error-text', attrs: {role: 'alert'}, text: message}) : null);
  }

  /** U47: only the newest read is applied; an older poll can never undo a Stop. */
  async function refresh() {
    const mine = (seq += 1);
    try {
      const data = await api.get(T.studyTimer());
      if (disposed || mine !== seq) return env;
      env = data && typeof data === 'object' ? data : {active: null, presets: []};
      receivedAt = Date.now(); loadError = '';
    } catch (err) {
      if (disposed || mine !== seq) return env;
      if (!env) loadError = friendlyError(err);
    }
    draw();
    return env;
  }

  async function act(action, payload, ok) {
    if (busy) return;
    busy = true; setError(''); status.textContent = ''; draw();
    try {
      await api.post(T.studyTimerAction(action), {...payload, op_id: opId(action)});
      open = null; form.note = ''; form.reason = ''; form.custom = ''; form.goal = '';
      status.textContent = ok;
      busy = false;
      await refresh();
      onChanged();
    } catch (err) {
      busy = false;
      setError(timerError(action, err));
      await refresh();
    }
  }

  function field(label, id, control) { return [h('label', {class: 'lh-label', attrs: {for: id}, text: label}), control]; }

  function startForm(presets, c) {
    const topics = timerTopics(c.detail);
    if (form.preset === null || (form.preset !== 'custom' && !presets.some(p => p.id === form.preset))) form.preset = defaultPreset(presets);
    if (form.topic === null) { const r = ctx.store.get().route; form.topic = topics.some(t => t.id === r.section) ? r.section : ''; }
    if (form.topic && !topics.some(t => t.id === form.topic)) form.topic = '';
    const custom = form.preset === 'custom' ? parseCustom(form.focus, form.brk) : {error: ''};
    const preset = h('select', {class: 'lh-select', id: ids.preset, onChange: e => { form.preset = e.target.value; draw(); }},
      presets.map(p => h('option', {value: p.id, text: presetLabel(p), selected: p.id === form.preset})),
      h('option', {value: 'custom', text: 'Choose my own lengths', selected: form.preset === 'custom'}));
    const presetControl = createCustomSelect(preset, {label: 'Session length', part: 'timer-preset'});
    const topic = h('select', {class: 'lh-select', id: ids.topic, onChange: e => { form.topic = e.target.value; }},
      h('option', {value: '', text: 'The whole course'}), topics.map(t => h('option', {value: t.id, text: t.title, selected: t.id === form.topic})));
    const topicControl = createCustomSelect(topic, {label: 'Topic', part: 'timer-topic'});
    const start = button('Start focus timer', {primary: true, icon: 'arrow', onClick: () => {
      const body = {course_id: c.id, preset_id: form.preset};
      if (form.topic) body.topic_id = form.topic;
      if (form.goal.trim()) body.goal = form.goal.trim().slice(0, 200);
      if (form.preset === 'custom') { const v = parseCustom(form.focus, form.brk); body.focus_minutes = v.focus; body.break_minutes = v.brk; }
      act('start', body, `Focus timer started for ${c.title}.`);
    }});
    start.disabled = busy || !!custom.error;
    return h('div', {dataset: {part: 'timer-start'}},
      h('p', {class: 'lh-small', text: 'Study time counts only while this timer runs. Reading or leaving the app open never counts.'}),
      h('div', {class: 'lh-field-row'}, h('div', null, field('Session length', ids.preset, presetControl.el)),
        h('div', null, field('Topic', ids.topic, topicControl.el))),
      form.preset === 'custom' ? h('div', {class: 'lh-field-row'},
        h('div', null, field('Focus minutes', ids.focus, h('input', {class: 'lh-input', id: ids.focus, inputmode: 'numeric', value: form.focus, attrs: {'aria-invalid': custom.error ? 'true' : null}, onInput: e => { form.focus = e.target.value; draw(true); }}))),
        h('div', null, field('Break minutes', ids.brk, h('input', {class: 'lh-input', id: ids.brk, inputmode: 'numeric', value: form.brk, onInput: e => { form.brk = e.target.value; draw(true); }})))) : null,
      custom.error ? h('p', {class: 'lh-error-text', text: custom.error}) : null,
      h('details', {class: 'lh-hint'}, h('summary', {text: 'Add a goal for this session'}),
        field('Goal (optional)', ids.goal, h('input', {class: 'lh-input', id: ids.goal, maxlength: 200, value: form.goal, placeholder: 'For example: finish the convergence tests', onInput: e => { form.goal = e.target.value; }}))),
      h('div', {class: 'lh-row', style: {'margin-top': '14px'}}, start));
  }

  function activeView(view, c) {
    const now = Date.now();
    const focus = liveFocusSeconds(view, receivedAt, now), phase = livePhaseSeconds(view, receivedAt, now);
    const foreign = view.course_id !== c.id;
    const topics = timerTopics(c.detail);
    const topicTitle = view.topic_id ? (topics.find(t => t.id === view.topic_id)?.title || 'One topic') : 'The whole course';
    const running = view.status === 'running';
    const target = num(view.phase_target_seconds);
    const kids = [
      h('div', {class: 'lh-clock', attrs: {role: 'timer', 'aria-label': `Focus time counted so far: ${formatClock(focus)}`}, dataset: {part: 'clock'}, text: formatClock(focus)}),
      h('p', {class: 'lh-small', text: foreign ? `${courseTitle(view.course_id) || 'Another course'} · ${view.topic_id ? 'one topic' : 'the whole course'}` : topicTitle}),
      view.phase_complete ? h('p', {class: 'lh-feedback ok', text: view.phase === 'focus' ? 'Focus block complete. Take the break, or keep going.' : 'Break over. Ready for the next focus block?'}) : null,
      foreign ? h('div', {class: 'lh-banner', dataset: {part: 'timer-foreign'}}, h('div', null,
        h('p', {text: `Your one running timer belongs to ${courseTitle(view.course_id) || 'another course'}. Finish or discard it before starting one here.`}),
        button('Open that course', {onClick: () => ctx.navigate({course: view.course_id, view: 'progress'})}))) : null,
      h('div', {class: 'lh-row'},
        running ? button('Pause', {onClick: () => act('pause', {}, 'Timer paused. Paused time is not counted.')})
          : button('Resume', {primary: true, onClick: () => act('resume', {}, 'Timer resumed.')}),
        view.phase === 'focus' ? button('Start break', {onClick: () => act('phase', {target: 'break'}, 'Break started. Breaks are not counted as study.')})
          : button('Back to focus', {onClick: () => act('phase', {target: 'focus'}, 'Back to focus.')}),
        button('Finish and save…', {primary: running, attrs: {'aria-expanded': String(open === 'finish')}, onClick: () => { open = open === 'finish' ? null : 'finish'; draw(); }}),
        button('Discard…', {attrs: {'aria-expanded': String(open === 'discard')}, onClick: () => { open = open === 'discard' ? null : 'discard'; draw(); }})),
      h('dl', {class: 'lh-meta'},
        h('dt', {text: 'Phase'}), h('dd', {text: `${view.phase === 'focus' ? 'Focus' : 'Break'} · ${formatClock(phase)}${target ? ` of ${formatClock(target)}` : ''}`}),
        view.goal ? [h('dt', {text: 'Goal'}), h('dd', {text: String(view.goal)})] : null,
        h('dt', {text: 'Breaks'}), h('dd', {text: `${formatClock(num(view.counted_break_seconds) ?? 0)} (not counted)`})),
    ];
    if (open === 'finish') {
      const mins = secondsToMinutes(focus);
      kids.push(h('div', {class: 'lh-panel-box', dataset: {part: 'timer-finish'}},
        field('Note for this session (optional)', ids.note, h('input', {class: 'lh-input', id: ids.note, maxlength: 1000, value: form.note, placeholder: 'What moved forward?', onInput: e => { form.note = e.target.value; }})),
        h('p', {class: 'lh-small', text: `Saves ${formatMinutes(mins) || '0 min'} of focus time to this course. Breaks are recorded but not counted.`}),
        button(`Save ${formatClock(focus)}`, {primary: true, onClick: () => act('stop', form.note.trim() ? {note: form.note.trim().slice(0, 1000)} : {}, 'Session saved.')})));
    } else if (open === 'discard') {
      const reasons = Array.isArray(env?.reasons) && env.reasons.length ? env.reasons : DEFAULT_REASONS;
      const reason = h('select', {class: 'lh-select', id: ids.reason,
        onChange: e => { form.reason = e.target.value; form.custom = ''; draw(); }},
      h('option', {value: '', text: 'Prefer not to say'}), reasons.map(r => h('option', {value: r, text: r[0].toUpperCase() + r.slice(1), selected: r === form.reason})));
      const reasonControl = createCustomSelect(reason, {label: 'What got in the way?', part: 'timer-reason'});
      kids.push(h('div', {class: 'lh-panel-box', dataset: {part: 'timer-discard'}},
        field('What got in the way? (optional)', ids.reason, reasonControl.el),
        form.reason === 'other' ? field('In your words', ids.custom, h('input', {class: 'lh-input', id: ids.custom, maxlength: 200, value: form.custom, onInput: e => { form.custom = e.target.value; }})) : null,
        h('p', {class: 'lh-small', text: 'Discarding records a cancelled session with zero counted time. It never deletes the fact that a session happened.'}),
        button('Discard without counting', {cls: 'danger', onClick: () => {
          const reason = form.reason === 'other' ? form.custom.trim() : form.reason;
          act('cancel', reason ? {reason: reason.slice(0, 200)} : {}, 'Session discarded. Zero time was counted.');
        }})));
    }
    return h('div', {dataset: {part: 'timer-active'}}, kids);
  }

  /** soft: keep focus in a text field the learner is typing in. */
  function draw(soft = false) {
    if (disposed) return;
    const c = course();
    if (c && c.id !== lastCourse) { lastCourse = c.id; form.topic = null; open = null; }
    const view = env?.active || null;
    badge.hidden = !view;
    if (view) {
      badge.textContent = view.status === 'paused' ? 'Paused' : (view.phase === 'focus' ? 'Focus running' : 'On a break');
      badge.className = `lh-badge lh-pill ${view.status === 'paused' ? 'lh-pill-grey' : (view.phase === 'focus' ? 'lh-tone-success' : 'lh-tone-accent')}`;
    }
    const keep = soft && el.ownerDocument.activeElement && body.contains(el.ownerDocument.activeElement) ? el.ownerDocument.activeElement.id : '';
    if (!env && loadError) {
      replace(body, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'timer-error'}},
        h('div', null, h('p', {text: `The timer could not load. ${loadError}`}), button('Try again', {icon: 'retry', onClick: () => refresh()}))));
    } else if (!env) {
      replace(body, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading the timer'}}, h('span'), h('span')));
    } else if (!c) {
      replace(body, h('p', {class: 'lh-small', text: 'Open a course to use the focus timer.'}));
    } else {
      replace(body, view ? activeView(view, c) : startForm(Array.isArray(env.presets) ? env.presets.filter(p => p && p.id) : [], c));
    }
    body.querySelectorAll('button').forEach(b => { if (busy) b.disabled = true; });
    if (keep) { const again = el.ownerDocument.getElementById(keep); if (again) { again.focus(); if (typeof again.value === 'string') again.setSelectionRange?.(again.value.length, again.value.length); } }
    schedule();
  }

  function schedule() {
    win.clearInterval(tick);
    tick = 0;
    const view = env?.active;
    if (active && view && view.status === 'running') {
      tick = win.setInterval(() => {
        const clock = body.querySelector('[data-part="clock"]');
        if (!clock || !env?.active) return;
        const v = formatClock(liveFocusSeconds(env.active, receivedAt, Date.now()));
        clock.textContent = v; clock.setAttribute('aria-label', `Focus time counted so far: ${v}`);
      }, 1000);
    }
  }
  const onFocus = () => { if (active) refresh(); };
  win.addEventListener('focus', onFocus);

  return {
    el, refresh, draw,
    state: () => ({env, loadError, busy, open}),
    /** U38: poll only while the view is on screen. */
    setActive(on) {
      active = !!on;
      win.clearInterval(poll); poll = 0;
      if (active) { refresh(); poll = win.setInterval(() => refresh(), POLL_MS); } else schedule();
    },
    dispose() { disposed = true; win.clearInterval(tick); win.clearInterval(poll); win.removeEventListener('focus', onFocus); },
  };
}
