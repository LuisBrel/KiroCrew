/** R16 H2 harness: an in-page stand-in for the Create routes (backend/create_resources.py
 * via content_routes.py), the practice and render routes, and a fake tutor ctx in the
 * hook-contract shape tutor.mjs builds. No network. Configure with
 * window.__lhHarness = {theme, canSend, behaviour: {kind: mode}, saved: [views], hostile}. */
const API = '/apps/learning-hub/api';
export const COURSE = 'math-analysis';
export const SLOT = 'learning-math-analysis-tutor-1';
const hex = (n, seed) => Number(seed).toString(16).padStart(n, '0').slice(-n);
let seq = 0;
const now = () => new Date(Date.UTC(2026, 9, 2, 14, 0, seq)).toISOString().replace(/\.\d+Z$/, 'Z');

/** The three preset tables GET /content/settings publishes (backend/content/generators.py), in the
 *  shape the Create card reads. Kept in step with the real labels so a test reads what a learner does. */
export const PRESETS = {
  image_styles: {
    'clean-diagram': {label: 'Clean diagram', blurb: 'Plain shapes.', prompt: 'plain white background', negative: 'text', size: 1024},
    'photo-analogy': {label: 'Everyday photo', blurb: 'A real-world scene.', prompt: 'photograph', negative: '', size: 1024},
    'labeled-figure': {label: 'Pointed figure', blurb: 'Pointer lines to its parts.', prompt: 'pointer lines, no words', negative: '', size: 1328},
  },
  deck_sizes: {
    quick: {label: 'Quick drill', blurb: 'A short warm-up.', counts: {flashcards: 8, quiz: 4}},
    standard: {label: 'Standard set', blurb: 'The usual pass.', counts: {flashcards: 20, quiz: 10}},
    deep: {label: 'Deep set', blurb: 'A longer sitting.', counts: {flashcards: 40, quiz: 20}},
  },
  diagram_kinds: {
    flow: {label: 'Flow', blurb: 'One step into the next.'},
    sequence: {label: 'Sequence', blurb: 'In order.'},
    concept_map: {label: 'Concept map', blurb: 'Ideas around one.'},
  },
};

export const UNAVAILABLE = {
  image: {backend: 'image', backend_state: 'unsupported-platform', detail: 'Local image generation runs on macOS or Linux; this host is win32.', fix: null},
  narration: {backend: 'narration', backend_state: 'unsupported-platform', detail: 'macOS say runs only on a Mac; this host is win32.', fix: 'On the Mac, set narration.engine in data/content/config.json.'},
  podcast: {backend: 'podcast', backend_state: 'not-configured', detail: 'Needs narration: macOS say runs only on a Mac.', fix: 'Set podcast.voice_a and podcast.voice_b in data/content/config.json.'},
  video: {backend: 'narrated-slides', backend_state: 'not-installed', detail: 'ffmpeg and ffprobe not on PATH; they mux and check the slides.', fix: 'Install ffmpeg on the Mac (brew install ffmpeg).'},
};

export const DIAGRAM_HTML = '<figure class="lh-visual" data-kind="flow"><div class="svg"><svg xmlns="http://www.w3.org/2000/svg" class="lhv lhv-flow" role="img" viewBox="0 0 420 90" width="420" height="90">'
  + '<title>From sequence to limit</title><desc>Three steps from terms to a limit.</desc>'
  + '<rect x="6" y="20" width="110" height="46" rx="8" fill="var(--lhv-tint)" stroke="currentColor"></rect><text x="61" y="48" text-anchor="middle" fill="currentColor">Terms</text>'
  + '<path d="M118 43h40" stroke="currentColor"></path>'
  + '<rect x="160" y="20" width="110" height="46" rx="8" fill="var(--lhv-tint)" stroke="currentColor"></rect><text x="215" y="48" text-anchor="middle" fill="currentColor">Tail</text>'
  + '<path d="M272 43h40" stroke="currentColor"></path>'
  + '<rect x="314" y="20" width="100" height="46" rx="8" fill="var(--lhv-tint-2)" stroke="currentColor"></rect><text x="364" y="48" text-anchor="middle" fill="currentColor">Limit L</text>'
  + '</svg></div><figcaption>From sequence to limit</figcaption></figure>';

/** The road map the explainer's own SVG engine draws for each step (explainer.road_map). One frame
 *  per step, revealed line by line; NO equation is baked in -- the exact maths stays in the card as
 *  MathML answers, which is what the video's manifest says (explainer_video.py). */
const EXPLAINER_FIGURE = '<figure class="lh-visual" data-kind="road-map"><div class="svg"><svg xmlns="http://www.w3.org/2000/svg" class="lhv lhv-roadmap" role="img" viewBox="0 0 420 60" width="420" height="60">'
  + '<title>Road map</title><desc>One line per step of the method.</desc>'
  + '<line x1="10" y1="16" x2="410" y2="16" stroke="currentColor"></line><line x1="10" y1="34" x2="410" y2="34" stroke="currentColor" stroke-dasharray="6 6"></line>'
  + '<line x1="10" y1="52" x2="410" y2="52" stroke="currentColor" stroke-dasharray="2 6"></line>'
  + '</svg></div><figcaption>Road map</figcaption></figure>';

/** One frame per step the card walks (media-cards.mjs explainerBody reads figure_html/work_html/
 *  reason_html), so a card can be offered "the animated version" of frames it is already showing. */
function explainerFrames(n = 3) {
  return Array.from({length: n}, (_, i) => ({
    work_html: `<p class="lh-ex-work">Line ${i + 1}: add the next term.</p>`,
    reason_html: `<p>Step ${i + 1} of ${n}.</p>`,
    figure_html: EXPLAINER_FIGURE,
  }));
}

const HOSTILE = '<img src=x onerror="window.__pwned=1"><script>window.__pwned=2</script>';

function deckItems(kind, n) {
  return Array.from({length: n}, (_, i) => ({card_id: `c-${hex(20, i + (kind === 'quiz' ? 40 : 1))}`, prompt: `${kind === 'quiz' ? 'Question' : 'Card'} ${i + 1}: what is a limit?`,
    answer: 'The value the terms settle near.', schedule: {due: true, status: 'new'}, origin: 'guide',
    ...(kind === 'quiz' ? {choices: ['Where terms settle', 'The first term'], correct: 0} : {})}));
}

export function createHarnessApi(cfg = {}) {
  const behaviour = {image: 'done', diagram: 'tutor', narration: 'tutor', podcast: 'tutor', video: 'tutor', flashcards: 'done', quiz: 'done', ...(cfg.behaviour || {})};
  const hostile = !!cfg.hostile;
  const calls = [], store = [], sets = [], feedback = [];
  const steps = new Map(); // creation id -> remaining states to step through on each list read
  for (const v of cfg.saved || []) store.push(JSON.parse(JSON.stringify(v)));

  function finish(v) {
    const jid = `cg-${hex(24, ++seq)}`;
    v.state = 'done'; v.job_id = jid; v.waiting_for = null; v.request_text = null;
    if (v.kind === 'image') Object.assign(v, {roles: ['image', 'prompt', 'receipt'], alt: hostile ? HOSTILE : `Explainer picture about ${v.topic}`, caption: hostile ? HOSTILE : (v.prompt || v.topic)});
    if (v.kind === 'narration') Object.assign(v, {roles: ['audio', 'cues', 'receipt', 'subtitles'], transcript: hostile ? HOSTILE : 'Limits\n\nA limit is where a sequence settles. The terms get as close as we like.'});
    if (v.kind === 'podcast') Object.assign(v, {roles: ['audio', 'cues', 'receipt', 'subtitles', 'transcript'], speakers: ['Ada', 'Ben'],
      transcript: '# Limits\n\n**Ada:** What does it mean for a sequence to have a limit?\n\n**Ben:** The terms settle near one number and stay there.\n\n**Ada:** ' + (hostile ? HOSTILE : 'So 1/n settles near zero?') + '\n\n**Ben:** Exactly.\n\n---\n\nAI-written script read by synthetic voices.'});
    if (v.kind === 'video') Object.assign(v, {roles: ['manifest', 'receipt', 'subtitles', 'video'], transcript: 'Limits\n\nTerms come closer.\n\nThey settle near L.', language: 'en'});
    return v;
  }

  function create(body) {
    seq += 1;
    const v = {creation_id: `cc-${hex(24, seq)}`, kind: body.kind, topic: body.topic, prompt: body.prompt || '', section_id: body.section_id || null,
      created_at: now(), updated_at: now(), state: 'queued', waiting_for: null, backend: null, backend_state: null, detail: '', fix: null,
      job_id: null, set_id: null, scope: body.scope || null, request_text: null, error: null, course_id: COURSE,
      styles: Array.isArray(body.styles) ? body.styles.slice() : [], length: body.length || ''};
    const mode = behaviour[v.kind];
    if (mode === 'unavailable') Object.assign(v, {state: 'unavailable', ...UNAVAILABLE[v.kind], detail: hostile ? HOSTILE : UNAVAILABLE[v.kind].detail});
    else if (mode === 'fail') Object.assign(v, {state: 'failed', error: hostile ? HOSTILE : 'The image worker ran out of memory (rc=1).'});
    else if (v.kind === 'image' && mode === 'progress') { steps.set(v.creation_id, ['running', 'done']); }
    else if (v.kind === 'image') finish(v);
    // The step-by-step explainer needs no maker: the server answers `done` at once, one frame per
    // step, with no video yet -- the learner can then ask for the frames as a file (the POST route).
    else if (v.kind === 'explainer') Object.assign(v, {state: 'done', source: 'worked-example', title: 'Worked example: partial sums',
      frames: explainerFrames(), video: null});
    else if (v.kind === 'flashcards' || v.kind === 'quiz') {
      const n = v.kind === 'quiz' ? 2 : 4;
      const set = {set_id: `ps-${hex(20, seq)}`, kind: v.kind, scope: 'section:s-1-1', source: 'guide', title: `${v.kind} - 1.1 Sequences`, created_at: now(), items: deckItems(v.kind, n)};
      sets.push(set);
      Object.assign(v, {state: 'done', set_id: set.set_id, scope: set.scope, count: n, due: n, source: 'guide'});
    } else {
      const words = v.kind === 'diagram' ? 'Reply with a single fenced ```visual block' : 'save it with save_content_script';
      Object.assign(v, {state: 'waiting', waiting_for: v.kind === 'diagram' ? 'visual' : 'script',
        request_text: `Please make a ${v.kind} about "${v.topic}"${v.prompt ? `, focusing on ${v.prompt}` : ''}: ${words}.`});
    }
    store.push(v);
    return v;
  }

  /** The fake tutor read the request: its script is saved, so the job walks queued -> running -> done. */
  function tutorSaved(text) {
    for (const v of store) if (v.state === 'waiting' && v.waiting_for === 'script' && v.request_text === text) steps.set(v.creation_id, ['queued', 'running', 'done']);
  }

  function step(v) {
    const left = steps.get(v.creation_id);
    if (!left || !left.length) return;
    const next = left.shift();
    if (next === 'done') { if (behaviour[v.kind] === 'render-fail') Object.assign(v, {state: 'failed', error: 'say crashed (rc=1): voice not found'}); else finish(v); }
    else Object.assign(v, {state: next, waiting_for: null});
  }

  async function answer(method, path, body) {
    calls.push({method, path, body: body === undefined ? undefined : JSON.parse(JSON.stringify(body))});
    await new Promise(r => setTimeout(r, 5));
    let m;
    if (method === 'POST' && path === `${API}/courses/${COURSE}/content/create`) return create(body);
    if (method === 'GET' && (m = path.match(/\/content\/creations\/([^/]+)$/))) {
      if (decodeURIComponent(m[1]) !== SLOT) return {items: []};
      for (const v of store) step(v);
      return {course_id: COURSE, slot: SLOT, items: JSON.parse(JSON.stringify(store))};
    }
    if (method === 'POST' && (m = path.match(/\/content\/creations\/(cc-[0-9a-f]{24})\/visual$/))) {
      const v = store.find(x => x.creation_id === m[1]);
      if (!v) { const e = new Error('HTTP 404'); e.status = 404; throw e; }
      if (/```visual/.test(body.text)) Object.assign(v, {state: 'done', waiting_for: null, request_text: null, title: 'From sequence to limit', alt: 'Three steps.',
        html: hostile ? DIAGRAM_HTML.replace('<title>', '<title>' + HOSTILE.replace(/</g, '&lt;')) + '<script>window.__pwned=3</script><svg onload="window.__pwned=4"></svg>' : DIAGRAM_HTML});
      else Object.assign(v, {state: 'failed', waiting_for: null, error: "The tutor's reply had no diagram Learning Hub can read. Ask again from Create."});
      return JSON.parse(JSON.stringify(v));
    }
    // The explainer's own authored frames encoded into a file (create_resources.render_explainer_video
    // -> explainer_video.py). Only an explainer has frames; the answer is the file's view plus the
    // render's own honest manifest -- the road map and each step's caption, no equation baked in,
    // never registered as generated video. The GET route below serves the bytes; the card just points
    // a player at it once this has answered with a file.
    if (method === 'POST' && (m = path.match(/\/content\/creations\/(cc-[0-9a-f]{24})\/video$/))) {
      const v = store.find(x => x.creation_id === m[1]);
      if (!v || v.kind !== 'explainer') { const e = new Error('HTTP 400'); e.status = 400; throw e; }
      const steps = (v.frames || []).length;
      const seconds_each = 2.5;
      const video = {file: 'explainer.mp4', bytes: 40960, kind: 'explainer-road-map', steps, seconds_each,
        fps: 25, width: 420, height: 60, duration: Math.round(steps * seconds_each * 1e6) / 1e6,
        equations: 'in the card (MathML); these frames carry the road map and each step\u2019s caption',
        engine: 'guide_html.svg (the study guide\u2019s own SVG engine; no model)',
        generated_video: false, registered_in_video_catalogue: false, review_status: 'candidate-requires-watching'};
      v.video = video;
      return {creation_id: v.creation_id, video: JSON.parse(JSON.stringify(video)),
        manifest: {...JSON.parse(JSON.stringify(video)), schema_version: 1, title: v.title || ''}};
    }
    if (method === 'GET' && path === `${API}/content/backends`) {
      return {backends: ['narration', 'podcast', 'image', 'narrated-slides', 'variant'].map(b => {
        const kind = b === 'narrated-slides' ? 'video' : b;
        return {backend: b, state: behaviour[kind] === 'unavailable' ? (UNAVAILABLE[kind]?.backend_state || 'not-installed') : 'ready'};
      })};
    }
    // The learner's remembered pre-generation choices, the way GET /api/content/settings publishes
    // them (backend/content/styles.py). The Create card reads this, so a creation started from the
    // tutor chat is asked for exactly the way one started from the Content studio is.
    if (method === 'GET' && path === `${API}/content/settings`) {
      return {create: JSON.parse(JSON.stringify(cfg.create || {length: '', styles: []})),
        generator_presets: JSON.parse(JSON.stringify(cfg.generator_presets || PRESETS))};
    }
    // The guide's own unit/section tree, which the Create menu asks "which part of the course is
    // this from?" with (GET courses/<id>/content/scope, backend/content/api.py content_scope).
    // Only a test that asks for it gets an answer: without cfg.scope the route answers 404,
    // which is the "outline is not available here" path the picker must handle honestly.
    if (method === 'GET' && path === `${API}/courses/${COURSE}/content/scope` && cfg.scope) {
      return JSON.parse(JSON.stringify({course_id: COURSE, detail: '', fix: null, units: [], ...cfg.scope}));
    }
    if (method === 'GET' && path === `${API}/courses/${COURSE}/practice`) return {course_id: COURSE, sets: JSON.parse(JSON.stringify(sets)), guide: {state: 'ready', outline: []}};
    if (method === 'POST' && /\/practice\/cards\/c-[0-9a-f]{20}\/review$/.test(path)) return {schedule: {interval_days: 1, due: false}};
    // What the learner thought of a finished artifact (backend/content/feedback.py). The harness only
    // records it, so a test can assert what the row actually sent.
    if (method === 'POST' && path === `${API}/content/feedback`) {
      feedback.push(JSON.parse(JSON.stringify(body)));
      return body.verdict || body.comment ? {...body, created_at: now(), updated_at: now()} : {removed: true, target_id: body.target_id};
    }
    if (method === 'POST' && path === `${API}/render`) return {html: `<p>${String(body.text).replace(/&/g, '&amp;').replace(/</g, '&lt;')}</p>`, engine: 'escaped'};
    const e = new Error('HTTP 404: Unknown route'); e.status = 404; throw e;
  }

  return {get: p => answer('GET', p), post: (p, b) => answer('POST', p, b), calls, store, sets, feedback, tutorSaved};
}

/* ----- media stand-ins: the harness answers the content file route without a network ----- */
function wavDataUrl(seconds = 1, rate = 8000) {
  const n = seconds * rate, buf = new ArrayBuffer(44 + n * 2), dv = new DataView(buf);
  const w = (o, s) => [...s].forEach((c, i) => dv.setUint8(o + i, c.charCodeAt(0)));
  w(0, 'RIFF'); dv.setUint32(4, 36 + n * 2, true); w(8, 'WAVEfmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
  dv.setUint32(24, rate, true); dv.setUint32(28, rate * 2, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true); w(36, 'data'); dv.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) dv.setInt16(44 + i * 2, Math.round(6000 * Math.sin(2 * Math.PI * 440 * i / rate)), true);
  let s = ''; new Uint8Array(buf).forEach(b => { s += String.fromCharCode(b); });
  return 'data:audio/wav;base64,' + btoa(s);
}
function pictureDataUrl() {
  const c = document.createElement('canvas'); c.width = 640; c.height = 360;
  const g = c.getContext('2d');
  const grad = g.createLinearGradient(0, 0, 640, 360); grad.addColorStop(0, '#dfe9e2'); grad.addColorStop(1, '#9fbfac');
  g.fillStyle = grad; g.fillRect(0, 0, 640, 360);
  g.strokeStyle = '#385c49'; g.lineWidth = 4; g.beginPath(); g.moveTo(40, 300);
  for (let x = 40; x <= 600; x += 8) g.lineTo(x, 180 + 120 / (1 + (x - 40) / 40));
  g.stroke(); g.setLineDash([10, 8]); g.beginPath(); g.moveTo(40, 180); g.lineTo(600, 180); g.stroke();
  g.fillStyle = '#232d27'; g.font = '22px sans-serif'; g.fillText('a_n → L', 470, 165);
  return c.toDataURL('image/png');
}

/** Answer media src values for the content file route with local data URLs, and record them. */
export function installMediaStandIns(record) {
  const urls = {image: pictureDataUrl(), audio: wavDataUrl(), subtitles: 'data:text/vtt;charset=utf-8,' + encodeURIComponent('WEBVTT\n\n00:00.000 --> 00:01.000\nTerms come closer.\n'), video: wavDataUrl()};
  const original = Element.prototype.setAttribute;
  Element.prototype.setAttribute = function (name, value) {
    const v = String(value);
    if (name === 'src' && v.startsWith(`${API}/content/jobs/`)) {
      record.push(v);
      const role = v.split('/').pop();
      return original.call(this, name, urls[role] || urls.image);
    }
    return original.call(this, name, value);
  };
}

/** The hook ctx tutor.mjs builds for one open conversation, with a fake chat session. */
export function fakeCtx({api, root, log, composerSlot, canSend = true, sectionTitle = '1.1 Sequences', sectionId = 's-1-1', pollMs = 120, switchModel = true}) {
  const sent = [], filled = [], listeners = new Set();
  const sessionListeners = new Set(), modelPicks = [];
  const box = composerSlot.ownerDocument.getElementById('h2-box');
  const session = {
    slot: SLOT,
    // The model state the Create menu's own Model row reads. Deliberately shaped like chat.mjs's
    // session state, so the row is exercised here rather than only in the running app.
    state: () => ({slot: SLOT, phase: 'ready', model: 'qwen::qwen3.8-flash-next', defaultModel: 'auto',
                   modelsState: 'ready', modelBusy: false,
                   models: [{id: 'auto', label: 'Auto (Kiro)'},
                            {id: 'qwen::qwen3.8-flash-next', label: 'Qwen 3.8 Flash Next'},
                            {id: 'deepseek::deepseek-flash', label: 'DeepSeek Flash'},
                            {id: 'openrouter::deepseek/deepseek-v4-flash', label: 'DeepSeek V4 Flash'}]}),
    busy: () => false,
    // `switchModel: false` models the session tutor.mjs used to hand this card -- the model STATE
    // without the switch -- which is what made the row a live-looking dead control in the app.
    ...(switchModel ? {
      loadModels: async () => true,
      setModel: async id => { modelPicks.push(id); return true; },
    } : {}),
    subscribe: fn => { sessionListeners.add(fn); return () => sessionListeners.delete(fn); },
    canSend: () => canSend,
    fill: text => { filled.push(text); if (box) box.value = text; },
    send: async text => { sent.push(text); api.tutorSaved(text); return true; },
  };
  const ctx = {
    root, win: window, api, courseId: COURSE, sectionId, sectionTitle, session, composerSlot,
    headerSlot: null, settingsSlot: null, pollMs,
    appendCard: el => { const li = document.createElement('li'); li.className = 'lh-msg tutor h2-card-row'; li.appendChild(el); log.appendChild(li); },
    onReply: fn => { listeners.add(fn); return () => listeners.delete(fn); },
  };
  return {ctx, sent, filled, modelPicks,
    reply: text => { for (const fn of Array.from(listeners)) fn({text, render: {}, el: null}); }, listeners};
}
