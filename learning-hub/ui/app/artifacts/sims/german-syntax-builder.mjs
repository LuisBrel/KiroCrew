/** Interactive German Satzbau (V2 vs Nebensatz) & Kasus declension table (pure DOM/SVG). */
import {h, button, replace} from '../../dom.mjs';

const CASES = {
  nom: ['Nominativ (Wer/Was?)', 'der / ein', 'die / eine', 'das / ein', 'die / —'],
  akk: ['Akkusativ (Wen/Was?)', 'den / einen', 'die / eine', 'das / ein', 'die / —'],
  dat: ['Dativ (Wem?)', 'dem / einem', 'der / einer', 'dem / einem', 'den / — (+n)'],
  gen: ['Genitiv (Wessen?)', 'des / eines (+s)', 'der / einer', 'des / eines (+s)', 'der / —'],
};

export function mount(host, spec, {onWorksheet} = {}) {
  let sentenceMode = spec.params?.sentence_mode === 'nebensatz' ? 'nebensatz' : 'hauptsatz';
  let connector = spec.params?.connector || 'weil';
  let caseFocus = CASES[spec.params?.case_focus] ? spec.params.case_focus : 'akk';
  const slots = spec.params?.slots || {vorfeld: 'Heute', verb1: 'lerne', mittelfeld: ['ich', 'mit System', 'Deutsch'], verb2: ''};

  const clauseBox = h('div', {class: 'lh-sim-clause'});
  const tableBox = h('div');

  const modeBtns = ['hauptsatz', 'nebensatz'].map(m => button(m === 'hauptsatz' ? 'Hauptsatz (V2)' : `Nebensatz (${connector} … Verb-End)`, {
    cls: 'lh-btn-sm',
    onClick: () => { sentenceMode = m; draw(); },
  }));
  const caseBtns = ['nom', 'akk', 'dat', 'gen'].map(c => button(c.toUpperCase(), {
    cls: 'lh-btn-sm',
    onClick: () => { caseFocus = c; draw(); },
  }));

  function tile(role, text, accent = false) {
    return h('div', {class: `lh-sim-tile${accent ? ' is-accent' : ''}`},
      h('span', {class: 'lh-small', text: role}),
      h('strong', {text}));
  }

  function draw() {
    modeBtns.forEach((b, idx) => b.setAttribute('aria-pressed', String((idx === 0 ? 'hauptsatz' : 'nebensatz') === sentenceMode)));
    caseBtns.forEach((b, idx) => b.setAttribute('aria-pressed', String(['nom', 'akk', 'dat', 'gen'][idx] === caseFocus)));

    const mf = Array.isArray(slots.mittelfeld) ? slots.mittelfeld : [];
    const tiles = [];
    if (sentenceMode === 'hauptsatz') {
      tiles.push(tile('1. Vorfeld', slots.vorfeld || 'Heute'));
      tiles.push(tile('2. Finite Verb (V2)', slots.verb1 || 'lerne', true));
      tiles.push(tile('3. Mittelfeld', mf.join(' · ') || 'ich Deutsch'));
      if (slots.verb2) tiles.push(tile('End (Satzklammer)', slots.verb2, true));
    } else {
      tiles.push(tile('Connector', connector, true));
      tiles.push(tile('Subject + Mittelfeld', [slots.vorfeld, ...mf].filter(Boolean).join(' · ')));
      tiles.push(tile('Final Verb Cluster', [slots.verb2, slots.verb1].filter(Boolean).join(' ') || slots.verb1 || 'lerne', true));
    }
    const preview = sentenceMode === 'hauptsatz'
      ? `${slots.vorfeld || 'Heute'} ${slots.verb1 || 'lerne'} ${mf.join(' ')}${slots.verb2 ? ' ' + slots.verb2 : ''}.`
      : `…, ${connector} ${[slots.vorfeld, ...mf].filter(Boolean).join(' ')} ${[slots.verb2, slots.verb1].filter(Boolean).join(' ')}.`;
    replace(clauseBox,
      h('div', {class: 'lh-sim-tile-row'}, ...tiles),
      h('p', {class: 'lh-small lh-sim-preview', text: `Live clause: "${preview.replace(/\s+/g, ' ').trim()}"`}));

    const [label, mask, fem, neut, pl] = CASES[caseFocus];
    replace(tableBox, h('table', {class: 'lh-sim-matrix'},
      h('thead', null, h('tr', null, h('th', {text: label}), h('th', {text: 'Mask.'}), h('th', {text: 'Fem.'}), h('th', {text: 'Neut.'}), h('th', {text: 'Plural'}))),
      h('tbody', null, h('tr', {class: 'is-active-row'},
        h('td', {text: 'Artikel'}), h('td', {text: mask}), h('td', {text: fem}), h('td', {text: neut}), h('td', {text: pl})))));
  }

  const wsBtn = typeof onWorksheet === 'function' ? button('Draft in Scratchpad', {
    cls: 'lh-btn-sm', icon: 'note',
    onClick: () => onWorksheet('scratchpad', `Topic: ${spec.title}\nConnector: ${connector}\n\n1. Hauptsatz (V2):\n\n2. Nebensatz (${connector}):\n`),
  }) : null;

  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'German Syntax & Kasus'})),
    spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    h('div', {class: 'lh-row'}, ...modeBtns, ...caseBtns, wsBtn),
    clauseBox,
    tableBox);
}
