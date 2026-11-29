/** Shared Study and offline listening exercise. Results stay on this page. */
const STUDIO_ID = /^DE-LISTEN-[A-Z0-9-]{1,60}$/;
const LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1'];
let radioGroup = 0;

function playable(studio) {
  return studio && STUDIO_ID.test(studio.id) && LEVELS.includes(studio.level)
    && typeof studio.title === 'string' && typeof studio.transcript === 'string'
    && Array.isArray(studio.questions) && studio.questions.length > 0 && studio.questions.length <= 12
    && studio.questions.every(q => q && typeof q.question === 'string' && Array.isArray(q.options)
      && q.options.length > 1 && q.options.every(text => typeof text === 'string')
      && Number.isInteger(q.correct) && q.correct >= 0 && q.correct < q.options.length);
}

function element(doc, tag, className, text) {
  const node = doc.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function playedAudio(audio) {
  // A pending play request or a seek does not create a played time range.
  for (let i = 0; i < audio.played.length; i++) {
    if (audio.played.end(i) - audio.played.start(i) >= 0.25) return true;
  }
  return false;
}

export function mountListeningStudios(host, studios, {source, onPlay = () => {}, groupByLevel = false, saveResult} = {}) {
  const doc = host.ownerDocument;
  const available = Array.isArray(studios) ? studios.filter(playable) : [];
  const audioPlayers = [];
  const root = element(doc, 'section', 'lh-listening-studios lh-stack');
  root.dataset.part = 'listening-studios';
  root.setAttribute('aria-label', 'German listening practice');
  const validIds = new Set();
  const groups = new Map();

  for (const studio of available) {
    if (validIds.has(studio.id)) continue;
    validIds.add(studio.id);
    const card = element(doc, 'section', 'lh-card lh-stack lh-listening-card');
    card.id = studio.id;
    card.dataset.part = 'listening-studio';
    const title = element(doc, 'h3', '', `${studio.level} · ${studio.title}`);
    title.id = `${studio.id}-heading`;
    title.tabIndex = -1;
    card.setAttribute('aria-labelledby', title.id);
    const intro = element(doc, 'p', 'lh-small', studio.gist || '');
    const audio = element(doc, 'audio');
    audio.controls = true;
    audio.preload = 'none';
    audio.setAttribute('playsinline', '');
    audio.setAttribute('aria-label', `German recording: ${studio.title}`);
    audio.style.maxWidth = '100%';
    audio.style.width = '100%';
    audio.src = source(studio.id);
    const playbackStatus = element(doc, 'p', 'lh-small', 'Synthetic German narration');
    playbackStatus.setAttribute('role', 'status');
    audio.addEventListener('error', () => {
      playbackStatus.textContent = 'Recording unavailable. You can use the transcript for reading practice.';
    });
    audio.addEventListener('play', () => {
      for (const player of audioPlayers) if (player !== audio) player.pause();
      onPlay();
    });
    audioPlayers.push(audio);
    card.append(title, intro, playbackStatus, audio);

    const form = element(doc, 'form', 'lh-stack');
    form.setAttribute('aria-label', `Questions for ${studio.title}`);
    const questions = studio.questions.map(q => {
      const field = element(doc, 'fieldset', 'lh-listening-question');
      field.style.minWidth = '0';
      field.style.margin = '0';
      field.style.borderRadius = '0.5rem';
      const legend = element(doc, 'legend', '', q.question);
      legend.style.overflowWrap = 'anywhere';
      field.append(legend);
      const name = `german-listening-${++radioGroup}`;
      q.options.forEach((text, value) => {
        const row = element(doc, 'label', 'lh-listening-option');
        row.style.display = 'grid';
        row.style.gridTemplateColumns = 'auto minmax(0, 1fr)';
        row.style.gap = '0.5rem';
        row.style.alignItems = 'center';
        row.style.minHeight = '44px';
        row.style.overflowWrap = 'anywhere';
        const input = element(doc, 'input');
        input.type = 'radio';
        input.name = name;
        input.value = String(value);
        row.append(input, element(doc, 'span', '', text));
        field.append(row);
      });
      const feedback = element(doc, 'p', 'lh-small');
      feedback.hidden = true;
      feedback.dataset.part = 'listening-feedback';
      field.append(feedback);
      form.append(field);
      return {question: q, field, feedback};
    });
    const submit = element(doc, 'button', 'lh-btn lh-btn-primary', 'Check answers');
    submit.type = 'submit';
    submit.style.minHeight = '44px';
    const result = element(doc, 'p', 'lh-small');
    result.setAttribute('role', 'status');
    result.dataset.part = 'listening-result';
    form.append(submit, result);
    const saveButton = element(doc, 'button', 'lh-btn', 'Save practice result');
    const saveStatus = element(doc, 'p', 'lh-small');
    saveButton.type = 'button';
    saveButton.hidden = true;
    saveButton.style.minHeight = '44px';
    saveStatus.setAttribute('role', 'status');
    let pendingResult = null;
    let saving = false;
    let saveStarted = false;
    let savedSignature = '';
    if (saveResult) {
      form.append(saveButton, saveStatus);
      form.addEventListener('change', () => {
        if (saveStarted) return;
        pendingResult = null;
        saveButton.hidden = true;
        saveStatus.textContent = '';
      });
      saveButton.addEventListener('click', async () => {
        if (!pendingResult || saving) return;
        saveStarted = true;
        saving = true;
        submit.disabled = true;
        saveButton.setAttribute('aria-disabled', 'true');
        saveStatus.textContent = 'Saving practice result…';
        try {
          const receipt = await saveResult(studio.id, pendingResult);
          if (receipt?.attempt_id !== pendingResult.attempt_id) throw new Error('Missing save receipt');
          savedSignature = JSON.stringify([pendingResult.mode, pendingResult.answers]);
          pendingResult = null;
          saveStarted = false;
          saveButton.textContent = 'Result saved';
          saveStatus.textContent = 'Saved to this lesson’s study evidence.';
          submit.disabled = false;
        } catch {
          saveButton.textContent = 'Retry saving this result';
          saveButton.removeAttribute('aria-disabled');
          saveStatus.textContent = 'The save could not be confirmed. Retry to check the same result.';
        } finally {
          saving = false;
        }
      });
    }

    const transcript = element(doc, 'details', 'lh-listening-transcript');
    const summary = element(doc, 'summary', '', 'Show transcript');
    summary.style.minHeight = '44px';
    const transcriptText = element(doc, 'p', '', studio.transcript);
    transcriptText.lang = 'de';
    transcriptText.style.whiteSpace = 'pre-wrap';
    transcriptText.style.overflowWrap = 'anywhere';
    transcript.append(summary, transcriptText);
    let transcriptOpened = false;
    let checked = false;
    let playbackRateChanged = false;
    audio.addEventListener('ratechange', () => { playbackRateChanged ||= audio.playbackRate !== 1; });
    summary.addEventListener('click', () => { transcriptOpened ||= !transcript.open; });
    transcript.addEventListener('toggle', () => { transcriptOpened ||= transcript.open; });

    form.addEventListener('submit', event => {
      event.preventDefault();
      if (saveStarted) return;
      const answers = questions.map(({field}) => field.querySelector('input:checked')?.value);
      if (answers.includes(undefined)) {
        result.textContent = 'Answer every question before checking.';
        questions[answers.indexOf(undefined)].field.querySelector('input').focus();
        return;
      }
      let correct = 0;
      questions.forEach(({question, feedback}, index) => {
        const right = Number(answers[index]) === question.correct;
        correct += Number(right);
        const explanation = [right ? 'Correct.' : `Answer: ${question.options[question.correct]}.`, question.reason].filter(Boolean);
        feedback.textContent = explanation.join(' ');
        if (question.evidence) {
          const quote = element(doc, 'q', '', question.evidence);
          quote.lang = 'de';
          feedback.append(' Recording: ', quote);
        }
        feedback.hidden = false;
      });
      const sawTranscript = transcriptOpened || transcript.open;
      const mode = playedAudio(audio) ?
        (sawTranscript || playbackRateChanged || checked ? 'assisted_after_playback' : 'audio_played') :
        (sawTranscript ? 'transcript_without_playback' : 'answers_without_playback');
      const condition = {
        audio_played: 'Audio played before this check.',
        assisted_after_playback: 'Assisted practice after playback.',
        transcript_without_playback: 'Transcript practice without playback.',
        answers_without_playback: 'Answer practice. Play the recording to try a listening check.',
      }[mode];
      result.textContent = `${correct} of ${questions.length} correct. ${condition}`;
      checked = true;
      if (saveResult) {
        const selected = answers.map(Number);
        const signature = JSON.stringify([mode, selected]);
        if (signature === savedSignature) {
          pendingResult = null;
          saveButton.textContent = 'Result saved';
          saveButton.setAttribute('aria-disabled', 'true');
          saveButton.hidden = false;
          saveStatus.textContent = 'Saved to this lesson’s study evidence.';
          return;
        }
        const random = doc.defaultView.crypto.getRandomValues(new Uint8Array(16));
        const attemptId = Array.from(random, byte => byte.toString(16).padStart(2, '0')).join('');
        pendingResult = {attempt_id: attemptId, mode, answers: selected};
        saveButton.textContent = 'Save practice result';
        saveButton.removeAttribute('aria-disabled');
        saveButton.hidden = false;
        saveStatus.textContent = 'Save the score and practice condition for your tutor to use with history enabled.';
      }
    });
    card.append(form, transcript);
    if (groupByLevel) {
      let level = groups.get(studio.level);
      if (!level) {
        level = element(doc, 'section', 'lh-stack listening-level');
        level.id = studio.level;
        level.append(element(doc, 'h2', '', studio.level));
        groups.set(studio.level, level);
        root.append(level);
      }
      level.append(card);
    } else {
      root.append(card);
    }
  }

  if (validIds.size) host.append(root);
  function stop() {
    for (const audio of audioPlayers) audio.pause();
  }
  return {
    get size() { return validIds.size; },
    focus() {
      const heading = root.querySelector('.lh-listening-card h3');
      heading?.focus();
      heading?.scrollIntoView({block: 'start'});
    },
    stop,
    dispose() {
      stop();
      for (const audio of audioPlayers) {
        audio.removeAttribute('src');
        audio.load();
      }
      root.remove();
    },
  };
}
