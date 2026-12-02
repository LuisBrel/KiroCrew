/** Interactive lab for commonly confused Spanish forms. */
import {h, button, replace} from '../../dom.mjs';

const CONTRASTS = {
  ser_estar: {
    label: 'Ser vs Estar',
    rule: 'Ser classifies identity, origin, profession, time, and where an event takes place. Estar marks a physical location or a contingent state or result. An exhibition can be an event or a display.',
    pairs: [
      ['Es listo', 'He is clever (inherent trait)', 'Está listo', 'He is ready (current state)'],
      ['La reunión es en la sala 4', 'Venue where the meeting takes place', 'El informe está en la mesa', 'Physical location of an object'],
      ['La exposición es en el museo', 'The exhibition takes place there as an event', 'La exposición está en el museo', 'The exhibition is on display there'],
      ['La clase es aburrida', 'The class is boring (characteristic)', 'Estoy aburrido', 'I am bored (state/mood)'],
    ],
  },
  por_para: {
    label: 'Por vs Para',
    rule: 'Por encodes origin, cause/motive, path/movement through, exchange, duration, and passive agent. Para encodes destination, goal (+ inf.), recipient, deadline, and perspective.',
    pairs: [
      ['Gracias por tu ayuda', 'Cause / motive = por', 'Este regalo es para ti', 'Recipient = para'],
      ['Caminamos por el parque', 'Path / through = por', 'Salimos para Madrid', 'Destination = para'],
      ['Es para el lunes', 'Deadline = para', 'Trabajé por dos horas', 'Duration = por'],
    ],
  },
  past_aspect: {
    label: 'Indefinido vs Imperfecto',
    rule: 'Imperfecto views inside an unbounded state, habit, or background. Indefinido imposes a closed boundary (completed event, onset, or refusal).',
    pairs: [
      ['Sabía la respuesta', 'Knew (ongoing background state)', 'Supe la verdad ayer', 'Found out (onset/discovery)'],
      ['No quería ir', 'Didn’t want to go (internal attitude)', 'No quiso firmar', 'Refused to sign (bounded act)'],
      ['Llovía mucho…', 'Background weather (imperfecto)', '…cuando salimos de casa', 'Interrupting event (indefinido)'],
    ],
  },
  mood_subjunctive: {
    label: 'Indicativo vs Subjuntivo',
    rule: 'Indicative asserts/declares a fact the speaker commits to. Subjunctive marks non-declaration (desire, evaluation, doubt, future temporal, or unknown antecedent).',
    pairs: [
      ['Creo que es verdad', 'Declaration -> Indicativo', 'No creo que sea verdad', 'Doubt/denial -> Subjuntivo'],
      ['Busco un piso que tiene terraza', 'Specific known flat -> Indicativo', 'Busco un piso que tenga terraza', 'Any flat matching criteria -> Subjuntivo'],
      ['Aunque llueve, salimos', 'Factual concession -> Indicativo', 'Aunque llueva mañana, iremos', 'Hypothetical -> Subjuntivo'],
    ],
  },
  saber_conocer: {
    label: 'Saber vs Conocer',
    rule: 'Saber expresses knowledge of a fact or how to do something. Conocer expresses familiarity with a person, place, or thing.',
    pairs: [
      ['Sé dónde vive Marta', 'I know where Marta lives', 'Conozco a Marta', 'I know Marta personally'],
      ['Sabemos llegar al museo', 'We know how to get to the museum', 'Conocemos el museo', 'We are familiar with the museum'],
      ['¿Sabes cómo se llama la canción?', 'Do you know what the song is called?', '¿Conoces esta canción?', 'Do you know this song?'],
    ],
  },
};

export function mount(host, spec, {onWorksheet} = {}) {
  let focus = CONTRASTS[spec.params?.focus] ? spec.params.focus : 'ser_estar';
  const scene = focus === 'past_aspect' ? spec.params?.scene : null;
  let revealed = false;

  const pairBox = h('div');
  const modeBtns = scene ? [] : Object.entries(CONTRASTS).map(([key, cfg]) =>
    button(cfg.label, {
      cls: 'lh-btn-sm',
      onClick: () => { focus = key; revealed = false; draw(); },
    }));

  const revealBtn = button('Reveal contrast rule', {
    cls: 'lh-btn-sm',
    onClick: () => { revealed = !revealed; draw(); },
  });

  function draw() {
    const keys = Object.keys(CONTRASTS);
    modeBtns.forEach((b, idx) => b.setAttribute('aria-pressed', String(keys[idx] === focus)));
    revealBtn.textContent = revealed ? 'Hide invariant rule' : 'Reveal invariant rule';
    revealBtn.setAttribute('aria-expanded', String(revealed));
    if (scene) {
      replace(pairBox,
        h('p', {class: 'lh-sim-scene', text: scene, attrs: {lang: 'es'}}),
        revealed
          ? h('p', {class: 'lh-small lh-sim-preview', text: 'El imperfecto presenta el fondo en curso. El indefinido presenta el suceso acotado que hace avanzar la escena.', attrs: {lang: 'es', 'aria-live': 'polite'}})
          : h('p', {class: 'lh-small', text: '¿Qué acción sirve de fondo y cuál hace avanzar la escena?', attrs: {lang: 'es'}}));
      return;
    }
    const cur = CONTRASTS[focus];
    replace(pairBox,
      revealed ? h('p', {class: 'lh-small lh-sim-preview', text: cur.rule}) : null,
      h('table', {class: 'lh-sim-matrix lh-sim-language-pairs'},
        h('thead', null, h('tr', null, h('th', {text: 'Form A', attrs: {scope: 'col'}}), h('th', {text: 'Form B', attrs: {scope: 'col'}}))),
        h('tbody', null, ...cur.pairs.map(([a, ma, b, mb]) =>
          h('tr', null, h('td', null, h('strong', {text: a, attrs: {lang: 'es'}}), h('div', {text: ma})),
            h('td', null, h('strong', {text: b, attrs: {lang: 'es'}}), h('div', {text: mb})))))));
  }

  const wsBtn = !scene && typeof onWorksheet === 'function' ? button('Draft in Scratchpad', {
    cls: 'lh-btn-sm', icon: 'note',
    onClick: () => onWorksheet('scratchpad', `Topic: ${spec.title}\nContrast: ${CONTRASTS[focus].label}\n\n1. Sentence A:\n\n2. Sentence B:\n`),
  }) : null;

  draw();
  replace(host,
    h('div', {class: 'lh-sim-head'}, h('strong', {text: spec.title}), h('span', {class: 'lh-badge', text: 'Spanish Contrast Lab'})),
    !scene && spec.caption ? h('p', {class: 'lh-small', text: spec.caption}) : null,
    scene ? pairBox : null,
    h('div', {class: 'lh-row'}, ...modeBtns, revealBtn, wsBtn),
    scene ? null : pairBox);
}
