/** Interactive SQL JOIN visualizer with Worksheet handoff (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

export function mount(host, spec, {onWorksheet} = {}) {
  const left = spec.params?.left_rows || [{id: 1, name: 'Ana'}, {id: 2, name: 'Ben'}, {id: 3, name: 'Cara'}];
  const right = spec.params?.right_rows || [{id: 1, order: 101}, {id: 1, order: 102}, {id: 4, order: 104}];
  const lk = spec.params?.left_key || 'id';
  const rk = spec.params?.right_key || 'id';
  let joinType = String(spec.params?.join_type || 'INNER').toUpperCase();

  const wrap = h('div', {class: 'lh-sim-join-out'});
  const sqlPre = h('pre', {class: 'md-code lh-sim-sql'});

  const buttons = ['INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS'].map(jt => button(jt, {
    cls: 'lh-btn-sm',
    onClick: () => {
      joinType = jt;
      buttons.forEach(b => b.setAttribute('aria-pressed', String(b.textContent === jt)));
      draw();
    },
  }));

  function computeJoin() {
    const rows = [];
    const rMatched = new Set();
    for (const l of left) {
      let matched = false;
      for (let ri = 0; ri < right.length; ri++) {
        const r = right[ri];
        if (joinType === 'CROSS' || String(l[lk]) === String(r[rk])) {
          matched = true;
          rMatched.add(ri);
          rows.push({l, r});
        }
      }
      if (!matched && (joinType === 'LEFT' || joinType === 'FULL')) {
        rows.push({l, r: null});
      }
    }
    if (joinType === 'RIGHT' || joinType === 'FULL') {
      right.forEach((r, ri) => { if (!rMatched.has(ri)) rows.push({l: null, r}); });
    }
    return rows;
  }

  function sqlVal(v) {
    if (v === null || v === undefined) return 'NULL';
    if (typeof v === 'number' && Number.isFinite(v)) return String(v);
    return "'" + String(v).replace(/'/g, "''") + "'";
  }

  function buildTableDdl(tblName, rows) {
    if (!rows.length) return '';
    const cols = Object.keys(rows[0]);
    const colDefs = cols.map(c => `"${c.replace(/"/g, '""')}"`).join(', ');
    const vals = rows.map(r => '(' + cols.map(c => sqlVal(r[c])).join(', ') + ')').join(',\n  ');
    return `CREATE TEMP TABLE ${tblName} (${colDefs});\nINSERT INTO ${tblName} (${colDefs}) VALUES\n  ${vals};`;
  }

  function buildSqlSeed() {
    if (spec.worksheet_seed?.code) return spec.worksheet_seed.code;
    const ddl = [buildTableDdl('left_tbl', left), buildTableDdl('right_tbl', right)].filter(Boolean).join('\n');
    return `-- Runnable self-contained SQLite example (${joinType} JOIN)\n${ddl}\n\n` +
      `SELECT l.*, r.*\nFROM left_tbl l\n${joinType} JOIN right_tbl r` +
      (joinType === 'CROSS' ? ';' : ` ON l.${lk} = r.${rk};`);
  }

  function draw() {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.textContent === joinType)));
    const joined = computeJoin();
    const lCols = Object.keys(left[0] || {});
    const rCols = Object.keys(right[0] || {});
    const tbl = h('table', {class: 'lh-sim-matrix'},
      h('thead', null, h('tr', null, ...lCols.map(c => h('th', {text: `L.${c}`})), ...rCols.map(c => h('th', {text: `R.${c}`})))),
      h('tbody', null, ...joined.map(({l, r}) => h('tr', null,
        ...lCols.map(c => h('td', {class: l ? '' : 'is-null', text: l ? String(l[c] ?? 'NULL') : 'NULL'})),
        ...rCols.map(c => h('td', {class: r ? '' : 'is-null', text: r ? String(r[c] ?? 'NULL') : 'NULL'}))))));
    replace(wrap, h('p', {class: 'lh-small', text: `${joinType} JOIN result: ${joined.length} rows`}), tbl);
    sqlPre.textContent = `SELECT * FROM left_tbl l ${joinType} JOIN right_tbl r${joinType === 'CROSS' ? '' : ` ON l.${lk} = r.${rk}`};`;
  }

  const wsBtn = typeof onWorksheet === 'function' ? button('Open in Worksheet', {
    cls: 'lh-btn-sm',
    icon: 'code',
    onClick: () => onWorksheet('sql', buildSqlSeed()),
  }) : null;

  draw();
  replace(
    host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'SQL JOIN Explorer'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, ...buttons, wsBtn),
    sqlPre,
    wrap,
  );
}
