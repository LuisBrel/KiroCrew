# SJ (sj.se) site pack

Browser recipes for **SJ**, Sweden's national rail operator, at `www.sj.se`. Read `references/sites/common.md` first. Every action here is a read;
nothing in this pack submits, buys, reserves or changes a setting. Booking a ticket is
a T2 action with its own gate and is deliberately not covered here.

**Terms line, read 2026-10-15 — NOT VERIFIED.** SJ publishes its travel and purchase
terms at `https://www.sj.se/en/about-sj/terms-and-conditions`, but a website-use
clause about automated access was not found in this pass, so this pack records the
gap rather than a claim. One related signal, deliberately not treated as a verdict:
SJ publicly stopped a third-party ticket tool in 2026, so this is a site with a
demonstrated interest in how its pages are reached. Read the terms at that URL and
record the finding here before reusing this pack as a template for another operator.

## Before you start

- Build links with `python3 tools/sites/urls.py sj_journey "<from>" "<to>" YYYY-MM-DD`.
  The journey deep link is `/en/search-journey/choose-journey/<from>/<to>/<date>` and
  takes free-text station names (`Stockholm Central`, `Narvik station`).
- **Travellers are not URL state.** There is no working `?adults=N` parameter: the
  count lives in app state and is lost on any filter change or re-search, so every
  run must re-apply it (recipe below). Verified by price: 1 adult 2 211 SEK vs
  2 adults 4 422 SEK for the same departure.
- A fresh session gets a **language dialog** (`Välj ett språk / Choose a language`).
  It sits in a `div[role=presentation]` with `z-index 9999` and silently swallows
  every other click, so dismiss it before touching the page. Choosing English can
  bounce you to `https://www.sj.se/?lang=sv` instead of keeping the deep link:
  after dismissing, check `page.url()` and re-navigate once if it bounced. With a
  language cookie already set the dialog stops appearing.
- The results list is complete for the day — there is no pagination and no
  "show more" control, so the card count is the day's full set.
- SJ's own **Changes** chip only offers `Journeys without changes` and
  `All journeys`; there is no "max N changes" filter, so filter on changes by
  reading the cards, not with the UI.
- `?travel-without-changes=true` is accepted in the URL but inert: results and the
  chip label are unchanged. Do not rely on it.

## Actions

### sj.journey-search - Search one date and read the departures
Tier: T0
Link: `sj_journey "<from>" "<to>" YYYY-MM-DD` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");   // reuse the space across rounds
await page.goto("<urls.py sj_journey 'Stockholm Central' 'Narvik station' 2027-01-04>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(7_000);                          // SPA renders the list client-side
let snap = await page.snapshot();                          // refs above are not reusable across runs
const lang = String(snap).match(/button \[ref=(\d+)\][\s\S]{0,200}?text "English"/);
if (lang) {
  await page.click("ref=" + lang[1]);
  await page.waitForTimeout(2_500);
  if (!/choose-journey/.test((await page.info()).url || "")) {   // bounced to the home page
    await page.goto("<urls.py sj_journey 'Stockholm Central' 'Narvik station' 2027-01-04>",
                    { timeout: 30_000, waitUntil: "domcontentloaded" });
    await page.waitForTimeout(7_000);
  }
}
const label = await page.evaluate(`(() => [...document.querySelectorAll("button")]
  .map((b) => b.getAttribute("aria-label") || "").find((l) => /adult|traveller/i.test(l)) || "")()`);
console.log({ travellers: label });
const departures = await page.evaluate(`(() => [...document.querySelectorAll("button")]
  .filter((b) => /Departure time/.test(b.innerText || ""))
  .map((b) => (b.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 300)))()`);
console.log({ url: (await page.info()).url, departures });
```
Notes: each card's accessible text starts with a machine-readable prefix —
`Departure time HH:MM, Arrival time HH:MM, price from N Swedish kronor,
Travel time N hours and N minutes, N changes, Available travel classes: …,
first <operator>, then <operator> … .` Parse that prefix rather than the rendered
card. `N changes` also renders as `no changes` when a trip is direct. Setting the
traveller count walks the dialog `1 adult, Press to change` → `Add traveller` →
menu `Adult` → `Save`; the price difference confirms it took.

### sj.release-notice - Read the ticket release window from the home page
Tier: T0
Link: `https://www.sj.se/` (doc)
Recipe:
```js
const task = await taskSpace("<goal>");
const page = (await task.pages())[0] || task.page("p1");
await page.goto("https://www.sj.se/", { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(4_000);
const notices = await page.evaluate(`(() => {
  const t = (document.body.innerText || "").replace(/\\s+/g, " ");
  return (t.match(/([^.]*?(släpper|släpps|köpa resor|biljetter|tickets|on sale)[^.]*\\.)/gi) || []).slice(0, 6);
})()`);
console.log({ notices });
```
Notes: this is where SJ announces how far ahead tickets are sold
("Du kan köpa resor till och med <date>") and any route held back
("Resor med nattåg Stockholm-Luleå-Narvik släpps vid ett senare tillfälle").
A search that returns only multi-change itineraries for a long-distance route is
usually this notice, not a missing connection — read it before reporting.

## Stop and hand over

- A sign-in wall, a MitID/BankID step, a CAPTCHA or an "unusual activity" page: stop.
  Call `task.handOff()`, end the round, and say what Luis must do.
- Buying, reserving, changing or cancelling a ticket is T2 and outside this pack:
  prepare the journey, then hand the screen to Luis to pay (`task.handOff()`).
- A task space the user takes over is frozen for the agent. Never call
  `task.finish()` on a space that later rounds must reuse — keep it agent-owned.

## Pacing

- One journey search per minute at most, and space repeat rounds by at least a
  minute: this is a retail site, not a feed. An hourly watch is fine.
- A full search round costs about 25–30 s (5–7 s of that is SPA render time).
- Stop at the first 403 or 429; do not retry through it.

## Research

- SJ "Choose journey" view: <https://www.sj.se/en/search-journey/choose-journey/Stockholm%20Central/Narvik%20station/2027-01-04> (observed 2026-10-12; card prefix format, filter states and the language dialog as written above).
- SJ home page release notice: <https://www.sj.se/> (observed 2026-10-12; sales window and the withheld Stockholm–Luleå–Narvik night train).
- Working example of a full watch built on this pack:
  `~/.kiro/crew/workspace/sj-monitor/` (fetch script, hourly cron, versioned artifact).
- The deep link, the card text format and the release notice are observed, not
  documented (`obs`).
