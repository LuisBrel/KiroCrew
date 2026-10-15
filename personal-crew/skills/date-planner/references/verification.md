# Verification — Gate 2

This file owns Gate 2: no venue reaches the user unless it was checked against a
current source, or is carrying the unverified label. It is loaded in Mode C,
after ideation and before anything is composed or shown, and again whenever a
stop is added or swapped. Gate 2 has no override — not for a small plan, not for
a hurry, not for a famous place.

**The contract is shared and lives once.** The five facts, the source ladder, the
recording rule (source + retrieval date, both required), the unverified label and the
no-override rule are defined in
[`../../../sops/venue-verification.md`](../../../sops/venue-verification.md), which
`trip-planner` also links. Read it first; what follows is date-planner's craft —
worked examples, the adapter ladder and the error codes (VERIFY001/003, TIME003/004/007,
META004) that make those rules usable on an evening. The five facts keep the same
numbering there, so §1, §5 and §6 below still read correctly.

---

## 1. The failure this gate prevents

Concretely, this is the output Gate 2 exists to stop:

```
19:00  Drinks at Bar Aurora, Rua da Rosa 12. Open until 01:00.
19:30  Walk 10 min to the museum. The modern collection is the good half.
21:00  Dinner at Taberna Velha. Kitchen open late.
```

Every line is plausible. None of it was checked. On the night:

- Bar Aurora closed in 2023. The user and the person they are with stand outside
  a shuttered door and read the sign together.
- It is a Monday. The museum closes Mondays, and has for decades.
- The walk is 34 minutes, uphill, with no shade.
- Taberna Velha's kitchen shut at 22:00. Dinner is a bag of crisps.

Notice what is being risked. This is not a wrong answer in a chat window that the
user reads alone and shrugs at. **It fails in public, in front of another
person**, at a moment the user chose because it mattered to them — and the user
is the one who looks unprepared, not the model. They cannot fix it by rephrasing
the prompt. The evening is the artifact and it is already spent.

That asymmetry is the whole reason Gate 2 has no override. None of these
arguments get past it, and each one is a thing a model actually says to itself:

| The excuse | Why it fails anyway |
|---|---|
| "It's just drinks, not the anchor." | A shut door at 19:00 kills the whole evening, not one stop. |
| "The user is in a hurry." | A fast wrong plan costs them the night. A slow honest one costs 90 seconds. |
| "I have no tools this session." | Then produce §9's output. Ideas, labelled, plus a call list. |
| "It's famous, it's obviously open." | Famous places move, renovate, and close Mondays too. |
| "I'll add a caveat at the bottom." | A caveat under a confident timeline is read as boilerplate. §8. |
| "I'll write 'check before you go' on everything." | A blanket disclaimer is not a label; it names nothing to check. |

The only two permitted responses to an unchecked venue are **drop it** or **label
it** (§8). There is no third.

---

## 2. The five facts every venue needs

A venue is verified when all five are known. Four of five is not verified — it is
a venue with a known hole, and the hole gets the §8 label.

| # | Fact | "Verified" means | Not verified |
|---|---|---|---|
| 1 | **It exists, at that address, and is not permanently closed** | A current source shows the venue at the street address you will print, with no closure notice. Address on the venue's own site matches the one you write down. | The name appears somewhere. A three-year-old review. A listing with a "permanently closed" flag you scrolled past. |
| 2 | **Hours for that weekday and that date** — including kitchen close and last entry | You read the line for that specific weekday, e.g. "Friday 12:00–00:00, kitchen to 22:30", and checked the date is not a holiday or a closure period. | "Open late". A weekly range that skips the day you need. Today's hours used for a Sunday. |
| 3 | **Reservation needed, and the realistic lead time** | The venue states walk-ins/bookings, and you can say a concrete lead: "book by Wednesday", "same-day is fine before 20:00", "no bookings, queue from 19:00". | "You might want to book." "Reservations recommended" with no lead time — that is not actionable and fires VERIFY003. |
| 4 | **Price level for the specific thing suggested** | A number from a current menu or price page for what you are proposing: two glasses of wine, two mains and a bottle, two adult tickets. | A price band symbol. "Mid-range." Last year's menu. The tasting menu price when you suggested à la carte. |
| 5 | **The constraint fact, when a constraint requires one** | The exact constraint from intake, confirmed at this venue: vegetarian mains count, gluten-free handling, step-free entry, whether there is a quiet room, whether under-18s are admitted after 20:00. | "They probably have something vegetarian." A cuisine that is usually accommodating. Silence, when the user told you about an allergy. |

Fact 5 only applies when intake recorded a constraint. Facts 1–4 are always
required.

**WRONG**

```
20:15  Dinner at Casa Pedro, Rua Y 2. Well reviewed, great for a quiet dinner.
       Around €60 for two. Should be able to walk in on a Friday.
```

Diagnosis: fact 2 is entirely absent (no hours, no kitchen close), fact 3 is a
guess dressed as advice ("should be able to"), and fact 4 has no source behind
the number. Zero of the five were checked; the confident tone came from nowhere.

**RIGHT**

```
20:30  Dinner at Casa Pedro, Rua Y 2. Kitchen closes 22:30, room closes 23:30
       (their site, checked 2026-07-28). BOOK THIS — 24 covers, fills by
       Wednesday. ~€58 for two with a bottle, from the current menu.
       Vegetarian: 4 mains.
```

Diagnosis of the difference: five facts, one retrieval date, one number each. The
warmth is gone and nothing is lost — warmth is `references/output-format.md`'s
job and it comes from the detail, not from the adjectives.

---

## 3. The adapter ladder for verification

Probe what exists in this session before planning a flow that needs it: look at
the tool list you were given for (a) a maps or places tool, (b) a browser or
computer-use tool, (c) a read-only fetch/search tool. Do not call a tool to find
out whether it exists, and **never install, download, or add anything** to reach
a higher rung (SKILL.md: source presence is not a grant to install). Announce the rung you used, once, in
the plan.

| Rung | What it is | Use it for | Announce as |
|---|---|---|---|
| **1** | A purpose-built maps/places tool | Existence, address, closure state, posted hours, travel time at a stated departure time | "Checked in maps" |
| **2** | A browser driving the web UI | The venue's own hours page and menu; its listing entry; a closure notice on its own feed | "Checked their site" |
| **3** | Read-only fetch + search (WebFetch, WebSearch) + local files | Fetch the venue's own URL; search `"<venue name>" <city> opening hours`. Read the page, do not trust the search snippet | "Checked their site" |
| **4** | Manual — you produce the call list, the user confirms | Everything, when 1–3 are unavailable or return nothing current | "I could not check these; here is the call list" |

Rules that hold at every rung:

- **Verification is never delegated to a subagent.** Fan-out is for candidate
  discovery only, one agent per venue category, max 4 (SKILL.md, "Fan-out and
  state"). The orchestrator confirms hours itself, because a
  subagent that returns "verified: yes" is a claim, not a check.
- **Search for the venue, never for the person.** Every query contains a venue
  name and a city. Gate 5: no looking up the other person, and never paste
  anything they wrote into a search box.
- **A search snippet is not a source.** Snippets cache hours for months. Open the
  page.
- **Rung 4 is not a failure state.** It is a supported output with its own format
  (§9). A desk that only works with integrations is a demo.

### Rung 4: the call list format

This is the deliverable when nothing can be checked. Copy this shape exactly. It
is ordered by what would break the plan worst, it gives the words to say, and it
says what each answer changes.

```
Call list — Lisbon, Friday 2026-08-14. 3 calls, about 6 minutes.
Best time to call a restaurant: 11:00–12:00 or 16:00–18:00, not during service.

1. Casa Pedro, Rua Y 2 — this is the anchor, call it first
   Number: I do not have it. It is on their site or their map listing.
   Say:  "Hi — are you open Friday the 14th, and what time does the kitchen
          close? Do I need a table for two at 20:30? And do you have
          vegetarian mains?"
   Write down:  open Y/N ____   kitchen closes ____   booking needed Y/N ____
                vegetarian mains ____
   Changes the plan if:  kitchen closes before 22:00 -> move dinner to 20:00
                         and drop the drinks stop.
                         Fully booked -> the fallback is Adega Rio, Rua Y 14,
                         same street, no bookings.
   No answer:  try once more the next morning. If still nothing, treat it as
               closed and use the fallback — an unanswered phone on a Wednesday
               lunchtime is itself a signal.

2. Bar Aurora, Rua da Rosa 12 — 3 min from the meeting point
   Say:  "Are you open Friday evening, and until when?"
   Write down:  open until ____
   Changes the plan if:  closes before 20:00 -> meet at Casa Pedro instead,
                         20:15 instead of 20:30.

3. The museum — no call needed, but check one page
   Look at their visit page for: Friday closing time, LAST ENTRY (it is usually
   30–60 min earlier), and whether entry is by timed slot.
   Write down:  last entry ____   timed slot Y/N ____
   Changes the plan if:  last entry is before 17:30 -> the museum moves to
                         Saturday and Friday becomes dinner plus a walk.

Send me the four numbers and I will rebuild the timeline in one pass.
```

What makes that list complete: a phone-or-page target, the verbatim question, a
blank to fill, the consequence, and a no-answer branch. A call list without the
consequence column is a chore; with it, the user knows which call matters.

---

## 4. Source priority

Use the highest tier you can reach. State which tier the fact came from when it
matters — "their site" and "a listing says" are different claims.

| Tier | Source | Why it is worse than the tier above **for hours specifically** |
|---|---|---|
| **1** | The venue's own site (hours page, menu page) and the venue's phone | — Best available. The phone beats the page for tonight: a page is written once a year, a person knows about the private party on Friday. |
| **2** | A major map/listing entry the venue itself can edit | Hours are a cached copy. A change made by the venue can take weeks to appear, and closure flags are partly crowd-sourced — they both miss real closures and flag open venues. |
| **3** | Aggregators, booking platforms, city guides, "best of" lists | They copy from each other, so three aggregators agreeing is one source agreeing with itself. Booking platforms show **bookable slots**, which is not opening hours: a full night looks like a closed night. Guide articles are dated and never revised. |
| **4** | Reviews, user photos of the door, comment threads | A review's hours are the hours on the day that person visited, which may be three years ago, and the review's post date is not the visit date. Useful for one thing only: spotting a recent "they've closed" or "they've moved" comment. |

Two more rules:

- **A dated post by the venue announcing a closure outranks its own hours page.**
  A holiday-closure or renovation notice is published; the hours page is not
  updated to match. If the notice covers your date, the venue is out.
- **Two sources disagree → call.** Do not average them, do not prefer the
  convenient one, do not pick the more recent-looking one. If you cannot call,
  the venue is unverified and gets the §8 label with both figures shown.

**WRONG**

```
Open until 23:00 (some places list 22:00, but 23:00 is more common for the area).
```

Diagnosis: a disagreement resolved by invention. "More common for the area" is
not a source, and the user will arrive at 22:20 to a closing till.

**RIGHT**

```
Hours disagree: their site says 23:00, the map listing says 22:00. Treat 22:00
as the real one and be seated by 21:00, or call +351 21 000 0000 to settle it.
```

---

## 5. Day-of-week and seasonal traps

Twelve things that are true of a venue in general and false on the specific date
in the plan. Walk the list once per plan, against the ISO date and its weekday.
Resolve the weekday explicitly before you start — "Friday the 14th" is a claim
about a calendar and it is worth one second of checking.

| # | Trap | How to check it |
|---|---|---|
| 1 | **Monday closures** — museums, galleries, many kitchens, most barbers | Read the weekday list on the venue's own page. If it says "Tue–Sun", Monday is **closed**, not unstated. A missing day is a closed day. |
| 2 | **Sunday hours** — often lunch only, or the kitchen closes 2 hours earlier | Look for a separate Sunday line. Never read a "Mon–Sat" range as covering Sunday. |
| 3 | **August closures** in Portugal, Spain, Italy, France, Greece — a family restaurant simply shuts for two to four weeks | If the date falls 1–31 August, look for a dated notice on the venue's front page or feed, and prefer a call. Small owner-run places are the risk; chains are not. |
| 4 | **Public holidays** | Resolve the date against the holiday calendar for that country and city before checking hours. A holiday usually runs Sunday hours or closes the venue; museums often close the day after. If you cannot confirm the calendar, ask the user — they live there. |
| 5 | **Kitchen closes before the venue** | Two separate facts, always. Record both: `--closes` and `--kitchen-closes`. Being seated 20 minutes before the kitchen shuts is a rushed meal, and TIME004 wants **45 minutes**. |
| 6 | **Last entry before closing** | Find the words "last admission" or "last entry" on the visit page — typically 30–60 min before closing. Record `--last-entry`. TIME003 wants **15 minutes** of margin. |
| 7 | **Timed entry / slot booking** | Check whether the ticket page forces a slot. If it does, the plan must name the slot time, and the slot is the anchor — everything else moves around it. |
| 8 | **Market days** | A market exists on named days only. Check the market's own schedule, and check the reverse case too: on a market day the surrounding streets may be closed to traffic, which changes the travel mode, not just the walk. |
| 9 | **Seasonal terraces, rooftops, gardens, river boats** | Confirm the outdoor part is open in that month and does not close for wind or rain. If the venue was chosen for the terrace, the terrace is the venue: no terrace, no stop. Record a `--rain-alternative`. |
| 10 | **Private events and buy-outs** | Only a call or the venue's own events calendar shows this. Any room under about 30 covers can be taken for a birthday on a Friday. This is the single trap that no page will tell you. |
| 11 | **Renovation / temporary closure** | Look for a "temporarily closed" banner on the listing and scan the newest reviews for it. A venue can be open on its own site and shut for six weeks in reality. |
| 12 | **A venue that moved** | Compare the address on the venue's own site with the address on the listing. If they differ, the site wins, and the old address will keep appearing in search results for months. Print the address you verified, not the one you remembered. |

Fastest way to burn all twelve: name the weekday out loud, then ask "what closes
on this weekday, in this month, in this city?" before you look at any venue.

---

## 6. Travel time

Verify travel **at the actual departure hour, in the actual mode**, for the
actual weekday. The average is not the number you need; a 12-minute walk is
12 minutes at 14:00 and 12 minutes at 20:00, but a 12-minute metro hop at 20:02
on a Sunday can be 26 minutes because the line runs every 15.

Ask the routing tool for the departure time you will actually leave at. If it
cannot take a departure time, treat what it returns as an average and apply the
margin table below — do not pretend it was hour-specific.

### The six things that break a travel estimate

| Breaker | What it does | The fix, as a number |
|---|---|---|
| **Hills** | A straight-line estimate assumes flat. In Lisbon, Porto, Edinburgh, San Francisco, a 1.2 km "14 min" walk is 20–22 min and arrives warm. | Add **50%** to any walk that climbs more than about 30 m. Or route around the hill and accept the longer flat path. |
| **River, rail, and motorway crossings** | The map's straight line ignores that you must reach a bridge, tunnel, or ferry. | Never estimate from distance. Route the actual walking or transit path; the detour can double it. |
| **Transfers** | Each change costs one headway, plus the walk between platforms. | Add the **full posted headway per transfer, minimum 5 minutes**. Two transfers on a 15-minute service is 30 minutes of pure waiting. |
| **Last service** | The route exists at 20:00 and not at 00:40. | Look up the last departure for **that exact line, that weekday**, and record it in `plan.py set --return-trip`. TIME008 exists for this. |
| **Rain** | Walking slows, people shelter, taxis vanish exactly when everyone wants one. | If rain probability is **40% or higher**, price every walk over 10 minutes as transit in the fallback, and say so. |
| **A party of more than two** | Groups do not move at one person's pace: someone is in the bathroom, someone is paying. | Add **5 minutes per person over two, at every stop**. A party of six is 20 extra minutes per transition. |

### The margin rule

Two separate numbers, and they do different jobs:

1. **Travel margin: add 25% to every leg, then round up to the next 5 minutes.**
   Minimum 5 minutes on any leg. This absorbs the route — the hill, the wrong
   exit, the crossing you did not see. Stack it after the six breakers above, not
   instead of them.
2. **Buffer between stops: at least 15 minutes, at least 25 before a
   reservation** (SKILL.md Gate 3, `MIN_BUFFER_MIN` / `MIN_BUFFER_BOOKED_MIN`).
   This absorbs the people — a slow bill, a phone call, a photo.

`--travel-next` takes the **padded** number, so the buffer is measured on top of
realistic travel rather than on top of an optimistic estimate.

**WRONG**

```
20:00  Leave the bar. It's 1.1 km to dinner, so about 13 min.
20:15  Dinner. Table booked.
```

Diagnosis: distance converted to time with no route, no hill, no margin — and
15 minutes of buffer before a booked stop, which is under the 25-minute floor and
fires TIME002.

**RIGHT**

```
20:00  Leave the bar. 1.1 km but it climbs to the miradouro: 20 min walking,
       padded to 20 min from the 14 min the map gives.
20:30  Dinner, Rua Y 2. Table booked — 10 min of slack in hand.
```

---

## 7. Recording it

Verification that is not recorded does not exist: the next run of `plan.py check`
cannot see it, and neither can the user in three days. Record it as you check it,
one venue at a time.

```bash
python scripts/plan.py add-stop --slug lisbon-2026-08-14 \
    --name "Casa Pedro" --kind dinner --address "Rua Y 2" \
    --arrive 20:30 --minutes 90 --cost 58 \
    --travel-next 8 --travel-mode walk \
    --booked --book-lead "book by Wednesday" \
    --closes 23:30 --kitchen-closes 22:30 \
    --verified 2026-07-28 --source "https://<their-site>/hours" \
    --note "vegetarian: 4 mains"
```

**What constitutes verification, mechanically.**

| Flag | Value | Rule |
|---|---|---|
| `--verified` | ISO date you actually looked, e.g. `2026-07-28` | Required. Missing → **VERIFY001 ERROR**. |
| `--source` | The URL you read, or `phone 2026-07-28` | Required, and required **in addition** to `--verified`. Either one missing fires VERIFY001. |
| `--closes` | HH:MM, 24-hour | Fact 2. Feeds TIME007. |
| `--kitchen-closes` | HH:MM | Fact 2, for any stop where food is the point. Feeds TIME004 (45 min margin). |
| `--last-entry` | HH:MM | Fact 2, for museums, shows, towers, anything ticketed. Feeds TIME003 (15 min margin). |
| `--opens` | HH:MM | Use it whenever you arrive within an hour of opening. |
| `--book-lead` | e.g. `book by Wednesday` | Fact 3. Required on any `--booked` stop, or **VERIFY003 WARN**. |
| `--note` | e.g. `vegetarian: 4 mains` | Fact 5. Echo the constraint's own words verbatim — META004 matches the constraint text against the stop, so "veggie options" does not satisfy a constraint recorded as "vegetarian". |

**Known limit, and it is on you.** `plan.py` only checks that `--verified` and
`--source` are present. It cannot tell that you left out `--closes` or invented
`--kitchen-closes`. Four of Gate 2's five facts are unenforceable by the script;
a green `check` is not evidence you verified anything. Do not treat exit 0 as
permission.

**Stale verification.** `VERIFY_STALE_DAYS = 14`.

- Checked 15 or more days ago → **VERIFY002 WARN**. Re-check before presenting.
  Hours change and places close; a fortnight is the limit.
- A `--verified` date in the future → **VERIFY002 WARN**. That is a typo or a
  fabrication.
- A `--verified` date that is not a real ISO date → **VERIFY002 ERROR**.
- Writing today's date into `--verified` for a check you did last month, or did
  not do at all, is fabrication. It is the same failure as §1, with a paper trail
  that says it was fine.

**What `--unverified-ok` does.** It downgrades VERIFY001 from ERROR to WARN, and
nothing else. Specifically:

| It does | It does not |
|---|---|
| Record that you know the venue is unchecked | Make `check` exit 0 — a WARN still returns 1 unless you also pass `--warn-ok` |
| Let `plan.py approve --approved` proceed (WARNs do not block approval) | Permit the venue to be presented as verified. The §8 label is mandatory in the output |
| Make `approve` print the "still unverified, tell the user to call" list | Excuse you from giving the user a phone number and a fallback |
| Cover a stop you tried to check and could not | Cover a stop you did not try to check |

Use it for a venue you attempted and could not confirm. If you never tried, the
answer is to try, or to drop the venue.

---

## 8. The unverified label

**Exact wording, defined in the shared contract
([§4](../../../sops/venue-verification.md)) and reproduced here because a plan has to
print it — a test asserts every copy in this tree matches that file character for
character:**

```
⚠ unverified — call first
```

Where it goes — **both places, every time**:

1. **Inline, on the stop's own line**, immediately after the address. This is the
   mandatory one. A user skimming the timeline must hit the label at the moment
   they read the venue, not four lines later.
2. **In the `Unverified` row of the fallback block**, with the phone number or
   the page to check, plus the specific fallback if the venue is shut.

If the medium cannot render `⚠` (a plain ASCII terminal, an SMS), drop the glyph
and keep the rest of the string exactly as the contract writes it — `unverified — call
first`, em dash included. Never substitute a different phrase, a hyphen, or an
abbreviation: a reader looking for the label must find the same one every time.

**The rule with no exceptions: an unverified venue is never presented as
verified.** No implied hours, no "open late", no confident time you did not read
off a page.

**RIGHT**

```
22:30  Cafe Zé, Rua Z 3. ⚠ unverified — call first. 8 min walk from dinner.
       Optional stop; drop it if the evening has done its work.

Unverified   Cafe Zé — I could not reach their hours page today. Call
             +351 21 000 0000 before you set out. If they are shut, Padaria
             Nova is 3 min further along the same street and is open to 02:00
             (their site, checked 2026-07-28).
```

**WRONG — four ways, all of them things a model does**

```
22:30  Cafe Zé, Rua Z 3. Open until 01:00.
```
Diagnosis: fabrication. No page was read; "01:00" came from what a cafe in that
area probably does. This is the §1 failure verbatim.

```
22:30  Cafe Zé, Rua Z 3. Open late (probably).
```
Diagnosis: hedged fabrication. "Probably" reads as a verified fact softened, it
appears nowhere in the Unverified block, and the user will not call. Hedging is
not labelling.

```
22:30  Cafe Zé, Rua Z 3. 8 min walk from dinner.
...
Note: some details may vary — it's always worth checking ahead!
```
Diagnosis: a blanket disclaimer instead of a label. It names no venue, no phone
number, and no fallback, so it transfers zero information and reads as
boilerplate. It is also the wrong voice.

```
22:30  Cafe Zé, Rua Z 3.*
       ...
       * unverified
```
Diagnosis: the label is in a footnote. Gate 2 says inline. A footnote marker
survives no copy-paste into a message, and a user reading on a phone will not
scroll for it.

**One more rule.** An unverified stop may never be the anchor. The anchor is the
booked, fixed thing the evening is built around
(`references/plan-craft.md`); if it cannot be verified, either verify it or make
a verified stop the anchor and demote the unverified one to the optional close.

---

## 9. When nothing can be verified at all

This is a common case, not an edge case: no maps tool, no browser, no fetch. The
correct response is **not** a timed itinerary with labels stapled to it, because
a timeline is itself a claim — printing `20:30 Dinner` asserts that 20:30 works.

**The rule: with zero facts, produce ideas and a call list, not a plan.** No
clock times, no `plan.py` timeline yet. Build the plan once the user comes back
with answers; that second pass takes one message.

A weak model's instinct here is to write the beautiful itinerary anyway and
apologise in the last line. Do not. Here is the full shape to copy.

```
I have no way to check anything this session — no maps, no browser, no web
access. So this is ideas, not a plan, and every venue below is unverified.
I am not going to print times that I cannot stand behind.

Three shapes that fit Friday evening, Lisbon, ~€100 for two, low-key
(from what you have told me and state/partner.md — tiled facades, dislikes
loud rooms, vegetarian):

1. Bairro Alto, walk-first
   Drinks at a small place on Rua da Rosa, dinner nearby, dessert on the walk
   back down. ⚠ every venue unverified — call first.
   Why this one: shortest distances, so a bad hill or a late table costs you
   nothing. Wrong for you if the streets are still hot at 19:00.

2. Alfama, view-first
   Sunset at a miradouro, then dinner in the streets below.
   ⚠ every venue unverified — call first.
   Why this one: the tiled facades are on that walk. Wrong for you if it
   rains — the whole first half is outdoors and there is no cover.

3. Cais do Sodré, dinner-first
   Eat early, then a quiet late bar. ⚠ every venue unverified — call first.
   Why this one: it is the version that survives a booked-out Friday, because
   nothing depends on a specific room.

What I could not check, and therefore do not know:
  - whether any of these venues still exists, or has moved
  - Friday hours, kitchen close, and last orders for any of them
  - whether Friday 2026-08-14 is a local holiday, which would change all of it
  - whether a reservation is needed, and how far ahead
  - current prices, so the €100 figure is your number, not a costed one
  - real walking times on those hills
  - whether any terrace is open in August, or the place is shut for the month

Call list — pick one shape first, then 3 calls, about 6 minutes.
Best time to call a restaurant: 11:00-12:00 or 16:00-18:00, not during service.

1. Whichever restaurant you choose — call this one first, it sets the evening
   Say:  "Are you open Friday the 14th, what time does the kitchen close, do
          I need a table for two, and do you have vegetarian mains?"
   Write down:  open Y/N ____  kitchen closes ____  booking Y/N ____  veg ____
   Changes the plan if:  kitchen closes before 22:00 -> dinner comes first and
                         drinks come after.

2. The bar or miradouro cafe
   Say:  "Are you open Friday evening, and until when?"
   Write down:  open until ____
   Changes the plan if:  closes before 21:00 -> it becomes the opener, not the
                         close.

3. One question for you, not a call
   Is Friday 2026-08-14 a holiday or a local festival day where you are? If it
   is, half of this list runs Sunday hours and I will rebuild it.

Send me those answers and I will turn the shape you picked into an actual
timeline with times, costs, and a rain fallback — one message.
```

What makes that output honest rather than useless: it still does the thinking the
user cannot do (three shapes, the tradeoff on each, the partner detail applied),
it names every gap specifically instead of once and vaguely, and it hands over a
6-minute task with a clear payoff. What it never does is invent a fact.

If some things can be verified and others cannot, do not fall back to this
format. Build the normal plan, verify what you can, and label the rest per §8.

---

## 10. The 12-item verification checklist

Run this once per plan, before `plan.py check`, and before the plan is shown to
anyone. Every item is answerable yes/no; a "no" is either fixed or labelled.

1. **Weekday resolved.** The ISO date's actual weekday is stated, and every
   hours check was made against that weekday — not against today.
2. **Holiday check done.** The date has been checked against the local holiday
   calendar, or the user has been asked.
3. **Every venue exists now.** Current source, address matches what you will
   print, no "permanently closed" or "temporarily closed" flag.
4. **Every venue's hours for that date** are recorded, including kitchen close
   and last entry where they apply (`--closes`, `--kitchen-closes`,
   `--last-entry`).
5. **Reservation status and lead time** recorded for every stop; `--book-lead`
   set on anything `--booked`.
6. **Price recorded for the specific thing suggested**, from a current menu or
   price page — `--cost` set on every stop, `0` for free, never blank.
7. **Every intake constraint answered at the venue that has to meet it**, in the
   constraint's own words, in `--note`.
8. **Travel checked at the actual hour, in the actual mode**, with the six
   breakers from §6 applied and 25% margin added; `--travel-next` holds the
   padded number.
9. **Return trip checked** — last service for that line on that weekday, in
   `--return-trip`.
10. **Every fact carries `--source` and `--verified`**, and no `--verified` date
    is more than 14 days old or in the future.
11. **Anything unverified carries the exact §8 label**, inline and in the
    Unverified block, with a phone number and a named fallback — and no
    unverified stop is the anchor.
12. **The twelve seasonal and day-of-week traps in §5 have been walked**, not
    skimmed. Terraces, market days, August, private events.

Then, and only then:

```bash
python scripts/plan.py check state/plans/<slug>.json    # exit 0 required
```

Exit 0 means the arithmetic holds. It does not mean the venues are real — items
1 to 12 above are what mean that, and only item 10 is machine-checked.
