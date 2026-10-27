# Opodo site pack

Browser recipes for **Opodo Spain** at `www.opodo.es`. Read
`references/sites/common.md` first. Every action here is a read: no account, no
login, no booking, no price freeze, no alert activation and no purchase.

**Terms line, read 2026-10-27** — documentation, not a gate. The general sales
conditions were opened and searched for automated-access language; no matching
clause was found in the visible page text during this pass. That is not legal
clearance. Use one route at a time for the reader's own trip, do not bulk-scrape,
and treat a block as final.

## Before you start

- Build the link with
  `python3 tools/sites/urls.py opodo_flights_search BCN LIS 2027-03-21 ret=2027-03-28 adults=2`.
- Route, dates and adults ARE URL state. The observed round-trip URL uses
  `/travel/#results/type=R;...`; a one-way search uses `type=O` and omits `ret`.
  IATA codes work in `from`/`to`. After an in-page search Opodo may replace them
  with internal numeric airport ids; do not re-navigate to the pre-search URL merely
  because the route changed shape.
- The homepage form can open its result in a second tab. Prefer the deep link. If
  the form was used, inspect `page.receipt.popups` or `task.tabs()` and adopt the
  result tab in the same TaskSpace.
- Itinerary cards are `[data-testid=itinerary]`. The displayed headline can be a
  **Prime/member price** and the card also prints a normal price. Keep both, name
  which is which, and use the normal price for a like-for-like comparison unless
  the traveller actually has the membership.
- Prices are printed **per passenger**, not as the party total. Read the traveller
  control and multiply only when producing a labelled party total.
- The page contains marketing promotions and price-freeze offers. Do not click
  “Congela este precio”, “Selecciona un vuelo”, price alerts or “Iniciar sesión”.

## Actions

### opodo.search - Search a flight route and read itinerary card prices
Tier: T0
Link: `opodo_flights_search <from> <to> <YYYY-MM-DD> [ret=YYYY-MM-DD] [adults=N]` (obs)
Recipe:
```js
const task = await taskSpace("<goal>");
console.log({ taskSpaceId: task.spaceId });
const page = (await task.pages())[0] || task.page("p1");
await page.goto("<urls.py opodo_flights_search BCN LIS 2027-03-21 ret=2027-03-28 adults=2>",
                { timeout: 30_000, waitUntil: "domcontentloaded" });
await page.waitForTimeout(12_000);
const out = await page.evaluate(`(() => {
  const text = (document.body.innerText || "").replace(/\\s+/g, " ");
  const rows = [...document.querySelectorAll('[data-testid="itinerary"]')]
    .map((row) => (row.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 900))
    .filter(Boolean);
  const numericInputs = [...document.querySelectorAll("input")]
    .map((input) => input.value)
    .filter((value) => /^\\d+$/.test(value));
  return {
    url: location.href,
    title: document.title,
    rowCount: rows.length,
    rows: rows.slice(0, 10),
    numericInputs: numericInputs.slice(0, 12),
    blocked: /captcha|verify you are human|access denied|unusual traffic|sospechoso|robot/i.test(text)
  };
})()`);
console.log(out);
```
Notes: assert that the traveller control shows the requested count before using a
price. If only one traveller appears, change it in the page and search again; never
quote a group total from an unlabelled per-passenger fare.

## Stop and hand over

- A cookie or consent wall: reject optional tracking where offered, then continue.
- A sign-in wall, CAPTCHA, “verify you are human”, suspicious-traffic or access-denied
  page: `await task.handOff()`, record the source as blocked, and stop. Never sign
  in, solve the challenge, change the user agent or route around it.
- A payment, price-freeze or booking step: stop. The user performs it themselves.

## Pacing

- At most six searches per run, at least five seconds between navigations, one
  route at a time, one tab for this site. Two blocked attempts ends Opodo for the run.

## Research

- `opodo_flights_search` (`obs`) probed live (observed 2026-10-27) with Ego Lite
  0.6.1.13 at
  `https://www.opodo.es/travel/#results/type=R;from=BCN;to=LIS;dep=2027-03-21;ret=2027-03-28;adults=2;buyPath=FLIGHTS_HOME_SEARCH_FORM;internalSearch=true`:
  no bot check, title `Vuelos Baratos Opodo | Las mejores ofertas en billetes de avión`,
  six `[data-testid="itinerary"]` rows on the first rendered page, the traveller
  control showed `2`, and fares were displayed per passenger with separate Prime
  and normal prices. A one-way `type=O` URL also rendered five rows. The homepage
  consent dialog offered explicit reject/accept controls; the rejection path was used.
- General sales conditions: `https://www.opodo.es/condiciones-generales-de-venta/`
  (opened and scanned 2026-10-27; no matching automated-access sentence was found).
