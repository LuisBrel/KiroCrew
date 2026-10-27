# Booking.com site pack

Browser recipes for **Booking.com** at `www.booking.com`. Read
`references/sites/common.md` first. Every action here is a read: no account, no
login, no booking, no message to a property.

**Terms line, read 2026-10-15** — documentation, not a gate. Booking.com's terms
say it is "not allowed to access, monitor, copy, scrape/crawl, download, reproduce,
or otherwise use anything on our Platform using any robot, spider, scraper, other
automated means, or automated assistants (including… those that operate by
interacting with or otherwise making use of your browser…)" — "whether or not you
have a commercial purpose" — and that it may seek injunctive relief. This pack is
the reader's own trip, read one page at a time; a block is final, and the plan must
carry the alternative (the reader reads the price themselves, recorded as
owner-read).

## Before you start

- Build the link with
  `python3 tools/sites/urls.py booking_search Lisbon 2027-03-21 2027-03-28 adults=2`.
  Destination, dates, occupancy and currency are all URL state (verified).
- Property cards are `[data-testid=property-card]` — 25 on the probed page. A
  card's text reads
  `Gulbenkian Park Residence … Avenidas Novas, Lisbon Show on map 2.6 km from downtown Subway Access Scored 7.4 7.4 Good 5 reviews Standard Double Room 2 twin be…`,
  so the name, district, distance, rating, review count and room type are in one
  string.
- A card can be **sponsored**: some carry `Featured This property matches your
  criteria and may be ranked higher in your search results. It will pay us a higher
  commission if you make a booking.` Keep that text with the row, and never present
  a sponsored card as though ranking decided it.
- Read the price from the card's own element, never from a page-wide regex: the
  probed page also matched `€ 500` / `€ 370` in unrelated text.
- The card price excludes city tax and any property fee unless the card says
  otherwise, so the plan records what the price covers.

## Actions

### booking.search - Search a stay and read the property cards
Tier: T0
Link: `booking_search <destination> <YYYY-MM-DD> <YYYY-MM-DD> [adults=N] [rooms=N] [children=N] [currency=EUR]` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await page.goto("<urls.py booking_search Lisbon 2027-03-21 2027-03-28 adults=2>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(8_000);
const out = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const cards = [...document.querySelectorAll("[data-testid=property-card]")]
    .map((c) => (c.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 240))
    .filter(Boolean);
  return {
    url: location.href.slice(0, 200),
    title: document.title,
    cardCount: cards.length,
    cards: cards.slice(0, 8),
    occupancy: (text.match(/\\d+ adults?[^.]{0,40}/) || [])[0] || "",
    blocked: /unusual traffic|not a robot|captcha|verify you are human|access denied/i.test(text)
  };
})()`);
console.log(out);
```

## Stop and hand over

- A cookie or consent banner: dismiss it without accepting tracking on the
  reader's behalf, then continue.
- `unusual traffic`, a CAPTCHA, an interstitial that will not clear, or a sign-in
  prompt: `await task.handOff()`, record the source as blocked, and stop. Never
  retry through a challenge, never change the user agent, never route around it.
- Two blocked attempts on this site ends the site for the run.

## Pacing

- At most six searches per run, at least five seconds between navigations, and one
  occupancy configuration per search (a second occupancy is a second search).
- Read the first page of results; paging is a separate, deliberate decision.

## Research

- `booking_search` (`obs`) probed live (observed 2026-10-15) with Ego Lite 0.5.1.13 at
  `https://www.booking.com/searchresults.html?ss=Lisbon&checkin=2027-03-21&checkout=2027-03-28&group_adults=2&no_rooms=1&group_children=0&selected_currency=EUR&lang=en-us`:
  no consent wall, no bot check, title `Booking.com: Hotels in Lisbon. Book your
  hotel now!`, 25 `[data-testid=property-card]` cards, EUR prices.
- Re-probed 2026-10-27 with Ego Lite 0.6.1.13: 25 property cards, the occupancy
  read back as `2 adults · 0 children · 1 room`, and no challenge. Prices included
  examples with and without stated taxes, so the card text still decides whether a
  total is comparable.
