# arXiv site pack

Browser recipes for reading arXiv. Read `references/sites/common.md` first. Every action
here is a read: this pack never submits, replaces or withdraws a paper, and never
signs in. For metadata on more than a handful of papers, use arXiv's sanctioned
machine routes instead of the browser: the API or RSS (Pacing), which is what the
briefing skill's arXiv fetcher already does.

## Before you start

arXiv's robots page: "Indiscriminate automated downloads from this site are not
permitted", "our first priority is to support interactive use by human users", and
repeated requests after a `403: Access denied` "will be interpreted as an attack". So:
browse the way a reader would, one paper at a time, and stop at the first 403.

Build links with `python3 tools/sites/urls.py arxiv_abs|arxiv_pdf|arxiv_html|arxiv_bibtex|arxiv_listing|arxiv_search`.
Identifiers: `YYMM.NNNNN` (5 digits from 2015, 4 before), optional `vN`; old style
`archive[.SC]/YYMMNNN`, for example `hep-th/9901001` or `math/0611800v2`. Without a
version an id means the latest version (doc).

## Actions

### arxiv.search - Search
Tier: T0
Link: `arxiv_search "<query>" field=all|title|author|abstract size=50` (obs); documented path: the "Search or Article-id" box
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_search 'diffusion transformers' field=title>");
await page.waitForLoadState("load", { timeout: 20_000 });
const hits = await page.evaluate(() => [...document.querySelectorAll("li.arxiv-result")].slice(0, 25).map((r) => ({
  id: r.querySelector(".list-title a")?.innerText ?? null,
  title: r.querySelector(".title")?.innerText.trim() ?? null,
  authors: r.querySelector(".authors")?.innerText.replace(/^Authors:\s*/, "") ?? null,
})));
console.log({ url: await page.url(), hits });
```
Notes: the web search sorts newest submissions first by default (doc); class names are
`obs`, so fall back to the snapshot when `hits` is empty.

### arxiv.advanced-search - Advanced search
Tier: T0
Link: `https://arxiv.org/search/advanced` (doc)
Recipe:
```js
await reuseOrGoto(page, "https://arxiv.org/search/advanced");
await page.fill("<ref: first search term field>", "<terms>");
await page.selectOption("<ref: field select>", { label: "Title" });
await page.click("<ref: Search button>", { label: "run advanced search" });
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```

### arxiv.listing - Browse a category's new or monthly listing
Tier: T0
Link: `arxiv_listing cs.AI new`, `arxiv_listing cs.HC 2026-09`, `arxiv_listing cs 2026` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_listing cs.AI new>");
await page.waitForLoadState("load", { timeout: 30_000 });
const items = await page.evaluate(() => [...document.querySelectorAll("dl dt")].slice(0, 50).map((dt) => ({
  id: dt.querySelector("a[title=Abstract]")?.innerText ?? null,
  title: dt.nextElementSibling?.querySelector(".list-title")?.innerText.replace(/^Title:\s*/, "") ?? null,
})));
console.log({ count: items.length, items });
```
Notes: announcements go out Sunday to Thursday at 20:00 US Eastern, none on Friday or
Saturday (doc). For a daily digest use RSS, not the listing page.

### arxiv.abstract - Read an abstract page
Tier: T0
Link: `arxiv_abs <id>` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_abs 2401.01234>");
await page.waitForLoadState("load", { timeout: 20_000 });
const meta = await page.evaluate(() => {
  const all = (n) => [...document.querySelectorAll(`meta[name="${n}"]`)].map((m) => m.content);
  return { title: all("citation_title")[0] ?? null, authors: all("citation_author"), date: all("citation_date")[0] ?? null,
           abstract: document.querySelector("blockquote.abstract")?.innerText.replace(/^Abstract:\s*/, "") ?? null };
});
console.log(meta);
```
Notes: the `citation_*` tags and `blockquote.abstract` are `obs`.

### arxiv.versions - See and open versions
Tier: T0
Link: `arxiv_abs <id>v<N>` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_abs 2401.01234>");
const history = await page.evaluate(() => document.querySelector(".submission-history")?.innerText ?? null);
console.log({ history });
```
Notes: the "Submission history" section lists every version (doc); a withdrawn version has no download.

### arxiv.pdf - Open or save the PDF
Tier: T0
Link: `arxiv_pdf <id>` (doc)
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_abs 2401.01234>");
const saved = await page.fetch("<urls.py arxiv_pdf 2401.01234>", { saveAs: "<task folder>/2401.01234.pdf", timeout: 30_000 });
console.log({ ok: saved.ok, status: saved.status });
```
Notes: `page.fetch` from the abstract page is a same-origin request; one paper at a
time. Save only what Luis asked to read; never mirror PDFs (API terms).

### arxiv.html - Read the HTML version
Tier: T0
Link: `arxiv_html <id>` (obs); documented path: the HTML link below the PDF link on the abstract page
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_html 2401.01234>");
await page.waitForLoadState("load", { timeout: 30_000 });
const text = await page.evaluate(() => (document.querySelector("article") ?? document.body).innerText.slice(0, 60000));
console.log({ url: await page.url(), chars: text.length, text });
```
Notes: HTML is experimental and missing for a small share of papers (doc); then use the PDF.
Text is cheaper to read than a PDF.

### arxiv.bibtex - Get a BibTeX entry
Tier: T0
Link: `arxiv_bibtex <id>` (obs; arXiv does not document a BibTeX export)
Recipe:
```js
await reuseOrGoto(page, "<urls.py arxiv_bibtex 2401.01234>");
await page.waitForLoadState("load", { timeout: 20_000 });
const bibtex = await page.evaluate(() => document.body.innerText.slice(0, 5000));
console.log({ bibtex });
```
Notes: if that page does not hold an `@misc` or `@article` entry, build one from the
abstract page's metadata (`arxiv.abstract`) with `eprint`, `archivePrefix = {arXiv}` and
`primaryClass`; arXiv's own citation form is `arXiv:YYMM.NNNNNvN [category]` (doc).

### arxiv.other-formats - Source and other formats
Tier: T0
Link: `https://arxiv.org/format/<id>` (doc)
Recipe:
```js
await reuseOrGoto(page, "https://arxiv.org/format/<id>");
await page.waitForLoadState("load", { timeout: 20_000 });
console.log(await page.snapshot());
```
Notes: the source is a gzipped TeX file or tar (doc). Download it only when Luis asks.

## Stop and hand over

Common §6 applies. arXiv-specific: a `403: Access denied` page or status means stop
every arXiv request at once, for the rest of the day, and tell Luis; arXiv treats
continued requests after a 403 as an attack (doc). Never sign in, submit, replace or
withdraw: those are not in this pack.

## Pacing

3 s or more between arXiv page loads and one tab at a time (arXiv's API terms ask for
"no more than one request every three seconds" on one connection; the browser keeps
the same pace); at most 30 arXiv page loads and 10 PDFs per task. For metadata on many
papers use the API (`http://export.arxiv.org/api/query`, `max_results` slices of at
most 2,000) or RSS (`https://rss.arxiv.org/rss/<cat>`), cached for the day, with the
same 3 s spacing; never the whole corpus (arXiv points to its S3 bulk data instead).

## Research

- Robots and automated downloads, 403 handling: https://info.arxiv.org/help/robots.html (read 2026-10-01).
- API terms, one request every three seconds, one connection: https://info.arxiv.org/help/api/tou.html (read 2026-10-01).
- API user manual (query, paging, 3 s delay, caching): https://info.arxiv.org/help/api/user-manual.html (read 2026-10-01).
- Bulk data, do not download the corpus programmatically: https://info.arxiv.org/help/bulk_data.html (read 2026-10-01).
- Identifiers and versions: https://info.arxiv.org/help/arxiv_identifier.html, https://info.arxiv.org/help/arxiv_identifier_for_services.html, https://info.arxiv.org/help/versions.html (read 2026-10-01).
- URL forms for abs, pdf, format, list: https://info.arxiv.org/help/arxiv_identifier_for_services.html, https://info.arxiv.org/help/view.html, https://info.arxiv.org/help/find/index.html (read 2026-10-01).
- HTML papers: https://info.arxiv.org/about/accessible_HTML.html (read 2026-10-01).
- Search box and advanced search: https://info.arxiv.org/help/find.html (read 2026-10-01).
- Announcement schedule: https://info.arxiv.org/help/availability.html (read 2026-10-01).
- RSS: https://info.arxiv.org/help/rss.html (read 2026-10-01).
- Citation form: https://info.arxiv.org/help/faq/references.html (read 2026-10-01).
- Not documented (`obs`): `/html/<id>`, `/bibtex/<id>`, the `/search/?query=` parameters,
  `/list/<cat>/recent` and `/pastweek` (left out of `urls.py`), and the page class names.
