/** Signed, bounded ranks over a learner's exact literal leaderboard. */
import {h} from '../dom.mjs';

const methods = ['ROW_NUMBER', 'RANK', 'DENSE_RANK'];
const covers = (spans, text) => Array.isArray(spans) && spans.length === 2 && typeof text === 'string'
  && spans.every(span => typeof span === 'string' && span.length > 0 && span.length <= 550 && text.includes(span));

export function normalizeWindowRanks(raw, currentText, previousText) {
  const {binding, cutoff, edit, rows} = raw || {};
  if (!covers(binding, edit ? previousText : currentText) || (edit && !covers(edit, currentText))
      || !Number.isInteger(cutoff) || cutoff < 1 || cutoff > 99 || !Array.isArray(rows) || rows.length < 2 || rows.length > 16) return null;
  if (!rows.every((row, index) => Array.isArray(row) && row.length === 5 && typeof row[0] === 'string'
      && /^[A-Za-z]{1,24}$/.test(row[0]) && Number.isInteger(row[1]) && Math.abs(row[1]) <= 9999 && row[2] === index + 1
      && row.slice(3).every(rank => Number.isInteger(rank) && rank >= 1 && rank <= row[2]))) return null;
  return {cutoff, rows, amended: !!edit};
}

export function appendWindowRanks(root, {cutoff, rows, amended}) {
  const method = h('select', {attrs: {'aria-label': 'Ranking function'}},
    ...methods.map((label, index) => h('option', {value: index, text: label})));
  method.value = amended ? '1' : '0';
  const cutoffToggle = h('input', {type: 'checkbox', checked: amended, attrs: {'aria-label': `Keep ranks at most ${cutoff}`}});
  const body = h('tbody');
  const result = h('p', {class: 'lh-small', attrs: {role: 'status', 'aria-atomic': 'true'}});
  const query = h('code');

  function draw() {
    const index = Number(method.value);
    const windowOrder = index === 0 ? 'score DESC, name ASC' : 'score DESC';
    const visible = cutoffToggle.checked ? rows.filter(row => row[index + 2] <= cutoff) : rows;
    body.replaceChildren(...visible.map(row => h('tr', null,
      h('th', {text: row[0], attrs: {scope: 'row'}, style: {'overflow-wrap': 'anywhere'}}),
      h('td', {text: row[1]}), h('td', {text: row[index + 2]}))));
    result.textContent = cutoffToggle.checked
      ? `${methods[index]} ≤ ${cutoff} keeps ${visible.length} of ${rows.length} players.` : `Showing all ${rows.length} players.`;
    query.textContent = [
      'WITH ranked AS (',
      '  SELECT name, score,',
      `         ${methods[index]}() OVER (`,
      '           PARTITION BY division',
      `           ORDER BY ${windowOrder}`,
      '         ) AS place',
      '  FROM leaderboard',
      ')',
      'SELECT name, score, place',
      'FROM ranked',
      ...(cutoffToggle.checked ? [`WHERE place <= ${cutoff}`] : []),
      'ORDER BY score DESC, name ASC;',
    ].join('\n');
  }

  method.addEventListener('change', draw);
  cutoffToggle.addEventListener('change', draw);
  const title = 'SQL window ranks';
  root.appendChild(h('section', {class: 'lh-card lh-stack', dataset: {part: 'sql-window-ranks'}, attrs: {'aria-label': title}},
    h('strong', {text: title}),
    h('div', {class: 'lh-sim-controls'}, h('label', {class: 'lh-sim-slider'}, h('span', {text: 'Ranking function'}), method),
      h('label', {class: 'lh-row'}, cutoffToggle, `Keep ranks at most ${cutoff}`)),
    result, h('table', {class: 'lh-sim-matrix', attrs: {'aria-label': 'Leaderboard'}},
      h('thead', null, h('tr', null, h('th', {text: 'Name', attrs: {scope: 'col'}}),
        h('th', {text: 'Score', attrs: {scope: 'col'}}), h('th', {text: 'Rank', attrs: {scope: 'col'}}))), body),
    h('details', null, h('summary', {text: 'SQL query'}), h('pre', {class: 'md-code'}, query))));
  draw();
}
