# Google Flights site pack

Browser recipes for **Google Flights** at `www.google.com/travel/flights`. Read
`references/sites/common.md` first. Every action here is a read: nothing is
submitted, no account is signed into, and no server-side state changes.

**Terms line, read 2026-10-15** — documentation, not a gate. Google's terms bar
"automated queries of any sort to Google's system without express permission", and
its robots file disallows the Flights search and booking pages to crawlers. What
this pack does is drive a page a person is looking at, one route at a time, for
their own trip; a block or a challenge is treated as final and handed over (below).

## Before you start

- Build the link with
  `python3 tools/sites/urls.py google_flights_search BCN LIS 2027-03-21 ret=2027-03-28`.
  The natural-language `q=` form is the stable one; the `tfs=` protobuf blob is
  deliberately not built here.
- **Travellers are not URL state.** Probed 2026-10-15: appending `for 2 adults` to
  `q=` left the traveller control reading "1 passenger" and the fares stayed on the
  one-adult round trip. Run `passengers` before reading any total, and say in the
  plan how many travellers the number covers.
- Result rows are `li.pIav2d`. A row's text reads
  `3:50 PM – 4:55 PM VuelingIberia 2 hr 5 min BCN–LIS Nonstop 100 kg CO2e Avg emissions €97 round trip`,
  so departure, arrival, carrier, duration, stops, emissions and the round-trip
  price are all in one string.
- The list renders client-side: wait about six seconds after the load or the page
  reports no results.
- The first page carried 15 itineraries (30 rows, outbound and return). There is
  pagination below the list; read the visible page rather than assuming it is all.

## Actions

### google-flights.search - Search one route and read the itineraries
Tier: T0
Link: `google_flights_search <from> <to> <YYYY-MM-DD> [ret=YYYY-MM-DD] [currency=EUR]` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");   // reuse the space across rounds
await page.goto("<urls.py google_flights_search BCN LIS 2027-03-21 ret=2027-03-28>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(6_000);
const out = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const rows = [...document.querySelectorAll("li.pIav2d")]
    .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 220));
  return {
    url: location.href,
    title: document.title,
    rows: rows.slice(0, 12),
    rowCount: rows.length,
    blocked: /unusual traffic|not a robot|captcha|verify you are human/i.test(text)
  };
})()`);
console.log(out);
```

### google-flights.passengers - Set the traveller count before reading a price
Tier: T0
Recipe:
```js
const page = (await task.pages())[0];
// The traveller dialog is NOT in the accessibility snapshot, so it cannot be driven
// by a snapshot ref: click the DOM element by its accessible name, and prove the
// result by reading the page back.
const clickByName = (name) => `(() => {
  const wanted = ${JSON.stringify(name)};
  const b = [...document.querySelectorAll("button")]
    .find((x) => ((x.getAttribute("aria-label") || x.innerText || "").trim() === wanted));
  if (!b) return { ok: false, why: "button not found: " + wanted };
  b.click();
  return { ok: true };
})()`;
console.log(await page.evaluate(`(() => {
  const b = [...document.querySelectorAll("button")].find((x) => /change number of passengers/i.test(x.getAttribute("aria-label") || ""));
  if (!b) return { ok: false, why: "traveller control not found" };
  b.click();
  return { ok: true };
})()`));
await page.waitForTimeout(1_500);
console.log(await page.evaluate(clickByName("Add adult")));
await page.waitForTimeout(1_200);
console.log(await page.evaluate(clickByName("Done")));
await page.waitForTimeout(4_500);
const after = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const label = [...document.querySelectorAll("button")].map((b) => b.getAttribute("aria-label") || "").find((l) => /passenger/i.test(l)) || "";
  return {
    travellers: label,
    pricedFor: (text.match(/taxes \\+ fees for \\d+ adult[s]?/) || [])[0] || "",
    rows: [...document.querySelectorAll("li.pIav2d")].map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 120)).slice(0, 3)
  };
})()`);
console.log(after);
```
**Verified 2026-10-15.** The page's own line said `taxes + fees for 1 adult` before
and `taxes + fees for 2 adults` after, the control read `2 passengers`, and the same
three itineraries went €86 → €174, €97 → €195, €98 → €206. So the displayed fare is
per the traveller count, and a two-adult price is roughly double the one-adult price
on this route — never quote a group total without running this first and reading the
`taxes + fees for N adults` line back as proof. If the control still reads the old
count afterwards, the click did not take: hand the page over rather than reporting
the fare.

## Stop and hand over

- A consent or country interstitial: dismiss it, and if the page bounces, navigate
  the deep link once more. Never accept a tracked-consent choice on the reader's
  behalf.
- `unusual traffic`, a CAPTCHA, or any "verify you are human" page: call
  `await task.handOff()`, record the source as blocked in the plan, and stop. No
  retry, no workaround, no alternate route to the same data.
- A sign-in prompt: hand over. This pack never signs in to Google.

## Pacing

- At most six searches per run, at least four seconds between navigations, one tab,
  one TaskSpace per trip.
- Two blocked attempts on this site ends it for the run, recorded as blocked.

## Research

- `google_flights_search` (`obs`) probed live (observed 2026-10-15) with Ego Lite
  0.5.1.13 at
  `https://www.google.com/travel/flights?q=Flights%20from%20BCN%20to%20LIS%20on%202027-03-21%20through%202027-03-28&curr=EUR&hl=en`:
  no consent wall, no bot check, title `Barcelona to Lisbon | Google Flights`,
  30 rows, EUR fares (€87–€107 on that date).
- Re-probed 2026-10-27 with Ego Lite 0.6.1.13: the same deep link rendered 30
  rows, no challenge, with visible round-trip fares from €96–€128.
