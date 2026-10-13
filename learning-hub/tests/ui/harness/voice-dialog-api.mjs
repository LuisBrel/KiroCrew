/** Voice-settings popup harness: an in-page stand-in for the routes the popup calls.
 *
 *  The module under test is the real ui/app/voice-dialog.mjs (openVoiceSettings). It
 *  GETs GET <api>/content/settings for the engines and the effective settings, POSTs
 *  POST <api>/content/previews to start an audition, then polls GET
 *  <api>/content/previews/<id> until the record turns ready or failed. Nothing here
 *  touches the network. Configure with window.__lhHarness = {kind, preview} before load.
 *
 *  Engines fixture (the live shape): qwen3-tts-local is the default engine, ready in en
 *  and de with two voices each; kokoro-mlx-local is ready in English only; dia-mlx-local
 *  advertises English but carries NO single voice at all -- the reported bug this pins. */
const API = '/apps/learning-hub/api';
export const SETTINGS_PATH = `${API}/content/settings`;
export const PREVIEWS_PATH = `${API}/content/previews`;
/** The one preview id every audition gets, so a test can read it off the player's URL. */
export const PREVIEW_ID = 'pv-1a2b3c4d';

/** The engines GET /content/settings publishes, in GUI order (backend/content/api.py). */
export const ENGINES = [
  {engine: 'qwen3-tts-local', label: 'Qwen3-TTS', state: 'ready', detail: '', fix: null,
   model_id: 'Qwen3-TTS-12Hz-1.7B-CustomVoice', languages: ['en', 'de'], controls: ['instruct'],
   delivery_note: 'Measured here: it reads a style direction, not a pace request.',
   voices: {en: ['Vivian', 'Serena'], de: ['Vivian', 'Serena']}},
  {engine: 'kokoro-mlx-local', label: 'Kokoro-82M', state: 'ready', detail: '', fix: null,
   model_id: 'Kokoro-82M', languages: ['en'], controls: ['speed'],
   delivery_note: 'Measured here: a speed multiplier, and a delivery preset really does change its pace.',
   voices: {en: ['af_heart', 'am_michael'], de: []}},
  // Copied from the live app: dia narrates English but offers no single voice (it takes two
  // speakers in one pass), so a Preview for it could only ever fail.
  {engine: 'dia-mlx-local', label: 'Dia (two hosts)', state: 'ready', detail: '', fix: null,
   model_id: 'Dia-1.6B', languages: ['en'], controls: [], voices: {en: [], de: []},
   delivery_note: 'Dia renders the whole exchange in one pass, so per-turn presets are not applied to it.'},
];

export const DEFAULT_SETTINGS = {
  narration: {engine: 'qwen3-tts-local', voice_en: 'Vivian', voice_de: 'Vivian', tail_silence: 0.6,
              instruct: '', speed: 1, exaggeration: 0.5, cfg_weight: 0.5, temperature: 0.8},
  podcast: {voice_a: 'Vivian', voice_b: 'Serena', voice_a_de: 'Vivian', voice_b_de: 'Serena'},
};

/** GET/POST answers for the settings and preview routes; records every call it replies to. */
export function createHarnessApi(cfg = {}) {
  const calls = [];
  const preview = {state: 'ready', error: null, seconds: 1.2, ...(cfg.preview || {})};

  async function answer(method, path, body) {
    calls.push({method, path, body: body === undefined ? undefined : JSON.parse(JSON.stringify(body))});
    await new Promise(r => setTimeout(r, 5));
    if (method === 'GET' && path === SETTINGS_PATH) {
      return {
        settings: JSON.parse(JSON.stringify(cfg.settings || DEFAULT_SETTINGS)),
        engines: JSON.parse(JSON.stringify(cfg.engines || ENGINES)),
        defaults: {narration: {...DEFAULT_SETTINGS.narration}, podcast: {...DEFAULT_SETTINGS.podcast}},
        podcast_voices: ['voice_a', 'voice_b', 'voice_a_de', 'voice_b_de'],
        delivery_presets: {}, style_presets: {}, lengths: {}, generator_presets: {},
      };
    }
    if (method === 'POST' && path === SETTINGS_PATH) {
      return {settings: JSON.parse(JSON.stringify(body)), engines: JSON.parse(JSON.stringify(ENGINES)),
              defaults: {}, delivery_presets: {}};
    }
    if (method === 'POST' && path === PREVIEWS_PATH) {
      return {preview: {preview_id: PREVIEW_ID, state: 'running', error: null, engine: body.engine,
                        voice: body.voice, language: body.language, seconds: null},
              audio_url: `/api/content/previews/${PREVIEW_ID}/audio`};
    }
    if (method === 'GET' && path === `${PREVIEWS_PATH}/${PREVIEW_ID}`) {
      return {preview: {preview_id: PREVIEW_ID, state: preview.state, error: preview.error, seconds: preview.seconds},
              audio_url: `/api/content/previews/${PREVIEW_ID}/audio`};
    }
    const e = new Error('HTTP 404: Unknown route'); e.status = 404; throw e;
  }

  return {get: p => answer('GET', p), post: (p, b) => answer('POST', p, b), calls, preview};
}

/* ----- a media stand-in: the harness answers the preview-audio src without a network ----- */
function wavDataUrl(seconds = 1, rate = 8000) {
  const n = seconds * rate, buf = new ArrayBuffer(44 + n * 2), dv = new DataView(buf);
  const w = (o, s) => [...s].forEach((c, i) => dv.setUint8(o + i, c.charCodeAt(0)));
  w(0, 'RIFF'); dv.setUint32(4, 36 + n * 2, true); w(8, 'WAVEfmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
  dv.setUint32(24, rate, true); dv.setUint32(28, rate * 2, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true); w(36, 'data'); dv.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) dv.setInt16(44 + i * 2, Math.round(6000 * Math.sin(2 * Math.PI * 440 * i / rate)), true);
  let s = ''; new Uint8Array(buf).forEach(b => { s += String.fromCharCode(b); });
  return 'data:audio/wav;base64,' + btoa(s);
}

/** The player's src is set as a property (player.src = ...), not with setAttribute, so the
 *  stand-in rewrites the HTMLMediaElement `src` setter: any preview-audio URL is recorded
 *  (so a test can read what the module aimed the player at) and swapped for a local WAV. */
export function installMediaStandIns(record) {
  const wav = wavDataUrl();
  const original = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'src');
  Object.defineProperty(HTMLMediaElement.prototype, 'src', {
    configurable: true, enumerable: original.enumerable,
    get() { return original.get.call(this); },
    set(value) {
      const v = String(value);
      if (v.startsWith(`${PREVIEWS_PATH}/`)) { record.push(v); return original.set.call(this, wav); }
      return original.set.call(this, value);
    },
  });
}
