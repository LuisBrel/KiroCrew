// Scrape a logged-in Gemini Web or public Gemini Share thread via Ego Lite (`ego-browser nodejs`).
// Usage: ego-browser nodejs backend/scripts/scrape_gemini_chat.mjs "https://gemini.google.com/app/..."
const fs = await import("node:fs/promises");

const REPORT_START = "<<<LEARNING_HUB_SESSION_REPORT_START>>>";
const REPORT_END = "<<<LEARNING_HUB_SESSION_REPORT_END>>>";
const ALLOWED_PATH_RE = /^\/(?:u\/\d+\/)?(?:app|share)\/[A-Za-z0-9_-]{4,128}\/?$/;
const PLACEHOLDER_STRINGS = new Set(["string", "string or null", "Exact doubt/question", "Recall question", "Concise answer"]);

function isValidGeminiUrl(rawUrl) {
  try {
    const u = new URL(String(rawUrl || "").trim());
    if (u.protocol !== "https:" || u.hostname !== "gemini.google.com") return false;
    if (u.pathname.includes("..")) return false;
    return ALLOWED_PATH_RE.test(u.pathname);
  } catch {
    return false;
  }
}

function parseLenientJson(rawText) {
  const s = String(rawText || "").trim();
  try {
    return JSON.parse(s);
  } catch {
    // Repair raw LaTeX backslashes inside JSON strings (e.g. \forall, \frac, \mathbb) when model omits double-escape
    const repaired = s.replace(/\\(?![\\"bfnrtu/])/g, "\\\\");
    return JSON.parse(repaired);
  }
}

function looksLikePlaceholderReport(obj) {
  if (!obj || typeof obj !== "object") return true;
  const serialized = JSON.stringify(obj);
  if (serialized.includes('"unit_id":"string or null"') || serialized.includes('"unit_id": "string or null"')) return true;
  let totalItems = 0;
  let placeholders = 0;
  for (const val of Object.values(obj)) {
    if (!Array.isArray(val)) continue;
    for (const item of val) {
      totalItems += 1;
      if (typeof item === "string" && PLACEHOLDER_STRINGS.has(item.trim())) placeholders += 1;
      else if (item && typeof item === "object") {
        const vals = Object.values(item).filter((v) => typeof v === "string").map((v) => v.trim());
        if (vals.length && vals.every((v) => PLACEHOLDER_STRINGS.has(v))) placeholders += 1;
      }
    }
  }
  return totalItems > 0 && placeholders === totalItems;
}

function extractFencedJsonCandidates(text) {
  const matches = [];
  const rx = /```(?:json)?\s*([\s\S]*?)```/gi;
  let m;
  while ((m = rx.exec(String(text || ""))) !== null) matches.push(m[1]);
  return matches;
}

export function extractReportFromTurnsOrText(turns, fullText = "") {
  const list = Array.isArray(turns) ? turns : [];
  for (let i = list.length - 1; i >= 0; i--) {
    const turn = list[i];
    if (turn.role !== "model") continue;
    const txt = String(turn.text || "");
    const sIdx = txt.lastIndexOf(REPORT_START);
    const eIdx = txt.lastIndexOf(REPORT_END);
    if (sIdx !== -1 && eIdx !== -1 && eIdx > sIdx) {
      const rawSlice = txt
        .slice(sIdx + REPORT_START.length, eIdx)
        .replace(/^```(?:json)?\s*/i, "")
        .replace(/\s*```$/i, "")
        .trim();
      try {
        const parsed = parseLenientJson(rawSlice);
        if (parsed && typeof parsed === "object" && !looksLikePlaceholderReport(parsed)) {
          return {
            found: true,
            method: "sentinel",
            report: parsed,
            humanSummary: txt.slice(0, sIdx).trim().slice(-2000),
          };
        }
      } catch {
        // fall through
      }
    }
  }

  for (let i = list.length - 1; i >= 0; i--) {
    const turn = list[i];
    if (turn.role !== "model") continue;
    const candidates = [...(turn.code_blocks || []), ...extractFencedJsonCandidates(turn.text)];
    for (const candidate of candidates) {
      try {
        const cleaned = String(candidate || "").replace(/^json\s*\n/i, "").trim();
        const parsed = parseLenientJson(cleaned);
        if (
          parsed &&
          typeof parsed === "object" &&
          !looksLikePlaceholderReport(parsed) &&
          ("units_and_topics_practiced" in parsed ||
            "topics_covered" in parsed ||
            "doubts_and_questions" in parsed ||
            "unresolved_doubts" in parsed ||
            "mistakes_and_misconceptions" in parsed)
        ) {
          return {
            found: true,
            method: "code_block_schema",
            report: parsed,
            humanSummary: String(turn.text || "").slice(0, 1500).trim(),
          };
        }
      } catch {
        // ignore non-matching JSON
      }
    }
  }

  const combined = String(fullText || "");
  const fbS = combined.lastIndexOf(REPORT_START);
  const fbE = combined.lastIndexOf(REPORT_END);
  if (fbS !== -1 && fbE !== -1 && fbE > fbS) {
    const rawSlice = combined.slice(fbS + REPORT_START.length, fbE).replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
    try {
      const parsed = parseLenientJson(rawSlice);
      if (parsed && typeof parsed === "object" && !looksLikePlaceholderReport(parsed)) {
        return {
          found: true,
          method: "sentinel",
          report: parsed,
          humanSummary: combined.slice(Math.max(0, fbS - 2000), fbS).trim(),
        };
      }
    } catch {
      // ignore
    }
  }

  return { found: false, method: "none", report: null, humanSummary: null };
}

export async function scrapeGeminiChat(targetUrl) {
  if (!isValidGeminiUrl(targetUrl)) {
    return {
      ok: false,
      error_code: "INVALID_URL",
      message: "URL must be a valid https://gemini.google.com/app/<id> or /share/<id> link.",
    };
  }

  let task = null;
  try {
    task = await taskSpace("lh-voice-scan-" + Date.now());
    const page = task.page("p1");
    await page.goto(targetUrl.trim(), { waitUntil: "domcontentloaded", timeout: 20000 });
    await page.waitForTimeout(1500);

    const curUrl = await page.url();
    if (String(curUrl).includes("accounts.google.com") || String(curUrl).includes("ServiceLogin")) {
      return {
        ok: false,
        error_code: "AUTH_REQUIRED",
        message: "Ego Lite Chromium is not signed into Google. Open Gemini in Ego Lite to sign in, or use a /share/ link or paste the End-Session Report manually.",
      };
    }
    try {
      if (new URL(String(curUrl)).origin !== "https://gemini.google.com") {
        return {
          ok: false,
          error_code: "AUTH_REQUIRED",
          message: "Gemini URL redirected outside gemini.google.com. Check authentication or paste the End-Session Report directly.",
        };
      }
    } catch {
      return {
        ok: false,
        error_code: "INVALID_URL",
        message: "Unexpected redirect while opening Gemini URL.",
      };
    }

    try {
      await page.waitForSelector(
        "user-query, model-response, message-content, .conversation-container, a[href*='ServiceLogin']",
        { timeout: 9000 }
      );
    } catch {
      // inspect below even on slow render
    }

    const signedOut = await page.evaluate(() => {
      const loginLink = document.querySelector("a[href*='ServiceLogin'], a[href*='accounts.google.com']");
      const hasTurns = document.querySelectorAll("user-query, model-response, message-content").length > 0;
      const bodyLow = (document.body?.innerText || "").toLowerCase();
      return (!hasTurns && Boolean(loginLink)) || (!hasTurns && bodyLow.includes("sign in") && bodyLow.includes("gemini"));
    });

    if (signedOut) {
      return {
        ok: false,
        error_code: "AUTH_REQUIRED",
        message: "Google session expired or blocked in Ego Lite. Sign into gemini.google.com in Ego Lite or paste the End-Session Report directly.",
      };
    }

    await page.evaluate(async () => {
      const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      const scroller =
        [
          document.querySelector("infinite-scroller"),
          document.querySelector("[data-test-id='chat-history-container']"),
          document.querySelector("mat-sidenav-content"),
          document.scrollingElement,
        ]
          .filter(Boolean)
          .find((el) => el.scrollHeight > el.clientHeight) || document.scrollingElement;
      if (!scroller) return;
      let stable = 0;
      let lastCount = document.querySelectorAll("user-query, model-response, message-content").length;
      for (let i = 0; i < 10; i++) {
        scroller.scrollTop = 0;
        await sleep(300);
        const nowCount = document.querySelectorAll("user-query, model-response, message-content").length;
        if (nowCount === lastCount) {
          stable += 1;
          if (stable >= 3) break;
        } else {
          stable = 0;
          lastCount = nowCount;
        }
      }
      scroller.scrollTop = scroller.scrollHeight;
      await sleep(300);
    });

    const extracted = await page.evaluate(() => {
      const title =
        document.querySelector(".conversation-title, [data-test-id='conversation-title']")?.textContent?.trim() ||
        document.title ||
        "Gemini Live Session";
      const turns = [];
      const nodes = document.querySelectorAll("user-query, model-response");
      if (nodes.length > 0) {
        nodes.forEach((node, idx) => {
          const role = node.tagName.toLowerCase() === "user-query" ? "user" : "model";
          const codeBlocks = Array.from(node.querySelectorAll("pre code, code-block pre, .code-container"))
            .map((cb) => (cb.innerText || "").trim())
            .filter(Boolean);
          const text = (node.innerText || "").trim();
          if (text) turns.push({ index: idx, role, text, code_blocks: codeBlocks });
        });
      } else {
        const blocks = document.querySelectorAll("message-content, .query-text, .response-content");
        blocks.forEach((node, idx) => {
          const isUser =
            node.classList.contains("query-text") || Boolean(node.closest("[data-message-author-role='user']"));
          const codeBlocks = Array.from(node.querySelectorAll("pre code, code-block pre"))
            .map((cb) => (cb.innerText || "").trim())
            .filter(Boolean);
          const text = (node.innerText || "").trim();
          if (text) turns.push({ index: idx, role: isUser ? "user" : "model", text, code_blocks: codeBlocks });
        });
      }
      return { title, turns, fullRawText: document.body?.innerText || "" };
    });

    if (!extracted.turns.length) {
      return {
        ok: false,
        error_code: "EMPTY_CHAT",
        message: "No conversation turns were found at that Gemini URL. Check that the link opens the chat cleanly.",
      };
    }

    const reportResult = extractReportFromTurnsOrText(extracted.turns, extracted.fullRawText);
    return {
      ok: true,
      source_url: targetUrl.trim(),
      chat_title: extracted.title,
      turn_count: extracted.turns.length,
      turns: extracted.turns,
      has_structured_report: reportResult.found,
      extraction_method: reportResult.method,
      report: reportResult.report,
      human_summary: reportResult.humanSummary,
    };
  } catch (err) {
    return {
      ok: false,
      error_code: "SCRAPE_EXCEPTION",
      message: err?.message || String(err),
    };
  } finally {
    if (task && typeof task.finish === "function") {
      await task.finish({ keep: false }).catch(() => {});
    }
  }
}

const urlArg = process.argv[2] || "";
const outFileArg = process.argv[3] || "";
if (urlArg) {
  const res = await scrapeGeminiChat(urlArg);
  if (outFileArg) {
    await fs.writeFile(outFileArg, JSON.stringify(res), "utf8");
  } else {
    process.stdout.write("<<<LH_SCRAPER_JSON>>>\n" + JSON.stringify(res) + "\n<<<END_LH_SCRAPER_JSON>>>\n");
  }
  process.exitCode = res.ok ? 0 : 1;
}
