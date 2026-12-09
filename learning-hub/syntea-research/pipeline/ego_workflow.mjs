// SUPERSEDED (2026-12-09) by pipeline/syntea_harvest.mjs + pipeline/syntea_course.py: the v1 mock-exam
// endpoint used below returns a small subset of the pool (12 of 1,032 questions for DLBDSMFC01). Kept for
// the record of how statistics / python / cloud-computing were first harvested.
//
// Reusable Ego Lite workflow helpers for Syntea Courses Analysis.
// Usage: run via `ego-browser nodejs` after 2FA is completed.
//
// Provides:
// 1. resumeAuthenticatedSpace(spaceId)
// 2. downloadFileFinderItem(page, itemText, destPath)
// 3. saturateCourseQuestionBank(page, courseCode, { minMockRuns: 15, zeroStreakStop: 8, maxMockRuns: 120 })
//    - Continues drawing Mock Exams and Cycle Quizzes until 0 new questions appear across `zeroStreakStop` consecutive runs.

export async function resumeAuthenticatedSpace(spaceId = 10) {
  const entry = (await listTaskSpaces()).find((s) => s.id === spaceId);
  if (!entry) {
    throw new Error(`TaskSpace ${spaceId} not found.`);
  }
  const task =
    entry.ownership === "agentDelegatedToUser"
      ? await takeOverTaskSpace(spaceId)
      : entry.ownership === "user"
        ? await claimTaskSpace(spaceId)
        : await taskSpace(spaceId);
  const page = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
  return { task, page };
}

export async function downloadFileFinderItem(page, itemText, destPath) {
  const downloadPromise = page.waitForEvent("download", { timeout: 30000 });
  await page.click(`text="${itemText}"`, { label: `Select ${itemText}` });
  await page.waitForTimeout(1000);
  const dlBtn = await page.evaluate(() => {
    const btns = [...document.querySelectorAll("button, a")];
    const match = btns.find((b) => /download/i.test(b.textContent || b.getAttribute("aria-label") || ""));
    return !!match;
  });
  if (dlBtn) {
    await page.click("button:has-text('Download'), a:has-text('Download')", { label: `Download ${itemText}` });
  }
  const download = await downloadPromise;
  await download.saveAs(destPath);
  return { suggestedFilename: download.suggestedFilename(), destPath };
}

export async function saturateCourseQuestionBank(
  page,
  courseCode = "DLBDSSPDS01-01",
  { minMockRuns = 15, zeroStreakStop = 8, maxMockRuns = 120 } = {},
) {
  // Ensure window.__trainerAuth is captured from Trainer Hub
  await page.evaluate(() => {
    if (window.__trainerAuth) return;
    const origFetch = window.fetch;
    window.fetch = async function (input, init) {
      if (init?.headers) {
        const h = init.headers instanceof Headers ? Object.fromEntries(init.headers.entries()) : init.headers;
        if (h?.Authorization || h?.authorization) {
          window.__trainerAuth = h.Authorization || h.authorization;
        }
      }
      return origFetch.apply(this, arguments);
    };
  });

  // Trigger Trainer Hub if auth not yet captured
  const hasAuth = await page.evaluate(() => !!window.__trainerAuth);
  if (!hasAuth) {
    await page.fill('textarea[name="chatInputBar"]', "Open Trainer Hub");
    await page.press('textarea[name="chatInputBar"]', "Enter");
    await page.waitForTimeout(6000);
  }

  // Saturate Mock Exam pool until zeroStreakStop consecutive runs return 0 new questions
  const mockResult = await page.evaluate(
    async ({ courseCode, minMockRuns, zeroStreakStop, maxMockRuns }) => {
      const headers = { Authorization: window.__trainerAuth, "Content-Type": "application/json" };
      const Oz = [
        { type: "single_choice", difficulty: "easy", count: 6 },
        { type: "single_choice", difficulty: "medium", count: 4 },
        { type: "single_choice", difficulty: "hard", count: 4 },
        { type: "open_question", difficulty: "easy", count: 2 },
        { type: "open_question", difficulty: "medium", count: 2 },
        { type: "open_question", difficulty: "hard", count: 2 },
      ];
      const byId = {};
      const runLog = [];
      let totalRuns = 0;
      let consecutiveZeroNew = 0;

      while (totalRuns < maxMockRuns && (totalRuns < minMockRuns || consecutiveZeroNew < zeroStreakStop)) {
        const r = await fetch("https://api-syntea.iu.de/trainerservice/private/v1/mock-exam/questions", {
          method: "POST",
          headers,
          body: JSON.stringify({ course_code: courseCode, questions: Oz }),
        });
        if (!r.ok) break;
        const data = await r.json();
        const qs = data?.questions || [];
        if (!qs.length) break;
        totalRuns++;
        let newInRun = 0;
        for (const q of qs) {
          if (!byId[q.id]) {
            newInRun++;
            byId[q.id] = { ...q, appearances: 0, source_modes: ["mock_exam"] };
          }
          byId[q.id].appearances++;
        }
        if (newInRun === 0) consecutiveZeroNew++;
        else consecutiveZeroNew = 0;
        runLog.push({ run: totalRuns, new: newInRun, cumulative: Object.keys(byId).length, consecutiveZeroNew });
      }
      return { totalRuns, uniqueCount: Object.keys(byId).length, runLog, questions: Object.values(byId) };
    },
    { courseCode, minMockRuns, zeroStreakStop, maxMockRuns },
  );

  return mockResult;
}

export async function harvestRadioSynteaTranscripts(page, courseCode) {
  return await page.evaluate(
    async ({ code }) => {
      const base = "https://api-syntea.iu.de/radiocontentservice";
      const [v1Res, epsRes] = await Promise.all([
        fetch(`${base}/v1?course_id=${encodeURIComponent(code)}`).then((r) => r.json()),
        fetch(`${base}/episodes/${encodeURIComponent(code)}`).then((r) => r.json()),
      ]);
      const podcastCatalog = v1Res?.courses?.[0]?.podcast || [];
      const episodesMeta = epsRes?.episodes || [];
      const byNum = new Map();
      for (const p of podcastCatalog) {
        if (p.episodeNumber != null) byNum.set(p.episodeNumber, p);
      }
      const merged = [];
      for (let i = 0; i < episodesMeta.length; i++) {
        const m = episodesMeta[i];
        const cat = byNum.get(m.episodeNumber) || podcastCatalog[i] || {};
        const fileId = cat.fileId || null;
        let transcript = null;
        if (fileId) {
          try {
            const trRes = await fetch(`${base}/v1/transcript/${encodeURIComponent(fileId)}`);
            if (trRes.ok) transcript = await trRes.json();
          } catch {}
        }
        merged.push({
          episodeNumber: m.episodeNumber,
          unitNumber: m.unitNumber,
          cycleNumber: m.cycleNumber,
          cycleTitle: m.cycleTitle,
          title: m.title || cat.title,
          durationSeconds: m.durationSeconds || cat.durationSeconds,
          fileId,
          fileURL: cat.fileURL || (fileId ? `${base}/v1/audio/${fileId}` : null),
          hasTranscript: Boolean(transcript && Array.isArray(transcript.turns) && transcript.turns.length > 0),
          turnCount: Array.isArray(transcript?.turns) ? transcript.turns.length : 0,
          turns: Array.isArray(transcript?.turns) ? transcript.turns : [],
        });
      }
      return {
        courseCode: code,
        courseName: epsRes?.courseName || v1Res?.courses?.[0]?.courseName || code,
        totalEpisodes: merged.length,
        withTranscript: merged.filter((e) => e.hasTranscript).length,
        episodes: merged,
      };
    },
    { code: courseCode },
  );
}
