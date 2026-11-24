import {friendlyError} from '../api.mjs';
import {button, h} from '../dom.mjs';

const TARGET = 15 * 60;
const format = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export function mountOralDefenseTimer(el, {api, moduleCode, onSave}) {
  let started = null, tick = null, duration = 0, saving = false, saved = false;
  const clock = h('output', {class: 'lh-mono-num', attrs: {'aria-label': 'Time remaining'}, text: format(TARGET)});
  const status = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const notes = h('textarea', {class: 'lh-input', rows: 3, maxLength: 4000});
  const start = button('Start 15-minute timer', {onClick: () => {
    started = {wallTime: new Date().toISOString(), monotonic: performance.now()};
    duration = 0;
    saved = false;
    status.textContent = '';
    tick = setInterval(update, 250);
    update();
  }});
  const stop = button('Stop timer', {onClick: () => {
    update();
    stopClock();
    status.textContent = `Stopped at ${format(duration)}.`;
    draw();
  }});
  const save = button('Save rehearsal', {primary: true, onClick: async () => {
    saving = true;
    draw();
    try {
      const result = await api.post(api.paths.nonExamOralRehearsal(moduleCode), {
        duration_seconds: duration, notes: notes.value.trim(), started_at: started.wallTime,
      });
      saved = true;
      status.textContent = `Saved a ${format(result.duration_seconds)} rehearsal.`;
      onSave?.(result);
    } catch (error) {
      status.textContent = friendlyError(error, 'The rehearsal could not be saved.');
    } finally { saving = false; draw(); }
  }});

  function stopClock() {
    if (tick !== null) clearInterval(tick);
    tick = null;
  }

  function draw() {
    clock.textContent = format(TARGET - duration);
    start.disabled = tick !== null || saving;
    stop.disabled = tick === null;
    save.disabled = tick !== null || saving || saved || duration === 0;
  }

  function update() {
    duration = Math.min(TARGET, Math.floor((performance.now() - started.monotonic) / 1000));
    if (duration === TARGET) {
      stopClock();
      status.textContent = '15 minutes elapsed. Save the rehearsal to record it.';
    }
    draw();
  }

  el.append(h('section', {class: 'lh-card lh-stack', dataset: {part: 'oral-defense-timer'}},
    h('div', {class: 'lh-row lh-between'}, h('h3', {text: 'Oral defense rehearsal'}), clock),
    h('label', null, 'Rehearsal notes', notes),
    h('div', {class: 'lh-row', style: {'flex-wrap': 'wrap'}}, start, stop, save), status));
  draw();
  return stopClock;
}
