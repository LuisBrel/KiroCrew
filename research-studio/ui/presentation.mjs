/**
 * Research Studio 0.4 — presentation-only building blocks.
 * No model calls, project writes, permissions, or readiness verdicts live here.
 * All interpolated external text is escaped. Icons are original inline SVG paths.
 */
export const VERSION = '0.5.1';
export const NATIVE_CHAT_WARNING = 'Native mentor chat may access local private files even after a simple greeting. There is no verified per-agent file isolation: Research Studio writes a deny for Claude built-in file, shell and web tools into each linked project folder, but no live host has confirmed that it holds. Public or synthetic prompts do not isolate local files. Use the Studio controls for private project work and approvals.';
export const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
})[char]);

const PATHS = {
  studio: '<path d="M4 5.5C7 4.5 9 5 12 7c3-2 5-2.5 8-1.5v14c-3-1-5-.5-8 1.5-3-2-5-2.5-8-1.5Z"/><path d="M12 7v14M7 9l2 1M15 10l2-1"/>',
  overview: '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
  guide: '<path d="m3 9 9-5 9 5-9 5-9-5ZM7 12v5c4 3 6 3 10 0v-5M21 9v7"/>',
  practice: '<path d="M5 20V4h14v16H5ZM9 8h6M9 12h3M9 16h6"/>',
  evidence: '<path d="M5 3h10l4 4v14H5ZM14 3v5h5M8 12h8M8 16h5"/>',
  documents: '<path d="M8 3h12v14H8ZM4 7v14h12M11 7h6M11 11h6"/>',
  methods: '<path d="M4 7h16M4 17h16M8 4v6M16 14v6"/><circle cx="8" cy="7" r="3"/><circle cx="16" cy="17" r="3"/>',
  experiments: '<path d="M9 3h6M10 3v7l-6 9c-.6 1 0 2 1 2h14c1 0 1.6-1 1-2l-6-9V3M8 15h8"/>',
  runs: '<path d="M20 9a8 8 0 1 0 0 6M20 3v6h-6"/><path d="m11 8 5 4-5 4Z"/>',
  manuscript: '<path d="M13 4H4v16h16v-9M9 15l1-4L18 3l3 3-8 8-4 1Z"/>',
  learning: '<path d="M4 20h16M7 16v-4M12 16V8M17 16V4"/>',
  improve: '<path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z"/>',
  library: '<path d="M4 4v16M9 4v16M14 4v16M18 4l3 16"/>',
  activity: '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
  data: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 4 16 4 16 0V5M4 12v7c0 4 16 4 16 0v-7"/>',
  search: '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  chevron: '<path d="m9 5 7 7-7 7"/>',
  plus: '<path d="M12 4v16M4 12h16"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  moon: '<path d="M20 14a8 8 0 0 1-10-10 8 8 0 1 0 10 10Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1 1M18 18l1 1M5 19l1-1M18 6l1-1"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9 8a3 3 0 1 1 5 3c-2 1-2 2-2 3M12 17h.01"/>',
  shield: '<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z"/><path d="m8 12 3 3 5-6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  focus: '<path d="M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5"/><circle cx="12" cy="12" r="3"/>',
  link: '<path d="m10 13 4-4M8 16l-1 1a4 4 0 0 1-6-6l5-5a4 4 0 0 1 6 0M16 8l1-1a4 4 0 0 1 6 6l-5 5a4 4 0 0 1-6 0" transform="translate(0 1) scale(.94)"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  warning: '<path d="m12 3 10 18H2L12 3ZM12 9v5M12 17h.01"/>',
  folder: '<path d="M3 7V4h7l2 3h9v13H3V7Z"/>',
};
export function icon(name, className = '') {
  return `<svg class="rs-icon ${escapeHTML(className)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${PATHS[name] || PATHS.studio}</svg>`;
}
export const GROUPS = [
  {title: 'Your workspace', views: ['overview', 'guide', 'practice', 'learning']},
  {title: 'The investigation', views: ['evidence', 'documents', 'methods', 'experiments', 'runs', 'manuscript']},
  {title: 'Studio', views: ['improve', 'library', 'activity', 'data']}
];
export const VIEW_META = {
  overview: ['Workspace', 'One clear next step. The whole investigation within reach.'],
  guide: ['Learn by doing', 'Build understanding through your own attempts, feedback, and revision.'],
  practice: ['Foundations & practice', 'Work on the prerequisite you need next, not an abstract readiness score.'],
  learning: ['Learning record', 'Separate assisted practice from what you have demonstrated yourself.'],
  evidence: ['Evidence', 'Connect every claim to material you actually inspected.'],
  documents: ['Documents & review', 'Preserve the passage, its provenance, and your interpretation.'],
  methods: ['Methods', 'Decide what would answer the question before interpreting a result.'],
  experiments: ['Experiments', 'Run bounded calculations. Preserve enough detail to reproduce them.'],
  runs: ['Research runs', 'Delegated work, explicit limits, and visible outcomes.'],
  manuscript: ['Manuscript', 'Make the argument. Keep the evidence attached.'],
  improve: ['Improve the harness', 'Propose, evaluate, approve, observe, and roll back.'],
  library: ['Reference library', 'A dated design review, not a list of installed integrations.'],
  activity: ['Activity & diagnostics', 'Inspect what changed and what still needs attention.'],
  data: ['Data & recovery', 'Keep your research portable, private, and recoverable.']
};
export const humanize = text => String(text || '').replace(/[_.-]/g, ' ').replace(/\b\w/g, x => x.toUpperCase());
export function readableDate(value) {
  if (value == null || value === '' || typeof value === 'boolean') return 'No date recorded';
  const d = new Date(value);
  if (!Number.isFinite(d.getTime())) return String(value || 'No date recorded');
  return new Intl.DateTimeFormat('en', {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'}).format(d);
}
export function statusTone(value) {
  const s = String(value).toLowerCase();
  if (['failed','blocked','interrupted','contradicted','wrong','retracted'].some(x => s === x)) return 'danger';
  if (['completed','accepted','acceptable','correct','finished'].includes(s)) return 'success';
  if (['running','queued','pausing','cancelling','paused','unresolved'].includes(s)) return 'warning';
  return 'neutral';
}

export function overview({project, snapshot, steps, records}) {
  const e = escapeHTML, p = project || {};
  const count = kind => Math.max(0, Number(snapshot.record_counts?.[kind] ?? (records(kind) || []).length) || 0);
  const totalSteps = Math.max(1, steps.length);
  const phase = Math.min(Math.max(0, Number(p.phase) || 0), totalSteps);
  const s = steps[Math.min(phase, totalSteps - 1)] || {title: 'Start your investigation', task: 'Begin with a clear question.'};
  const complete = phase >= steps.length;
  const jobs = records('job') || [];
  const active = jobs.filter(j => ['queued','running','pausing','cancelling'].includes(j.status));
  const uncertain = jobs.filter(j => j.status === 'interrupted' && j.resolution?.confirmed_stopped !== true);
  const events = (snapshot.events || []).slice(0,5);
  const go = (view, text, primary = false) => `<button type="button" class="rs-btn ${primary ? 'primary' : ''}" data-jump="${e(view)}">${e(text)}${icon('arrow')}</button>`;
  const tally = (n, label) => `${n} ${label}${n === 1 ? '' : 's'}`;
  const stages = [
    {title: 'Question & Sources', counts: [['document', 'document'], ['source', 'source']], links: [['documents', 'Documents'], ['evidence', 'Evidence']]},
    {title: 'Method & Design', counts: [['protocol', 'protocol'], ['investigation', 'investigation']], links: [['methods', 'Methods']]},
    {title: 'Experiments & Runs', counts: [['run', 'execution record'], ['job', 'research job']], links: [['experiments', 'Experiments'], ['runs', 'Research runs']]},
    {title: 'Manuscript', counts: [['manuscript', 'manuscript revision']], links: [['manuscript', 'Manuscript']]}
  ];
  const followUpJobs = [
    active.length && tally(active.length, 'active job'),
    uncertain.length && tally(uncertain.length, 'uncertain job')
  ].filter(Boolean).join(' · ');
  return `<div class="rs-stack">
    <section class="rs-card rs-overview-hero">
      <div class="rs-overview-copy"><div class="rs-kicker">The research workspace</div>
        <h2>Good questions.<br><em>Visible progress.</em></h2>
        <p>${complete ? 'Review your completed practice or inspect the evidence and work already recorded.' : `Your next checkpoint is <strong>${e(s.title.toLowerCase())}</strong>. Work through it yourself, or inspect the evidence and work already recorded.`}</p>
        <div class="rs-row">${go('guide', complete ? 'Review your practice' : 'Continue learning', true)}${go('runs', 'Inspect research runs')}</div>
      </div>
      <div class="rs-compass" aria-label="${phase} of ${totalSteps} guided checkpoints completed">
        <div class="rs-compass-ring" style="--rs-progress:${phase / totalSteps * 100}%"><div><strong>${phase}<small>/${totalSteps}</small></strong><span>guided checkpoints</span></div></div>
        <p>Practice recorded.<br>Not a competence score.</p>
      </div>
    </section>
    <section class="rs-card rs-investigation-flow">
      <h2>Investigation flow &amp; follow-up</h2>
      ${uncertain.length ? `<div class="rs-banner rs-error" role="status">${icon('warning')}<div><strong>Execution needs your review.</strong> ${uncertain.length} interrupted run(s) have no recorded resolution. Do not assume remote work stopped. ${go('runs', 'Inspect uncertainty')}</div></div>` : ''}
      <ol class="rs-investigation-stages">
        ${stages.map(({title, counts, links}) => `<li>
          <h3>${e(title)}</h3>
          <p class="rs-small rs-muted">${counts.map(([kind, label]) => tally(count(kind), label)).join(' · ')}</p>
          <div class="rs-row">${links.map(([view, label]) => go(view, label)).join('')}</div>
        </li>`).join('')}
      </ol>
      <div class="rs-follow-up rs-row rs-between">
        <div>
          <h3>Next follow-up</h3>
          <p>${complete ? 'Guided checkpoints complete.' : `Next checkpoint · <strong>${e(s.title)}</strong>`}</p>
          ${followUpJobs ? `<p class="rs-small rs-muted">${followUpJobs}</p>` : ''}
          ${count('job') > jobs.length ? `<p class="rs-small rs-muted">Job statuses shown for the latest ${jobs.length} of ${count('job')} jobs.</p>` : ''}
        </div>
        ${go('practice', 'Review prerequisites')}
      </div>
    </section>
    <section class="rs-metrics" aria-label="Research record counts">
      ${[['source','Source records','evidence'],['run','Execution records','experiments'],['claim','Claims to evaluate','evidence'],['manuscript','Manuscript revisions','manuscript']].map(([kind,title,v]) => `<button type="button" class="rs-card rs-metric rs-metric-link" data-jump="${v}"><span class="rs-row rs-between"><span class="rs-small rs-muted">${title}</span>${icon(v)}</span><strong>${count(kind)}</strong><span class="rs-small rs-muted">Open records ${icon('arrow')}</span></button>`).join('')}
    </section>
    <div class="rs-two"><section class="rs-card"><div class="rs-section-heading">${icon('guide')}<h2>A method, not a shortcut</h2></div>
      <div class="rs-next-step"><span class="rs-stage-number">${String(Math.min(p.phase + 1,12)).padStart(2,'0')}</span><div><h3>${e(s.title)}</h3><p>${e(s.task)}</p></div></div>
      <div class="rs-row">${go('guide', complete ? 'Review final checkpoint' : 'Open this checkpoint')}${go('practice','Build a prerequisite')}</div>
      <div class="rs-inline-note">${icon('shield')}Agent outputs never award independent learning credit.</div>
    </section><section class="rs-card"><div class="rs-row rs-between"><div class="rs-section-heading">${icon('activity')}<h2>Recent activity</h2></div><span class="rs-badge">${active.length} active run(s)</span></div>
      ${events.length ? `<ol class="rs-timeline">${events.map(ev=>`<li><span class="rs-timeline-dot"></span><div><strong>${e(humanize(ev.action))}</strong><time class="rs-small rs-muted" datetime="${e(ev.at)}">${e(readableDate(ev.at))} · ${e(ev.actor)}</time></div></li>`).join('')}</ol>` : '<div class="rs-empty">Your decisions and work will appear here.</div>'}
      ${go('activity','Open the activity record')}
    </section></div>
  </div>`;
}

/** A deliberately small safe reading renderer. Never interprets raw HTML, links,
 * images or scripts from a source. Plain scientific text is preserved. */
export function readingMarkup(text) {
  const e = escapeHTML;
  let code = false;
  return String(text || '').split('\n').map(line => {
    if (line.startsWith('```')) {code = !code; return code ? '<pre class="rs-reading-code"><code>' : '</code></pre>';}
    if (code) return e(line) + '\n';
    const heading = /^(#{1,6})\s+(.+)$/.exec(line);
    if (heading) return `<h${Math.min(heading[1].length + 2, 6)}>${e(heading[2])}</h${Math.min(heading[1].length + 2, 6)}>`;
    if (/^[-*]\s+/.test(line)) return `<p class="rs-reading-item">${e(line.slice(2))}</p>`;
    if (!line.trim()) return '<div class="rs-reading-gap"></div>';
    return `<div>${e(line).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/`([^`]+)`/g,'<code>$1</code>')}</div>`;
  }).join('') + (code ? '</code></pre>' : '');
}

export const PREF_KEY = 'research-studio:ui:v1';
export function readPreferences(storage) {
  const fallback = {appearance: 'auto', focus: false};
  try {
    const p = JSON.parse(storage?.getItem(PREF_KEY) || 'null');
    return p && typeof p === 'object' ? {appearance: ['auto','light','dark'].includes(p.appearance) ? p.appearance : 'auto', focus: p.focus === true} : fallback;
  } catch {return fallback;}
}
export function writePreferences(storage, value) {
  try {storage?.setItem(PREF_KEY, JSON.stringify({appearance: value.appearance, focus: value.focus === true})); return !!storage;} catch {return false;}
}

/**
 * Tutorial text: the ONE source for the guided tour, How it works, field help and tooltips.
 * tools/tutorial_doc.py renders the reference half of docs/TUTORIAL.md from the JSON between
 * the two markers, and tests/test_tutorial.py fails when the document drifts from it.
 * Keep the block strict JSON (double quotes, no comments, no trailing commas).
 */
export const TUTORIAL = /* TUTORIAL-JSON-BEGIN */{
 "version": 1,
 "tour": [
  {
   "id": "question",
   "title": "Start with one answerable question",
   "body": "Create a small test project. Name the study, write the question and choose the method closest to the work you want to do. You can practise without a model.",
   "note": "Example: How does sample size affect the variability of sample means?",
   "where": "Where: ＋ New project in the sidebar, or Create your first project on the welcome page.",
   "view": "overview",
   "cta": "Open workspace"
  },
  {
   "id": "attempt",
   "title": "Make your own first attempt",
   "body": "In Learn by doing, read the current checkpoint and write your reasoning. Save my attempt creates a research record; typing alone does not.",
   "note": "Then run a structural check or prepare a mentor review. A structural check checks record shape, not scientific correctness.",
   "where": "Where: Learn by doing in the sidebar, then the Your attempt card.",
   "view": "guide",
   "cta": "Open Learn by doing"
  },
  {
   "id": "evidence",
   "title": "Keep sources and support distinct",
   "body": "Add source identity in Evidence. If you have permission to import a document, use Documents & review to inspect passages. Record why the evidence supports or challenges a claim.",
   "note": "A source entry or an imported file does not mean the source has been read or the claim verified.",
   "where": "Where: Evidence and Documents & review, under The investigation in the sidebar.",
   "view": "evidence",
   "cta": "Open Evidence"
  },
  {
   "id": "method",
   "title": "Choose a method before running it",
   "body": "Read the relevant method, decide what you will measure and review the experiment inputs. Start with the fixed sampling or Iris study when practising.",
   "note": "Opening a form only prepares work. A run starts only after you review and approve its exact plan.",
   "where": "Where: Methods and Experiments in the sidebar. Every plan opens an approval dialog before anything runs.",
   "view": "experiments",
   "cta": "Open Experiments"
  },
  {
   "id": "outcome",
   "title": "Review the outcome and its limits",
   "body": "Research runs shows completed, failed and uncertain work. Inspect the actual records before using a result. A cancellation request is not proof that execution stopped.",
   "note": "For model work, choose a currently advertised model and a small call, time and output budget. Availability in the list is not proof that its provider is ready.",
   "where": "Where: Research runs in the sidebar. Pause, Resume and Cancel sit on each run card.",
   "view": "runs",
   "cta": "Open Research runs"
  },
  {
   "id": "write",
   "title": "Write, save and preserve your work",
   "body": "Draft a manuscript section, link the inspected evidence, explain limitations and save the revision. Export when you are ready to keep or share a copy.",
   "note": "Before closing or reloading, save your work or export Unsaved drafts. A draft recovery file is different from a project export or a full backup.",
   "where": "Where: Manuscript in the sidebar. Save section revision keeps the text; Export research bundle downloads a copy.",
   "view": "manuscript",
   "cta": "Open Manuscript"
  }
 ],
 "howItWorks": [
  {
   "title": "Create a project and frame the question",
   "body": "Choose a method pack and write what you want to find out. Editing the question later makes affected reviews and approvals stale."
  },
  {
   "title": "Choose how you will work",
   "body": "Learn by doing asks you to write and revise your own attempt. Assisted and autonomous modes can produce provisional agent work; they do not award learning credit."
  },
  {
   "title": "Gather and inspect evidence",
   "body": "Add a bibliographic source in Evidence. Import a document only when you have rights to use it, then inspect exact passages and record what they do or do not support."
  },
  {
   "title": "Pick a method and make an attempt",
   "body": "Methods explain procedures. In Learn by doing, read the checkpoint, save your reasoning, request a structural or mentor review, revise and explicitly advance."
  },
  {
   "title": "Approve any run and inspect its result",
   "body": "Experiments and research runs show exact inputs, model, time and call limits before they start. Choose a model advertised by KiroCrew, approve the plan, then inspect Runs for completed, failed or uncertain work. Cancellation must be confirmed there."
  },
  {
   "title": "Explain limits, write and preserve",
   "body": "Link claims to inspected evidence and run records. Draft a manuscript, review its limitations, save a revision and export only when you choose. Exports and backups have different purposes."
  }
 ],
 "fieldHelp": {
  "title": "Use a short name you can recognise in the project picker. This is separate from the research question.",
  "question": "Ask one answerable question. Say what you will compare or measure. Changing it later makes affected reviews and approvals stale.",
  "method": "Choose the procedure that fits your question. The method pack supplies guidance; choosing it does not run an experiment.",
  "model": "Choose an exact model currently advertised by KiroCrew. Auto lets Kiro choose per task; it is not the host default. This selection does not test access or start a model call.",
  "max_calls": "The maximum number of model calls allowed by this plan. Start small; the plan may finish before using them all.",
  "seconds": "The elapsed-time ceiling in seconds. Review the final plan for the actual allowed limits.",
  "tokens": "The output-token ceiling for each model call. Longer output can take more time; this is not an input-context limit or a quality score.",
  "model_standalone": "The standalone controller offers Auto only and cannot list KiroCrew models. Auto lets Kiro choose per task; it is not the host default. Open the app in KiroCrew to choose an advertised model. This selection does not start a call."
 },
 "tips": {
  "project-select": {
   "control": "Projects picker (sidebar)",
   "text": "Switch between your saved projects. Unsaved text in this tab is kept per project; nothing is copied between projects."
  },
  "edit-project": {
   "control": "Edit project details (sidebar)",
   "text": "Rename the project or revise its research question. A changed question makes affected reviews and approvals stale; earlier records stay in history."
  },
  "jump": {
   "control": "Jump to (magnifier, sidebar and top bar)",
   "text": "Search views and project names, then go there. Shortcut: Alt+/. Searching never changes a record."
  },
  "theme": {
   "control": "Appearance (sidebar)",
   "text": "Switch between light and dark. To follow the system or KiroCrew appearance again, use How it works."
  },
  "help": {
   "control": "How it works and the help icon",
   "text": "Open How it works: the six-step path, the guided tour, keyboard shortcuts and what happens to unsaved text."
  },
  "navigation": {
   "control": "Menu button (narrow screens)",
   "text": "Show or hide the project picker and the list of views. Escape closes it."
  },
  "review-drafts": {
   "control": "Unsaved drafts (top bar)",
   "text": "Text you typed but have not saved. Review it, download a private copy or discard it. Drafts last only while this tab stays open."
  },
  "focus": {
   "control": "Focus mode (top bar)",
   "text": "Hide the side panels to concentrate on the current task. Your mode, drafts and approvals do not change."
  },
  "mode-select": {
   "control": "Working mode (page header)",
   "text": "Learn by doing: you write and revise your own attempts. Assisted and Autonomous: agents can draft work, which never earns learning credit. Changing mode does not start or stop a run."
  },
  "tour-skip": {
   "control": "Skip tour (tour banner and tour dialog)",
   "text": "Hide the tour invitation. Start it again at any time from How it works."
  },
  "lesson": {
   "control": "Read the explanation (Learn by doing)",
   "text": "Show the explanation for this checkpoint. Reading it is recorded as assistance."
  },
  "hint": {
   "control": "Give me one small step (Learn by doing)",
   "text": "Show one small next step. Hints are recorded as assistance, so they never count as independent work."
  },
  "example": {
   "control": "Study a worked example (Learn by doing)",
   "text": "Show a worked example of a similar task. Recorded as assistance."
  },
  "structural": {
   "control": "Run structural check (Learn by doing)",
   "text": "Check that your saved attempt has the expected parts. It checks structure only, not whether the reasoning is right."
  },
  "model-feedback": {
   "control": "Ask the mentor to evaluate (Learn by doing)",
   "text": "Prepare a model review of your saved attempt. You choose the model and limits, then approve the exact plan before any call. Feedback is provisional."
  },
  "external-feedback": {
   "control": "Record an external review (Learn by doing)",
   "text": "Record feedback a person gave you against this checkpoint's criteria, with their name or role."
  },
  "metadata-plan": {
   "control": "Search Crossref metadata (Evidence)",
   "text": "Plan a Crossref metadata search. It is off unless the operator sets RESEARCH_STUDIO_ALLOW_CROSSREF=1 before start, and then runs only after you approve the exact plan. It returns metadata, not full texts."
  },
  "new-claim": {
   "control": "Link a claim to evidence (Evidence)",
   "text": "Write a claim and select the sources and runs that bear on it. Linking a record does not mean it supports the claim."
  },
  "source-status": {
   "control": "Record correction / retraction status (Evidence)",
   "text": "Record that a source was corrected or retracted. Older versions are kept; later learning gates and approvals become stale."
  },
  "triage": {
   "control": "Request evidence triage (Evidence)",
   "text": "Plan one bounded model call that judges whether the linked evidence supports, contradicts or is insufficient for this claim. You approve the plan first."
  },
  "screen": {
   "control": "Record a screening decision (Documents & review)",
   "text": "Record whether a source meets the reviewed protocol's inclusion criteria. Decisions become stale when the protocol changes."
  },
  "support": {
   "control": "Review claim support (Documents & review)",
   "text": "Record your own judgment of whether an exact passage supports a claim. The app never infers support for you."
  },
  "investigation": {
   "control": "Record a non-computational investigation (Methods)",
   "text": "Record a proof, screening record, qualitative analysis or replication observation that needs no computation."
  },
  "capability": {
   "control": "Create a capability request (Methods)",
   "text": "Ask for a tool, dataset, expert review or resource you are missing. Nothing is installed or bought automatically."
  },
  "iris-plan": {
   "control": "Plan the Iris study (Experiments)",
   "text": "Plan the fixed Iris reproducibility study on real historical data. The plan shows the exact inputs; nothing runs until you approve it."
  },
  "docker": {
   "control": "Prepare a container experiment (Experiments)",
   "text": "Prepare your own Python code for a local Docker image with no network and strict limits. Needs Docker and a reviewed image ID; it never falls back to running code in the gateway."
  },
  "campaign-plan": {
   "control": "Plan an evidence-producing campaign (Research runs)",
   "text": "Plan an investigation that searches, synthesises and criticises within fixed call, time and round limits. Available in Autonomous mode."
  },
  "research-plan": {
   "control": "Plan a synthesis workflow (Research runs)",
   "text": "Plan a bounded model workflow with a call budget and time limit. You approve the exact plan before it starts. Available in Autonomous mode."
  },
  "control:pause": {
   "control": "Pause after current step (run card)",
   "text": "Ask the run to pause at the next safe step boundary. The step in progress finishes first."
  },
  "control:resume": {
   "control": "Resume approved run (run card)",
   "text": "Continue a paused run within the limits you already approved."
  },
  "control:cancel": {
   "control": "Cancel (run card)",
   "text": "Request a stop. Until the run reports that it stopped, treat it as uncertain and check Research runs."
  },
  "resolve": {
   "control": "Resolve uncertain execution (run card)",
   "text": "Record that you checked an interrupted run and confirmed it is no longer executing. The app cannot probe the remote process for you."
  },
  "write-plan": {
   "control": "Request an evidence-linked draft (Manuscript)",
   "text": "Ask a model for a provisional draft of one section from approved evidence. It is recorded as assistance and never adopted automatically."
  },
  "validate": {
   "control": "Check provenance links (Manuscript)",
   "text": "Check that the claims and runs your sections cite exist and are current. It does not judge the writing."
  },
  "preview-writing": {
   "control": "Preview this draft (Manuscript)",
   "text": "Show the unsaved section text as it will read. Previewing does not save or publish anything."
  },
  "export": {
   "control": "Export research bundle (Manuscript and Data & recovery)",
   "text": "Download a research bundle with the manuscript, records and reproducibility files. Learner records and full-text passages are left out."
  },
  "private-export": {
   "control": "Export private archive (Manuscript and Data & recovery)",
   "text": "Download a private archive that also holds learner records and passages. Keep it private; it is not a full backup."
  },
  "html-export": {
   "control": "Export safe HTML manuscript (Data & recovery)",
   "text": "Download the manuscript as escaped, script-free HTML for reading or printing."
  },
  "venue": {
   "control": "Record a venue checklist (Manuscript)",
   "text": "Record a venue's scope, review, fees and AI policy from its official pages. Nothing is submitted."
  },
  "adopt": {
   "control": "Review and adopt this draft (Manuscript)",
   "text": "Review a model draft and, if you accept it, save it as a new section revision with your reasons."
  },
  "transfer": {
   "control": "Record an independent-task review (Foundations & practice)",
   "text": "Record a reviewed attempt at an unseen task. Conditions are self-declared; the app does not certify competence."
  },
  "portfolio": {
   "control": "Review practice across my projects (Foundations & practice)",
   "text": "Summarise practice outcomes across projects. It reports observations, not a readiness score."
  },
  "practice-hint": {
   "control": "Request a hint (Foundations & practice)",
   "text": "Show a hint for this practice task. It is recorded as assistance."
  },
  "practice-solution": {
   "control": "Show solution; record assistance (Foundations & practice)",
   "text": "Reveal the worked solution. The task is then recorded as assisted."
  },
  "withdraw-practice": {
   "control": "Withdraw this task (Foundations & practice)",
   "text": "Withdraw the current practice task without an outcome. It stays in your history."
  },
  "candidate": {
   "control": "Write a candidate (Improve the harness)",
   "text": "Write your own evidence-triage prompt, linked to the failures it should fix. Saving it does not deploy it."
  },
  "improve-plan": {
   "control": "Ask for a candidate (Improve the harness)",
   "text": "Plan one model call that proposes a candidate prompt from recorded failures. It cannot change the active prompt."
  },
  "rollback": {
   "control": "Roll back active candidate (Improve the harness)",
   "text": "Restore the previous evidence-triage prompt for this project, with a recorded reason."
  },
  "evaluate": {
   "control": "Plan a repeated baseline/candidate evaluation (Improve the harness)",
   "text": "Plan a repeated comparison of the baseline and this candidate on public and independent challenge cases."
  },
  "promote": {
   "control": "Review promotion (Improve the harness)",
   "text": "Review this exact candidate and approve it as a canary for this project only."
  },
  "suite": {
   "control": "Create a challenge suite (Improve the harness)",
   "text": "Freeze an operator-authored set of independent challenge cases before any comparison uses it."
  },
  "health": {
   "control": "Refresh health checks (Activity & diagnostics)",
   "text": "Re-read the controller's health checks. It changes nothing."
  },
  "import": {
   "control": "Import a private archive (Activity and Data & recovery)",
   "text": "Import a private project archive as inert history. No approvals, active jobs or learning credit are restored."
  },
  "note": {
   "control": "Record a reflection or next action / Add a note",
   "text": "Record a research decision, reflection, setback or next action."
  },
  "archive-project": {
   "control": "Archive this project (Data & recovery)",
   "text": "Make the project read-only and hide it from active work. You can restore it later."
  },
  "restore-project": {
   "control": "Restore archived project (Data & recovery)",
   "text": "Make an archived project editable again."
  },
  "delete-preview": {
   "control": "Preview permanent erasure (Data & recovery)",
   "text": "Show exactly what permanent erasure would delete. Nothing is deleted until you confirm with the exact title."
  },
  "retention": {
   "control": "Preview archived projects older than 90 days (Data & recovery)",
   "text": "List archived projects past the 90-day retention window. It is a preview; nothing is deleted."
  },
  "adopt-archive": {
   "control": "Adopt selected historical records (Data & recovery)",
   "text": "Copy chosen imported records into this project as history. They grant no approvals or learning credit."
  }
 },
 "ui": {
  "invite_title": "New here? Take the six-step guided tour.",
  "invite_body": "It shows where each part of a first research project lives. The tour never saves records or starts a run.",
  "invite_start": "Take the guided tour",
  "paused_title": "Guided tour paused at step {step} of {total}.",
  "paused_body": "Pick up where you left off, or end the tour. How it works can restart it at any time.",
  "resume": "Resume the tour",
  "end": "End the tour",
  "skip": "Skip tour",
  "help_resume": "Resume the tour at step {step} of {total}",
  "dialog_note": "This walkthrough does not save records or start runs. Close keeps your place; resume from the banner or How it works.",
  "skipped_toast": "Tour hidden. Start it again at any time from How it works.",
  "done_toast": "Tour finished. Reopen it at any time from How it works."
 }
}/* TUTORIAL-JSON-END */;

/** Tour progress is the only tutorial state kept, and it holds no research text: a status
 * and a step index. The app supplies browser storage when available. */
export const TOUR_KEY = 'research-studio:tour:v1';
const TOUR_STATUSES = ['new', 'active', 'skipped', 'done'];
export function readTourState(storage, total = TUTORIAL.tour.length) {
  const fallback = {status: 'new', step: 0};
  try {
    const t = JSON.parse(storage?.getItem(TOUR_KEY) || 'null');
    if (!t || typeof t !== 'object' || !TOUR_STATUSES.includes(t.status)) return fallback;
    const step = Number.isInteger(t.step) ? Math.min(Math.max(t.step, 0), total - 1) : 0;
    return {status: t.status, step};
  } catch {return fallback;}
}
export function writeTourState(storage, value) {
  try {storage?.setItem(TOUR_KEY, JSON.stringify({status: value.status, step: value.step})); return !!storage;} catch {return false;}
}
/** Pure transition function; the UI and tests/test_tutorial.py share it.
 * start: restart at step 1. resume: reopen at the saved step. next/back: move, and next on
 * the last step finishes. goto: keep the place while the learner opens that step's view.
 * skip: hide the invitation for good (How it works can still start the tour). */
export function tourReducer(state, event, total = TUTORIAL.tour.length) {
  const step = Math.min(Math.max(Number.isInteger(state?.step) ? state.step : 0, 0), total - 1);
  switch (event) {
    case 'start': return {status: 'active', step: 0};
    case 'resume': return {status: 'active', step};
    case 'next': return step >= total - 1 ? {status: 'done', step} : {status: 'active', step: step + 1};
    case 'back': return {status: 'active', step: Math.max(0, step - 1)};
    case 'goto': return {status: 'active', step};
    case 'skip': return {status: 'skipped', step};
    case 'finish': return {status: 'done', step};
    default: return {status: TOUR_STATUSES.includes(state?.status) ? state.status : 'new', step};
  }
}
/** Fill {step}/{total} placeholders in a TUTORIAL.ui string. */
export function tourText(key, values = {}) {
  return String(TUTORIAL.ui[key] || '').replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? ''));
}
