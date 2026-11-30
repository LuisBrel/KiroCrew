import {button, h, replace} from '../dom.mjs';
import {friendlyError} from '../api.mjs';

export const TENSE_CONTRAST_SECTION = 's-11-3';
const MODES = {production: 'Escribir las formas', recognition: 'Identificar los tiempos'};
const TENSES = ['imperfecto', 'indefinido'];

/** Learner-initiated practice. The server returns model forms only after submission. */
export function openTenseContrast({api, dialog, win}, section, initialType = '') {
  const controller = new win.AbortController();
  const {signal} = controller;
  const path = api.paths.tenseContrast('spanish');
  let type = Object.hasOwn(MODES, initialType) ? initialType : '';
  let activities = [], current = 0, checking = false;
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}, text: 'Cargando la práctica…'});
  const content = h('div', {class: 'lh-stack'});
  const choose = Object.entries(MODES).map(([key, label]) => button(label, {cls: 'lh-btn-sm', onClick: () => {
    type = key;
    draw();
  }}));
  const selection = h('select', {class: 'lh-select', onChange: () => { current = Number(selection.value); draw(); }});
  const activityControls = h('div', {class: 'lh-stack', hidden: true}, h('div', {class: 'lh-row'}, choose),
    h('label', {class: 'lh-stack'}, 'Situación', selection));
  const body = h('div', {class: 'lh-stack', attrs: {lang: 'es'}}, status, activityControls, content,
    h('p', {class: 'lh-small', text: 'Autocomprobación. Las respuestas no se guardan en tu expediente de estudio.'}));
  const handle = dialog({title: 'Spanish tense contrast', body});
  handle.done.then(() => controller.abort());

  function draw() {
    choose.forEach((control, index) => control.setAttribute('aria-pressed', String(Object.keys(MODES)[index] === type)));
    if (!type) {
      replace(content, h('p', {text: 'Elige cómo quieres practicar.'}));
      return;
    }
    const item = activities[current];
    const production = type === 'production';
    const feedback = h('div', {class: 'lh-stack', attrs: {role: 'status'}});
    const fields = item.prompts.map((_, index) => production ? h('input', {class: 'lh-input', type: 'text',
      attrs: {required: true, maxlength: 60, autocomplete: 'off', autocorrect: 'off', spellcheck: 'false',
        'aria-label': `Forma ${index + 1}`}}) : h('select', {class: 'lh-select',
      attrs: {required: true, 'aria-label': `Tiempo ${index + 1}`}}, h('option', {value: '', text: 'Elige un tiempo'}),
      TENSES.map(tense => h('option', {value: tense, text: tense}))));
    const send = h('button', {type: 'submit', class: 'lh-btn primary', text: 'Comprobar', disabled: true});
    const setReady = () => { send.disabled = checking || fields.some(field => !field.value.trim()); };
    const form = h('form', {class: 'lh-stack', onInput: setReady, onChange: setReady,
      onSubmit: async event => {
        event.preventDefault();
        if (checking || send.disabled) return;
        checking = true;
        setReady();
        for (const control of [...choose, selection, ...fields]) control.disabled = true;
        feedback.textContent = 'Comprobando…';
        try {
          const result = await api.post(path, {section_id: section, activity_id: item.id, response_type: type,
            answers: fields.map(field => field.value)});
          if (signal.aborted) return;
          if (result?.feedback?.length !== fields.length) throw new Error('Practice feedback is incomplete.');
          replace(feedback, h('ul', {class: 'lh-stack'}, result.feedback.map((entry, index) => h('li', null,
            h('strong', {text: `${index + 1}. ${entry.matches ? 'Coincide' : 'Modelo'} — ${entry.form} (${entry.tense})`}),
            h('p', {text: entry.reason}),
            entry.alternative_reading ? h('p', {class: 'lh-small', text: 'Tu forma puede expresar otra lectura. El modelo sigue la perspectiva de esta escena.'}) : null))),
          button('Otra situación', {cls: 'lh-btn-sm', onClick: () => {
              current = (current + 1) % activities.length;
              selection.value = String(current);
              draw();
              selection.focus();
            }}));
          send.hidden = true;
        } catch (err) {
          if (!signal.aborted) feedback.textContent = friendlyError(err, 'No se pudo comprobar la respuesta.');
        } finally {
          checking = false;
          for (const control of [...choose, selection]) control.disabled = false;
          if (!send.hidden) for (const field of fields) field.disabled = false;
          setReady();
        }
      }}, h('p', {text: production ? 'Completa cada espacio con una forma del verbo.' : 'Elige el tiempo para cada espacio.'}),
    ...item.prompts.map((prompt, index) => h('label', {class: 'lh-stack'},
      `${index + 1}. ${prompt.text} (${prompt.infinitive})`, fields[index])), send, feedback);
    replace(content, form);
  }

  const opened = api.get(api.paths.tenseContrast('spanish', section), {signal}).then(result => {
    if (signal.aborted) return false;
    activities = Array.isArray(result?.activities) ? result.activities : [];
    if (!activities.length) { status.textContent = 'No hay situaciones disponibles.'; return false; }
    activities.forEach((item, index) => selection.append(h('option', {value: String(index), text: item.title})));
    status.hidden = true;
    activityControls.hidden = false;
    draw();
    (choose.find(control => control.getAttribute('aria-pressed') === 'true') || choose[0]).focus();
    return true;
  }).catch(err => {
    if (!signal.aborted) status.textContent = friendlyError(err, 'No se pudo abrir la práctica.');
    return false;
  });
  return {handle, opened};
}
