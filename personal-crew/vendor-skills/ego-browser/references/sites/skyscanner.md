# Skyscanner site pack

Browser recipes for **Skyscanner** at `www.skyscanner.net`. Read
`references/sites/common.md` first. Every action here is a read.

**Terms line, read 2026-10-15** — documentation, not a gate. Skyscanner's terms
state that it offers travel data "on a commercial API basis" and that it "reserves
the right to take any technical or legal action to detect and restrict unauthorized
automated access". This pack therefore reads one route at a time at human pace for
the reader's own trip, and a block is final (below).

## Before you start

- Build the link with
  `python3 tools/sites/urls.py skyscanner_search BCN LIS 2027-03-21 ret=2027-03-28 adults=2`.
- **Travellers and dates ARE URL state here** (unlike Google Flights): the probed
  page reported `2 travellers , Economy Departure date Sun, 21 Mar • Return date
  Sun, 28 Mar` straight from the link.
- The `.net` host redirects to the reader's market domain (`skyscanner.es` here)
  and returns `session_handoff` and `redirectedFrom` in the query. Read the URL the
  page actually landed on; re-navigating to the original link loops.
- The itinerary rows are `div[class*=Itinerary]` — a hashed class name, so it can
  change without notice. A page-wide price regex is not the result prices: the
  probed page matched `€ 1` fragments that are not fares. Read each itinerary's own
  element text, and re-probe this pack when the row count comes back zero.
- If the row selector returns nothing, snapshot the results region and read that,
  rather than falling back to a regex over the whole page.

## Actions

### skyscanner.search - Search one route and read the itineraries
Tier: T0
Link: `skyscanner_search <from> <to> <YYYY-MM-DD> [ret=YYYY-MM-DD] [adults=N] [currency=EUR]` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await page.goto("<urls.py skyscanner_search BCN LIS 2027-03-21 ret=2027-03-28 adults=2>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(9_000);
const out = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const rows = [...document.querySelectorAll("div[class*=Itinerary]")]
    .map((r) => (r.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 220))
    .filter(Boolean);
  return {
    url: location.href.slice(0, 200),
    title: document.title,
    rowCount: rows.length,
    rows: rows.slice(0, 8),
    travellers: (text.match(/\\d+ travellers?/) || [])[0] || "",
    blocked: /unusual traffic|not a robot|captcha|verify you are human|access denied/i.test(text)
  };
})()`);
console.log(out);
```

## Stop and hand over

- A cookie or consent banner: dismiss it without accepting tracking on the
  reader's behalf, then continue.
- A CAPTCHA, an "unusual traffic" page, or a challenge that will not clear:
  `await task.handOff()`, record the site as blocked in the plan, and stop. No
  retry through a challenge, no user-agent change, no proxy.
- A sign-in or price-alert prompt: hand over; this pack never signs in.

## Pacing

- At most six searches per run, at least five seconds between navigations, one tab,
  one TaskSpace per trip.
- Two blocked attempts on this site ends it for the run.

## Research

- `skyscanner_search` (`obs`) probed live (observed 2026-10-15) with Ego Lite
  0.5.1.13 using
  `https://www.skyscanner.net/transport/flights/bcn/lis/270321/270328/?adultsv2=2&cabinclass=economy&currency=EUR&locale=en-GB&market=ES`:
  no consent wall, no bot check, title `Cheap flights from Barcelona to Lisbon at
  Skyscanner`, redirected to `www.skyscanner.es` with the search intact,
  `div[class*=Itinerary]` matched 13 elements and `a[href*="/transport/flights"]`
  matched 8; `[data-testid=itinerary]` and `[data-testid=price-option]` matched 0,
  so the testid-based selectors documented elsewhere do not work here.
- Re-probed 2026-10-27 with Ego Lite 0.6.1.13: the page redirected to
  `www.skyscanner.es`, retained `2 travellers`, and returned nine
  `div[class*=Itinerary]` rows. The first visible rows were eDreams sponsored
  placements, not an organic ranking. Keep the sponsored label and do not use this
  page alone to declare the best fare.
