# Airbnb site pack

Browser recipes for **Airbnb** at `www.airbnb.com`. Read `references/sites/common.md`
first. Every action here is a read: no account, no login, no booking, no message to a
host.

**Terms line, read 2026-10-27** — documentation, not a gate. The official Terms of
Service page was opened and scanned for automated-access wording; no matching visible
sentence was found in this pass. That is not permission or legal clearance. The site
is a commercial platform whose listings are the hosts' property: use this pack only
for the reader's own trip, one result page at a time, and stop on any block.

## Before you start

- Build the link with
  `python3 tools/sites/urls.py airbnb_search Lisbon Portugal 2027-03-21 2027-03-25 adults=2`.
  The path is `City--Country`; dates and guests are URL state (verified). Add
  `region=Ishikawa` for Kanazawa when the city name is ambiguous: without the region,
  `Kanazawa--Japan` resolves to Kanezawa in Tokushima.
- Cards are `[itemprop=itemListElement]` or `div[data-testid=card-container]` — 48 on
  the probed page. A card's text reads
  `Apartment in Santo António 4.64 out of 5 average rating, 434 reviews 4.64 (434) #STAYATmyHome …`
  with the price as `€255`, and the page marks that figure as a **total**.
- **A card total is not the full cost.** Cleaning and service fees are shown later in
  the flow, not on the card, so a stay compared by card price alone flatters Airbnb
  against a hotel that states "includes taxes and fees". Read the fee breakdown
  before the number enters a comparison, and record what it covers.
- The property type is in the card text (`Apartment in …`, `Room in …`, `Home in …`):
  an entire place, a private room and a shared room are three different products and
  the search filter changes what comes back.
- Star ratings carry a review count; a 4.9 from 12 reviews is not a 4.6 from 900.
  Keep the count with the rating.

## Actions

### airbnb.search - Search homes for a city and dates and read the cards
Tier: T0
Link: `airbnb_search <city> <country> <YYYY-MM-DD> <YYYY-MM-DD> [adults=N] [region=<region>]` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await page.goto("<urls.py airbnb_search Lisbon Portugal 2027-03-21 2027-03-25 adults=2>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(9_000);
const out = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const cards = [...document.querySelectorAll("[itemprop=itemListElement], div[data-testid=card-container]")]
    .map((c) => (c.innerText || "").replace(/\\s+/g, " ").trim())
    .filter(Boolean);
  return {
    url: location.href.slice(0, 160),
    title: document.title,
    cardCount: cards.length,
    cards: cards.slice(0, 8).map((t) => t.slice(0, 200)),
    totalsSeen: (text.match(/€\\s?\\d[\\d.,]*/g) || []).slice(0, 8),
    blocked: /unusual traffic|not a robot|captcha|verify you are human|access denied|press and hold/i.test(text)
  };
})()`);
console.log(out);
```

## Stop and hand over

- A challenge, a "press and hold", a CAPTCHA or an access-denied page: call
  `await task.handOff()`, record the read as blocked, and stop. No retry through a
  challenge, no user-agent change, no proxy, no alternate route to the same data.
- A sign-in wall (some flows ask for it): hand over. This pack never signs in.
- A consent or country banner: dismiss it without accepting tracking on the reader's
  behalf, then continue.

## Pacing

- At most four searches per run, at least five seconds between navigations, one tab,
  one TaskSpace per trip. This is a commercial site with cheap bot detection: a quiet
  read is the only kind worth attempting.
- Two blocked attempts on this site ends it for the run.

## Research

- `airbnb_search` (`obs`) probed live (observed 2026-10-15) with Ego Lite 0.5.1.13 at
  `https://www.airbnb.com/s/Lisbon--Portugal/homes?checkin=2027-03-21&checkout=2027-03-25&adults=2`:
  no challenge, no consent wall, title `Airbnb | Lisbon - Vacation Rentals & Places to
  Stay - Lisbon`, 48 cards read, the page header confirmed `Mar 21 – 25, 2027 · 2
  guests`, and card totals of €255 and €351 appeared with the page marking them as
  totals for the stay.
- Re-probed 2026-10-27 with Ego Lite 0.6.1.13 for Lisbon with two adults: 48 card
  elements, no challenge, and stay totals of €480–€616 on the first visible cards.
- Airbnb Terms of Service: `https://www.airbnb.com/help/article/2908` (opened and
  scanned 2026-10-27; no matching automated-access sentence was found).
