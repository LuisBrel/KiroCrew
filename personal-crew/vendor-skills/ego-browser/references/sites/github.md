# GitHub site pack

Browser recipes for **GitHub** at `github.com`. Read `references/sites/common.md`
first. Every action here is a read; writing anywhere on GitHub (issues, comments,
reviews, merges, releases, settings) is T2 and is not covered here: prepare it,
then hand off, or use `gh` in a session after Luis's yes.

## Before you start

- Build links with `python3 tools/sites/urls.py github_repo "<owner>" "<repo>"`,
  `github_issues "<owner>" "<repo>"`, `github_pulls "<owner>" "<repo>"` or
  `github_search "<query>" repositories`.
- The pages work signed out; whether the browser's own session is signed in does
  not change the recipes. If a sign-in wall appears, stop and hand off.
- The header, the issue list, the pull list and the search results render
  client-side after the HTML arrives; each recipe waits before reading. If a list
  comes back empty, wait longer and read again.
- The issue and pull lists are the new React lists (Views / Milestones / Labels
  sidebar). The rows on screen are one screen's worth, not the total; the sidebar
  counters ("Open 1,902") are the totals for the current filter.
- Search: `type=repositories` was verified signed out; code search is not covered.

## Actions

### github.repo-view - Open a repository and read its header
Tier: T0
Link: `github_repo "<owner>" "<repo>"` (doc)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");   // reuse the space across rounds
await reuseOrGoto(page, "<urls.py github_repo '<owner>' '<repo>'>", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(3_500);                          // the header renders client-side
const repo = await page.evaluate(`(() => {
  const meta = document.querySelector('meta[name="octolytics-dimension-repository_nwo"]');
  return {
    nwo: meta ? meta.getAttribute("content") : null,
    title: document.title,
    tabs: [...document.querySelectorAll("nav a")].map((a) => (a.textContent || "").trim()).filter(Boolean).slice(0, 12)
  };
})()`);
console.log({ url: (await page.info()).url, repo });
```
Notes: `nwo` is `owner/repo`, read from the page's own meta tag — the reliable key.
The `h1` shows the display name ("Kiro Crew"), not the slug. Star counts and the
language strip do not sit in stable selectors; read the snapshot if you need them.

### github.issues-view - Read the open issues list
Tier: T0
Link: `github_issues "<owner>" "<repo>"` (doc)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await reuseOrGoto(page, "<urls.py github_issues '<owner>' '<repo>'>", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(5_000);                          // the React list paints late
const issues = await page.evaluate(`(() => {
  const digits = (s) => s.length > 0 && [...s].every((c) => c >= "0" && c <= "9");
  const rows = [...document.querySelectorAll('a[href*="/issues/"]')].filter((a) => {
    const href = a.getAttribute("href") || "";
    return href.indexOf("/issues/") !== -1 && digits(href.split("/").pop());
  });
  return {
    onScreen: rows.length,
    first: rows.slice(0, 5).map((a) => ({ id: a.getAttribute("href").split("/").pop(), title: (a.textContent || "").trim().slice(0, 200) }))
  };
})()`);
console.log({ url: (await page.info()).url, issues });
```
Notes: row links are absolute (`https://github.com/<owner>/<repo>/issues/<number>`),
so the recipe keeps the ones whose last path segment is all digits. One screen
held about 25 rows on 2026-10-12; scroll or use the view's search query for more.

### github.pulls-view - Read the open pull request list
Tier: T0
Link: `github_pulls "<owner>" "<repo>"` (doc)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await reuseOrGoto(page, "<urls.py github_pulls '<owner>' '<repo>'>", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(5_000);                          // the React list paints late
const pulls = await page.evaluate(`(() => {
  const digits = (s) => s.length > 0 && [...s].every((c) => c >= "0" && c <= "9");
  const rows = [...document.querySelectorAll('a[href*="/pull/"]')].filter((a) => {
    const href = a.getAttribute("href") || "";
    return href.indexOf("/pull/") !== -1 && digits(href.split("/").pop());
  });
  return {
    onScreen: rows.length,
    first: rows.slice(0, 5).map((a) => ({ id: a.getAttribute("href").split("/").pop(), title: (a.textContent || "").trim().slice(0, 200) }))
  };
})()`);
console.log({ url: (await page.info()).url, pulls });
```
Notes: the sidebar carries the useful views ("Authored by me", "Review
requests"); the same digits filter works because PR links end `/pull/<number>`.

### github.search-repos - Search repositories
Tier: T0
Link: `github_search "<query>" repositories` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await reuseOrGoto(page, "<urls.py github_search '<query>' repositories>", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(4_000);                          // results render client-side
const results = await page.evaluate(`(() => {
  const seen = new Set();
  const out = [];
  for (const a of document.querySelectorAll('[data-testid="results-list"] a[href^="/"]')) {
    const path = a.getAttribute("href") || "";
    if (path.split("/").filter(Boolean).length !== 2 || path.indexOf("/topics/") === 0 || seen.has(path)) continue;
    seen.add(path);
    out.push({ path, title: (a.textContent || "").trim().slice(0, 160) });
  }
  return out;
})()`);
console.log({ url: (await page.info()).url, results });
```
Notes: `[data-testid="results-list"]` is the results container; topic chips
(`/topics/...`) sit in it too and are filtered out. The header tabs carry the
per-kind counts ("Repositories 70 (70)").

## Stop and hand over

- A sign-in wall, a password field, a CAPTCHA or an "unusual activity" page: stop.
  Call `task.handOff()`, end the round, and say what Luis must do.
- Writing anywhere on GitHub is T2 and outside this pack: prepare the exact text,
  then hand off, or use `gh` in a session.
- Stop at the first 403, 429 or rate-limit page; do not retry through it.

## Pacing

- The recipes already wait; keep at least 2 s between navigations and do not loop
  over lists faster than about once a minute. An hourly watch is fine.
- One repository or search per TaskSpace round is enough; reuse the space.

## Research

- Repository view: <https://github.com/kirodotdev/KiroCrew> (observed 2026-10-12: the `octolytics-dimension-repository_nwo` meta tag, nav tabs, client-side header).
- Issue list: <https://github.com/kirodotdev/KiroCrew/issues> and pull list: <https://github.com/kirodotdev/KiroCrew/pulls> (observed 2026-10-12: React lists, row links `/issues/<n>` and `/pull/<n>`, sidebar Open/Closed counters).
- Repository search: <https://github.com/search?q=ego-lite&type=repositories> (observed 2026-10-12: `[data-testid="results-list"]`, topic links present and filtered).
- GitHub documents repository and list URLs; the header, the row links and the
  search container are observed, not documented (`obs`).
