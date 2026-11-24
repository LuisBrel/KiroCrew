/** 80% Exam Admission (PZ) per-unit readiness card for Exam Prep. */
import {h} from '../dom.mjs';

const STATUS_LABEL = Object.freeze({
  READY_FOR_PZ: 'PZ Ready (>= 80%)',
  BELOW_THRESHOLD: 'Below 80%',
  IN_PROGRESS: 'In progress (< 6 Qs)',
  NOT_STARTED: 'Not started',
});

const STATUS_TONE = Object.freeze({
  READY_FOR_PZ: 'var(--lh-success)',
  BELOW_THRESHOLD: 'var(--lh-rust)',
  IN_PROGRESS: 'var(--lh-warning)',
  NOT_STARTED: 'var(--lh-border)',
});

export function renderExamReadinessCard(readiness) {
  if (!readiness || !Array.isArray(readiness.units) || !readiness.units.length) return null;
  const eligible = !!readiness.eligible_for_exam;
  const gateText = eligible
    ? 'PZ Gate: Eligible (all units >= 80%)'
    : `PZ Gate: ${readiness.ready_units}/${readiness.total_units} units ready (80% across >= ${readiness.min_questions_per_unit} Qs)`;

  return h('section', {class: 'lh-card lh-pz-card', dataset: {part: 'pz-readiness'}},
    h('div', {class: 'lh-row lh-between', style: {marginBottom: '10px', alignItems: 'center'}},
      h('div', null,
        h('h3', {style: {fontFamily: 'var(--lh-serif)', margin: '0'}, text: 'Exam Admission (PZ) Unit Readiness'}),
        h('p', {class: 'lh-small', style: {margin: '2px 0 0'}, text: 'Based on recorded practice quiz grades only (never auto-claimed mastery).'})),
      h('span', {
        class: `lh-badge lh-mono-num ${eligible ? 'lh-tone-success' : 'lh-tone-warn'}`,
        text: gateText,
      })),
    h('div', {class: 'lh-pz-grid'},
      ...readiness.units.map(u => {
        const pct = Math.max(0, Math.min(100, Number(u.unit_avg_pct || 0)));
        const color = STATUS_TONE[u.status] || 'var(--lh-border)';
        return h('div', {class: 'lh-pz-row', dataset: {unit: u.unit_id, status: u.status}},
          h('div', {class: 'lh-row lh-between', style: {gap: '8px'}},
            h('strong', {text: u.title || u.unit_id}),
            h('span', {class: 'lh-small lh-mono-num', text: `${u.answered_count}/${u.min_questions} Qs · ${pct.toFixed(0)}% · ${STATUS_LABEL[u.status] || u.status}`})),
          h('div', {class: 'lh-pz-bar', attrs: {role: 'progressbar', 'aria-valuenow': String(pct), 'aria-valuemin': '0', 'aria-valuemax': '100'}},
            h('span', {class: 'lh-pz-fill', style: {width: `${pct}%`, background: color}}),
            h('span', {class: 'lh-pz-threshold', title: '80% PZ pass threshold'})));
      })));
}
