// Syntea course harvest for Learning Hub, run inside Ego Lite with `ego-browser nodejs`.
//
// Driven by pipeline/syntea_course.py (one short ego-browser call per step); it can also be imported by
// hand:   const h = await import("file:///<abs>/pipeline/syntea_harvest.mjs");
//
// Every long job runs as a background promise inside the Syntea page (page.evaluate has a 15 s limit),
// keeps its state on window.__SH, and is polled with status(). Nothing here clicks through the UI except
// sending "Open Trainer Hub" once so the page makes an authorised request we can read the token from.
//
// Endpoints (observed 2026-12-09, tenant iu):
//   GET  trainerservice/private/v2/availability/<code>?tenant=iu          units -> cycles (quiz availability)
//   POST trainerservice/private/v2/cycle-quiz/questions?tenant=iu         {course_id, unit_id, cycle_id, quiz_id, round, total_rounds, questions:[{type: ssq|msq|oeq, count, difficulty}]}
//   POST trainerservice/private/v2/mock-exam/questions?tenant=iu          {course_id} -> {exam_id, questions[20]}
//   POST trainerservice/private/v2/mock-exam/exams/<exam_id>/grade?tenant=iu  {answers:[{question_id, selected_index}|{question_id, student_answer}]}
//   GET  trainerservice/private/v2/mock-exam/attempts/<attempt_id>?tenant=iu  graded results incl. correct_answer + feedback
//   GET  contentservice/private/courseware?course=<code>                  File Finder listing (modules -> files[fileurl])
//   GET  contentservice/private/courseware/file?file_url=<url>&course=<code>  file bytes (413 for very large files)
//   GET  contentservice/private/courseware/script?course=<code>           signed URL of the course book PDF
//   GET  radiocontentservice/v1?course_id=<code>, /episodes/<code>, /v1/transcript/<fileId>  Radio Syntea
//
// Side effects on the student's Syntea account: cycle-quiz questions are only DRAWN (never submitted, so
// exam admission / PZ is untouched); every graded mock exam is a real attempt in the account history.

export const API = "https://api-syntea.iu.de";
export const FAIL_TEXT = "I am not sure; I would need to look up the exact formula and I am omitting the steps.";

/** Resume (or create) the harvest TaskSpace and return {task, page} on syntea.com, logged in. */
export async function connect({spaceId = null, name = "syntea harvest"} = {}) {
  const entry = spaceId == null ? undefined : (await listTaskSpaces()).find((s) => s.id === spaceId);
  const task = !entry
    ? await taskSpace(name)
    : entry.ownership === "user" ? await claimTaskSpace(spaceId)
      : entry.ownership === "agentDelegatedToUser" ? await takeOverTaskSpace(spaceId)
        : await taskSpace(spaceId);
  const page = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
  if (!/syntea\.com/.test(await page.url())) await page.goto("https://syntea.com/", {timeout: 60000});
  const ready = await page.waitForSelector('textarea[name="chatInputBar"]', {state: "visible", timeout: 30000})
    .then(() => true).catch(() => false);
  if (!ready) return {task, page, loggedIn: false};
  await installEngine(page);
  return {task, page, loggedIn: true};
}

/** The course currently selected in Syntea (header text). The harvest refuses to run for another course. */
export async function activeCourse(page) {
  return page.evaluate(() => (document.querySelector('[aria-label="Course header"]')?.innerText || "").trim());
}

/** Capture the bearer token: hook fetch, then ask Syntea to open the Trainer Hub once if needed. */
export async function ensureAuth(page) {
  if (await page.evaluate(() => !!window.__SH?.auth)) return true;
  await page.fill('textarea[name="chatInputBar"]', "Open Trainer Hub");
  await page.press('textarea[name="chatInputBar"]', "Enter");
  return page.waitForFunction(() => !!window.__SH?.auth, undefined, {timeout: 45000}).then(() => true).catch(() => false);
}

async function installEngine(page) {
  await page.evaluate(() => {
    if (window.__SH) return;
    const SH = window.__SH = {auth: null, jobs: {}, data: {cycle: {byId: {}, stats: {}, cycles: []}, mock: {byId: {}, draws: 0, zero: 0, log: []},
      keys: {}, probes: {}, attempts: [], radio: null}};
    const orig = window.fetch;
    window.fetch = async function (input, init) {
      const h = init && init.headers;
      const a = h && (h.Authorization || h.authorization || (typeof h.get === "function" && h.get("authorization")));
      if (a && /^Bearer /.test(a)) SH.auth = a;
      return orig.apply(this, arguments);
    };
  });
}

/** Load what an earlier harvest already knows (answer keys, probe tiers, pool ids) so grading only fills
 *  gaps. Pool entries are stubs {id, choice}: they let grading see which questions exist; save() never
 *  writes a stub back to disk (a stub has no question text). */
export async function preload(page, {keys = [], probes = {}, pool = []} = {}) {
  for (let i = 0; i < pool.length; i += 400) {
    await page.evaluate((chunk) => {
      const M = window.__SH.data.mock.byId;
      for (const p of chunk) M[p.id] ||= {id: p.id, options: p.choice ? ["(choice)"] : null, appearances: 0, source_modes: ["known"], stub: true};
    }, pool.slice(i, i + 400));
  }
  for (let i = 0; i < keys.length; i += 150) {
    await page.evaluate((chunk) => { for (const k of chunk) window.__SH.data.keys[k.id] ||= k; }, keys.slice(i, i + 150));
  }
  const ids = Object.keys(probes);
  for (let i = 0; i < ids.length; i += 100) {
    await page.evaluate((part) => { for (const [id, list] of part) window.__SH.data.probes[id] ||= list; },
      ids.slice(i, i + 100).map((id) => [id, probes[id]]));
  }
}

/** Start one background job: structure | cycle | mock | grade | radio. Returns immediately. */
export async function startJob(page, job, opts = {}) {
  return page.evaluate(({job, opts, FAIL_TEXT, API}) => {
    const SH = window.__SH;
    if (SH.jobs[job]?.status === "running") return {job, status: "already-running"};
    const J = SH.jobs[job] = {status: "running", startedAt: Date.now(), progress: {}, errors: []};
    const code = opts.code;
    const H = () => ({Authorization: SH.auth, "Content-Type": "application/json"});
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const req = async (path, init = {}, tries = 4) => {
      for (let i = 0; i < tries; i++) {
        try {
          const r = await fetch(`${API}${path}`, {...init, headers: {...H(), ...(init.headers || {})}});
          if (r.status === 429 || r.status >= 500) { await sleep(2500 * (i + 1)); continue; }
          if (!r.ok) throw new Error(`${path.split("?")[0]} -> HTTP ${r.status}`);
          return await r.json();
        } catch (e) {
          if (i === tries - 1) throw e;
          await sleep(2500 * (i + 1));
        }
      }
      throw new Error(`${path.split("?")[0]} -> gave up`);
    };
    const finish = (fn) => fn().then(() => { J.status = "done"; }, (e) => { J.status = "error"; J.errors.push(String(e).slice(0, 300)); })
      .finally(() => { J.finishedAt = Date.now(); });
    const addQuestion = (store, q, mode, extra = {}) => {
      let e = store[q.id];
      const isNew = !e;
      if (!e) e = store[q.id] = {...q, ...extra, appearances: 0, source_modes: [mode]};
      e.appearances++;
      return isNew;
    };

    const structure = async () => {
      const av = await req(`/trainerservice/private/v2/availability/${encodeURIComponent(code)}?tenant=iu`, {method: "GET"});
      const cycles = [];
      (av.units || []).forEach((u, ui) => (u.cycles || []).forEach((c, ci) => cycles.push({unit_id: u.unit_id, cycle_id: c.cycle_id,
        unit_index: ui + 1, cycle_index: ci + 1, served: !!c.cycle_quiz?.served_to_students, status: c.cycle_quiz?.status})));
      SH.data.cycle.cycles = cycles;
      SH.data.mockAvailability = av.mock_exam || null;
      J.progress = {units: (av.units || []).length, cycles: cycles.length};
    };

    // Cycle quizzes: ask for far more than a real quiz so one draw returns the cycle's pool, repeat until
    // `zeroStreak` draws in a row add nothing, then run `randomChecks` real-sized random quizzes per cycle.
    const cycle = async () => {
      if (!SH.data.cycle.cycles.length) await structure();
      const {minDraws = 20, zeroStreak = 19, maxDraws = 250, randomChecks = 10} = opts;
      const mk = (t, d, c) => ({type: t, count: c, difficulty: d});
      const BIG = ["easy", "medium", "hard"].flatMap((d) => [mk("ssq", d, 30), mk("msq", d, 10), mk("oeq", d, 10)]);
      const rnd = (n) => 1 + Math.floor(Math.random() * n);
      for (const cy of SH.data.cycle.cycles) {
        const key = `${cy.unit_index}.${cy.cycle_index}`;
        const st = SH.data.cycle.stats[key] = {draws: 0, unique: 0, zero: 0, randomDraws: 0, randomNew: 0};
        J.progress = {current: key, cycles: SH.data.cycle.cycles.length, unique: Object.keys(SH.data.cycle.byId).length};
        const draw = async (questions, total = 1) => {
          const body = {course_id: code, unit_id: cy.unit_id, cycle_id: cy.cycle_id, quiz_id: crypto.randomUUID(),
            round: rnd(total), total_rounds: total, questions};
          const d = await req("/trainerservice/private/v2/cycle-quiz/questions?tenant=iu", {method: "POST", body: JSON.stringify(body)});
          let fresh = 0;
          for (const q of d.questions || []) if (addQuestion(SH.data.cycle.byId, q, "cycle_quiz", {unit_index: cy.unit_index, cycle_index: cy.cycle_index})) fresh++;
          return fresh;
        };
        while (st.draws < maxDraws && (st.draws < minDraws || st.zero < zeroStreak)) {
          const fresh = await draw(BIG);
          st.draws++; st.unique += fresh; st.zero = fresh ? 0 : st.zero + 1;
          await sleep(120);
        }
        for (let i = 0; i < randomChecks; i++) {
          const total = rnd(4);
          const fresh = await draw([mk("ssq", "easy", rnd(4)), mk("ssq", "medium", rnd(4)), mk("ssq", "hard", rnd(3)),
            mk("oeq", ["easy", "medium", "hard"][rnd(3) - 1], rnd(2))], total);
          st.randomDraws++; st.randomNew += fresh; st.unique += fresh;
          await sleep(100);
        }
      }
      J.progress = {done: true, unique: Object.keys(SH.data.cycle.byId).length};
    };

    // Mock exams: draw whole papers until `zeroStreak` papers in a row add no new question.
    const mock = async () => {
      const {zeroStreak = 40, maxDraws = 2000} = opts;
      const M = SH.data.mock;
      while (M.draws < maxDraws && M.zero < zeroStreak) {
        const d = await req("/trainerservice/private/v2/mock-exam/questions?tenant=iu", {method: "POST", body: JSON.stringify({course_id: code})});
        let fresh = 0;
        for (const q of d.questions || []) if (addQuestion(M.byId, q, "mock_exam")) fresh++;
        M.draws++; M.zero = fresh ? 0 : M.zero + 1;
        if (M.draws % 10 === 0) M.log.push([M.draws, Object.keys(M.byId).length, fresh]);
        J.progress = {draws: M.draws, unique: Object.keys(M.byId).length, zeroStreak: M.zero};
        await sleep(120);
      }
    };

    // Grading: submit only papers that teach us something - an unkeyed question (answered as a non-answer,
    // which also returns the "fail" feedback) or an open question still missing a partial / full probe.
    const grade = async () => {
      const {tiers = ["tier_0_fail", "tier_1_partial", "tier_2_full"], maxGraded = 1000, maxIdleDraws = 600} = opts;
      const K = SH.data.keys, P = SH.data.probes, M = SH.data.mock;
      const pool = () => new Set([...Object.keys(M.byId), ...Object.keys(SH.data.cycle.byId)]);
      const partialOf = (m) => { const s = String(m).split(/(?<=[.!?])\s+/).filter(Boolean);
        return s.length >= 2 ? s.slice(0, Math.ceil(s.length / 2)).join(" ") : String(m).split(/\s+/).slice(0, Math.max(6, Math.floor(String(m).split(/\s+/).length / 2))).join(" "); };
      const hasTier = (id, t) => (P[id] || []).some((p) => p.tier === t) || (t === "tier_0_fail" && (K[id]?.feedback || []).length > 0);
      const isChoice = (q) => Array.isArray(q?.options) && q.options.length > 0;
      const needs = (q) => {
        if (!K[q.id]) return "tier_0_fail";
        if (isChoice(q)) return null;
        return tiers.find((t) => t !== "tier_0_fail" && !hasTier(q.id, t)) || null;
      };
      let graded = 0, idle = 0, draws = 0;
      const remaining = () => [...pool()].filter((id) => !K[id] || (!isChoice(M.byId[id] || SH.data.cycle.byId[id])
        && tiers.some((t) => t !== "tier_0_fail" && !hasTier(id, t)))).length;
      while (graded < maxGraded && idle < maxIdleDraws && remaining() > 0) {
        const d = await req("/trainerservice/private/v2/mock-exam/questions?tenant=iu", {method: "POST", body: JSON.stringify({course_id: code})});
        draws++;
        for (const q of d.questions || []) addQuestion(M.byId, q, "mock_exam");
        const wants = (d.questions || []).map(needs).filter(Boolean);
        if (!wants.length) { idle++; J.progress = {graded, draws, idle, remaining: remaining()}; await sleep(80); continue; }
        idle = 0;
        // One tier per paper: keys first, then the tier most questions on this paper still lack.
        const tier = wants.includes("tier_0_fail") ? "tier_0_fail"
          : tiers.filter((t) => t !== "tier_0_fail").sort((a, b) => wants.filter((w) => w === b).length - wants.filter((w) => w === a).length)[0];
        const answers = d.questions.map((q) => {
          const k = K[q.id];
          if (isChoice(q)) return {question_id: q.id, selected_index: tier === "tier_0_fail" || !k ? 0 : Math.max(0, q.options.indexOf(k.correct_answer))};
          const text = tier === "tier_0_fail" || !k ? FAIL_TEXT : tier === "tier_1_partial" ? partialOf(k.correct_answer) : k.correct_answer;
          return {question_id: q.id, student_answer: text};
        });
        const g = await req(`/trainerservice/private/v2/mock-exam/exams/${d.exam_id}/grade?tenant=iu`, {method: "POST", body: JSON.stringify({answers})});
        let a = null;
        for (let i = 0; i < 40; i++) {
          a = await req(`/trainerservice/private/v2/mock-exam/attempts/${g.attempt_id}?tenant=iu`, {method: "GET"});
          if (a.status === "graded") break;
          await sleep(1000);
        }
        if (a?.status !== "graded") { J.errors.push(`attempt ${g.attempt_id} not graded`); continue; }
        graded++;
        SH.data.attempts.push({attempt_id: a.attempt_id, exam_id: a.exam_id, max_points: a.max_points, tier,
          results: a.results.map((r) => ({type: r.type, difficulty: r.difficulty, max_points: r.max_points}))});
        for (const r of a.results) {
          if (r.correct_answer == null) continue;
          const k = K[r.question_id] ||= {id: r.question_id, question: r.question_text, type: r.type, difficulty: r.difficulty,
            options: r.options, correct_answer: r.correct_answer, max_points: r.max_points, feedback: []};
          if (r.type !== "open_question") continue;
          const probe = {tier, submitted_answer: r.student_answer, syntea_feedback: r.explanation || "", points_earned: r.points_earned,
            max_points: r.max_points, score_pct: r.max_points ? Math.round(1000 * r.points_earned / r.max_points) / 10 : null,
            passed: r.is_correct === true, captured_at: a.graded_at || new Date().toISOString(), mode: "mock_exam"};
          if (tier === "tier_0_fail" && r.explanation) k.feedback.push(probe);
          (P[r.question_id] ||= []).push(probe);
        }
        J.progress = {graded, draws, idle, keys: Object.keys(K).length, remaining: remaining()};
        await sleep(250);
      }
      J.progress = {...J.progress, graded, draws, keys: Object.keys(K).length, remaining: remaining(), stoppedBy:
        remaining() === 0 ? "complete" : graded >= maxGraded ? "maxGraded" : "idle"};
    };

    const radio = async () => {
      const base = `${API}/radiocontentservice`;
      const [v1, eps] = await Promise.all([fetch(`${base}/v1?course_id=${encodeURIComponent(code)}`).then((r) => r.json()),
        fetch(`${base}/episodes/${encodeURIComponent(code)}`).then((r) => r.json())]);
      const cat = v1?.courses?.[0]?.podcast || [];
      const byNum = new Map(cat.map((p) => [p.episodeNumber, p]));
      const out = [];
      for (const m of eps?.episodes || []) {
        const c = byNum.get(m.episodeNumber) || {};
        let tr = null;
        if (c.fileId) { try { const r = await fetch(`${base}/v1/transcript/${c.fileId}`); if (r.ok) tr = await r.json(); } catch {} }
        const turns = Array.isArray(tr?.turns) ? tr.turns : [];
        out.push({episodeNumber: m.episodeNumber, unitNumber: m.unitNumber, cycleNumber: m.cycleNumber, cycleTitle: m.cycleTitle,
          title: m.title || c.title, durationSeconds: m.durationSeconds || c.durationSeconds, fileId: c.fileId || null,
          fileURL: c.fileURL || null, hasTranscript: turns.length > 0, turnCount: turns.length, turns});
        J.progress = {episodes: out.length};
      }
      SH.data.radio = {courseCode: code, courseName: eps?.courseName || v1?.courses?.[0]?.courseName || code,
        totalEpisodes: out.length, withTranscript: out.filter((e) => e.hasTranscript).length, episodes: out};
    };

    const jobs = {structure, cycle, mock, grade, radio};
    if (!jobs[job]) { J.status = "error"; J.errors.push(`unknown job ${job}`); return {job, status: "error"}; }
    if (!SH.auth) { J.status = "error"; J.errors.push("no Syntea token captured: run ensureAuth first"); return {job, status: "error"}; }
    finish(jobs[job]);
    return {job, status: "started"};
  }, {job, opts, FAIL_TEXT, API});
}

/** {job: {status, progress, errors, seconds}} for every job started in this page. */
export async function status(page) {
  return page.evaluate(() => Object.fromEntries(Object.entries(window.__SH?.jobs || {}).map(([k, j]) =>
    [k, {status: j.status, progress: j.progress, errors: j.errors.slice(-3), seconds: Math.round(((j.finishedAt || Date.now()) - j.startedAt) / 1000)}])));
}

async function pull(page, expr) {
  // Read a large window.__SH map in chunks (one evaluate stays well below the 15 s limit).
  const ids = await page.evaluate((e) => Object.keys(Function(`return (${e})`)() || {}), expr);
  const out = {};
  for (let i = 0; i < ids.length; i += 120) {
    Object.assign(out, await page.evaluate(({e, part}) => { const m = Function(`return (${e})`)(); return Object.fromEntries(part.map((id) => [id, m[id]])); },
      {e: expr, part: ids.slice(i, i + 120)}));
  }
  return out;
}

/** Write what the page holds into <courseDir>/raw_runs and analytics/ (canonical file names). */
export async function save(page, courseDir, {code}) {
  const fs = await import("node:fs/promises");
  const raw = `${courseDir}/raw_runs`, analytics = `${courseDir}/analytics`;
  await fs.mkdir(raw, {recursive: true});
  await fs.mkdir(analytics, {recursive: true});
  const now = new Date().toISOString();
  const jobs = await status(page);
  const written = [];
  const write = async (path, doc) => { await fs.writeFile(path, JSON.stringify(doc, null, 1)); written.push(path.slice(courseDir.length + 1)); };
  if (jobs.cycle?.status === "done") {
    const byId = await pull(page, "window.__SH.data.cycle.byId");
    const meta = await page.evaluate(() => ({cycles: window.__SH.data.cycle.cycles, stats: window.__SH.data.cycle.stats}));
    await write(`${raw}/cycle_quiz_saturation.json`, {course_code: code, endpoint: "v2/cycle-quiz/questions", captured_at: now,
      cycles: meta.cycles, cycleStats: Object.entries(meta.stats).map(([cycle, s]) => ({cycle, ...s})), questions: Object.values(byId)});
  }
  if (jobs.mock?.status === "done" || jobs.grade) {
    const byId = await pull(page, "window.__SH.data.mock.byId");
    const real = Object.values(byId).filter((q) => !q.stub && q.question);
    const m = await page.evaluate(() => ({draws: window.__SH.data.mock.draws, zero: window.__SH.data.mock.zero, log: window.__SH.data.mock.log}));
    if (jobs.mock?.status === "done") {
      await write(`${raw}/mock_exam_saturation.json`, {course_code: code, endpoint: "v2/mock-exam/questions", captured_at: now,
        totalRuns: m.draws, consecutive_zero_new: m.zero, growth_log: m.log, questions: real});
    } else if (real.length) {
      // Grading without a mock sweep in this page: add the questions its papers surfaced to the saved pool.
      const path = `${raw}/mock_exam_saturation.json`;
      const doc = JSON.parse(await fs.readFile(path, "utf8").catch(() => "{}"));
      const have = new Set((doc.questions || []).map((q) => q.id));
      const extra = real.filter((q) => !have.has(q.id));
      if (extra.length) {
        await write(path, {...doc, course_code: code, questions: [...(doc.questions || []), ...extra],
          added_during_grading: [...(doc.added_during_grading || []), {at: now, count: extra.length}]});
      }
    }
  }
  if (jobs.grade?.status === "done" || jobs.grade?.status === "error") {
    const keys = await pull(page, "window.__SH.data.keys");
    const probes = await pull(page, "window.__SH.data.probes");
    await write(`${raw}/answer_keys.json`, {course_code: code, captured_at: now,
      source: "v2/mock-exam grade endpoint (official correct_answer; feedback from tier_0_fail submissions)", keys: Object.values(keys)});
    await write(`${raw}/open_ended_probes.json`, {course_code: code, captured_at: now,
      tiers: {tier_0_fail: "non-answer text", tier_1_partial: "first half of the model answer", tier_2_full: "the full model answer"}, probes});
    const shape = await page.evaluate(() => {
      const A = window.__SH.data.attempts; const pts = {}, types = {};
      for (const a of A) for (const r of a.results) { types[r.type] = (types[r.type] || 0) + 1; const k = `${r.type}/${r.difficulty}/${r.max_points}`; pts[k] = (pts[k] || 0) + 1; }
      const n = A.length || 1;
      return {graded_attempts: A.length, questions_per_exam: A[0]?.results.length, max_points_total: [...new Set(A.map((a) => a.max_points))],
        per_exam_type_counts: Object.fromEntries(Object.entries(types).map(([k, v]) => [k, +(v / n).toFixed(2)])),
        per_exam_type_difficulty_points: Object.fromEntries(Object.entries(pts).map(([k, v]) => [k, +(v / n).toFixed(2)]))};
    });
    if (shape.graded_attempts) await write(`${raw}/mock_exam_shape.json`, shape);
  }
  if (jobs.radio?.status === "done") {
    const radio = await page.evaluate(() => { const {episodes, ...meta} = window.__SH.data.radio; return {meta, n: episodes.length}; });
    const episodes = [];
    for (let i = 0; i < radio.n; i += 3) episodes.push(...await page.evaluate((a) => window.__SH.data.radio.episodes.slice(a, a + 3), i));
    await write(`${analytics}/radio_transcripts.json`, {...radio.meta, episodes});
  }
  return {written, jobs};
}

/** Download every File Finder document for the course into <courseDir>/materials (canonical names). */
export async function harvestDocuments(page, courseDir, {code}) {
  const fs = await import("node:fs/promises");
  const auth = await page.evaluate(() => window.__SH?.auth);
  if (!auth) throw new Error("no Syntea token captured: run ensureAuth first");
  const H = {Authorization: auth, "Accept-Language": "en"};
  const listing = await (await fetch(`${API}/contentservice/private/courseware?course=${encodeURIComponent(code)}`, {headers: H})).json();
  const active = (Array.isArray(listing) ? listing : []).find((g) => g.type === "Active-Course");
  const course = (active?.content || []).find((c) => c.code === code) || (active?.content || [])[0];
  const files = (course?.modules || []).flatMap((m) => (m.files || []).map((f) => ({module: m.name, ...f})));
  const dir = `${courseDir}/materials`;
  await fs.mkdir(`${dir}/sessions`, {recursive: true});
  const results = [];
  for (const f of files) {
    const dest = `${dir}/${canonicalName(f.module, f.filename, code)}`;
    const known = await fs.stat(dest).then((s) => s.size).catch(() => -1);
    if (known === f.filesize) { results.push({file: f.filename, dest: dest.slice(dir.length + 1), status: "unchanged"}); continue; }
    let buf = null, how = "courseware/file";
    const r = await fetch(`${API}/contentservice/private/courseware/file?file_url=${encodeURIComponent(f.fileurl)}&course=${encodeURIComponent(code)}`, {headers: H});
    if (r.ok) buf = Buffer.from(await r.arrayBuffer());
    else if (r.status === 413 && /course[_ ]?book/i.test(`${f.module} ${f.filename}`)) {
      how = "courseware/script";
      const s = await (await fetch(`${API}/contentservice/private/courseware/script?course=${encodeURIComponent(code)}`, {headers: H})).json();
      const r2 = await fetch(s.url);
      if (r2.ok) buf = Buffer.from(await r2.arrayBuffer());
    }
    const head = buf ? buf.subarray(0, 4).toString("latin1") : "";
    if (!buf || !(head.startsWith("%PDF") || head.startsWith("PK"))) {
      results.push({file: f.filename, status: "failed", http: r.status}); continue;
    }
    await fs.mkdir(dest.slice(0, dest.lastIndexOf("/")), {recursive: true});
    await fs.writeFile(`${dest}.part`, buf);
    await fs.rename(`${dest}.part`, dest);
    results.push({file: f.filename, dest: dest.slice(dir.length + 1), bytes: buf.length, via: how, status: "saved"});
  }
  await fs.writeFile(`${dir}/.syntea_listing.json`, JSON.stringify({course_code: code, captured_at: new Date().toISOString(),
    files: files.map((f) => ({module: f.module, filename: f.filename, filesize: f.filesize, timemodified: f.timemodified}))}, null, 1));
  return {course: course?.name || code, files: files.length, results};
}

/** File Finder label -> canonical name used by pipeline/config.py (00 book, 01 formulary, 02 review book,
 *  03 practice exam, 04 master solution, sessions/...). Keeps the original extension (.pdf or .docx). */
export function canonicalName(module, filename, code) {
  const ext = (filename.match(/\.[A-Za-z0-9]+$/) || [".pdf"])[0].toLowerCase();
  const stem = filename.replace(/\.[A-Za-z0-9]+$/, "").replace(/[^\w.-]+/g, "_").replace(/^_+|_+$/g, "");
  const label = `${module} ${filename}`.toLowerCase();
  if (/course[ _]?book/.test(label)) return `00_${stem}${ext}`;
  if (/formul/.test(label)) return `01_${stem}${ext}`;
  if (/review[ _]?book/.test(label)) return `02_${stem}${ext}`;
  if (/practice[ _]?exam/.test(label)) return `03_${stem}${ext}`;
  if (/master[ _]?solution/.test(label)) return `04_${stem}${ext}`;
  const slides = label.match(/slides.*?unit\s*(\d+)|q\d-\d{4}.*?session[ _]*(\d+)/);
  if (slides) return `sessions/Slides_${stem}${ext}`;
  const s = label.match(/session[ _]*0*(\d+)/);
  if (s) return `sessions/Session_${String(s[1]).padStart(2, "0")}_${stem}${ext}`;
  return `${stem}${ext}`;
}
