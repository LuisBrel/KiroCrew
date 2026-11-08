/**
 * Voice settings: pick the engine and the voices, audition a line, then generate.
 *
 * The narration and two-voice podcast rows open this before a job is queued, so the
 * choice is made with the ear rather than after the render. Only the engines the
 * server advertises are offered -- today Kokoro, Chatterbox, Qwen3-TTS, Higgs, VoxCPM2
 * and Dia -- and each one tells the dialog which languages it can actually narrate
 * (Kokoro is English-only, Dia takes two speakers in one pass), so a language a voice
 * cannot speak is never offered, and an audition is only offered where a voice exists.
 *
 * Nothing here invents a parameter: the controls are exactly the settings the pipeline
 * honours (engine, the per-language voices, tail silence). The engine ignores the
 * speaking rate, so that control is not shown rather than shown and ignored.
 *
 * The delivery presets are the same story: a preset row is a shortcut that WRITES the
 * sliders (server-supplied ``delivery_presets``, one table, see backend/content/config.py),
 * never a setting of its own, so the knobs stay the only value anything saves or reads.
 */
import {h, button, uid} from './dom.mjs';
import {friendlyError} from './api.mjs';
import {createCustomSelect} from './select-menu.mjs';

const KIND_WORDS = {
  narration: {title: 'Narration voice', description: 'Choose the engine and the voice this course narrates with, then audition it.'},
  podcast: {title: 'Podcast voices', description: 'Choose two different voices for the two-voice podcast, then audition each one.'},
};

const PREVIEW_LINE = 'This is how your narration will sound before you generate it.';
/** What the pipeline's defaults are, so a slider can say what "normal" is. */
const RECOMMENDED = {speed: 1, exaggeration: 0.5, cfg_weight: 0.5, temperature: 0.8, tail_silence: 0.6};
/** Delivery controls, with the range the backend validates. Only the ones the selected
 *  engine reports are shown, so a knob an engine ignores is never offered. */
const CONTROLS = [
  ['speed', 'Speed', 0.5, 2, 0.05],
  ['exaggeration', 'Expressiveness', 0, 2, 0.05],
  ['cfg_weight', 'Adherence to the text', 0, 1, 0.05],
  ['temperature', 'Variation', 0.1, 2, 0.05],
];
/** Slider key -> the label it is shown under, so a preset button can say what it writes. */
const CONTROL_LABELS = Object.fromEntries(CONTROLS.map(([key, label]) => [key, label]));
/** Controls that are words, not numbers: the label each is shown under. */
const TEXT_LABELS = {instruct: 'Style direction'};
const LANGUAGES = [['en', 'English'], ['de', 'German']];

function option(value, label, selected) {
  return h('option', {value, text: label, selected: selected === value});
}

/** A slider that shows its own value and the recommended one, so a number is never hidden.
 *  A range input is the right control here: the backend validates a range, and dragging
 *  back to the recommended value is how a bad-sounding setting gets undone. */
function sliderRow(key, label, min, max, step, current, onChange) {
  const value = Number.isFinite(Number(current)) ? Number(current) : RECOMMENDED[key];
  const out = h('span', {class: 'lh-voice-value', text: String(value)});
  const hint = h('span', {class: 'lh-small', text: `recommended ${RECOMMENDED[key]}`});
  const input = h('input', {type: 'range', class: 'lh-voice-slider', min: String(min), max: String(max),
                            step: String(step), value: String(value), attrs: {'aria-label': label}});
  input.addEventListener('input', () => { out.textContent = input.value; });
  input.addEventListener('change', () => {
    if (typeof onChange === 'function') onChange(Number(input.value));
  });
  return h('label', {class: 'lh-voice-row'}, h('span', {class: 'lh-small', text: label}),
           h('div', {class: 'lh-voice-slide', dataset: {part: `voice-${key}`}},
             h('div', {class: 'lh-voice-slidehead'}, out, hint), input));
}

function labeled(text, control) {
  const id = uid('lh-voice');
  control.id = id;
  return h('label', {class: 'lh-voice-row', attrs: {for: id}}, h('span', {class: 'lh-small', text}), control);
}

/** What one preset would write, in the sliders' own words, for the button's tooltip. */
function presetWords(values, keys) {
  return keys.filter(key => key in values)
    .map(key => key in CONTROL_LABELS ? `${CONTROL_LABELS[key]} ${values[key]}`
                                      : `${TEXT_LABELS[key] || key}: ${values[key]}`)
    .join('; ');
}

/** Voices of one engine for one language, as [value, label] pairs. */
function voiceOptions(engine, language) {
  const list = (engine && engine.voices && engine.voices[language]) || [];
  return list.map(name => [name, name]);
}

const VOICE_CSS_ID = 'lh-voice-css';

/** Layout for the popup: centred on the viewport, sliders wide and readable. Injected
 *  once, the way the other view modules carry their own styles. */
function ensureVoiceStyles(root) {
  const doc = root && root.ownerDocument;
  if (!doc || doc.getElementById(VOICE_CSS_ID)) return;
  const style = doc.createElement('style');
  style.id = VOICE_CSS_ID;
  style.textContent = `
.lh-voice-dialog { margin: auto; max-width: 640px; width: min(92vw, 640px); }
.lh-voice-dialog .lh-dlg-body { display: grid; gap: 14px; }
.lh-voice-fields { display: grid; gap: 14px; }
.lh-voice-row { display: grid; gap: 6px; }
.lh-voice-engines, .lh-voice-langs, .lh-voice-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lh-voice-presets { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.lh-voice-engine { display: inline-flex; gap: 6px; align-items: center; }
.lh-voice-slide { display: grid; gap: 4px; }
.lh-voice-slidehead { display: flex; gap: 8px; align-items: baseline; }
.lh-voice-value { font-variant-numeric: tabular-nums; font-weight: 600; min-width: 3.2ch; }
.lh-voice-slider { width: 100%; accent-color: var(--lh-accent, #0a7d55); }
.lh-voice-style { width: 100%; min-height: 52px; resize: vertical; font: inherit; line-height: 1.4; }
`;
  doc.head.appendChild(style);
}

export function openVoiceSettings(ctx, {kind = 'narration', onSaved = null} = {}) {
  const {api, dialog, toast} = ctx;
  ensureVoiceStyles(ctx.root || document.body);
  const words = KIND_WORDS[kind] || KIND_WORDS.narration;
  const isPodcast = kind === 'podcast';
  const box = h('div', {class: 'lh-voice'});
  const notice = h('p', {class: 'lh-small', attrs: {role: 'status'}});
  const detail = h('p', {class: 'lh-reason', hidden: true});
  const stage = h('div', {class: 'lh-voice-fields'});
  const player = h('audio', {attrs: {controls: '', preload: 'none'}, dataset: {part: 'voice-preview'}});
  player.hidden = true;
  const data = {settings: null, engines: [], defaults: null, presets: {}, preview: null, poll: null};
  let language = 'en';
  let previewLanguage = 'en';

  const handle = dialog({title: words.title, description: words.description, body: box,
                         actions: [{label: 'Close', value: null}], className: 'lh-voice-dialog'});
  const stopPolling = () => { if (data.poll) { clearInterval(data.poll); data.poll = null; } };
  handle.done.then(stopPolling);

  function engineFor(id) { return data.engines.find(row => row.engine === id) || null; }

  function currentNarration() { return data.settings ? data.settings.narration : {}; }
  function currentPodcast() { return data.settings ? data.settings.podcast : {}; }
  function selectedEngine() { return engineFor(currentNarration().engine) || data.engines[0] || null; }

  function voiceSelect(engine, value, onPick) {
    const options = voiceOptions(engine, language);
    const select = h('select', {class: 'lh-select', onChange: e => onPick(e.target.value)});
    if (!options.length) {
      select.appendChild(h('option', {value: '', text: `No ${language.toUpperCase()} voice for this engine`}));
      select.disabled = true;
      return createCustomSelect(select, {label: 'Voice', part: 'voice-engine'}).el;
    }
    for (const [val, label] of options) select.appendChild(option(val, label, value));
    if (value && !options.some(([val]) => val === value)) {
      select.insertBefore(h('option', {value, text: `${value} (not available)`, selected: true}), select.firstChild);
    }
    void engine;
    return createCustomSelect(select, {label: 'Voice', part: 'voice-engine'}).el;
  }

  function render() {
    stage.replaceChildren();
    if (!data.settings) {
      stage.appendChild(h('p', {class: 'lh-small', text: 'Loading the voice settings…'}));
      return;
    }
    const narration = currentNarration();
    const engine = selectedEngine();

    // Engine picker: one radio per advertised engine, each carrying its readiness.
    const enginesRow = h('div', {class: 'lh-voice-engines'});
    for (const row of data.engines) {
      const id = uid('lh-engine');
      const radio = h('input', {type: 'radio', name: id + '-group', id, value: row.engine,
                                checked: row.engine === narration.engine,
                                onChange: () => choose('narration', 'engine', row.engine)});
      radio.disabled = row.state !== 'ready';
      enginesRow.appendChild(h('label', {class: 'lh-voice-engine', attrs: {for: id}},
        radio, h('span', {text: row.label || row.engine}),
        h('span', {class: 'lh-small', dataset: {part: 'engine-state'},
                   text: row.state === 'ready' ? row.languages.join(' / ') : row.state})));
    }
    stage.appendChild(labeled('Engine', enginesRow));
    // What the app has MEASURED about the selected engine's delivery, beside the engine itself: a
    // slider that changes nothing is worse than no slider, and a preset that promises a pace the
    // engine cannot give is a promise the learner would only discover in the audio. The words come
    // from the settings route (`engine.delivery_note`), so there is one source for them.
    if (engine && engine.delivery_note) {
      stage.appendChild(h('p', {class: 'lh-small', dataset: {part: 'engine-note'}, text: engine.delivery_note}));
    }
    if (engine && engine.state !== 'ready') {
      detail.hidden = false;
      detail.textContent = [engine.detail, engine.fix].filter(Boolean).join(' ');
    } else if (detail) {
      detail.hidden = true;
    }

    const langsRow = h('div', {class: 'lh-voice-langs'});
    for (const [code, label] of LANGUAGES) {
      const supported = engine ? engine.languages.includes(code) : false;
      const tab = button(label, {cls: 'lh-btn', primary: code === language,
                                 title: supported ? '' : `${engine ? engine.label : 'This engine'} cannot narrate ${label}`});
      tab.disabled = !supported;
      tab.addEventListener('click', () => { language = code; render(); });
      tab.dataset.language = code;
      langsRow.appendChild(tab);
    }
    stage.appendChild(labeled('Language', langsRow));

    if (isPodcast) {
      for (const slot of ['a', 'b']) {
        const key = slot === 'a' ? 'voice_a' : 'voice_b';
        const value = currentPodcast()[language === 'de' ? `${key}_de` : key] || '';
        stage.appendChild(labeled(`Voice ${slot.toUpperCase()}`, voiceSelect(engine, value,
          picked => choose('podcast', language === 'de' ? `${key}_de` : key, picked))));
      }
    } else {
      stage.appendChild(labeled(`Voice (${language.toUpperCase()})`,
        voiceSelect(engine, language === 'de' ? narration.voice_de : narration.voice_en,
          picked => choose('narration', language === 'de' ? 'voice_de' : 'voice_en', picked))));
    }

    stage.appendChild(sliderRow('tail_silence', 'Pause after each line (seconds)', 0, 3, 0.1,
                                narration.tail_silence, val => choose('narration', 'tail_silence', val)));

    for (const [key, label, min, max, step] of CONTROLS) {
      if (!(engine && engine.controls || []).includes(key)) continue;
      stage.appendChild(sliderRow(key, label, min, max, step, narration[key], val => choose('narration', key, val)));
    }

    // A control whose value is a sentence rather than a number (Qwen3-TTS's style direction).
    // It is rendered for exactly the engines that report it, and the delivery presets below
    // write into it the same way they write into a slider.
    if ((engine && engine.controls || []).includes('instruct')) {
      const style = h('textarea', {class: 'lh-input lh-voice-style',
                                   attrs: {rows: '2', 'aria-label': 'Style direction',
                                           placeholder: 'How it should sound: warm, unhurried, one idea at a time'},
                                   value: narration.instruct || ''});
      style.dataset.part = 'voice-instruct';
      style.addEventListener('input', () => { currentNarration().instruct = style.value; });
      stage.appendChild(labeled('Style direction (how it should sound)', style));
    }

    // Delivery presets: one button per server-supplied preset, which WRITES the controls
    // above -- the sliders, and the style field where the engine reads one -- rather than
    // setting anything of its own. Only the controls this engine reports are written, so a
    // button can never set a value the engine would ignore, and those controls stay the one
    // place the value lives (Save posts exactly them).
    const controls = (engine && engine.controls) || [];
    const presetButtons = Object.entries(data.presets)
      .filter(([, values]) => controls.some(key => key in values))
      .map(([name, values]) => {
        const words = presetWords(values, controls);
        const preset = button(name.charAt(0).toUpperCase() + name.slice(1),
                              {cls: 'lh-btn', title: `Apply — ${words}`,
                               onClick: () => applyPreset(values, controls)});
        preset.dataset.preset = name;
        return preset;
      });
    if (presetButtons.length) {
      stage.appendChild(labeled('Delivery preset',
        h('div', {class: 'lh-voice-presets', attrs: {role: 'group', 'aria-label': 'Delivery presets'}},
          presetButtons)));
    }

    // Audition: renders one line through the engine the settings currently select.
    const line = h('input', {type: 'text', class: 'lh-input', value: PREVIEW_LINE,
                             attrs: {'aria-label': 'Line to audition'}});
    const previewButtons = h('div', {class: 'lh-voice-langs'});
    for (const [code] of LANGUAGES) {
      const supported = engine ? engine.languages.includes(code) : false;
      // A voice has to exist for that language as well as the engine claiming it. Dia narrates
      // English but offers no single voice at all (it takes two speakers in one pass), so an
      // enabled Preview for it could only ever fail -- the button says why instead.
      const usable = supported && voiceOptions(engine, code).length > 0;
      const tab = button(`Preview ${code.toUpperCase()}`, {cls: 'lh-btn', primary: previewLanguage === code,
        title: usable ? '' : (supported
          ? `No ${code.toUpperCase()} voice for this engine, so there is nothing to audition`
          : `${engine ? engine.label : 'This engine'} cannot narrate ${code.toUpperCase()}`)});
      tab.disabled = !usable;
      tab.addEventListener('click', () => { previewLanguage = code; startPreview(line.value, code, tab); });
      previewButtons.appendChild(tab);
    }
    stage.appendChild(labeled('Audition', h('div', null, line, previewButtons)));
    stage.appendChild(player);

    const save = button('Save voices', {primary: true, onClick: () => save_()});
    save.dataset.part = 'voice-save';
    stage.appendChild(h('div', {class: 'lh-voice-actions'}, save));
  }

  /** Point every voice of *section* at a voice the CHOSEN engine actually offers.
   *
   *  Engine and voice are one choice: switching from Kokoro to Chatterbox used to leave
   *  ``voice_en`` at the Kokoro name, so the next preview (and the next render) was refused
   *  with "not a Chatterbox voice name". The first option wins, except for the two-voice
   *  podcast, where the second voice takes the first DIFFERENT one the engine offers.
   */
  function reconcileVoices(section) {
    const engine = selectedEngine();
    if (!data.settings || !engine) return;
    const pairs = section === 'podcast'
      ? [['voice_a', 'en'], ['voice_b', 'en'], ['voice_a_de', 'de'], ['voice_b_de', 'de']]
      : [['voice_en', 'en'], ['voice_de', 'de']];
    const settings = section === 'podcast' ? currentPodcast() : currentNarration();
    for (const [key, lang] of pairs) {
      const options = voiceOptions(engine, lang).map(([name]) => name);
      if (!options.length) continue;                     // this engine cannot narrate that language
      if (options.includes(settings[key])) continue;
      const other = key === 'voice_a' ? settings.voice_b : key === 'voice_b' ? settings.voice_a : null;
      settings[key] = options.find(name => name !== other) || options[0];
    }
  }

  function choose(section, key, value) {
    if (!data.settings) return;
    data.settings[section][key] = value;
    if (key === 'engine') { reconcileVoices('narration'); reconcileVoices('podcast'); }
    render();
  }

  /** Write a preset's own values into the narration settings the controls show.
   *
   *  A preset is a shortcut over those controls, never a second value: it is applied here and
   *  then it is gone, and Save posts the control values regardless of how they were chosen --
   *  knob numbers for Kokoro and Chatterbox, the style sentence for Qwen3-TTS. *keys* is the
   *  chosen engine's control list, so only what that engine reads is set.
   */
  function applyPreset(values, keys) {
    if (!data.settings) return;
    const narration = currentNarration();
    for (const key of keys) if (key in values) narration[key] = values[key];
    render();
  }

  async function save_() {
    const payload = {narration: {...currentNarration()}, podcast: {...currentPodcast()}};
    delete payload.narration.engine_unused;
    try {
      const saved = await api.post(api.paths.contentSettings(), payload);
      data.settings = saved.settings;
      notice.textContent = 'Voices saved. New jobs use them.';
      if (toast) toast('Voices saved');
      if (typeof onSaved === 'function') onSaved(saved.settings);
      try { (ctx.win || window).dispatchEvent(new CustomEvent('learning-hub:voice-settings-changed', {detail: saved})); } catch { /* ignore */ }
      render();
    } catch (error) {
      notice.textContent = friendlyError(error, 'The voices could not be saved.');
    }
  }

  async function startPreview(text, code, tab) {
    const engine = selectedEngine();
    const narration = currentNarration();
    const podcast = currentPodcast();
    const voice = isPodcast
      ? (code === 'de' ? podcast.voice_a_de : podcast.voice_a)
      : (code === 'de' ? narration.voice_de : narration.voice_en);
    notice.textContent = 'Rendering a preview…';
    tab.disabled = true;
    try {
      const started = await api.post(api.paths.contentPreviews(),
                                     {engine: narration.engine, voice, language: code, text});
      const id = started.preview.preview_id;
      pollPreview(id, started.audio_url, tab);
    } catch (error) {
      tab.disabled = false;
      notice.textContent = friendlyError(error, 'The preview could not be rendered.');
    }
  }

  function pollPreview(id, url, tab) {
    stopPolling();
    let tries = 0;
    data.poll = setInterval(async () => {
      tries += 1;
      try {
        const seen = await api.get(api.paths.contentPreview(id));
        const state = seen.preview.state;
        if (state === 'ready') {
          stopPolling();
          tab.disabled = false;
          player.src = api.paths.contentPreviewAudio(id);
          player.hidden = false;
          notice.textContent = 'Preview ready.';
        } else if (state === 'failed') {
          stopPolling();
          tab.disabled = false;
          notice.textContent = seen.preview.error || 'The preview failed.';
        } else if (tries > 60) {
          stopPolling();
          tab.disabled = false;
          notice.textContent = 'The preview is taking too long; try a shorter line.';
        }
      } catch (error) {
        stopPolling();
        tab.disabled = false;
        notice.textContent = friendlyError(error, 'The preview could not be checked.');
      }
    }, 2000);
  }

  box.append(stage, detail, notice);
  (async () => {
    try {
      const seen = await api.get(api.paths.contentSettings());
      data.settings = seen.settings;
      data.engines = seen.engines || [];
      data.defaults = seen.defaults || null;
      data.presets = seen.delivery_presets || {};
      render();
    } catch (error) {
      notice.textContent = friendlyError(error, 'The voice settings could not be read.');
      render();
    }
  })();
  return handle;
}
