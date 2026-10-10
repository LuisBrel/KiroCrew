# Google Scholar site pack

Browser recipes for Google Scholar. Read `references/sites/common.md` first. Scholar has
no API and no fallback path: when the browser is unavailable, give Luis the search
link from `urls.py` to open himself.

## Before you start: Scholar is human-paced, attended and low volume

Scholar's own help, asked to raise the limit for "a program to download lots of search
results", answers "please respect our robots.txt when you access Google Scholar using
automated software", and it offers no bulk access. Google's Terms bar "using automated
means to access content ... in violation of the machine-readable instructions on our
web pages". So, from this skill:

- **Luis is present.** Scholar runs only in a session where he asked for it and is at
  the machine, never from a cron, a loop or a subagent.
- **One query at a time, at reading speed** (Pacing below). No crawling of result
  pages, citation graphs or author lists; no harvesting.
- **First CAPTCHA, "unusual traffic" or "please show you're not a robot" page: stop.**
  `await task.handOff()`, tell Luis, and make no further Scholar calls this session.
  Never solve it for him and never retry.
- Settings live in a browser cookie, so a fresh profile shows the defaults.

Build links with `python3 tools/sites/urls.py scholar_search|scholar_cited_by|scholar_versions|scholar_author|scholar_page`.

## Actions

### google-scholar.search - Search
Tier: T0
Link: `scholar_search "<query>"` (obs URL form; operators doc: `author:"d knuth"`, a title in quotes, `site:`)
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_search 'author:\"d knuth\" literate programming'>");
await page.waitForLoadState("load", { timeout: 20_000 });
const hits = await page.evaluate(() => [...document.querySelectorAll(".gs_ri")].slice(0, 10).map((r) => ({
  title: r.querySelector(".gs_rt")?.innerText ?? null,
  byline: r.querySelector(".gs_a")?.innerText ?? null,
  links: [...r.querySelectorAll(".gs_fl a")].map((a) => ({ text: a.innerText, href: a.href })).slice(0, 6),
})));
console.log({ url: await page.url(), hits });
```
Notes: the `.gs_*` class names are `obs`; when `hits` is empty, read the snapshot and
check for a CAPTCHA before anything else. Scholar shows at most 1,000 results per query
(doc); never page past the third results page without asking.

### google-scholar.filter - Narrow by year, sort by date, drop citations
Tier: T0
Link: `scholar_search "<query>" ylo=2023 yhi=2026` or `by_date=1` (obs); documented path: the left sidebar ("Since 2023", "Sort by date", "include citations")
Recipe:
```js
await page.click("<ref: 'Since 2023' or 'Sort by date' in the sidebar>", { label: "filter results" });
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-scholar.cited-by - See what cites a paper
Tier: T0
Link: `scholar_cited_by <cites id>` from the result's "Cited by N" link (obs)
Recipe:
```js
await page.click("<ref: 'Cited by N' under the result>", { label: "open cited by" });
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-scholar.versions - See all versions of a paper
Tier: T0
Link: `scholar_versions <cluster id>` from "All N versions" (obs)
Recipe:
```js
await page.click("<ref: 'All N versions' under the result>", { label: "open versions" });
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-scholar.cite-export - Get BibTeX (or EndNote, RefMan, RefWorks)
Tier: T0
Recipe:
```js
await page.click("<ref: Cite under the result>", { label: "open cite dialog" });
await page.waitForSelector("loc=role:dialog", { state: "visible", timeout: 10_000 });
const href = await page.evaluate(() => [...document.querySelectorAll("a")].find((a) => a.innerText.trim() === "BibTeX")?.href ?? null);
const popup = await task.newPage();
await popup.goto(href, { timeout: 30_000 });
const bibtex = await popup.evaluate(() => document.body.innerText.slice(0, 5000));
await popup.close();
console.log({ bibtex });
```
Notes: the dialog also shows formatted citations (MLA, APA and others) to copy as text.
Opening the BibTeX link is one more Scholar page load: count it in Pacing.

### google-scholar.open-full-text - Open the [PDF] or [HTML] link
Tier: T0
Recipe:
```js
await page.click("<ref: [PDF] or [HTML] link right of the result>", { label: "open full text" });
await page.waitForLoadState("load", { timeout: 30_000 });
console.log({ url: await page.url(), title: await page.title() });
```
Notes: this leaves Scholar for a publisher or repository: from here the generic pack
(or `arxiv.md`) applies, including its sign-in and paywall stops.

### google-scholar.author-profile - Read an author profile
Tier: T0
Link: `scholar_author <user id>` (doc: `citations?user=ID&hl=en`; works only for a public profile)
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_author <user id>>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```
Notes: read the name, affiliation, h-index, i10-index and the papers asked for; do
not walk co-author lists.

### google-scholar.library-view - Open My Library
Tier: T0
Link: `scholar_page library` (obs); documented path: "My library" at the top or in the side drawer
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_page library>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### google-scholar.library-save - Save a paper to My Library
Tier: T1
Recipe:
```js
await page.click("<ref: Save under the result>", { label: "save to library" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: `scholar_page library`, `--expect "<title>"`. The library is private (doc).

### google-scholar.library-label - Label a saved paper
Tier: T1
Recipe:
```js
await page.click("<ref: Label under the saved result>", { label: "open labels" });
await page.click("<ref: label checkbox>", { label: "choose label" });
await page.click("<ref: Done>", { label: "apply label" });
await page.waitForTimeout(2_000);
console.log(await page.snapshot());
```
Read-back: click the label in the library's left sidebar, `--expect "<title>"`.

### google-scholar.library-remove - Remove a paper from My Library
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_page library>");
console.log(await page.snapshot());
// GATE: show the paper and its labels; wait for Luis's yes
await page.click("<ref: Delete under the result>", { label: "remove from library" });
```
Read-back: `scholar_page library`, `--absent "<title>"`.
Approval: the paper title.

### google-scholar.alert-create - Create an alert
Tier: T2
Recipe:
```js
console.log(await page.snapshot());
// GATE: show the query (or paper, for a citation alert) and the address the alert mails; wait for Luis's yes
await page.click("<ref: envelope icon in the sidebar>", { label: "open alert form" });
await page.click("<ref: Create alert>", { label: "create alert" });
```
Read-back: `scholar_page alerts`, `--expect "<query>"`.
Approval: the query and the email address.

### google-scholar.alert-delete - Delete an alert
Tier: T2
Link: `scholar_page alerts` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_page alerts>");
console.log(await page.snapshot());
// GATE: show the alert to cancel; wait for Luis's yes
await page.click("<ref: cancel or delete on that alert>", { label: "delete alert" });
```
Read-back: `scholar_page alerts`, `--absent "<query>"`.
Approval: the alert's query.

### google-scholar.follow-author - Follow an author
Tier: T2
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_author <user id>>");
await page.click("<ref: Follow>", { label: "follow author" });
console.log(await page.snapshot());
// GATE: show the author and the choice (new articles, new citations) and the email address; wait for Luis's yes
await page.click("<ref: Done>", { label: "confirm follow" });
```
Read-back: `scholar_page alerts`, `--expect "<author name>"`.
Approval: the author, the alert kind and the address.

### google-scholar.settings-change - Change a Scholar setting
Tier: T2
Link: `scholar_page settings` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py scholar_page settings>");
console.log(await page.snapshot({ scope: "full_page" }));
// GATE: show the setting, old and new value (for example Bibliography manager: Show links to import citations into BibTeX); wait for Luis's yes
await page.click("<ref: the new option>", { label: "choose setting" });
await page.click("<ref: Save>", { label: "save settings" });
```
Read-back: reload `scholar_page settings`, `--expect "<new value>"`.
Approval: setting, old value, new value.

## Stop and hand over

Common §6 applies, and for Scholar the CAPTCHA rule ends all Scholar work for the
session. Also stop on an HTTP 429 or 503 page, an empty results page where results
are expected, or a "Sorry" page.

## Pacing

Scholar publishes no rate, so these limits are this pack's own and deliberately low:
15 s or more between Scholar page loads (every search, filter, "Cited by", "All
versions" and BibTeX load counts); at most 10 Scholar page loads per task without
Luis's go-ahead, and at most 30 a day; one Scholar tab at a time; no paging past
results page 3 without asking.

## Research

- Scholar help (automated software and robots.txt, no bulk access, 1,000-result cap,
  operators, sidebar filters, Cite formats, My Library, labels, alerts, settings in a
  cookie): https://scholar.google.com/intl/en/scholar/help.html (read 2026-10-01).
- Author profiles (URL form, metrics, export formats): https://scholar.google.com/intl/en/scholar/citations.html (read 2026-10-01).
- Library links and off-campus settings: https://scholar.google.com/intl/en/scholar/libraries.html (read 2026-10-01).
- Google Terms of Service, automated access: https://policies.google.com/terms (read 2026-10-01).
- Unusual traffic and reCAPTCHA: https://support.google.com/websearch/answer/86640 (read 2026-10-01).
- Not documented (`obs`): the `as_ylo`, `as_yhi`, `scisbd`, `start`, `cites`, `cluster`
  and `scilib` URL parameters, and the result class names. Not read: Scholar's
  robots.txt (left alone on purpose: no request to scholar.google.com beyond its help pages).
