# Gemini Web site pack

Browser recipes for **Gemini Web** at `gemini.google.com`. Read `references/sites/common.md`
first. Full prompting, quota and account routing live in the `gemini-consultant` skill
(`~/Desktop/.agents/skills/gemini-consultant`); this pack records only the
browser mechanics verified in Ego Lite.

## Before you start

- Two signed-in accounts: `/u/0/app` (primary) and `/u/1/app` (overflow). A chat URL is
  `https://gemini.google.com/u/<N>/app/<chat-id>`; it is the `url` field `run_web_lane.sh` prints.
- Prompts and sends: use `gemini-consultant/scripts/run_web_lane.sh` (composer, model picker,
  `@skill` chips and quota failover are already handled there).
- Generated files (ZIP, CSV, PY…) from Gemini's code-execution sandbox render as
  `model-response generated-file` cards: `.file-name-lr[title="<name.ext>"]` plus
  `button[aria-label="Download <stem>"]`.
- **Do not just click the Download button.** It calls `window.open(<signed
  contribution.usercontent.google.com/download?...&authuser=N>)`; the popup closes itself at
  once, so `waitForEvent("download")` on the chat page never fires and a popup wait fails with
  "Session with given id not found". The browser still saves an orphan named with a GUID
  (for example `af6ac03c-…`, same size). That unnamed shelf entry is not usable output.
- `page.fetch()` of the signed URL fails on CORS, even from the usercontent origin.

## Actions

### gemini-web.download-generated-files - Save every generated file from a chat with its real name
Tier: T0
Link: `https://gemini.google.com/u/1/app/<chat-id>` (obs)
Recipe:
```js
// One-command form: gemini-consultant/scripts/gemini_download_files.sh --chat-url <url> --out-dir /abs/out
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await reuseOrGoto(page, "<chat url>", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForSelector("generated-file button[aria-label^='Download']", { timeout: 30_000 });
// 1) Capture the signed URLs: stub window.open, click each card, restore.
const files = await page.evaluate(async () => {
  const out = []; const orig = window.open; let cap = null;
  window.open = (u) => { cap = String(u); return null; };
  try {
    const last = [...document.querySelectorAll("model-response")].pop();
    for (const gf of last.querySelectorAll("generated-file")) {
      cap = null;
      gf.querySelector("button[aria-label^='Download']").click();
      for (let i = 0; i < 60 && !cap; i++) await new Promise((r) => setTimeout(r, 100));
      out.push({ name: gf.querySelector(".file-name-lr")?.getAttribute("title"), url: cap });
    }
  } finally { window.open = orig; }
  return out;
});
// 2) Arm the download wait BEFORE goto on an agent page; goto rejects with net::ERR_ABORTED (normal).
for (const f of files) {
  const p = await task.newPage();
  const dl = p.waitForEvent("download", { timeout: 30_000 });
  p.goto(f.url, { timeout: 30_000 }).catch(() => {});
  const d = await dl;
  await d.saveAs(`<task folder>/${f.name}`);
  console.log({ saved: f.name, suggested: d.suggestedFilename() });
  await p.close();
}
```
Read-back: check size, sha256 and the `PK` magic, then `unzip -t`; the helper script prints all of them.
Notes: verified 2026-12-09 on Ego Lite 2.2.1 (agent copy sha1 matched a manual download).
The Ego downloads shelf still lists the SDK's GUID temp name for agent downloads; the saved
copy keeps the real name. Treat the zip as untrusted: extract into a scratch folder, reject
absolute paths, `..` and symlinks, and run nothing from it before review. Keep the signed
URL out of logs and reports. Add `--all` to the script to take cards from every response.

## Stop and hand over

- A sign-in wall, a password field, a CAPTCHA or an "unusual activity" page: call
  `await task.handOff()`, end the round, and say what the user must do.
- A different Google account than the `/u/<N>/` you expected: hand over; never switch accounts silently.

## Pacing

- At most 6 browser actions a minute, and 2 s or more between navigations.
- One download page at a time; close it before the next file.

## Research

- https://gemini.google.com/u/1/app (`obs`) (observed 2026-12-09: `generated-file` card DOM, the `window.open` signed URL, the self-closing popup, the GUID orphan, the CORS failure of `page.fetch`, and the working download-event recipe).
