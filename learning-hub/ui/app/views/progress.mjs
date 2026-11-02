/** Progress: time studied against ONE server-side target model (weekly and 30-day goals
 * plus a plan per topic, all in /study/prefs), the focus timer, weak spots with the
 * numbers behind them, progress by unit, recorded attempts, study history, patterns,
 * reminders and the degree plan. Ports the old Overview, StudyDashboard, StudyProgress
 * and StudyTimer with a3 U23, U27-U42 fixed (each fix is named where it happens). */
import {h, replace, button, bar, uid} from '../dom.mjs';
import {friendlyError, plainTitle} from '../api.mjs';
import {formatMinutes, outlineStats, firstOpenSection} from '../store.mjs';
import {ensureC2Styles, normalizeWeak, LEVEL_WORDS, keepFocus} from '../quiz.mjs';
import {createTimer, timerTopics} from '../timer.mjs';
import {copyText} from '../content-studio.mjs';
import {examCard, normalizePlan} from '../exam-plan.mjs';
import {createCustomSelect} from '../select-menu.mjs';

export const DAYS = Object.freeze([['mon', 'Mon'], ['tue', 'Tue'], ['wed', 'Wed'], ['thu', 'Thu'], ['fri', 'Fri'], ['sat', 'Sat'], ['sun', 'Sun']]);
export const LIMITS = Object.freeze({weekly_goal_minutes: [30, 10080], monthly_goal_minutes: [30, 44640], plan_minutes_per_topic: [5, 600]});
export const RESULT_WORDS = Object.freeze({pass: 'Passed', partial: 'Partly right', fail: 'Missed', 'not-scored': 'Not scored'});
const SIGNAL_WORDS = Object.freeze({gap: ['Worth a look', 'lh-tone-warning'], friction: ['Worth a look', 'lh-tone-warning'], plan: ['Your plan', 'lh-tone-accent'],
  review: ['Review due', 'lh-tone-accent'], pattern: ['Pattern', 'lh-pill-grey']});
const EVIDENCE_WORDS = Object.freeze({days_since_last: 'Days since you last studied', cancelled: 'Sessions discarded', short: 'Very short sessions',
  week_minutes: 'Minutes this week', goal_minutes: 'Weekly goal (minutes)', missed: 'Planned slots missed', planned: 'Slots planned',
  overdue: 'Reviews overdue', studied_topics: 'Topics studied', untouched_count: 'Topics not touched yet'});

/** U41: "90", "1h30", "1 h 30 min", "1:30", "2 h" and "1.5 h" all read as minutes.
 * Blank means "no target". Returns {value: int|null, error: ''}. */
export function parseMinutes(input, [min, max] = [1, 100000]) {
  const s = String(input ?? '').trim().toLowerCase();
  if (!s) return {value: null, error: ''};
  let m = null, x;
  if ((x = s.match(/^(\d+)$/))) m = Number(x[1]);
  else if ((x = s.match(/^(\d+):([0-5]\d)$/))) m = Number(x[1]) * 60 + Number(x[2]);
  else if ((x = s.match(/^(\d+(?:[.,]\d+)?)\s*h(?:ours?|rs?)?$/))) m = Math.round(Number(x[1].replace(',', '.')) * 60);
  else if ((x = s.match(/^(\d+)\s*h(?:ours?|rs?)?\s*(\d+)\s*(?:m(?:in(?:utes?)?)?)?$/))) m = Number(x[1]) * 60 + Number(x[2]);
  else if ((x = s.match(/^(\d+)\s*m(?:in(?:utes?)?)?$/))) m = Number(x[1]);
  if (m === null || !Number.isFinite(m)) return {value: null, error: 'Write minutes (90) or hours and minutes (1 h 30).'};
  if (m < min || m > max) return {value: null, error: `Choose between ${formatMinutes(min)} and ${formatMinutes(max)}.`};
  return {value: m, error: ''};
}

/** U27: a measured zero is "0 min"; U36: an unknown is a dash, never a made-up zero. */
export const minutes = v => formatMinutes(v) ?? '—';
export const count = v => (typeof v === 'number' && Number.isFinite(v) ? String(v) : '—');

/** U35: "reached" only when the remaining time is a number at or below zero. */
export function goalLine(goal) {
  const target = goal?.target_minutes;
  if (typeof target !== 'number') return null;
  const done = typeof goal.progress_minutes === 'number' ? goal.progress_minutes : null;
  const left = goal.remaining_minutes;
  const tail = typeof left === 'number' ? (left <= 0 ? ' · reached' : ` · ${formatMinutes(left)} to go`) : '';
  return {text: `${minutes(done)} of ${formatMinutes(target)}${tail}`,
    pct: typeof goal.progress_ratio === 'number' ? Math.round(goal.progress_ratio * 100) : (done !== null ? Math.round(done / target * 100) : 0)};
}

export function when(iso, win = globalThis) {
  const t = Date.parse(iso || '');
  if (!Number.isFinite(t)) return '';
  try { return new win.Intl.DateTimeFormat(undefined, {weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'}).format(new Date(t)); }
  catch { return new Date(t).toISOString().slice(0, 16).replace('T', ' '); }
}

/** Evidence as plain lines; unknown keys and ids are left out (no raw JSON). */
export function evidenceLines(evidence, courseTitle) {
  if (!evidence || typeof evidence !== 'object') return [];
  const out = [];
  if (typeof evidence.course_id === 'string' && courseTitle(evidence.course_id)) out.push(`Course: ${courseTitle(evidence.course_id)}`);
  for (const [k, label] of Object.entries(EVIDENCE_WORDS)) if (typeof evidence[k] === 'number') out.push(`${label}: ${evidence[k]}`);
  if (typeof evidence.last_studied_at === 'string' && when(evidence.last_studied_at)) out.push(`Last studied: ${when(evidence.last_studied_at)}`);
  return out;
}

export function signalWords(kind) { return SIGNAL_WORDS[kind] || ['Note', 'lh-pill-grey']; }

/** Reminder fields from prefs, for the form. */
export function reminderOf(prefs) {
  const r = prefs?.reminder && typeof prefs.reminder === 'object' ? prefs.reminder : {};
  return {enabled: r.enabled === true, time: typeof r.time_of_day === 'string' && /^\d\d:\d\d$/.test(r.time_of_day) ? r.time_of_day : '19:00',
    days: Array.isArray(r.days) ? r.days.filter(d => DAYS.some(([k]) => k === d)) : []};
}

function card(part, headId, title, ...kids) {
  return h('section', {class: 'lh-card', attrs: {'aria-labelledby': headId}, dataset: {part}}, h('h2', {id: headId, text: title}), kids);
}

/** Top stats. U29: the week is labelled "since Monday", next to a rolling 30 days. */
export function statsRow(summary, outline) {
  const t = summary?.totals || {};
  const st = outlineStats(outline);
  const stat = (label, value, small, part) => h('div', {class: 'lh-stat', dataset: {part}}, h('div', {class: 'lh-kicker', text: label}),
    h('div', {class: 'lh-stat-num', text: value}), small ? h('div', {class: 'lh-small', text: small}) : null);
  const week = goalLine(summary?.weekly_goal), month = goalLine(summary?.monthly_goal);
  return h('div', {class: 'lh-stack', dataset: {part: 'stats'}},
    h('div', {class: 'lh-stats'},
      stat('This week (since Monday)', minutes(t.week_minutes), week ? `Goal: ${week.text}` : 'No weekly goal set', 'stat-week'),
      stat('Last 30 days', minutes(t.month_minutes), month ? `Goal: ${month.text}` : 'No 30-day goal set', 'stat-month'),
      stat('Sections done', `${st.done} of ${st.total}`, `Across ${st.units.length} ${st.units.length === 1 ? 'unit' : 'units'}`, 'stat-sections')),
    h('div', {class: 'lh-stats'},
      stat('Today', minutes(t.today_minutes), '', 'stat-today'),
      stat('All time', minutes(t.all_time_minutes), `${count(t.completed_sessions)} saved sessions`, 'stat-all'),
      stat('Average session', minutes(t.average_focus_minutes), '', 'stat-average')));
}

/** One target model (U23, U40): weekly, 30-day and plan-per-topic, all on the server.
 * U33: every field is validated before Save is enabled; U39: each field clears on its own. */
export function targetsCard(ids, summary, draft, {onField, onSave, onClearField, busy}) {
  const prefs = summary?.prefs || {};
  const rows = [['weekly_goal_minutes', 'Weekly target', 'For example 5 h or 300', summary?.weekly_goal],
    ['monthly_goal_minutes', '30-day target', 'For example 20 h', summary?.monthly_goal],
    ['plan_minutes_per_topic', 'Plan per topic', 'Used where the course gives no estimate', null]];
  const fields = rows.map(([key, label, hint, goal]) => {
    const id = `${ids.targets}-${key}`, errId = `${id}-err`;
    const parsed = parseMinutes(draft[key], LIMITS[key]);
    const line = goal ? goalLine(goal) : null;
    return h('div', {class: 'lh-panel-box', dataset: {target: key}},
      h('label', {class: 'lh-label', style: {'margin-top': 0}, attrs: {for: id}, text: label}),
      h('input', {class: 'lh-input', id, value: draft[key], placeholder: hint, autocomplete: 'off',
        attrs: {'aria-invalid': parsed.error ? 'true' : null, 'aria-describedby': parsed.error ? errId : null}, onInput: e => onField(key, e.target.value)}),
      parsed.error ? h('p', {class: 'lh-error-text', id: errId, text: parsed.error}) : null,
      line ? [bar(line.pct, {label: `${label} progress`}), h('p', {class: 'lh-small', text: line.text})]
        : (typeof prefs[key] === 'number' ? h('p', {class: 'lh-small', text: `Now: ${formatMinutes(prefs[key])}`}) : h('p', {class: 'lh-small', text: 'Not set'})),
      typeof prefs[key] === 'number' ? button(`Clear ${label.toLowerCase()}`, {onClick: () => onClearField(key)}) : null);
  });
  const invalid = rows.some(([key]) => parseMinutes(draft[key], LIMITS[key]).error);
  const save = button('Save targets', {primary: true, onClick: onSave});
  save.disabled = busy || invalid;
  return card('targets', ids.targets, 'Your targets',
    h('p', {class: 'lh-small', text: 'One set of targets for all your study, kept by Learning Hub so every device shows the same numbers.'}),
    h('div', {class: 'lh-stack', style: {gap: '10px'}}, fields), h('div', {class: 'lh-row', style: {'margin-top': '12px'}}, save));
}

export function weakCard(ids, weak, outline, navigate) {
  const title = r => plainTitle(r.title, (outline?.units || []).flatMap(u => u.sections).find(s => s.id === r.topicId)?.title || 'A topic in this course');
  if (!weak) return card('weak-why', ids.weak, 'Weak spots', h('p', {text: 'Weak spots appear here after a few practice rounds.'}));
  if (!weak.rows.length) return card('weak-why', ids.weak, 'Weak spots',
    h('p', {text: weak.insufficient ? 'Practice a few more questions first. A topic shows up after at least two scored tries.' : 'Nothing needs another look right now.'}));
  return card('weak-why', ids.weak, 'Weak spots',
    h('p', {class: 'lh-small', text: 'Each topic is scored from your answers, the help you used, open reviews and time since you practised. Higher means it needs more work.'}),
    h('div', {class: 'lh-table-wrap'},
      h('table', {class: 'lh-table', dataset: {part: 'weak-table'}},
        h('thead', null, h('tr', null, h('th', {attrs: {scope: 'col'}, text: 'Topic'}), h('th', {attrs: {scope: 'col'}, text: 'Where it stands'}), h('th', {attrs: {scope: 'col'}, text: 'Why'}))),
        h('tbody', null, weak.rows.slice(0, 8).map(r => {
          const [label, tone] = LEVEL_WORDS[r.level];
          return h('tr', null, h('th', {attrs: {scope: 'row'}, text: title(r)}),
            h('td', null, h('span', {class: `lh-badge lh-pill ${tone}`, text: label}), h('div', {class: 'lh-small lh-num', text: `Score ${Math.round(r.score * 100)} of 100`})),
            h('td', null, r.terms.length ? h('ul', {class: 'lh-plain-list lh-small'}, r.terms.slice(0, 3).map(t => h('li', {text: `${t.name}: ${Math.round(t.value * 100)}%${t.detail ? ` (${t.detail})` : ''}`})))
              : h('span', {class: 'lh-small', text: r.why || 'No details yet.'})));
        })))),
    weak.insufficient ? h('p', {class: 'lh-small', text: `${weak.insufficient} more ${weak.insufficient === 1 ? 'topic needs' : 'topics need'} a few scored tries before they can be judged.`}) : null,
    button('Practice my weak spots', {icon: 'target', primary: true, onClick: () => navigate({view: 'practice'})}));
}

export function unitsCard(ids, outline, navigate) {
  const st = outlineStats(outline);
  return card('units', ids.units, 'Progress by unit', h('ul', {class: 'lh-units'}, (outline?.units || []).map((unit, i) => {
    const u = st.units[i];
    const target = firstOpenSection(unit);
    return h('li', null, h('button', {type: 'button', class: 'lh-unit-row', attrs: {title: `Open ${unit.title} in Study`},
      onClick: () => target && navigate({unit: unit.id, section: target.id, view: 'study'})},
    h('span', {text: unit.title}), h('span', {class: 'lh-small', text: u.pct === 100 ? 'Done' : (u.done ? `${u.pct}%` : 'Not started')}), bar(u.pct, {label: `${unit.title} progress`})));
  })));
}

/** Attempts the tutor recorded that wait for the learner's confirmation, plus what was
 * reported before and where to spend attention (the old Overview "What is recorded"). */
export function recordCard(ids, detail, outline, onConfirm, busyIds) {
  const progress = detail?.progress || {};
  const topicTitle = id => (outline?.units || []).flatMap(u => [u, ...u.sections]).find(x => x.id === id)?.title
    || timerTopics(detail).find(t => t.id === id)?.title || 'This course';
  const pending = (Array.isArray(progress.attempts) ? progress.attempts : []).filter(a => a && typeof a.id === 'string' && !a.confirmed).slice(-5).reverse();
  const list = (items, label) => (Array.isArray(items) && items.filter(x => typeof x === 'string' && x.trim()).length
    ? [h('h3', {text: label}), h('ul', {class: 'lh-small'}, items.filter(x => typeof x === 'string' && x.trim()).slice(0, 8).map(x => h('li', {text: x.length > 220 ? x.slice(0, 217) + '…' : x})))] : null);
  return card('record', ids.record, 'What your tutor recorded',
    pending.length ? [h('p', {class: 'lh-small', text: 'Confirm an attempt when it matches what you did. Only confirmed attempts count toward your progress.'}),
      h('ul', {class: 'lh-sets', dataset: {part: 'attempts'}}, pending.map(a => h('li', {dataset: {attempt: a.id}},
        h('div', {class: 'lh-row lh-between'}, h('strong', {text: topicTitle(a.topic_id)}), h('span', {class: 'lh-badge', text: RESULT_WORDS[a.result] || 'Recorded'})),
        typeof a.learner_output === 'string' ? h('p', {class: 'lh-small', text: a.learner_output.length > 200 ? a.learner_output.slice(0, 197) + '…' : a.learner_output}) : null,
        (() => { const b = button('Confirm this attempt', {onClick: () => onConfirm(a.id)}); b.disabled = busyIds.has(a.id); return b; })())))]
      : h('p', {class: 'lh-small', text: 'No attempts are waiting for you to confirm.'}),
    list(progress.struggles, 'Where you found it hard'), list(progress.review_topics, 'Topics to revisit'),
    list(progress.reported_mastery, 'What you told the tutor you already know'));
}

/** Tutor sessions, newest first, with the note each one ended on; plus "Leave a note for
 * next time" (the old checkpoint dialog). U2: a failed save shows its error in place.
 * U3: a refresh that fails after a successful save is reported as saved, never re-sent. */
export function sessionsCard(ids, detail, cp, {onField, onSave, onTutor}) {
  const rows = (Array.isArray(detail?.sessions) ? detail.sessions : []).filter(x => x && typeof x.id === 'string')
    .slice().sort((a, b) => String(b.started_at || '').localeCompare(String(a.started_at || '')));
  const last = x => { const c = Array.isArray(x.checkpoints) ? x.checkpoints[x.checkpoints.length - 1] : null; return c && typeof c.exact_next_action === 'string' ? c.exact_next_action : ''; };
  const nId = uid('lh-cp-next'), mId = uid('lh-cp-notes');
  const save = button(cp.busy ? 'Saving…' : 'Save the note', {primary: true, onClick: onSave});
  save.disabled = cp.busy || !cp.next.trim() || !rows.length;
  return card('sessions', ids.sessions, 'Your sessions with the tutor',
    rows.length ? h('ul', {class: 'lh-plain-list', dataset: {part: 'session-list'}}, rows.slice(0, 8).map((x, i) => h('li', {class: 'lh-small'},
      h('strong', {text: plainTitle(x.title, `Session ${rows.length - i}`)}), ` · ${when(x.started_at) || 'date not recorded'}`,
      last(x) ? h('div', {text: `Next time: ${last(x)}`}) : null)))
      : h('p', {class: 'lh-small', text: 'No tutor sessions yet. Open the Tutor to start one.'}),
    h('h3', {style: {'margin-top': '14px'}, text: 'Leave a note for next time'}),
    rows.length ? [
      h('p', {class: 'lh-small', text: 'Your tutor reads this when you come back, so you pick up exactly where you stopped.'}),
      h('label', {class: 'lh-label', attrs: {for: nId}, text: 'Next action'}),
      h('input', {class: 'lh-input', id: nId, maxlength: 2000, value: cp.next, placeholder: 'For example: try the ratio test on question 3', onInput: e => onField('next', e.target.value)}),
      h('label', {class: 'lh-label', attrs: {for: mId}, text: 'What should your tutor remember? (optional)'}),
      h('textarea', {class: 'lh-input', id: mId, maxlength: 8000, value: cp.notes, onInput: e => onField('notes', e.target.value)}),
      cp.error ? h('p', {class: 'lh-error-text', attrs: {role: 'alert'}, dataset: {part: 'cp-error'}, text: cp.error}) : null,
      cp.saved ? h('p', {class: 'lh-small', attrs: {role: 'status'}, dataset: {part: 'cp-saved'}, text: cp.saved}) : null,
      h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, save)]
      : button('Open the Tutor', {icon: 'chat', onClick: onTutor}));
}

export function historyCard(ids, summary, courseTitle, navigate, win) {
  const recent = Array.isArray(summary?.recent_sessions) ? summary.recent_sessions : [];
  const per = (Array.isArray(summary?.per_course) ? summary.per_course : []).filter(r => courseTitle(r.course_id));
  return card('history', ids.history, 'Study history',
    h('h3', {text: 'Recent sessions'}),
    recent.length ? h('ul', {class: 'lh-plain-list', dataset: {part: 'recent'}}, recent.map(e => h('li', {class: 'lh-small'},
      h('strong', {text: courseTitle(e.course_id) || 'A course'}), ` · ${when(e.ended_at, win) || 'time not recorded'} · `,
      e.kind === 'session' ? `${minutes(e.counted_minutes)} counted` : 'discarded, nothing counted',
      typeof e.note === 'string' && e.note.trim() ? ` · ${e.note.trim()}` : '')))
      : h('p', {class: 'lh-small', text: 'No timed sessions yet. Start the focus timer on this page to begin.'}), // U32: the timer is here
    h('h3', {style: {'margin-top': '16px'}, text: 'Time per course'}),
    per.length ? h('div', {class: 'lh-table-wrap'},
      h('table', {class: 'lh-table', dataset: {part: 'per-course'}},
        h('thead', null, h('tr', null, ['Course', 'Counted', 'Sessions', 'Last studied', ''].map(t => h('th', {attrs: {scope: 'col'}, text: t})))),
        h('tbody', null, per.map(r => h('tr', null, h('th', {attrs: {scope: 'row'}, text: courseTitle(r.course_id)}),
          h('td', {class: 'lh-num', text: minutes(r.all_time_minutes)}), h('td', {class: 'lh-num', text: count(r.completed_focus_sessions)}),
          h('td', {text: when(r.last_studied_at, win) || 'Never timed'}),
          h('td', null, button('Open', {attrs: {'aria-label': `Open ${courseTitle(r.course_id)}`}, onClick: () => navigate({course: r.course_id, view: 'progress'})})))))))
      : h('p', {class: 'lh-small', text: 'No course has timed study yet.'}));
}

/** Patterns. U30: a signal without its own course asks which course it was about;
 * U37: the reason must be chosen, so "Record" is never a dead button. */
export function patternsCard(ids, summary, ctx, open, {courseTitle, courses, onToggle, onRecord}) {
  const signals = Array.isArray(summary?.signals) ? summary.signals.filter(s => s && typeof s.id === 'string' && typeof s.observation === 'string') : [];
  const reasons = Array.isArray(summary?.reasons) && summary.reasons.length ? summary.reasons : [];
  return card('patterns', ids.patterns, 'Patterns in your study',
    signals.length ? h('ul', {class: 'lh-sets'}, signals.map(sig => {
      const [label, tone] = signalWords(sig.kind);
      const lines = evidenceLines(sig.evidence, courseTitle);
      const own = typeof sig.evidence?.course_id === 'string' && courseTitle(sig.evidence.course_id) ? sig.evidence.course_id : null;
      const f = open.get(sig.id);
      let form = null;
      if (f) {
        const rid = uid('lh-reason'), nid = uid('lh-note'), cid = uid('lh-which');
        const rec = button('Record this reason', {primary: true, onClick: () => onRecord(sig, own || f.course, f)});
        rec.disabled = !f.reason || f.busy;
        const courseSelect = own ? null : h('select', {class: 'lh-select', id: cid, onChange: e => { f.course = e.target.value; }},
          courses.map(c => h('option', {value: c.id, text: c.title, selected: c.id === f.course})));
        const reasonSelect = h('select', {class: 'lh-select', id: rid, onChange: e => { f.reason = e.target.value; rec.disabled = !f.reason; }},
          h('option', {value: '', text: 'Choose a reason', selected: !f.reason}),
          reasons.map(r => h('option', {value: r, text: r[0].toUpperCase() + r.slice(1), selected: r === f.reason})));
        form = h('div', {class: 'lh-panel-box', dataset: {part: 'reason-form'}},
          own ? null : [h('label', {class: 'lh-label', style: {'margin-top': 0}, attrs: {for: cid}, text: 'Which course was this about?'}),
            createCustomSelect(courseSelect, {label: 'Which course was this about?', part: 'reason-course'}).el],
          h('label', {class: 'lh-label', attrs: {for: rid}, text: 'Reason'}),
          createCustomSelect(reasonSelect, {label: 'Reason', part: 'reason-kind'}).el,
          h('label', {class: 'lh-label', attrs: {for: nid}, text: 'Note (optional)'}),
          h('input', {class: 'lh-input', id: nid, maxlength: 1000, value: f.note, onInput: e => { f.note = e.target.value; }}),
          h('div', {class: 'lh-row', style: {'margin-top': '10px'}}, rec));
      }
      return h('li', {dataset: {signal: sig.id}},
        h('div', {class: 'lh-row lh-between'}, h('span', {text: sig.observation}), h('span', {class: `lh-badge lh-pill ${tone}`, text: label})),
        lines.length ? h('details', {class: 'lh-hint'}, h('summary', {text: 'What this is based on'}), h('ul', {class: 'lh-small'}, lines.map(l => h('li', {text: l})))) : null,
        sig.reflection_prompt ? h('div', {class: 'lh-row', style: {'margin-top': '8px'}},
          button(f ? 'Close' : 'Add a reason (optional)', {attrs: {'aria-expanded': String(!!f)}, onClick: () => onToggle(sig)})) : null, form);
    })) : h('p', {class: 'lh-small', text: 'Nothing stands out in your study pattern right now.'}));
}

/** Reminders. U28: an unsaved edit is never overwritten by a refresh; U34: a failed
 * copy says so. The reminder itself is created in KiroCrew, never by this app. */
export function reminderCard(ids, draft, handoff, {onChange, onSave, onHandoff, onCopy, copyNote, busy}) {
  const tId = uid('lh-time');
  const save = button('Save reminder', {primary: true, onClick: onSave});
  save.disabled = busy;
  return card('reminder', ids.reminder, 'Study reminder',
    h('label', {class: 'lh-row'}, h('input', {type: 'checkbox', checked: draft.enabled, onChange: e => onChange({enabled: e.target.checked})}), h('span', {text: 'Remind me to study'})),
    h('label', {class: 'lh-label', attrs: {for: tId}, text: 'At'}),
    h('input', {class: 'lh-input', id: tId, type: 'time', value: draft.time, style: {'max-width': '160px'}, onChange: e => onChange({time: e.target.value})}),
    h('fieldset', {class: 'lh-quiz-q', style: {'margin-top': '12px'}}, h('legend', {class: 'lh-label', text: 'On these days'}),
      h('div', {class: 'lh-row'}, DAYS.map(([k, label]) => h('label', {class: 'lh-row', style: {gap: '4px'}},
        h('input', {type: 'checkbox', checked: draft.days.includes(k), onChange: e => onChange({day: k, on: e.target.checked})}), h('span', {text: label}))))),
    h('div', {class: 'lh-row', style: {'margin-top': '12px'}}, save, button('Show the reminder for KiroCrew', {onClick: onHandoff})),
    handoff ? h('div', {class: 'lh-panel-box', dataset: {part: 'handoff'}}, h('p', {text: handoff.statement}),
      h('div', {class: 'lh-row'}, button('Copy the reminder', {onClick: onCopy}), h('span', {class: 'lh-small', attrs: {'aria-live': 'polite'}, text: copyNote}))) : null);
}

export function degreeCard(ids, degree, courses, {onLoad, navigate}) {
  let body;
  if (!degree) body = button('Show my degree plan', {icon: 'cap', onClick: onLoad});
  else if (degree.state === 'loading') body = h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading your degree plan'}}, h('span'), h('span'));
  else if (degree.state === 'error') body = h('div', {attrs: {role: 'alert'}}, h('p', {class: 'lh-error-text', text: `The degree plan could not load. ${degree.error}`}), button('Try again', {icon: 'retry', onClick: onLoad}));
  else {
    const sems = Array.isArray(degree.data?.semesters) ? degree.data.semesters : [];
    body = sems.length ? sems.map((sem, i) => [h('h3', {text: plainTitle(String(sem.semester ?? ''), `Semester ${i + 1}`).replace(/^(\d+)$/, 'Semester $1')}),
      h('ul', {class: 'lh-plain-list'}, (Array.isArray(sem.courses) ? sem.courses : []).filter(c => c && typeof c === 'object').map((c, j) => {
        const mine = courses.find(x => x.id === c.id);
        const name = mine ? mine.title : plainTitle(c.title, `Course ${j + 1}`);
        return h('li', null, mine ? button(name, {onClick: () => navigate({course: c.id})}) : h('span', {text: name}));
      }))]) : h('p', {class: 'lh-small', text: 'No degree plan is set up.'});
  }
  return card('degree', ids.degree, 'Degree plan', body);
}

export function mount(el, ctx) {
  ensureC2Styles(el);
  const {api, store, navigate} = ctx;
  const win = el.ownerDocument.defaultView || window;
  const ids = Object.fromEntries(['targets', 'weak', 'units', 'record', 'sessions', 'history', 'patterns', 'reminder', 'degree'].map(k => [k, uid(`lh-pg-${k}`)]));
  const cp = {next: '', notes: '', busy: false, error: '', saved: ''};
  let summary = null, summaryError = '', sumSeq = 0, saving = false, degree = null, handoff = null, copyNote = '';
  let targetsDirty = false, reminderDirty = false;
  const draft = {weekly_goal_minutes: '', monthly_goal_minutes: '', plan_minutes_per_topic: ''};
  let remDraft = {enabled: false, time: '19:00', days: []};
  const open = new Map(), weak = new Map(), confirming = new Set();
  // R17 K13 G8: the exam date and its plan, per course; a course switch drops an unsaved date.
  const examIds = {head: uid('lh-pg-exam'), input: uid('lh-pg-exam-date')};
  const plans = new Map(), planSeq = new Map(), examForm = {course: null, draft: null, busy: false, error: ''};
  const nextPlanSeq = id => { const n = (planSeq.get(id) || 0) + 1; planSeq.set(id, n); return n; };
  const courseTitle = id => store.get().courses.list.find(c => c.id === id)?.title || '';
  const timer = createTimer(ctx, {course: () => { const s = store.get(); return s.course.state === 'ready' ? {id: s.course.id, title: courseTitle(s.course.id), detail: s.course.detail} : null; },
    courseTitle, onChanged: () => loadSummary(), win});
  const status = h('div'), top = h('div'), grid = h('div', {class: 'lh-two'}), rest = h('div', {class: 'lh-stack lh-progress-rest'});
  el.appendChild(h('div', {class: 'lh-stack lh-progress'}, status, top, grid, rest));

  function seed() {
    const p = summary?.prefs || {};
    if (!targetsDirty) for (const k of Object.keys(draft)) draft[k] = typeof p[k] === 'number' ? String(p[k]) : '';
    if (!reminderDirty) remDraft = reminderOf(p);
  }

  /** U38: the newest response wins, and an older one can never undo a save. */
  async function loadSummary() {
    const mine = (sumSeq += 1);
    try { const data = await api.get(api.paths.studySummary()); if (mine !== sumSeq) return; summary = data || {}; summaryError = ''; seed(); }
    catch (err) { if (mine !== sumSeq) return; if (!summary) summaryError = friendlyError(err); }
    render();
  }
  async function loadWeak(id) {
    weak.set(id, {state: 'loading'});
    try { weak.set(id, {state: 'ready', data: normalizeWeak(await api.weakAreas(id), id)}); } catch { weak.set(id, {state: 'unavailable'}); }
    render();
  }
  async function loadPlan(id) {
    const mine = nextPlanSeq(id);   // an older reply never undoes a newer save or read
    let next;
    try { next = normalizePlan(await api.get(api.paths.examPlan(id))) || 'unavailable'; } catch { next = 'unavailable'; }
    if (planSeq.get(id) !== mine) return;
    if (next !== 'unavailable' || !plans.get(id)) plans.set(id, next);   // a failed refresh keeps a shown plan
    render();
  }
  async function saveExamDate(value, ok) {
    const id = store.get().course.id;
    examForm.busy = true; examForm.error = ''; render();
    try {
      nextPlanSeq(id);   // reads already in flight answer for the old date: drop them
      const plan = normalizePlan(await api.post(api.paths.examPlan(id), {exam_date: value}));
      nextPlanSeq(id);
      if (plan) plans.set(id, plan);
      examForm.draft = null;
      ctx.toast(ok);
    } catch (err) {
      examForm.error = err?.status === 400 ? 'That date could not be saved. Choose a day from today to a year ahead.' : friendlyError(err);
    } finally { examForm.busy = false; render(); }
  }
  function examSection(s) {
    if (examForm.course !== s.course.id) Object.assign(examForm, {course: s.course.id, draft: null, error: ''});
    const plan = plans.get(s.course.id);
    if (plan === 'unavailable') return null;
    return h('section', {class: 'lh-card', attrs: {'aria-labelledby': examIds.head}, dataset: {part: 'exam-plan', state: plan ? plan.status : 'loading'}},
      examCard(plan || null, examForm, {headId: examIds.head, inputId: examIds.input, win,
        onSave: () => examForm.draft && saveExamDate(examForm.draft, 'Exam date saved. Your plan is ready.'),
        onClear: () => saveExamDate(null, 'Exam date cleared.')}));
  }
  async function savePrefs(body, ok) {
    saving = true; render();
    try { await api.post(api.paths.studyPrefs(), body); ctx.toast(ok); return true; }
    catch (err) { ctx.toast(friendlyError(err)); return false; }
    finally { saving = false; await loadSummary(); }
  }
  async function confirm(aid) {
    const id = store.get().course.id;
    confirming.add(aid); render();
    try {
      await api.post(api.paths.confirmAttempt(id, aid), {});
      ctx.toast('Attempt confirmed.');
      const fresh = await api.course(id);
      const s = store.get();
      if (s.course.id === id) store.set({course: {...s.course, detail: fresh}});
    } catch (err) { ctx.toast(friendlyError(err)); }
    finally { confirming.delete(aid); render(); }
  }

  const handlers = {
    sessions: {onField: (k, v) => { cp[k] = v; cp.error = ''; cp.saved = '';
      const save = el.querySelector('[data-part="sessions"] .lh-btn.primary'); if (save) save.disabled = cp.busy || !cp.next.trim(); },
    onTutor: () => navigate({view: 'tutor'}),
    onSave: async () => {
      const s = store.get(), id = s.course.id;
      const rows = (s.course.detail?.sessions || []).filter(x => x && typeof x.id === 'string').sort((a, b) => String(b.started_at || '').localeCompare(String(a.started_at || '')));
      if (!rows.length || !cp.next.trim()) return;
      cp.busy = true; cp.error = ''; cp.saved = ''; render();
      const body = {session_id: rows[0].id, exact_next_action: cp.next.trim().slice(0, 2000)};
      if (cp.notes.trim()) body.notes = cp.notes.trim().slice(0, 8000);
      try { await api.post(api.paths.checkpoint(id), body); }
      catch (err) { cp.busy = false; cp.error = `The note was not saved. ${friendlyError(err)}`; render(); return; }
      cp.busy = false; cp.next = ''; cp.notes = ''; cp.saved = 'Saved. Your tutor will see it next time.';
      try { const fresh = await api.course(id); const now = store.get(); if (now.course.id === id) store.set({course: {...now.course, detail: fresh}}); }
      catch { cp.saved = 'Saved. The list above refreshes the next time you open this course.'; }
      render();
    }},
    targets: {onField: (k, v) => { draft[k] = v; targetsDirty = true; renderTargets(); },
      onSave: async () => {
        const body = {};
        for (const k of Object.keys(draft)) body[k] = parseMinutes(draft[k], LIMITS[k]).value;
        if (await savePrefs(body, 'Targets saved.')) { targetsDirty = false; seed(); render(); }
      },
      onClearField: async k => { if (await savePrefs({[k]: null}, 'Target cleared.')) { draft[k] = ''; render(); } }},
    patterns: {courseTitle, onToggle: sig => { if (open.has(sig.id)) open.delete(sig.id); else open.set(sig.id, {reason: '', note: '', course: store.get().course.id, busy: false}); render(); },
      onRecord: async (sig, course, f) => {
        f.busy = true;
        const body = {course_id: course, signal_id: sig.id.slice(0, 80), reason: f.reason};
        if (f.note.trim()) body.note = f.note.trim().slice(0, 1000);
        try { await api.post(api.paths.studyReflection(), body); open.delete(sig.id); ctx.toast('Reason recorded. Thank you.'); await loadSummary(); }
        catch (err) { f.busy = false; ctx.toast(friendlyError(err)); render(); }
      }},
    reminder: {onChange: c => { reminderDirty = true;
      if ('enabled' in c) remDraft.enabled = c.enabled; if ('time' in c) remDraft.time = c.time;
      if ('day' in c) remDraft.days = c.on ? Array.from(new Set([...remDraft.days, c.day])) : remDraft.days.filter(d => d !== c.day); },
    onSave: async () => {
      if (await savePrefs({reminder: {enabled: remDraft.enabled, time_of_day: remDraft.time || null, days: remDraft.days}}, 'Reminder saved.')) { reminderDirty = false; seed(); render(); }
    },
    onHandoff: async () => { try { handoff = await api.get(api.paths.studyReminderHandoff()); } catch (err) { ctx.toast(friendlyError(err)); } render(); },
    onCopy: async () => { copyNote = (await copyText(JSON.stringify(handoff?.cron_definition ?? {}, null, 2), win)) ? 'Copied. Paste it to the Learning Hub conductor in KiroCrew.' : 'Copy was blocked. Ask the Learning Hub conductor to set the reminder instead.'; render(); }},
  };

  const targetsBox = h('div');
  function renderTargets() {
    const node = targetsCard(ids, summary, draft, {...handlers.targets, busy: saving});
    const focused = el.ownerDocument.activeElement?.id;
    replace(targetsBox, node);
    if (focused && targetsBox.querySelector(`#${CSS.escape(focused)}`)) { const f = el.ownerDocument.getElementById(focused); f.focus(); f.setSelectionRange?.(f.value.length, f.value.length); }
  }

  function render() { keepFocus(el, draw); }
  function draw() {
    const s = store.get();
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    if (!weak.has(s.course.id)) loadWeak(s.course.id);
    if (!plans.has(s.course.id)) { plans.set(s.course.id, null); loadPlan(s.course.id); }
    if (!summary && !summaryError) { replace(status, h('div', {class: 'lh-skeleton', attrs: {role: 'status', 'aria-label': 'Loading your progress'}}, h('span'), h('span'), h('span'))); } // U31
    else if (!summary) replace(status, h('section', {class: 'lh-banner error', attrs: {role: 'alert'}, dataset: {state: 'progress-error'}},
      h('div', null, h('p', {text: `Your study totals could not load. ${summaryError}`}), button('Try again', {icon: 'retry', onClick: () => { summaryError = ''; loadSummary(); }}))));
    else replace(status);
    const w = weak.get(s.course.id);
    replace(top, summary ? statsRow(summary, s.course.outline) : null);
    renderTargets();
    replace(grid, timer.el, summary ? targetsBox : h('div'));
    replace(rest,
      examSection(s),
      weakCard(ids, w.state === 'ready' ? w.data : null, s.course.outline, navigate),
      h('div', {class: 'lh-two'}, unitsCard(ids, s.course.outline, navigate), recordCard(ids, s.course.detail, s.course.outline, confirm, confirming)),
      sessionsCard(ids, s.course.detail, cp, handlers.sessions),
      summary ? historyCard(ids, summary, courseTitle, navigate, win) : null,
      summary ? patternsCard(ids, summary, ctx, open, {...handlers.patterns, courses: s.courses.list}) : null,
      summary ? reminderCard(ids, remDraft, handoff, {...handlers.reminder, copyNote, busy: saving}) : null,
      degreeCard(ids, degree, s.courses.list, {navigate, onLoad: async () => {
        degree = {state: 'loading'}; render();
        try { degree = {state: 'ready', data: await api.get(api.paths.degree())}; } catch (err) { degree = {state: 'error', error: friendlyError(err)}; }
        render();
      }}));
    timer.draw();
  }

  const off = store.subscribe((s, prev) => {
    const mine = s.route.view === 'progress';
    if (mine !== (prev.route.view === 'progress')) { timer.setActive(mine); if (mine) { loadSummary(); if (s.course.id) { loadWeak(s.course.id); loadPlan(s.course.id); } } }
    if (s.course !== prev.course || s.route !== prev.route || s.courses !== prev.courses) render();
  });
  timer.setActive(store.get().route.view === 'progress');
  loadSummary();
  render();
  return () => { off(); timer.dispose(); };
}
