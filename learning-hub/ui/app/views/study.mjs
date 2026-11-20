/** Study mode (PLAN B4): one section at a time, from the published guide (F5) or, until
 * C3 publishes, A3's render_section over the course contract; the server decides
 * which (backend/render_bridge.py study_section). The reader shows A3's fragment with
 * its focus box and inline hints and answers; a toolbar has Listen (the browser's own
 * voice) and the section tick; glossary terms open a definition in place. Ids stay in
 * URLs and data attributes; the learner only ever reads titles and sentences. */
import {h, replace, button, uid} from '../dom.mjs';
import {icon} from '../icons.mjs';
import {findSection, nextSection, READING_WIDTHS, DEFAULT_READING_WIDTH, setReadingWidth} from '../store.mjs';
import {friendlyError} from '../api.mjs';
import {sanitize, ensureStyles} from '../render-client.mjs';
import {openGuide, createGuideDock} from '../guide.mjs';
import {askTutor, recordReview, GRADES} from '../quiz.mjs';
import {copyGeminiLivePrompt} from '../voice-prompt.mjs';

const DONE_KEY = 'learning-hub:study-done:v1:';
const RECALL_KEY = 'learning-hub:study-recall:v1:';
const EXAM_EX_KEY = 'learning-hub:study-exam-ex:v1:';
const MATH_CHIPS = ['lim', '∞', '→', '≤', '≥', '∀', '∃', '∑', '∈', 'ℝ', '≠', '√'];
const CACHE_MAX = 40;
const PRIORITY = [[/^high|critical|foundational/i, 'High priority', 'danger'], [/^med/i, 'Medium priority', 'warning'], [/^low/i, 'Lower priority', '']];

/* ----- practice cards: ask the tutor about this one (never the answer) ----- */
const ASK_CHARS = 300;
const flat = v => String(v ?? '').replace(/\s+/g, ' ').trim();
const readableText = node => {
  if (!node) return '';
  const copy = node.cloneNode(true);
  copy.querySelectorAll?.('annotation').forEach(a => a.remove());
  return flat(copy.textContent || '');
};

/** The item id a practice card names: the guide's own qid, else the card's data-atom. */
export function practiceItemId(qa) {
  const qid = flat(qa?.querySelector?.('.qid')?.textContent || '');
  return qid || flat(qa?.getAttribute?.('data-atom') || '');
}

/** The card's own Type tag ("explain"), when the guide printed one. */
export function practiceType(qa) {
  for (const tag of (qa?.querySelectorAll?.('.tags .tag') || [])) {
    if (/^type$/i.test(flat(tag.querySelector('.k')?.textContent || ''))) return flat(tag.querySelector('.v')?.textContent || '');
  }
  return '';
}

/** The button's own name, so the item id stays in the label when the guide prints one. */
export function practiceAskLabel(qa) {
  const id = practiceItemId(qa);
  return id ? `Ask the tutor about ${id}` : 'Ask the tutor about this question';
}

/** The tutor request for one practice card, built when the learner clicks it: names the
 * item, quotes the question (bounded) and asks for a hint or first step, never the answer. */
export function practiceAskText(qa, title) {
  const id = practiceItemId(qa);
  const question = readableText(qa?.querySelector?.('.q'));
  const quoted = question.length > ASK_CHARS ? `${question.slice(0, ASK_CHARS - 1).trimEnd()}…` : question;
  const type = practiceType(qa);
  const where = flat(title) || 'this section';
  const head = id ? `Practice item "${id}" in "${where}"` : `Practice item in "${where}"`;
  const asks = 'Please give me a hint or the first step, and check my thinking after — do not give me the answer yet.';
  return `${head}${quoted ? `: "${quoted}"` : ''}\n${type ? `This is ${/^[aeiou]/i.test(type) ? 'an' : 'a'} '${type}' question. ` : ''}${asks}`;
}

function safeStorage(win) { try { return win.localStorage || null; } catch { return null; } }

/** Sections the learner ticked on this device, per course. */
export function readDone(storage, course) {
  try { const v = JSON.parse(storage?.getItem(DONE_KEY + course) || '[]'); return new Set(Array.isArray(v) ? v.filter(x => typeof x === 'string') : []); } catch { return new Set(); }
}
export function writeDone(storage, course, set) {
  try { storage?.setItem(DONE_KEY + course, JSON.stringify(Array.from(set).slice(0, 2000))); return true; } catch { return false; }
}

export function readRecallProgress(storage, course, sectionId) {
  try {
    const raw = JSON.parse(storage?.getItem(RECALL_KEY + course) || '{}');
    return raw && typeof raw === 'object' ? (raw[sectionId] || {}) : {};
  } catch { return {}; }
}

export function writeRecallProgress(storage, course, sectionId, progress) {
  try {
    const raw = JSON.parse(storage?.getItem(RECALL_KEY + course) || '{}');
    const updated = {...(raw && typeof raw === 'object' ? raw : {}), [sectionId]: progress};
    storage?.setItem(RECALL_KEY + course, JSON.stringify(updated));
    return true;
  } catch { return false; }
}

/** The outline with local ticks applied; the same object when nothing changes. */
export function withTicks(outline, done) {
  if (!outline || !done.size) return outline;
  let changed = false;
  const units = outline.units.map(u => {
    let touched = false;
    const sections = u.sections.map(x => { if (done.has(x.id) && !x.done) { touched = changed = true; return {...x, done: true, local: true}; } return x; });
    return touched ? {...u, sections} : u;
  });
  return changed ? {...outline, units} : outline;
}

/** Previous and next section across units, from the outline the sidebar shows. */
export function neighbours(outline, sectionId) {
  const flat = (outline?.units || []).flatMap(u => u.sections.map(s => ({unit: u, section: s})));
  const i = flat.findIndex(x => x.section.id === sectionId);
  return i < 0 ? {prev: null, next: null} : {prev: flat[i - 1] || null, next: flat[i + 1] || null};
}

/** Plain text to read aloud: the lesson without hidden answers, math sources or drawings. */
export function listenText(root) {
  const copy = root.cloneNode(true);
  copy.querySelectorAll('details, annotation, svg, .lh-vh, header.lh, script, style, [data-part="practice-ask"], [data-part="recall-launcher"], [data-part="recall-player"]').forEach(n => n.remove());
  copy.querySelectorAll('p, li, h4, h5, dt, dd, tr').forEach(n => n.append('. '));
  return copy.textContent.replace(/\s+/g, ' ').replace(/(\.\s*){2,}/g, '. ').trim();
}

/** Speech chunks short enough for every browser voice (some stop at ~250 characters). */
export function speechChunks(text, max = 220) {
  const out = [];
  for (const sentence of String(text || '').match(/[^.!?]+[.!?]*\s*/g) || []) {
    let s = sentence.trim();
    while (s.length > max) { const cut = s.lastIndexOf(' ', max) > 40 ? s.lastIndexOf(' ', max) : max; out.push(s.slice(0, cut)); s = s.slice(cut).trim(); }
    if (s) out.push(s);
  }
  return out;
}

const WIDTH_LABELS = {comfortable: ['Comfortable', 'A narrower column, easy on the eyes'],
  wide: ['Wide', 'A wide column (the default)'], full: ['Full', 'Use the whole width of the window']};

/** Reading width switch (G3): three radios; the choice lives in the app store as reading.width. */
export function widthControl(store) {
  const name = uid('lh-width');
  const seg = h('fieldset', {class: 'lh-seg lh-width-seg', dataset: {part: 'width'}},
    h('legend', {class: 'lh-vh', text: 'Reading width'}),
    READING_WIDTHS.map(value => {
      const id = uid('lh-w');
      const [label, title] = WIDTH_LABELS[value];
      return [h('input', {type: 'radio', name, id, value, onChange: () => setReadingWidth(store, value)}),
        h('label', {attrs: {for: id, title}}, h('span', {text: label}))];
    }));
  const sync = width => { for (const r of seg.querySelectorAll('input')) r.checked = r.value === (width || DEFAULT_READING_WIDTH); };
  return {el: seg, sync};
}

export function priorityBadge(value) {
  const hit = PRIORITY.find(([rx]) => rx.test(String(value || '')));
  return hit ? h('span', {class: `lh-badge${hit[2] ? ' lh-tone-' + hit[2] : ''}`, text: hit[1]}) : null;
}


export function mount(el, ctx, {win = window} = {}) {
  const {api, store, navigate, toast} = ctx;
  ensureStyles(el);
  const storage = safeStorage(win);
  const cache = new Map();
  const speech = win.speechSynthesis && typeof win.SpeechSynthesisUtterance === 'function' ? win.speechSynthesis : null;
  const isFileHarness = win.location?.protocol === 'file:';
  let seq = 0, shownKey = '', speaking = false, speakRunId = 0, activeAudio = null;
  let narrationReady = null, voiceCfgCache = null, disposed = false, pop = null, data = null;

  const onVoiceChanged = () => { voiceCfgCache = null; narrationReady = null; };
  try { win.addEventListener?.('learning-hub:voice-settings-changed', onVoiceChanged); } catch { /* ignore */ }

  const listen = button('Listen', {attrs: {'aria-pressed': 'false', title: 'Read this section aloud with live text highlighting'}, onClick: toggleListen});
  if (!speech && isFileHarness) listen.disabled = true;
  const tick = button('Mark section as done', {icon: 'check', attrs: {'aria-pressed': 'false'}, onClick: toggleTick});
  const studyWrap = h('div', {class: 'lh-study'});

  function sectionSpec(hit, targetId = '') {
    if (!hit?.section) return null;
    const num = hit.section.number || `${hit.unit?.number || (Number(hit.unitIndex) + 1)}.${Number(hit.sectionIndex) + 1}`;
    return {
      id: hit.section.id,
      number: String(num),
      title: hit.section.title || '',
      unitId: hit.unit?.id || '',
      unitTitle: hit.unit?.title || '',
      targetId: targetId || '',
    };
  }

  function resolveOutlineSection(outline, spec) {
    if (!outline?.units || !spec) return null;
    const units = outline.units;
    if (spec.ref) {
      const rm = String(spec.ref).match(/\/units\/(\d+)\/sections\/(\d+)\b/);
      if (rm) {
        const ui = Number(rm[1]), si = Number(rm[2]);
        const u = units[ui], s = u?.sections?.[si];
        if (u && s) return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
      }
    }
    const wantId = flat(spec.id || '').replace(/^#/, '');
    const wantAltId = wantId ? wantId.replace(/^sec-/i, 's-') : '';
    const wantNum = flat(spec.number || '');
    const wantTitle = flat(spec.title || '').replace(/^\d+(?:\.\d+)*[.)]?\s*/, '').toLowerCase();
    for (let ui = 0; ui < units.length; ui += 1) {
      const u = units[ui];
      const secs = u?.sections || [];
      for (let si = 0; si < secs.length; si += 1) {
        const s = secs[si];
        const sid = flat(s.id || '');
        const sAlt = sid.replace(/^sec-/i, 's-');
        const sNum = flat(s.number || `${u.number || ui + 1}.${si + 1}`);
        if (wantId && (sid === wantId || sAlt === wantAltId || `s-${sNum.replace(/\./g, '-')}` === wantAltId)) {
          return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
        }
        if (wantNum && (sNum === wantNum || flat(s.title || '').startsWith(`${wantNum} `))) {
          return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
        }
      }
    }
    if (wantTitle) {
      for (let ui = 0; ui < units.length; ui += 1) {
        const u = units[ui];
        const secs = u?.sections || [];
        for (let si = 0; si < secs.length; si += 1) {
          const s = secs[si];
          const sTitle = flat(s.title || '').replace(/^\d+(?:\.\d+)*[.)]?\s*/, '').toLowerCase();
          if (sTitle && (sTitle === wantTitle || sTitle.includes(wantTitle) || wantTitle.includes(sTitle))) {
            return {unit: u, section: s, unitIndex: ui, sectionIndex: si};
          }
        }
      }
    }
    const wantUnit = flat(spec.unitId || wantId).replace(/^#/, '');
    if (wantUnit) {
      for (let ui = 0; ui < units.length; ui += 1) {
        const u = units[ui];
        if ((u.id === wantUnit || `u${ui + 1}` === wantUnit) && u.sections?.[0]) {
          return {unit: u, section: u.sections[0], unitIndex: ui, sectionIndex: 0};
        }
      }
    }
    return null;
  }

  function handleGuideSelectSection(spec) {
    const s = store.get();
    const match = resolveOutlineSection(s.course?.outline, spec);
    if (!match) return;
    if (s.route.unit !== match.unit.id || s.route.section !== match.section.id || s.route.view !== 'study') {
      navigate({unit: match.unit.id, section: match.section.id, view: 'study'});
    }
  }

  const dockToggle = button('Guide panel', {icon: 'layers', attrs: {'aria-pressed': 'false', 'data-part': 'guide-side-toggle',
    title: 'Open or close the study guide in a resizable side panel beside your lesson'},
    onClick: () => {
      const s = store.get();
      guideDock.toggle(s.course.id, s.course.detail?.title || '', sectionSpec(current(s)));
    }});
  const guideDock = createGuideDock(ctx, {
    container: studyWrap,
    win,
    storage,
    onStateChange: open => dockToggle.setAttribute('aria-pressed', String(open)),
    onSelectSection: handleGuideSelectSection,
    onFullScreen: (cid, lbl, sec) => openGuide(ctx, cid || store.get().course.id, {
      win, title: 'Study guide', label: lbl || store.get().course.detail?.title || '',
      section: sec || sectionSpec(current(store.get())),
      onSelectSection: handleGuideSelectSection,
      onDock: () => guideDock.open(cid || store.get().course.id, lbl || store.get().course.detail?.title || '', sec || sectionSpec(current(store.get()))),
    }),
  });
  const preview = button('Study guide', {icon: 'book', title: 'Open this course’s full study guide',
    onClick: () => {
      const s = store.get();
      const sec = sectionSpec(current(s));
      openGuide(ctx, s.course.id, {
        win, title: 'Study guide', label: s.course.detail?.title || '',
        section: sec,
        onSelectSection: handleGuideSelectSection,
        onDock: () => guideDock.open(s.course.id, s.course.detail?.title || '', sec),
      });
    }});
  const width = widthControl(store);
  width.sync(store.get().reading?.width);
  const meta = h('div', {class: 'lh-meta', dataset: {part: 'meta'}});
  const tabBar = h('div', {class: 'lh-study-tabs', attrs: {role: 'tablist', 'aria-label': 'Study workspace sections'}});
  const paneLesson = h('div', {class: 'lh-study-pane', dataset: {pane: 'lesson'}});
  const paneWorked = h('div', {class: 'lh-study-pane', dataset: {pane: 'worked'}, hidden: true});
  const paneExercises = h('div', {class: 'lh-study-pane', dataset: {pane: 'exercises'}, hidden: true});
  let activeStudyTab = 'lesson';
  const listenNote = h('p', {class: 'lh-small lh-listen-note', hidden: true, dataset: {part: 'listen-note'}});
  const reader = h('div', {class: 'lh-reader', attrs: {tabindex: '-1', 'aria-live': 'off'}, dataset: {part: 'reader'}});
  const nav = h('nav', {class: 'lh-reader-nav', attrs: {'aria-label': 'Previous and next section'}});
  const status = h('div', {attrs: {role: 'status', 'aria-live': 'polite'}, dataset: {part: 'status'}});
  const card = h('article', {class: 'lh-card', attrs: {'aria-label': 'Study'}},
    h('div', {class: 'lh-toolbar'}, h('div', {class: 'lh-row'}, listen, preview, dockToggle), h('div', {class: 'lh-row'}, width.el, tick)), listenNote, meta, tabBar, status, reader, nav);
  const upNext = h('div', {class: 'lh-card', dataset: {part: 'up-next'}});
  const practise = h('div', {class: 'lh-card'}, h('h2', {text: 'Practise this section'}),
    h('p', {class: 'lh-small', text: 'Questions and cards built from this section, or a question of your own for the tutor.'}),
    h('div', {class: 'lh-stack'},
      button('Practice this section', {icon: 'target', primary: true, onClick: () => navigate({view: 'practice'})}),
      button('Exam-style exercises', {icon: 'sparkle', onClick: () => { setStudyTab('exercises'); card.scrollIntoView({behavior: 'smooth', block: 'start'}); }}),
      button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})}),
      button('Practise aloud in Gemini Live', {icon: 'mic', attrs: {'data-part': 'study-live-prompt',
        title: 'Open and copy a Gemini Live voice-tutor prompt for this exact section'},
        onClick: () => copyGeminiLivePrompt(ctx)})));
  const side = h('aside', {class: 'lh-study-side', attrs: {'aria-label': 'Next steps'}}, practise, upNext);
  studyWrap.append(card, guideDock.el, side);
  el.appendChild(studyWrap);

  const SKIP_SPEECH_SEL = 'details, annotation, svg, .lh-vh, header.lh, script, style, [data-part="practice-ask"], [data-part="recall-launcher"], [data-part="recall-player"]';

  function cleanNodeSpeechText(node) {
    const copy = node.cloneNode(true);
    copy.querySelectorAll(SKIP_SPEECH_SEL).forEach(n => n.remove());
    return copy.textContent.replace(/\s+/g, ' ').trim();
  }

  function clearSpeechClasses({resetDone = false} = {}) {
    for (const seg of reader.querySelectorAll('.lh-speech-active')) seg.classList.remove('lh-speech-active');
    if (resetDone) {
      for (const seg of reader.querySelectorAll('.lh-speech-done')) seg.classList.remove('lh-speech-done');
    }
  }

  function prepareSpeechSegments() {
    clearSpeechClasses({resetDone: true});
    const segments = [];
    const blocks = Array.from(reader.querySelectorAll('p, li, h4, h5, dt, dd, tr')).filter(b => {
      if (b.closest(SKIP_SPEECH_SEL)) return false;
      return !b.querySelector('p, li, h4, h5, dt, dd, tr');
    });
    for (const block of blocks) {
      const txt = cleanNodeSpeechText(block);
      const chunks = speechChunks(txt, 220);
      if (!chunks.length) continue;
      if (block.childElementCount === 0 && chunks.length > 1) {
        block.replaceChildren();
        chunks.forEach((chunk, idx) => {
          if (idx > 0) block.appendChild(el.ownerDocument.createTextNode(' '));
          const span = h('span', {class: 'lh-read-seg', text: chunk});
          block.appendChild(span);
          segments.push({text: chunk, el: span});
        });
      } else {
        block.classList.add('lh-read-seg');
        for (const chunk of chunks) segments.push({text: chunk, el: block});
      }
    }
    return segments;
  }

  function markSpeechSegment(segments, activeIndex) {
    for (let j = 0; j < segments.length; j += 1) {
      const node = segments[j]?.el;
      if (!node) continue;
      node.classList.remove('lh-speech-active');
      if (j < activeIndex) node.classList.add('lh-speech-done');
      else node.classList.remove('lh-speech-done');
    }
    const active = segments[activeIndex]?.el;
    if (active) {
      active.classList.remove('lh-speech-done');
      active.classList.add('lh-speech-active');
      if (typeof active.getBoundingClientRect === 'function' && typeof active.scrollIntoView === 'function') {
        const r = active.getBoundingClientRect();
        if (r.top < 70 || r.bottom > (win.innerHeight || 900) - 70) {
          try { active.scrollIntoView({block: 'nearest', behavior: 'smooth'}); } catch { /* ignore */ }
        }
      }
    }
  }

  function finishSpeechSegments(segments) {
    for (const s of segments) {
      if (s?.el) {
        s.el.classList.remove('lh-speech-active');
        s.el.classList.add('lh-speech-done');
      }
    }
  }

  function stopSpeaking({clearDone = false} = {}) {
    speakRunId += 1;
    if (activeAudio) {
      try { activeAudio.pause(); activeAudio.src = ''; } catch { /* ignore */ }
      activeAudio = null;
    }
    if (speech && speaking) {
      try { speech.cancel(); } catch { /* ignore */ }
    }
    speaking = false;
    clearSpeechClasses({resetDone: clearDone});
    listen.setAttribute('aria-pressed', 'false');
    listen.querySelector('span').textContent = 'Listen';
  }

  async function resolveNeuralVoice(lang) {
    const fallback = lang === 'de'
      ? {engine: 'qwen3-tts-local', voice: 'Serena'}
      : {engine: 'kokoro-mlx-local', voice: 'af_heart'};
    if (!voiceCfgCache) {
      try { voiceCfgCache = await api.get(api.paths.contentSettings()); } catch { voiceCfgCache = null; }
    }
    const settings = voiceCfgCache?.settings?.narration;
    const rawEngines = voiceCfgCache?.engines;
    const engines = Array.isArray(rawEngines)
      ? Object.fromEntries(rawEngines.map(row => [row.engine, row]))
      : (rawEngines || {});
    if (settings) {
      const eng = settings.engine;
      const v = lang === 'de' ? settings.voice_de : settings.voice_en;
      if (eng && eng !== 'macos-say' && v && engines[eng]?.state === 'ready' && (engines[eng]?.languages || []).includes(lang)) {
        return {engine: eng, voice: v};
      }
    }
    if (lang === 'en' && engines['kokoro-mlx-local']?.state === 'ready') {
      const voices = engines['kokoro-mlx-local']?.voices?.en || [];
      return {engine: 'kokoro-mlx-local', voice: voices.includes('af_heart') ? 'af_heart' : (voices[0] || 'af_heart')};
    }
    if (lang === 'de' && engines['qwen3-tts-local']?.state === 'ready') {
      const voices = engines['qwen3-tts-local']?.voices?.de || [];
      return {engine: 'qwen3-tts-local', voice: voices.includes('Serena') ? 'Serena' : (voices[0] || 'Serena')};
    }
    return fallback;
  }

  async function synthesizeNeuralChunk(text, lang, cfg, runId) {
    const started = await api.post(api.paths.contentPreviews(), {
      engine: cfg.engine,
      voice: cfg.voice,
      language: lang,
      text: String(text || '').slice(0, 290),
    });
    const id = started?.preview?.preview_id;
    if (!id) throw new Error('No preview id');
    for (let tries = 0; tries < 80; tries += 1) {
      if (disposed || !speaking || runId !== speakRunId) return null;
      const seen = await api.get(api.paths.contentPreview(id));
      const st = seen?.preview?.state;
      if (st === 'ready') return api.paths.contentPreviewAudio(id);
      if (st === 'failed') throw new Error(seen?.preview?.error || 'Preview failed');
      await new Promise(r => win.setTimeout(r, 220));
    }
    throw new Error('Preview timed out');
  }

  function speakWithBrowser(segments, startIndex = 0, runId = speakRunId) {
    if (!speech) { stopSpeaking(); return; }
    speech.cancel();
    markSpeechSegment(segments, startIndex);
    for (let i = startIndex; i < segments.length; i += 1) {
      const u = new win.SpeechSynthesisUtterance(segments[i].text);
      u.lang = store.get().course.id === 'german' ? 'de' : ((el.closest('[lang]')?.getAttribute('lang')) || 'en');
      u.onstart = () => {
        if (speaking && runId === speakRunId) markSpeechSegment(segments, i);
      };
      u.onend = () => {
        if (!speaking || runId !== speakRunId) return;
        if (i + 1 < segments.length) markSpeechSegment(segments, i + 1);
        else { finishSpeechSegments(segments); stopSpeaking(); }
      };
      speech.speak(u);
    }
  }

  async function speakWithNeuralModel(segments, runId) {
    const lang = store.get().course.id === 'german' ? 'de' : 'en';
    const cfg = await resolveNeuralVoice(lang);
    if (disposed || !speaking || runId !== speakRunId) return;
    let nextAudioPromise = synthesizeNeuralChunk(segments[0].text, lang, cfg, runId);
    for (let i = 0; i < segments.length; i += 1) {
      if (disposed || !speaking || runId !== speakRunId) return;
      markSpeechSegment(segments, i);
      let audioUrl = null;
      try {
        audioUrl = await nextAudioPromise;
      } catch {
        if (speaking && runId === speakRunId && speech) {
          speakWithBrowser(segments, i, runId);
        } else if (speaking && runId === speakRunId) {
          stopSpeaking();
        }
        return;
      }
      if (disposed || !speaking || runId !== speakRunId || !audioUrl) return;
      if (i + 1 < segments.length) {
        nextAudioPromise = synthesizeNeuralChunk(segments[i + 1].text, lang, cfg, runId);
      }
      await new Promise((resolve, reject) => {
        const audio = new win.Audio(audioUrl);
        activeAudio = audio;
        audio.onended = () => { activeAudio = null; resolve(); };
        audio.onerror = err => { activeAudio = null; reject(err); };
        const p = audio.play();
        if (p && typeof p.catch === 'function') p.catch(reject);
      }).catch(() => {
        if (speaking && runId === speakRunId && speech) speakWithBrowser(segments, i, runId);
        else if (speaking && runId === speakRunId) stopSpeaking();
      });
      if (!speaking || runId !== speakRunId) return;
    }
    if (speaking && runId === speakRunId) {
      finishSpeechSegments(segments);
      stopSpeaking();
    }
  }

  function toggleListen() {
    if (speaking) { stopSpeaking(); return; }
    const rawChunks = speechChunks(listenText(reader));
    if (!rawChunks.length) return;
    const prepared = prepareSpeechSegments();
    const segments = prepared.length ? prepared : rawChunks.map(text => ({text, el: null}));
    const runId = ++speakRunId;
    speaking = true;
    listen.setAttribute('aria-pressed', 'true');
    listen.querySelector('span').textContent = 'Stop reading';
    const useBrowserDirectly = isFileHarness || Array.isArray(speech?.spoken) || (!narrationReady && !!speech && narrationReady !== null);
    if (useBrowserDirectly) {
      const browserSegs = Array.isArray(speech?.spoken)
        ? rawChunks.map((text, idx) => ({text, el: segments[Math.min(idx, segments.length - 1)]?.el || null}))
        : segments;
      speakWithBrowser(browserSegs, 0, runId);
    } else {
      speakWithNeuralModel(segments, runId);
    }
  }

  function current(s) {
    const hit = s.course.state === 'ready' && s.route.unit ? findSection(s.course.outline, s.route.unit, s.route.section) : null;
    return hit && hit.section ? hit : null;
  }

  function renderTick(s) {
    const hit = current(s);
    const done = !!hit?.section.done;
    tick.setAttribute('aria-pressed', String(done));
    tick.querySelector('span').textContent = done ? 'Done' : 'Mark section as done';
    tick.disabled = !hit;
  }
  function toggleTick() {
    const s = store.get(), hit = current(s);
    if (!hit) return;
    const local = readDone(storage, s.course.id);
    if (hit.section.done && !local.has(hit.section.id)) { toast('This section is already done in your course record.'); return; }
    if (local.has(hit.section.id)) local.delete(hit.section.id); else local.add(hit.section.id);
    writeDone(storage, s.course.id, local);
    const units = s.course.outline.units.map(u => (u.id !== hit.unit.id ? u : {...u, sections: u.sections.map(x => (x.id === hit.section.id ? {...x, done: local.has(x.id), local: true} : x))}));
    store.set({course: {...s.course, outline: {...s.course.outline, units}}});
    toast(local.has(hit.section.id) ? 'Section marked as done.' : 'Section marked as not done.');
  }

  function renderSide(s, hit) {
    const {prev, next} = neighbours(s.course.outline, hit.section.id);
    replace(nav,
      prev ? button(prev.section.title, {icon: 'chevron', cls: 'lh-prev', attrs: {title: `Previous: ${prev.section.title}`}, onClick: () => navigate({unit: prev.unit.id, section: prev.section.id})}) : h('span'),
      next ? button(next.section.title, {icon: 'arrow', primary: true, cls: 'lh-next', attrs: {title: `Next: ${next.section.title}`}, onClick: () => navigate({unit: next.unit.id, section: next.section.id})}) : h('span'));
    replace(upNext, h('p', {class: 'lh-kicker', text: 'Up next'}),
      next ? [h('h3', {text: next.section.title}), h('p', {class: 'lh-small', text: next.unit.id === hit.unit.id ? 'Later in this unit' : `Next unit · ${next.unit.title}`}),
        button('Continue', {icon: 'arrow', onClick: () => navigate({unit: next.unit.id, section: next.section.id})})]
        : h('p', {class: 'lh-small', text: 'This is the last section of the course.'}));
  }

  function closePop() { if (pop) { pop.remove(); pop = null; } }
  reader.addEventListener('click', e => {
    const zoom = e.target.closest('button.zoom');
    if (zoom && reader.contains(zoom)) {
      const svg = zoom.closest('.visual, figure')?.querySelector('svg');
      if (svg) ctx.dialog({title: svg.querySelector('title')?.textContent || 'Diagram', className: 'lh-zoom',
        body: () => h('div', {class: 'lh-reader lh-zoom-body'}, svg.cloneNode(true))});
      return;
    }
    const a = e.target.closest('a[href^="#"]');
    if (!a || !reader.contains(a)) return;
    e.preventDefault(); // in-guide anchors must never move the app's own hash route
    const id = a.getAttribute('href').slice(1);
    const entry = data?.glossary?.[id];
    closePop();
    if (entry) {
      pop = h('div', {class: 'lh-gloss-pop', attrs: {role: 'dialog', 'aria-label': entry.term}, dataset: {part: 'glossary'}},
        h('strong', {text: entry.term}), h('span', {text: entry.definition || 'No definition is given for this term.'}));
      const box = card.getBoundingClientRect(), r = a.getBoundingClientRect();
      pop.style.left = `${Math.max(8, r.left - box.left)}px`; pop.style.top = `${r.bottom - box.top + 6}px`;
      card.style.position = 'relative'; card.appendChild(pop);
      const popBox = pop.getBoundingClientRect();
      pop.style.left = `${Math.max(8, Math.min(parseFloat(pop.style.left), box.width - popBox.width - 8))}px`;
      const below = r.bottom - box.top + 6;
      if (below + popBox.height > box.height - 8) {
        pop.style.top = `${Math.max(8, r.top - box.top - popBox.height - 6)}px`;
      }
      return;
    }
    const target = Array.from(reader.querySelectorAll('[id]')).find(n => n.id === id);
    if (target) {
      target.scrollIntoView({block: 'center'});
      if (guideDock.isOpen()) {
        const hit = current(store.get());
        if (hit) guideDock.syncSection(sectionSpec(hit, id));
      }
      return;
    }
    const ref = a.getAttribute('data-ref') || '';
    const numMatch = flat(a.textContent || '').match(/\b(\d+(?:\.\d+)+)\b/);
    const match = resolveOutlineSection(store.get().course?.outline, {
      id,
      ref,
      number: numMatch ? numMatch[1] : '',
    });
    if (match) {
      guideDock.syncSection(sectionSpec(match, id));
      navigate({unit: match.unit.id, section: match.section.id, view: 'study'});
    }
  });
  const onKey = e => { if (e.key === 'Escape') closePop(); };
  const onDocClick = e => { if (pop && !pop.contains(e.target) && !e.target.closest('a.gl')) closePop(); };
  el.ownerDocument.addEventListener('keydown', onKey);
  el.ownerDocument.addEventListener('click', onDocClick);

  function showMessage(title, text, actions, state) {
    reader.replaceChildren(); meta.replaceChildren(); listen.disabled = true;
    replace(status, h('section', {class: state === 'error' ? 'lh-banner error' : 'lh-empty', dataset: {state}},
      icon(state === 'error' ? 'alert' : 'book', {size: 24}), h('div', null, h('h2', {text: title}), h('p', {text}), h('div', {class: 'lh-row'}, actions))));
  }


  function setStudyTab(nextTab) {
    activeStudyTab = nextTab;
    stopSpeaking({clearDone: true});
    paneLesson.hidden = activeStudyTab !== 'lesson';
    paneWorked.hidden = activeStudyTab !== 'worked';
    paneExercises.hidden = activeStudyTab !== 'exercises';
    for (const btn of tabBar.querySelectorAll('[role="tab"]')) {
      const sel = btn.dataset.tab === activeStudyTab;
      btn.setAttribute('aria-selected', String(sel));
      btn.classList.toggle('is-active', sel);
    }
  }

  let appliedSearchSeq = 0;
  function clearSearchHighlights() {
    for (const m of Array.from(reader.querySelectorAll('mark.lh-search-hit'))) {
      const parent = m.parentNode;
      if (!parent) continue;
      parent.replaceChild(el.ownerDocument.createTextNode(m.textContent || ''), m);
      parent.normalize?.();
    }
  }

  function _fieldSelectorsFor(fieldName) {
    const map = {
      worked_examples: '.worked',
      how_to_guides: '.role-howto, .howto-card',
      symbol_reference: '.role-symbols, .symref-table',
      formulas: '.formula',
      traps: '.caution, .trap-cards',
      watch_out: '.caution, .trap-cards',
      definitions: '.deflist, dl',
      recall_questions: '.practice',
      practice_problems: '.practice',
      exercises: '.practice',
    };
    return map[fieldName] || '';
  }

  function applySearchJump(jump, hit) {
    if (!jump || !jump.query || !hit?.section?.id) return;
    if (jump.sectionId && jump.sectionId !== hit.section.id) return;
    if (jump.seq && jump.seq === appliedSearchSeq) return;
    appliedSearchSeq = jump.seq || Date.now();
    clearSearchHighlights();
    const targetTab = (jump.tab === 'worked' || jump.tab === 'exercises') ? jump.tab : 'lesson';
    setStudyTab(targetTab);
    const pane = targetTab === 'worked' ? paneWorked : targetTab === 'exercises' ? paneExercises : paneLesson;
    const doc = el.ownerDocument;
    const rawTerms = Array.from(new Set(String(jump.query || '').trim().split(/\s+/).filter(t => t.length >= 2)));
    if (!rawTerms.length && String(jump.query || '').trim()) rawTerms.push(String(jump.query || '').trim());
    if (!rawTerms.length || !doc.createTreeWalker) return;
    const pat = `(${rawTerms.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).sort((a, b) => b.length - a.length).join('|')})`;
    const testRx = new RegExp(pat, 'i');
    const rx = new RegExp(pat, 'gi');
    const skipTags = new Set(['SCRIPT', 'STYLE', 'DEFS', 'ANNOTATION', 'MARK', 'BUTTON', 'INPUT', 'TEXTAREA', 'SELECT', 'OPTION']);
    const walker = doc.createTreeWalker(pane, 4 /* NodeFilter.SHOW_TEXT */, {
      acceptNode(node) {
        let p = node.parentElement;
        while (p && p !== pane) {
          if (skipTags.has(p.tagName?.toUpperCase()) || p.closest?.('svg, .katex-mathml')) return 2;
          p = p.parentElement;
        }
        return node.nodeValue && testRx.test(node.nodeValue) ? 1 : 3;
      },
    });
    const textNodes = [];
    while (walker.nextNode()) textNodes.push(walker.currentNode);
    const allMarks = [];
    for (const node of textNodes) {
      const txt = node.nodeValue || '';
      rx.lastIndex = 0;
      const frag = doc.createDocumentFragment();
      let pos = 0;
      for (const m of txt.matchAll(rx)) {
        const idx = m.index ?? 0;
        if (idx > pos) frag.appendChild(doc.createTextNode(txt.slice(pos, idx)));
        const mk = doc.createElement('mark');
        mk.className = 'lh-search-hit';
        mk.textContent = m[0];
        allMarks.push(mk);
        frag.appendChild(mk);
        pos = idx + m[0].length;
      }
      if (pos < txt.length) frag.appendChild(doc.createTextNode(txt.slice(pos)));
      node.parentNode?.replaceChild(frag, node);
    }
    const fieldSel = _fieldSelectorsFor(jump.field);
    const targetMark = (fieldSel && allMarks.find(mk => mk.closest?.(fieldSel))) || allMarks[0] || null;
    if (targetMark) {
      let d = targetMark.closest?.('details');
      while (d) { d.open = true; d = d.parentElement?.closest?.('details'); }
      win?.requestAnimationFrame?.(() => { targetMark.scrollIntoView?.({behavior: 'smooth', block: 'center'}); });
    }
  }

  function copySync(text, msg = 'Copied.') {
    const val = String(text || '').trim();
    if (!val) return false;
    const doc = el.ownerDocument;
    const navObj = doc?.defaultView?.navigator;
    if (navObj?.clipboard?.writeText) {
      try { navObj.clipboard.writeText(val).catch(() => {}); } catch { /* ignore */ }
    }
    const ta = doc.createElement('textarea');
    ta.value = val;
    ta.setAttribute('readonly', '');
    ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0;font-size:16px';
    doc.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = doc.execCommand('copy'); } catch { ok = false; }
    ta.remove();
    toast?.(ok ? msg : 'Select the text to copy.');
    return ok;
  }

  function readExamScratch(courseId, sectionId) {
    try {
      const raw = JSON.parse(storage?.getItem(EXAM_EX_KEY + courseId) || '{}');
      return Array.isArray(raw?.[sectionId]) ? raw[sectionId] : [];
    } catch { return []; }
  }
  function writeExamScratch(courseId, sectionId, list) {
    try {
      const raw = JSON.parse(storage?.getItem(EXAM_EX_KEY + courseId) || '{}');
      storage?.setItem(EXAM_EX_KEY + courseId, JSON.stringify({...(raw || {}), [sectionId]: list}));
    } catch { /* ignore */ }
  }

  function buildExamBoard(hit) {
    const courseId = store.get().course.id;
    const sectionId = hit.section.id;
    const sectionTitle = hit.section.title;
    let items = readExamScratch(courseId, sectionId);
    const board = h('section', {class: 'lh-exam-board', dataset: {part: 'exam-board'}});
    const listWrap = h('div', {class: 'lh-exam-list'});
    let adding = false;

    function renderBoard() {
      const addForm = adding ? (() => {
        const qIn = h('textarea', {class: 'lh-input lh-exam-attempt', rows: 2, placeholder: 'Paste or type an exam-style exercise from the tutor…'});
        return h('div', {class: 'lh-exam-ex-card'},
          qIn,
          h('div', {class: 'lh-row', style: {'margin-top': '8px'}},
            button('Save exercise', {primary: true, onClick: () => {
              const p = qIn.value.trim();
              if (!p) return;
              items = [{id: `${sectionId}.ex.${Date.now()}`, prompt: p, attempt: '', verdict: ''}, ...items].slice(0, 15);
              writeExamScratch(courseId, sectionId, items);
              adding = false;
              renderBoard();
            }}),
            button('Cancel', {onClick: () => { adding = false; renderBoard(); }})));
      })() : null;

      replace(listWrap, addForm, ...(items.length ? items.map((ex, idx) => {
        const ta = h('textarea', {
          class: 'lh-input lh-exam-attempt', rows: 3,
          placeholder: 'Write your step-by-step working or final answer…',
          value: ex.attempt || '',
          onInput: e => { ex.attempt = e.target.value; writeExamScratch(courseId, sectionId, items); },
        });
        const chips = h('div', {class: 'lh-math-chips'}, MATH_CHIPS.map(sym => h('button', {
          type: 'button', class: 'lh-math-chip', text: sym,
          onClick: () => {
            const st = ta.selectionStart ?? ta.value.length;
            const en = ta.selectionEnd ?? ta.value.length;
            ta.value = ta.value.slice(0, st) + sym + ta.value.slice(en);
            ex.attempt = ta.value;
            ta.focus();
            try { ta.setSelectionRange(st + sym.length, st + sym.length); } catch { /* ignore */ }
            writeExamScratch(courseId, sectionId, items);
          },
        })));
        const promptEl = h('div', {class: 'lh-exam-prompt'});
        ctx.render.into(promptEl, ex.prompt);
        return h('article', {class: 'lh-exam-ex-card', dataset: {verdict: ex.verdict || ''}},
          h('div', {class: 'lh-exam-ex-head'},
            h('span', {class: 'lh-badge lh-tone-success', text: `Exercise ${idx + 1}`}),
            button('Copy', {icon: 'copy', onClick: () => copySync(ex.prompt, 'Exercise copied.')})),
          promptEl,
          ta, chips,
          h('div', {class: 'lh-exam-ex-actions'},
            button('Check with Tutor', {icon: 'chat', primary: true, onClick: () => {
              const ans = flat(ex.attempt);
              const msg = ans
                ? `Exam exercise (${sectionTitle}): "${ex.prompt}"\n\nMy solution:\n${ex.attempt}\n\nPlease check every step against exam grading standards and show what to fix.`
                : `Exam exercise (${sectionTitle}): "${ex.prompt}"\n\nGuide me through the first step without giving the final answer.`;
              askTutor(ctx, courseId, msg);
            }}),
            button('Remove', {onClick: () => {
              items = items.filter(x => x.id !== ex.id);
              writeExamScratch(courseId, sectionId, items);
              renderBoard();
            }})));
      }) : [h('p', {class: 'lh-small', text: 'Ask the tutor for exam-style exercises or add one here to solve inline (also synced on iPhone).'})]));

      replace(board,
        h('div', {class: 'lh-exam-board-head'},
          h('div', null,
            h('h4', {text: 'Exam-Style Exercises'}),
            h('p', {class: 'lh-small', text: 'Request exam-phrased problems from the tutor, solve inline, or copy questions.'})),
          h('div', {class: 'lh-row lh-exam-controls'},
            button('Ask tutor for exam exercises', {icon: 'sparkle', primary: true, onClick: () => {
              askTutor(ctx, courseId, `Give me 3 university exam-style exercises for "${sectionTitle}" (section ${sectionId}) phrased exactly like an exam (with points and command verbs like Prove, Determine, or Show that). Wait for my attempt before revealing the full solutions.`);
            }}),
            button('Add / paste exercise', {icon: 'note', onClick: () => { adding = !adding; renderBoard(); }}))),
        listWrap);
    }
    renderBoard();
    return board;
  }

  function showSection(s, hit, result) {
    data = result;
    status.replaceChildren();
    const frag = sanitize(result.html, el.ownerDocument);
    const workedNodes = Array.from(frag.querySelectorAll('section.grp.role-worked'));
    workedNodes.forEach(n => n.remove());
    const practiceNodes = Array.from(frag.querySelectorAll('section.practice'));
    practiceNodes.forEach(n => n.remove());

    const workedCount = workedNodes.reduce((acc, sec) => acc + Math.max(1, sec.querySelectorAll('.worked, .ex, article').length), 0);
    const recallCount = practiceNodes.reduce((acc, sec) => acc + sec.querySelectorAll('.qa').length, 0);

    paneLesson.replaceChildren(frag);
    if (workedCount > 0 || recallCount > 0) {
      paneLesson.appendChild(h('div', {class: 'lh-lesson-bridge'},
        workedCount > 0 ? button(`Worked examples (${workedCount})`, {icon: 'arrow', onClick: () => setStudyTab('worked')}) : null,
        button(`Exercises & Recall (${recallCount})`, {icon: 'target', primary: workedCount === 0, onClick: () => setStudyTab('exercises')})));
    }
    paneWorked.replaceChildren(...(workedNodes.length
      ? workedNodes
      : [h('div', {class: 'lh-empty'}, h('p', {text: 'No worked examples in this section yet.'}),
          button('Open Exercises & Recall', {primary: true, onClick: () => setStudyTab('exercises')}))]));
    paneExercises.replaceChildren(buildExamBoard(hit), ...practiceNodes);
    reader.replaceChildren(paneLesson, paneWorked, paneExercises);
    reader.dataset.source = result.source || '';

    replace(tabBar,
      h('button', {type: 'button', role: 'tab', class: 'lh-study-tab is-active', dataset: {tab: 'lesson'}, attrs: {'aria-selected': 'true'}, onClick: () => setStudyTab('lesson')},
        h('span', {text: 'Lesson'})),
      h('button', {type: 'button', role: 'tab', class: 'lh-study-tab', dataset: {tab: 'worked'}, attrs: {'aria-selected': 'false'}, onClick: () => setStudyTab('worked')},
        h('span', {text: 'Worked examples'}),
        workedCount > 0 ? h('span', {class: 'lh-tab-pill', text: String(workedCount)}) : null),
      h('button', {type: 'button', role: 'tab', class: 'lh-study-tab', dataset: {tab: 'exercises'}, attrs: {'aria-selected': 'false'}, onClick: () => setStudyTab('exercises')},
        h('span', {text: 'Exercises & Recall'}),
        recallCount > 0 ? h('span', {class: 'lh-tab-pill', text: String(recallCount)}) : null));
    setStudyTab('lesson');
    addPracticeAsk(hit);
    enhanceRecallSections(hit);
    applySearchJump(s.reading?.searchJump, hit);
    replace(meta, priorityBadge(result.section?.priority),
      h('span', {class: 'lh-badge', text: `Section ${hit.sectionIndex + 1} of ${hit.unit.sections.length}`}),
      result.source === 'contract' ? h('span', {class: 'lh-badge', attrs: {title: 'Shown from the course contract until the reading guide is published'}, text: 'Draft reading view'}) : null);
    listen.disabled = !speech && isFileHarness;
  }

  /** One secondary "Ask the tutor" per practice question card, after its Answer fold.
   * Added to the live reader only: the sanitized fragment (and the guide file) stay as served. */
  function addPracticeAsk(hit) {
    const title = hit?.section?.title || '';
    for (const qa of reader.querySelectorAll('section.practice .qa')) {
      if (qa.querySelector('[data-part="practice-ask"]')) continue;   // already added
      const ask = button('Ask the tutor', {icon: 'chat',
        attrs: {'data-part': 'practice-ask', 'aria-label': practiceAskLabel(qa)},
        onClick: () => askTutor(ctx, store.get().course.id, practiceAskText(qa, title))});
      const cp = button('Copy', {icon: 'copy', onClick: () => copySync(flat(qa.querySelector('.qline, .q')?.textContent || qa.textContent), 'Question copied.')});
      const row = h('div', {class: 'lh-row', style: {'margin-top': '8px'}}, ask, cp);
      const fold = qa.querySelector('details.answer');
      if (fold) fold.after(row); else qa.appendChild(row);
    }
  }

  /** Interactive "Start Recalling" flashcard/question deck for every Recall / Practice section. */
  function enhanceRecallSections(hit) {
    const sectionTitle = hit?.section?.title || '';
    const sectionId = hit?.section?.id || '';
    const courseId = store.get()?.course?.id || '';
    const saved = readRecallProgress(storage, courseId, sectionId);

    for (const sec of reader.querySelectorAll('section.practice')) {
      if (sec.querySelector('[data-part="recall-launcher"]')) continue;
      const qas = Array.from(sec.querySelectorAll(':scope > .qa'));
      if (!qas.length) continue;
      const heading = sec.querySelector(':scope > h4');
      const headingText = flat(heading?.textContent || 'Recall');
      const deck = qas.map((qa, idx) => {
        const cardId = practiceItemId(qa) || `q-${idx}`;
        const prior = saved[cardId] || {};
        const qClone = (qa.querySelector('.qline .q') || qa.querySelector('.qline'))?.cloneNode(true) || h('span', {text: `Question ${idx + 1}`});
        qClone.querySelectorAll?.('.qid').forEach(n => n.remove());
        const typeLabel = practiceType(qa) || flat(qa.querySelector('.tags .tag .v')?.textContent || '');
        const choices = Array.from(qa.querySelectorAll('.choices li')).map(li => {
          const span = h('span');
          for (const ch of Array.from(li.childNodes)) span.appendChild(ch.cloneNode(true));
          return span;
        });
        const hintEl = qa.querySelector('details.hint');
        const hintBody = hintEl ? Array.from(hintEl.children).filter(c => c.localName !== 'summary').map(c => c.cloneNode(true)) : [];
        const ansEl = qa.querySelector('details.answer, details.solution');
        const ansNodes = ansEl ? Array.from(ansEl.children).filter(c => c.localName !== 'summary').map(c => c.cloneNode(true)) : [];
        return {
          qa,
          idx,
          cardId,
          qClone,
          typeLabel,
          choices,
          hintBody,
          ansNodes,
          verdict: prior.verdict ?? null,
          revealed: !!prior.revealed,
          pickedChoice: prior.pickedChoice ?? -1,
          scratch: prior.scratch ?? '',
        };
      });

      function persistDeck() {
        const prog = {};
        for (const d of deck) {
          if (d.verdict !== null || d.revealed || d.pickedChoice !== -1 || d.scratch) {
            prog[d.cardId] = {
              verdict: d.verdict,
              revealed: d.revealed,
              pickedChoice: d.pickedChoice,
              scratch: d.scratch,
            };
          }
        }
        writeRecallProgress(storage, courseId, sectionId, prog);
      }

      async function markVerdict(item, verdict) {
        item.verdict = verdict;
        persistDeck();
        renderCard();
        if (item.cardId && ctx?.api) {
          const grade = verdict === 'right' ? GRADES.good : GRADES.again;
          try { await recordReview(ctx.api, item.cardId, grade); } catch { /* ignore offline/preview */ }
        }
      }

      let currentIdx = deck.findIndex(d => d.verdict === null);
      if (currentIdx < 0) currentIdx = 0;

      const player = h('div', {class: 'lh-recall-player', hidden: true, dataset: {part: 'recall-player'}});
      const startBtn = button('Start Recalling', {icon: 'cards', primary: true,
        attrs: {'data-part': 'start-recall', 'aria-expanded': 'false'},
        onClick: () => {
          const opening = player.hidden;
          player.hidden = !opening;
          startBtn.setAttribute('aria-expanded', String(opening));
          startBtn.querySelector('span').textContent = opening ? 'Hide Recall Cards' : 'Start Recalling';
          if (opening) renderCard();
        }});
      const launcher = h('div', {class: 'lh-recall-launcher', dataset: {part: 'recall-launcher'}},
        h('div', {class: 'lh-recall-launcher-info'},
          h('strong', {text: `${headingText} flashcards · ${deck.length} ${deck.length === 1 ? 'question' : 'questions'}`}),
          h('span', {class: 'lh-small', text: 'Work through each question one by one, check if you got it right or why, or ask the tutor.'})),
        h('div', {class: 'lh-row'}, startBtn));

      function renderCard() {
        const item = deck[currentIdx];
        const rightCount = deck.filter(d => d.verdict === 'right').length;
        const wrongCount = deck.filter(d => d.verdict === 'wrong').length;
        const head = h('div', {class: 'lh-recall-head'},
          h('div', {class: 'lh-row'},
            h('span', {class: 'lh-badge lh-tone-accent', text: `Card ${currentIdx + 1} of ${deck.length}`}),
            item.typeLabel ? h('span', {class: 'lh-badge', text: `Type: ${item.typeLabel}`}) : null,
            rightCount > 0 ? h('span', {class: 'lh-badge lh-tone-success', text: `${rightCount} right`}) : null,
            wrongCount > 0 ? h('span', {class: 'lh-badge lh-tone-warning', text: `${wrongCount} to review`}) : null),
          button('Close', {icon: 'close', onClick: () => {
            player.hidden = true;
            startBtn.setAttribute('aria-expanded', 'false');
            startBtn.querySelector('span').textContent = 'Start Recalling';
          }}));

        const qBox = h('div', {class: 'lh-recall-q'}, item.qClone.cloneNode(true));
        const choiceList = item.choices.length
          ? h('ul', {class: 'lh-recall-choices'}, item.choices.map((cNode, cIdx) =>
              h('li', null, h('button', {
                type: 'button',
                class: 'lh-recall-choice',
                attrs: {'aria-pressed': String(item.pickedChoice === cIdx)},
                onClick: () => { item.pickedChoice = cIdx; item.revealed = true; persistDeck(); renderCard(); },
              }, h('strong', {text: `${String.fromCharCode(65 + cIdx)}.`}), typeof cNode === 'string' ? h('span', {text: cNode}) : cNode.cloneNode(true)))))
          : h('textarea', {
              class: 'lh-input lh-recall-scratch',
              placeholder: 'Write or think through your answer before checking…',
              value: item.scratch,
              onInput: e => { item.scratch = e.target.value; persistDeck(); },
            });

        const hintBox = item.hintBody.length
          ? h('details', {class: 'lh-hint'}, h('summary', {text: 'Need a hint first?'}), ...item.hintBody.map(n => n.cloneNode(true)))
          : null;

        const revealBtn = !item.revealed
          ? h('div', {class: 'lh-row'},
              button('Check answer & explanation', {icon: 'check', primary: true, attrs: {'data-part': 'recall-reveal'},
                onClick: () => { item.revealed = true; persistDeck(); renderCard(); }}),
              button('Ask the tutor for a hint', {icon: 'chat', attrs: {'data-part': 'recall-tutor-hint'},
                onClick: () => askTutor(ctx, store.get().course.id, practiceAskText(item.qa, sectionTitle))}))
          : null;

        const answerStage = item.revealed ? h('div', {class: 'lh-recall-a', dataset: {verdict: item.verdict || 'pending'}},
          h('div', {class: 'lh-recall-verdict-row'},
            h('strong', {text: item.verdict === 'right' ? '✓ Marked as right — great recall!'
              : item.verdict === 'wrong' ? '✗ Needs review — see why below or ask the tutor:'
              : 'Did your answer match the key idea?'}),
            h('div', {class: 'lh-row'},
              button('I got it right', {icon: 'check', primary: item.verdict === 'right', attrs: {'data-part': 'recall-right'},
                onClick: () => markVerdict(item, 'right')}),
              button('I got it wrong · Explain why', { primary: item.verdict === 'wrong', attrs: {'data-part': 'recall-wrong'},
                onClick: () => markVerdict(item, 'wrong')}))),
          h('div', {class: 'lh-recall-explain'},
            ...item.ansNodes.map(n => n.cloneNode(true))),
          h('div', {class: 'lh-row'},
            button('Ask the tutor to explain this', {icon: 'chat', attrs: {'data-part': 'recall-tutor'},
              onClick: () => askTutor(ctx, store.get().course.id, practiceAskText(item.qa, sectionTitle))}))) : null;

        const foot = h('div', {class: 'lh-recall-foot'},
          button('Previous question', {disabled: currentIdx === 0, onClick: () => { if (currentIdx > 0) { currentIdx -= 1; renderCard(); } }}),
          h('span', {class: 'lh-small', text: `${deck.filter(d => d.verdict !== null).length} of ${deck.length} answered`}),
          currentIdx + 1 < deck.length
            ? button('Next question', {icon: 'arrow', primary: item.revealed, onClick: () => { currentIdx += 1; renderCard(); }})
            : button('Restart deck', {icon: 'retry', onClick: () => {
                deck.forEach(d => { d.verdict = null; d.revealed = false; d.pickedChoice = -1; d.scratch = ''; });
                persistDeck();
                currentIdx = 0;
                renderCard();
              }}));

        replace(player, head, h('div', {class: 'lh-recall-card'}, qBox, choiceList, hintBox, revealBtn, answerStage), foot);
      }

      if (heading) {
        heading.after(launcher);
        launcher.after(player);
      } else {
        sec.prepend(player);
        sec.prepend(launcher);
      }
    }
  }

  async function probeNarration() {
    if (narrationReady !== null) return;
    narrationReady = false;
    try {
      const raw = await api.get(api.paths.contentBackends());
      const rows = Array.isArray(raw) ? raw : (raw?.backends || []);
      narrationReady = rows.some(r => r && r.backend === 'narration' && r.state === 'ready');
    } catch { narrationReady = false; }
    if (disposed) return;
    listenNote.hidden = !narrationReady && !!speech;
    replace(listenNote, narrationReady
      ? ['A narrated recording of a section can be made in ', button('Content studio', {cls: 'lh-linkish', onClick: () => navigate({view: 'studio'})})]
      : (speech ? [] : ['This browser has no built-in voice, so Listen is not available here.']));
  }

  async function load(s) {
    const hit = current(s);
    stopSpeaking({clearDone: true}); closePop();
    if (!hit) {
      data = null; nav.replaceChildren(); upNext.replaceChildren();
      const unitFirst = s.route.unit ? findSection(s.course.outline, s.route.unit, null)?.unit?.sections?.[0] : null;
      const fallbackNext = !unitFirst ? nextSection(s.course.outline) : null;
      const targetSec = unitFirst || fallbackNext?.section || null;
      const targetUnit = s.route.unit || fallbackNext?.unit?.id || null;
      showMessage('Pick a section to study', 'Choose a section in the sidebar. Study shows one section at a time, with its hints and answers.',
        targetSec ? [button(`Start with ${targetSec.title}`, {icon: 'arrow', primary: true, onClick: () => navigate({unit: targetUnit, section: targetSec.id, view: 'study'})})] : [], 'pick');
      return;
    }
    renderSide(s, hit);
    const key = `${s.course.id}/${hit.section.id}`;
    const mine = ++seq;
    if (cache.has(key)) { showSection(s, hit, cache.get(key)); return; }
    reader.replaceChildren(); meta.replaceChildren();
    replace(status, h('div', {class: 'lh-skeleton', attrs: {'aria-label': `Opening ${hit.section.title}`}}, h('span'), h('span'), h('span')));
    let result;
    try { result = await api.get(api.paths.studySection(s.course.id, hit.section.id)); }
    catch (err) {
      if (disposed || mine !== seq) return;
      const missing = err?.kind === 'not-found';
      showMessage(missing ? 'This section is not ready to read yet' : 'This section could not open',
        missing ? 'Its reading guide has not been published. The tutor can still explain it, and practice still works.' : friendlyError(err),
        [missing ? null : button('Try again', {icon: 'retry', primary: true, onClick: () => load(store.get())}),
          button('Ask the tutor about it', {icon: 'chat', onClick: () => navigate({view: 'tutor'})})], missing ? 'not-published' : 'error');
      return;
    }
    if (disposed || mine !== seq) return;
    if (!result || result.state !== 'ready' || typeof result.html !== 'string') {
      showMessage('This section is not ready to read yet', 'Its reading guide has not been published. The tutor can still explain it, and practice still works.',
        [button('Ask the tutor about it', {icon: 'chat', primary: true, onClick: () => navigate({view: 'tutor'})})], 'not-published');
      return;
    }
    cache.set(key, result);
    if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
    showSection(s, hit, result);
  }

  /** Local ticks survive a course reload: re-apply them to a fresh outline. */
  function keepTicks(s) {
    if (s.course.state !== 'ready' || !s.course.outline) return false;
    const next = withTicks(s.course.outline, readDone(storage, s.course.id));
    if (next !== s.course.outline) { store.set({course: {...s.course, outline: next}}); return true; }
    return false;
  }

  function onState(s, prev) {
    if (s.reading !== prev?.reading) width.sync(s.reading?.width);
    if (s.course.state !== 'ready' || s.course.id !== s.route.course) return;
    guideDock.syncCourse(s.course.id, s.course.detail?.title || '');
    if ((!prev || s.course.outline !== prev.course?.outline) && keepTicks(s)) return;
    renderTick(s);
    if (s.route.view !== 'study') { if (speaking && s.route !== prev?.route) stopSpeaking(); return; }
    const hit = current(s);
    const key = hit ? `${s.course.id}/${hit.section.id}` : `${s.course.id}/-`;
    if (key !== shownKey) {
      shownKey = key;
      guideDock.syncSection(sectionSpec(hit));
      load(s);
    } else if (hit) {
      if (s.course.outline !== prev.course?.outline) renderSide(s, hit);
      if (s.reading?.resyncSeq !== prev?.reading?.resyncSeq) guideDock.syncSection(sectionSpec(hit));
      if (s.reading?.searchJump && s.reading?.searchJump !== prev?.reading?.searchJump) applySearchJump(s.reading.searchJump, hit);
    }
    probeNarration();
  }
  const unsubscribe = store.subscribe(onState);
  onState(store.get(), null);
  return () => {
    disposed = true; unsubscribe(); stopSpeaking({clearDone: true}); closePop(); guideDock.dispose();
    try { win.removeEventListener?.('learning-hub:voice-settings-changed', onVoiceChanged); } catch { /* ignore */ }
    el.ownerDocument.removeEventListener('keydown', onKey);
    el.ownerDocument.removeEventListener('click', onDocClick);
  };
}
